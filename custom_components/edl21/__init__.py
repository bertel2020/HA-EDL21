"""The edl21 component."""

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.event import async_track_time_interval

from .const import CHECK_INTERVAL, CONF_SERIAL_PORT, DOMAIN, READER_PREFIX
from .sensor import EDL21

PLATFORMS = [Platform.BUTTON, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up EDL21 integration from a config entry."""
    api = EDL21(hass, config_entry)
    await api.connect()
    if not api.connected:
        await api.disconnect()
        raise ConfigEntryNotReady(
            f"Cannot connect to {config_entry.data[CONF_SERIAL_PORT]}; will retry"
        )
    config_entry.runtime_data = api
    config_entry.async_on_unload(api.disconnect)
    config_entry.async_on_unload(
        async_track_time_interval(hass, api.async_check, timedelta(seconds=CHECK_INTERVAL))
    )
    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # No telegram may create entities on a platform that is being unloaded.
    config_entry.runtime_data.detach()
    return await hass.config_entries.async_unload_platforms(config_entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, config_entry: ConfigEntry, device_entry: DeviceEntry
) -> bool:
    """Allow removing meter devices from the UI, but not the reading head."""
    meter_ids = [i for domain, i in device_entry.identifiers if domain == DOMAIN]
    if any(i.startswith(READER_PREFIX) for i in meter_ids):
        return False
    if api := getattr(config_entry, "runtime_data", None):
        for meter_id in meter_ids:
            api.forget_meter(meter_id)
    return True
