"""Button to test the connection to the meter."""

from __future__ import annotations

from homeassistant.components import persistent_notification
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.translation import async_get_translations

from .const import CONF_SERIAL_PORT, DOMAIN, READER_PREFIX, TEST_TIMEOUT


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the test button."""
    async_add_entities([EDL21TestButton(config_entry)])


class EDL21TestButton(ButtonEntity):
    """Waits for the next telegram and reports the result as a notification."""

    _attr_has_entity_name = True
    entity_description = ButtonEntityDescription(
        key="test_connection",
        translation_key="test_connection",
        entity_category=EntityCategory.DIAGNOSTIC,
    )

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize the button."""
        self._entry = config_entry
        self._attr_unique_id = f"{config_entry.entry_id}_test_connection"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{READER_PREFIX}{config_entry.entry_id}")},
            translation_key="reader",
            translation_placeholders={"title": config_entry.title},
        )

    async def async_press(self) -> None:
        """Run the test."""
        texts = await async_get_translations(
            self.hass, self.hass.config.language, "exceptions", [DOMAIN]
        )

        def text(key: str, **placeholders: object) -> str:
            return texts[f"component.{DOMAIN}.exceptions.{key}.message"].format(**placeholders)

        api = getattr(self._entry, "runtime_data", None)
        if api is None:
            message = text("test_connection_not_ready")
        elif (obis := await api.async_test()) is None:
            message = text(
                "test_connection_none",
                seconds=TEST_TIMEOUT,
                port=self._entry.data[CONF_SERIAL_PORT],
            )
        else:
            message = text("test_connection_ok", obis=", ".join(obis) or "-")
        persistent_notification.async_create(
            self.hass,
            message,
            title=text("test_connection_title"),
            notification_id=f"{DOMAIN}_test_{self._entry.entry_id}",
        )
