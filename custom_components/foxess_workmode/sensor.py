"""Sensor platform for FoxESS Workmode Switcher."""
import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FoxESS sensors."""
    _LOGGER.info("Setting up FoxESS sensors")
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    device_sn = entry.data["device_sn"]

    sensors = [
        FoxESSMeterPowerSensor(coordinator, device_sn),
        FoxESSInverterPowerSensor(coordinator, device_sn),
        FoxESSBatterySoCRensor(coordinator, device_sn),
    ]

    _LOGGER.debug("Adding %d sensors for device %s", len(sensors), device_sn)
    async_add_entities(sensors)
    _LOGGER.info("FoxESS sensors setup complete")


class FoxESSSensorBase(CoordinatorEntity, SensorEntity):
    """Base class for FoxESS sensors."""

    def __init__(self, coordinator, device_sn: str, sensor_type: str):
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._device_sn = device_sn
        self._sensor_type = sensor_type
        self._attr_unique_id = f"{device_sn}_{sensor_type}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_sn)},
            name=f"FoxESS {self._device_sn}",
            manufacturer="FoxESS",
            model="Inverter",
        )


class FoxESSMeterPowerSensor(FoxESSSensorBase):
    """Sensor for meter power."""

    def __init__(self, coordinator, device_sn: str):
        """Initialize the meter power sensor."""
        super().__init__(coordinator, device_sn, "meter_power")
        self._attr_name = f"FoxESS {device_sn} Meter Power"
        self._attr_device_class = SensorDeviceClass.POWER
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
        _LOGGER.debug("Meter Power sensor initialized for device %s", device_sn)

    def _get_variable_value(self, variable_name: str):
        """Extract value from API response by variable name."""
        if self.coordinator.data and len(self.coordinator.data) > 0:
            result = self.coordinator.data[0]
            datas = result.get("datas", [])
            for data in datas:
                if data.get("variable") == variable_name:
                    return data.get("value")
        return None

    @property
    def native_value(self):
        """Return the state of the sensor."""
        # Try meterPower first, fallback to meterPower2
        value = self._get_variable_value("meterPower")
        if value is None:
            value = self._get_variable_value("meterPower2")
        _LOGGER.debug("Meter Power value: %s", value)
        return value


class FoxESSInverterPowerSensor(FoxESSSensorBase):
    """Sensor for inverter power (battery power)."""

    def __init__(self, coordinator, device_sn: str):
        """Initialize the inverter power sensor."""
        super().__init__(coordinator, device_sn, "inverter_power")
        self._attr_name = f"FoxESS {device_sn} Inverter Power"
        self._attr_device_class = SensorDeviceClass.POWER
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
        _LOGGER.debug("Inverter Power sensor initialized for device %s", device_sn)

    def _get_variable_value(self, variable_name: str):
        """Extract value from API response by variable name."""
        if self.coordinator.data and len(self.coordinator.data) > 0:
            result = self.coordinator.data[0]
            datas = result.get("datas", [])
            for data in datas:
                if data.get("variable") == variable_name:
                    return data.get("value")
        return None

    @property
    def native_value(self):
        """Return the state of the sensor."""
        # invBatPower represents inverter battery power
        value = self._get_variable_value("invBatPower")
        _LOGGER.debug("Inverter Power value: %s", value)
        return value


class FoxESSBatterySoCRensor(FoxESSSensorBase):
    """Sensor for battery state of charge."""

    def __init__(self, coordinator, device_sn: str):
        """Initialize the battery SoC sensor."""
        super().__init__(coordinator, device_sn, "battery_soc")
        self._attr_name = f"FoxESS {device_sn} Battery SoC"
        self._attr_device_class = SensorDeviceClass.BATTERY
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = "%"
        _LOGGER.debug("Battery SoC sensor initialized for device %s", device_sn)

    def _get_variable_value(self, variable_name: str):
        """Extract value from API response by variable name."""
        if self.coordinator.data and len(self.coordinator.data) > 0:
            result = self.coordinator.data[0]
            datas = result.get("datas", [])
            for data in datas:
                if data.get("variable") == variable_name:
                    return data.get("value")
        return None

    @property
    def native_value(self):
        """Return the state of the sensor."""
        # Try both "SoC" (capital) and "batSoc" as the API uses "SoC"
        value = self._get_variable_value("SoC")
        if value is None:
            value = self._get_variable_value("batSoc")
        _LOGGER.debug("Battery SoC value: %s", value)
        return value
