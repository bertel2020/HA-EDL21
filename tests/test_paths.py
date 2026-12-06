"""Tests for validation, error and edge paths."""

from datetime import timedelta
from unittest.mock import MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from sml import SmlGetListResponse

from custom_components.edl21 import async_remove_config_entry_device, async_unload_entry
from custom_components.edl21.button import EDL21TestButton
from custom_components.edl21.config_flow import _async_validate
from custom_components.edl21.const import DOMAIN
from custom_components.edl21.diagnostics import async_get_config_entry_diagnostics
from custom_components.edl21.sensor import EDL21

OPEN = "custom_components.edl21.config_flow.asyncio.open_connection"
POWER = {"objName": "1-0:16.7.0*255", "value": 250, "unit": "W"}
ENTITY = "1EBZ0100001234_1-0:16.7.0*255"


async def _setup(hass: HomeAssistant, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"}, options=options
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, unique_id: str = ENTITY):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    return hass.states.get(entity_id)


# --- config flow -----------------------------------------------------------


async def test_validate_socket(tmp_path) -> None:
    """Sockets are checked by connecting; serial URLs and paths are checked cheaply."""
    assert await _async_validate("socket://:2000") == "invalid_port"
    assert await _async_validate("sokcet://1.2.3.4:2000") == "invalid_port"
    assert await _async_validate("http://meter.invalid/sml") is None
    writer = MagicMock()
    with patch(OPEN, return_value=(None, writer)):
        assert await _async_validate("socket://1.2.3.4:2000") is None
    writer.close.assert_called_once()
    with patch(OPEN, side_effect=OSError):
        assert await _async_validate("socket://1.2.3.4:2000") == "cannot_connect"
    assert await _async_validate("rfc2217://host:2000") is None
    device = tmp_path / "ttyUSB0"
    device.touch()
    assert await _async_validate(str(device)) is None


async def test_flow_shows_errors_and_recovers(hass: HomeAssistant, sml) -> None:
    """Invalid input is reported and the next attempt can succeed."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "tcp"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "bad/host", "port": 2000}
    )
    assert result["errors"] == {"base": "invalid_port"}
    with patch(OPEN, side_effect=OSError):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"host": "1.2.3.4", "port": 2000}
        )
    assert result["errors"] == {"base": "cannot_connect"}

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "serial"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"serial_port": "/dev/does-not-exist"}
    )
    assert result["errors"] == {"base": "cannot_connect"}


# --- button ----------------------------------------------------------------


async def test_button_reports_not_ready_and_timeout(hass: HomeAssistant, sml) -> None:
    """The test button explains an unstarted reader and a silent meter."""
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"})
    entry.add_to_hass(hass)
    button = EDL21TestButton(entry)
    button.hass = hass
    with patch("custom_components.edl21.button.persistent_notification.async_create") as notify:
        await button.async_press()
        assert "not running" in notify.call_args.args[1]

    entry = await _setup(hass)
    button = EDL21TestButton(entry)
    button.hass = hass
    with (
        patch("custom_components.edl21.sensor.TEST_TIMEOUT", 0.05),
        patch("custom_components.edl21.button.persistent_notification.async_create") as notify,
    ):
        await button.async_press()
    assert "No telegram" in notify.call_args.args[1]


# --- integration and diagnostics -------------------------------------------


def _device(identifier: str) -> MagicMock:
    device = MagicMock()
    device.identifiers = {(DOMAIN, identifier)}
    return device


async def test_reader_device_cannot_be_removed(hass: HomeAssistant, sml) -> None:
    """The reading head device (test button) stays."""
    entry = await _setup(hass)
    assert not await async_remove_config_entry_device(
        hass, entry, _device(f"reader_{entry.entry_id}")
    )


async def test_removed_meter_is_recreated_on_next_telegram(hass: HomeAssistant, sml) -> None:
    """Removing an active meter does not leave it without sensors."""
    entry = await _setup(hass)
    sml([POWER])
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id.startswith("1EBZ0100001234_"):
            registry.async_remove(entity.entity_id)
    assert await async_remove_config_entry_device(hass, entry, _device("1EBZ0100001234"))
    sml([POWER])
    await hass.async_block_till_done()
    assert registry.async_get_entity_id("sensor", DOMAIN, "1EBZ0100001234_1-0:16.7.0*255")
    assert registry.async_get_entity_id("sensor", DOMAIN, "1EBZ0100001234_last_telegram")


async def test_removal_without_runtime_data(hass: HomeAssistant) -> None:
    """A device of an entry that never started can be removed."""
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"})
    assert await async_remove_config_entry_device(hass, entry, _device("1EBZ0100001234"))


async def test_diagnostics_of_running_entry(hass: HomeAssistant, sml) -> None:
    """Diagnostics list connection type and seen OBIS codes, not the address."""
    entry = await _setup(hass)
    sml([POWER])
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["connection_type"] == "socket"
    assert result["seen_obis"] == {"1-0:16.7.0*255": True}
    assert "1.2.3.4" not in str(result)


# --- telegrams -------------------------------------------------------------


def _message(vals, server_id="1 EBZ01 0000 1234") -> SmlGetListResponse:
    msg = SmlGetListResponse.__new__(SmlGetListResponse)
    dict.update(msg, serverId=server_id, valList=vals)
    return msg


async def test_odd_telegrams_are_ignored(hass: HomeAssistant, sml) -> None:
    """Other messages, missing server IDs and entries without OBIS create nothing."""
    entry = await _setup(hass)
    api = entry.runtime_data
    api.event("not a list response")
    sml([POWER], server_id=None)
    sml([{"value": 1}, POWER])
    await hass.async_block_till_done()
    assert list(api.seen_obis) == ["1-0:16.7.0*255"]


async def test_telegram_before_platform_is_dropped(hass: HomeAssistant, sml) -> None:
    """A telegram that arrives before the sensors are set up creates no entities."""
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"})
    entry.add_to_hass(hass)
    api = EDL21(hass, entry)
    api.event(_message([POWER]))
    assert api.last_telegram is not None
    assert api.seen_obis == {}


async def test_update_interval_and_minimum_change(hass: HomeAssistant, sml, freezer) -> None:
    """Values inside the interval or below the minimum change are not written."""
    await _setup(hass, update_interval=60, min_change=10)
    sml([POWER])
    await hass.async_block_till_done()
    sml([{**POWER, "value": 400}])  # inside the interval
    await hass.async_block_till_done()
    assert _state(hass).state == "250"

    freezer.tick(timedelta(seconds=61))
    sml([{**POWER, "value": 255}])  # below the minimum change
    await hass.async_block_till_done()
    assert _state(hass).state == "250"

    sml([{**POWER, "value": 300}])
    await hass.async_block_till_done()
    assert _state(hass).state == "300"


async def test_non_numeric_value_is_written_as_text(hass: HomeAssistant, sml) -> None:
    """Values that are neither text nor numbers are converted to text."""
    await _setup(hass)
    sml([{"objName": "1-0:96.5.0*255", "value": b"ab"}])
    await hass.async_block_till_done()
    assert _state(hass, "1EBZ0100001234_1-0:96.5.0*255").state == "b'ab'"


async def test_diagnostic_sensor_follows_telegrams(hass: HomeAssistant, sml, freezer) -> None:
    """The last-telegram sensor is refreshed by the periodic check, at most once a minute."""
    await _setup(hass)
    sml([POWER])
    await hass.async_block_till_done()
    first = _state(hass, "1EBZ0100001234_last_telegram").state

    freezer.tick(timedelta(seconds=90))
    sml([POWER])
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, "1EBZ0100001234_last_telegram").state != first


async def test_button_texts_are_translated(hass: HomeAssistant, sml) -> None:
    """The notification uses the UI language and falls back to English."""
    entry = MockConfigEntry(domain=DOMAIN, data={"serial_port": "socket://1.2.3.4:2000"})
    entry.add_to_hass(hass)
    button = EDL21TestButton(entry)
    button.hass = hass
    for language, expected in (("de", "Der Leser läuft noch nicht."), ("fr", "not running yet")):
        hass.config.language = language
        with patch("custom_components.edl21.button.persistent_notification.async_create") as notify:
            await button.async_press()
        assert expected in notify.call_args.args[1]


async def test_no_entities_created_while_unloading(hass: HomeAssistant, sml) -> None:
    """A telegram between platform unload and disconnect adds no orphan entities."""
    entry = await _setup(hass)
    sml([POWER])
    before = set(hass.states.async_entity_ids())
    assert await async_unload_entry(hass, entry)
    sml([POWER], server_id="1 EBZ01 0000 5678")
    assert set(hass.states.async_entity_ids()) == before


async def test_telegram_after_disconnect_is_ignored(hass: HomeAssistant, sml) -> None:
    """A closed reader drops telegrams."""
    entry = await _setup(hass)
    await entry.runtime_data.disconnect()
    last = entry.runtime_data.last_telegram
    sml([POWER])
    assert entry.runtime_data.last_telegram == last


async def test_frequency_and_angles_have_statistics() -> None:
    """Supply frequency and phase angles are recorded as measurements."""
    from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass  # noqa: PLC0415

    from custom_components.edl21.sensor import SENSORS  # noqa: PLC0415

    freq = SENSORS["1-0:14.7.0*255"]
    assert freq.device_class is SensorDeviceClass.FREQUENCY
    for key in ("1-0:14.7.0*255", "1-0:81.7.1*255", "1-0:81.7.26*255"):
        assert SENSORS[key].state_class is SensorStateClass.MEASUREMENT
