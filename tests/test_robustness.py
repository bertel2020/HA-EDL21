"""Tests with the real pysml: parsing, connection handling and setup input."""

import asyncio
import errno
from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from sml import Crc, SmlBase

from custom_components.edl21.config_flow import _async_validate, _url_host
from custom_components.edl21.const import DOMAIN
from custom_components.edl21.diagnostics import async_get_config_entry_diagnostics

CREATE = "sml.asyncio.SmlSerialProtocol._create_connection"
ENERGY = {"objName": "1-0:1.8.0*255", "value": 100, "unit": "kWh"}


async def _setup(hass: HomeAssistant, port="socket://meter.invalid:2000", **options):
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": port}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_parses_a_real_telegram() -> None:
    """pysml and bitstring can parse an SML frame."""
    value = bytes.fromhex("77070100100700ff0101621b520055000004d201")
    body = bytes.fromhex("76050000000162006200726307017701040a01450101") + b"\x71" + value
    body += b"\x01\x01"
    body += b"\x63" + Crc.crc16(body).to_bytes(2, "big") + b"\x00"
    pad = -len(body) % 4
    esc = b"\x1b" * 4
    head = esc + b"\x01" * 4 + body + b"\x00" * pad + esc + b"\x1a" + bytes([pad])
    frames = (head + Crc.crc16(head).to_bytes(2, order) for order in ("little", "big"))
    frame = next(frame for frame in frames if Crc.verify_fcs(frame))

    _, parsed = SmlBase.find_frame(frame)

    entry = parsed[0]["messageBody"]["valList"][0]
    assert (entry["objName"], entry["value"]) == ("1-0:16.7.0*255", 1234)


async def test_retries_after_connection_loss(hass: HomeAssistant) -> None:
    """Errors pysml does not handle are retried; unload stops a waiting retry."""
    calls, waiting, release = [], asyncio.Event(), asyncio.Event()
    transport = MagicMock()
    real_sleep = asyncio.sleep

    async def sleep(delay, *args):
        if delay == 1:
            return
        if delay != 10:
            return await real_sleep(delay, *args)
        if len(calls) >= 2:
            waiting.set()
            await release.wait()

    async def create(self):
        calls.append(1)
        if len(calls) >= 2:
            raise OSError(errno.EHOSTUNREACH, "No route to host")
        return transport, self

    with patch(CREATE, create), patch("sml.asyncio.asyncio.sleep", sleep):
        entry = await _setup(hass)
        entry.runtime_data._proto._impl.connection_lost(OSError("lost"))  # noqa: SLF001
        async with asyncio.timeout(2):
            await waiting.wait()
        assert len(calls) == 2
        assert await hass.config_entries.async_unload(entry.entry_id)
        release.set()
        await real_sleep(0.05)

    assert len(calls) == 2


async def test_setup_retries_when_first_connect_fails(hass: HomeAssistant) -> None:
    """A failed first connection puts the entry into setup retry, not 'loaded'."""
    calls = []

    async def create(self):
        calls.append(1)
        raise OSError(errno.EHOSTUNREACH, "No route to host")

    with patch(CREATE, create):
        entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://meter.invalid:2000"})
        entry.add_to_hass(hass)
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.SETUP_RETRY
        await asyncio.sleep(0.05)

    assert len(calls) == 1  # no background retry keeps running


async def test_unload_stops_http_polling(hass: HomeAssistant) -> None:
    """The HTTP poll task ends with the entry."""

    async def poll(self):
        await asyncio.Event().wait()

    with patch("sml.asyncio.SmlHttpProtocol._poll", poll):
        entry = await _setup(hass, port="http://meter.invalid/sml")
        task = entry.runtime_data._proto._impl._task  # noqa: SLF001
        assert await hass.config_entries.async_unload(entry.entry_id)
        await asyncio.sleep(0)

    assert task.cancelled()


async def test_first_value_after_outage(hass: HomeAssistant, sml, freezer) -> None:
    """The update interval does not hold back the first value after an outage."""
    await _setup(hass, update_interval=600)
    sml([ENERGY])
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=240))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    sml([{**ENERGY, "value": 200}])
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, "1EBZ0100001234_1-0:1.8.0*255"
    )
    assert hass.states.get(entity_id).state == "200"


async def test_devices_without_telegram(hass: HomeAssistant, sml) -> None:
    """Known meters get diagnostic sensors at once; the button has its own device."""
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"})
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "1EBZ0100001234")}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    assert registry.async_get_entity_id("sensor", DOMAIN, "1EBZ0100001234_reconnects")
    button = registry.async_get_entity_id("button", DOMAIN, f"{entry.entry_id}_test_connection")
    reader = devices.async_get(registry.async_get(button).device_id)
    assert reader.identifiers == {(DOMAIN, f"reader_{entry.entry_id}")}
    assert not registry.async_get_entity_id("sensor", DOMAIN, f"reader_{entry.entry_id}_reconnects")


@pytest.mark.parametrize(
    ("port", "error"),
    [("socket://host:99999", "invalid_port"), ("garbage", "cannot_connect")],
)
async def test_rejects_unusable_ports(port: str, error: str) -> None:
    """Bad input yields an error instead of an entry or an exception."""
    assert await _async_validate(port) == error


def test_url_host() -> None:
    """IPv6 addresses are bracketed, other separators are rejected."""
    assert _url_host(" fd00::1 ") == "[fd00::1]"
    assert _url_host("[fd00::1]") == "[fd00::1]"
    assert _url_host("meter.local") == "meter.local"
    assert _url_host("host:2000") is None
    assert _url_host("a/b") is None


async def test_diagnostics_while_setup_retries(hass: HomeAssistant) -> None:
    """A reader that never connected is not reported as running."""

    async def create(self):
        raise OSError(errno.EHOSTUNREACH, "No route to host")

    with patch(CREATE, create):
        entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://meter.invalid:2000"})
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert (await async_get_config_entry_diagnostics(hass, entry))["running"] is False


async def test_unexpected_error_in_reconnect_is_retried(hass: HomeAssistant, sml) -> None:
    """Any exception during a reconnect is logged and retried, not lost."""
    impl = sml.proto._impl  # noqa: SLF001
    original = impl._reconnect  # noqa: SLF001  # replaced by the guard during setup
    entry = await _setup(hass)
    original.side_effect = [ValueError("bad url"), None]
    await impl._reconnect()  # noqa: SLF001
    await hass.async_block_till_done()
    assert original.call_count == 2
    assert entry.runtime_data.reconnects == 1  # only the successful one counts


async def test_reconnect_without_transport_is_not_counted(hass: HomeAssistant, sml) -> None:
    """pysml may swallow an error and leave no transport; that is no reconnect."""
    entry = await _setup(hass)
    impl = sml.proto._impl  # noqa: SLF001
    impl._transport = None  # noqa: SLF001
    await impl._reconnect()  # noqa: SLF001
    assert entry.runtime_data.reconnects == 0
