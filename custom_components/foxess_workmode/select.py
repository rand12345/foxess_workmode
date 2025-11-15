"""Select platform for FoxESS Workmode Switcher."""
import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, WORK_MODES

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FoxESS work mode selector."""
    _LOGGER.info("Setting up FoxESS work mode selector")
    api = hass.data[DOMAIN][entry.entry_id]["api"]
    device_sn = entry.data["device_sn"]

    _LOGGER.debug("Adding work mode selector for device %s", device_sn)
    async_add_entities([FoxESSWorkModeSelect(api, device_sn)])
    _LOGGER.info("FoxESS work mode selector setup complete")


class FoxESSWorkModeSelect(SelectEntity):
    """FoxESS Work Mode Select Entity."""

    _attr_should_poll = True  # Enable polling to update current state
    _attr_icon = "mdi:battery-charging"  # Icon for the selector
    _attr_assumed_state = False  # State comes from device, not assumed
    _attr_has_entity_name = False  # Use full name, not relative to device

    def __init__(self, api, device_sn: str):
        """Initialize the work mode selector."""
        self._api = api
        self._device_sn = device_sn
        self._attr_unique_id = f"{device_sn}_work_mode"
        self._attr_name = f"FoxESS {device_sn} Work Mode"
        self._attr_options = WORK_MODES
        self._attr_current_option = None
        _LOGGER.debug("Work mode selector initialized for device %s with options: %s", device_sn, WORK_MODES)

    async def async_added_to_hass(self) -> None:
        """Run when entity is added to Home Assistant."""
        # Don't restore state - always read from device instead
        # This prevents the integration from trying to enforce a previous state
        await super().async_added_to_hass()
        # Fetch initial work mode from device
        await self.async_update()

    async def async_internal_added_to_hass(self) -> None:
        """Disable state restoration to prevent automatic mode changes."""
        # Override to prevent state restoration from triggering work mode changes
        await super().async_internal_added_to_hass()

    @property
    def should_poll(self) -> bool:
        """Return True to enable polling."""
        return True

    async def async_update(self) -> None:
        """Fetch current work mode from device - READ ONLY, never writes."""
        _LOGGER.debug("Reading work mode state from device (read-only operation)")
        current_mode = await self._api.get_work_mode()
        if current_mode:
            # Only update if it's a valid work mode
            if current_mode in WORK_MODES:
                if self._attr_current_option != current_mode:
                    _LOGGER.info("Work mode changed externally from %s to %s (updating UI only)", self._attr_current_option, current_mode)
                self._attr_current_option = current_mode
            else:
                _LOGGER.warning("Device returned unknown work mode: %s", current_mode)
        else:
            _LOGGER.debug("Could not fetch current work mode from device")

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_sn)},
            name=f"FoxESS {self._device_sn}",
            manufacturer="FoxESS",
            model="Inverter",
        )

    async def async_select_option(self, option: str) -> None:
        """Change the selected work mode - ONLY called when user manually selects."""
        import traceback
        _LOGGER.warning("===== WORK MODE CHANGE REQUESTED =====")
        _LOGGER.warning("Work mode select requested: %s (current: %s)", option, self._attr_current_option)
        _LOGGER.warning("Call stack: %s", ''.join(traceback.format_stack()))

        if option not in WORK_MODES:
            _LOGGER.error("Invalid work mode: %s. Valid modes: %s", option, WORK_MODES)
            return

        _LOGGER.info("USER INITIATED: Calling API to set work mode to: %s", option)
        success = await self._api.set_work_mode(option)

        # Always read back the actual state from device, don't assume it worked
        # This prevents our integration from overriding changes made by other integrations
        await self.async_update()

        if success:
            _LOGGER.info("Work mode set command sent successfully for: %s", option)
        else:
            _LOGGER.error("Failed to send work mode change to: %s", option)
