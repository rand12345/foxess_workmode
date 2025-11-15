"""FoxESS Workmode Switcher integration."""
import hashlib
import logging
import time
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

_LOGGER = logging.getLogger(__name__)

DOMAIN = "foxess_workmode"
PLATFORMS = [Platform.SENSOR, Platform.SELECT]

API_BASE_URL = "https://www.foxesscloud.com/op/v0"


class FoxESSApi:
    """FoxESS API Client."""

    def __init__(self, session: aiohttp.ClientSession, api_key: str, device_sn: str):
        """Initialize the API client."""
        self.session = session
        self.api_key = api_key
        self.device_sn = device_sn
        _LOGGER.info("FoxESS API initialized for device: %s", device_sn)
        _LOGGER.debug("API key (masked): %s...%s", api_key[:4] if len(api_key) > 8 else "***", api_key[-4:] if len(api_key) > 8 else "***")

    def _generate_signature(self, path: str, timestamp: str) -> str:
        """Generate MD5 signature for API request."""
        # Use raw f-string like the working foxessprom implementation
        message = fr'{path}\r\n{self.api_key}\r\n{timestamp}'
        signature = hashlib.md5(message.encode(encoding='UTF-8')).hexdigest()
        _LOGGER.debug("Signature string (repr): %r", message)
        _LOGGER.debug("Signature string (raw): %s", message)
        _LOGGER.debug("Generated signature for path: %s, timestamp: %s, signature: %s", path, timestamp, signature)
        return signature

    async def get_device_data(self) -> dict:
        """Get real-time device data."""
        path = "/op/v0/device/real/query"
        timestamp = str(round(time.time() * 1000))
        signature = self._generate_signature(path, timestamp)

        headers = {
            "token": self.api_key,
            "timestamp": timestamp,
            "signature": signature,
            "lang": "en",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
        }

        # Request all variables (don't filter) to get battery SoC
        # The API will return all available variables when variables is omitted
        payload = {
            "sn": self.device_sn,
        }

        url = f"https://www.foxesscloud.com{path}"

        _LOGGER.debug("Fetching device data from: %s", url)
        _LOGGER.debug("Request headers: %s", {k: v if k != 'token' else f"{v[:4]}...{v[-4:]}" for k, v in headers.items()})
        _LOGGER.debug("Request payload: %s", payload)

        try:
            async with self.session.post(url, json=payload, headers=headers) as response:
                _LOGGER.debug("Response status: %s", response.status)
                response_text = await response.text()
                _LOGGER.debug("Response body: %s", response_text)

                response.raise_for_status()
                data = await response.json()

                if data.get("errno") != 0:
                    _LOGGER.error("API returned error code %s: %s", data.get("errno"), data.get("msg", "Unknown error"))
                    raise UpdateFailed(f"API error: {data.get('msg', 'Unknown error')}")

                _LOGGER.debug("Device data retrieved successfully: %s", data.get("result", {}))
                return data.get("result", {})
        except aiohttp.ClientError as err:
            _LOGGER.error("HTTP client error when fetching device data: %s", err)
            raise UpdateFailed(f"Error communicating with API: {err}")
        except Exception as err:
            _LOGGER.error("Unexpected error when fetching device data: %s", err, exc_info=True)
            raise UpdateFailed(f"Unexpected error: {err}")

    async def get_work_mode(self) -> str | None:
        """Get current device work mode from scheduler."""
        path = "/op/v0/device/scheduler/get"
        timestamp = str(round(time.time() * 1000))
        signature = self._generate_signature(path, timestamp)

        headers = {
            "token": self.api_key,
            "timestamp": timestamp,
            "signature": signature,
            "lang": "en",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
        }

        payload = {
            "deviceSN": self.device_sn,
        }

        url = f"https://www.foxesscloud.com{path}"

        _LOGGER.debug("Getting work mode - URL: %s", url)
        _LOGGER.debug("Getting work mode - Payload: %s", payload)

        try:
            async with self.session.post(url, json=payload, headers=headers) as response:
                _LOGGER.debug("Get work mode response status: %s", response.status)
                response_text = await response.text()
                _LOGGER.debug("Get work mode response body: %s", response_text)

                response.raise_for_status()
                data = await response.json()

                if data.get("errno") == 0:
                    # Extract work mode from scheduler groups
                    result = data.get("result", {})
                    groups = result.get("groups", [])
                    scheduler_enabled = result.get("enable", 0)

                    if groups:
                        # If scheduler is enabled, find the first enabled group
                        if scheduler_enabled == 1:
                            for group in groups:
                                if group.get("enable") == 1:
                                    work_mode = group.get("workMode")
                                    _LOGGER.debug("Current work mode from enabled group: %s", work_mode)
                                    return work_mode

                        # If scheduler is disabled or no enabled groups found,
                        # look for the group with non-zero time settings (most recently configured)
                        for group in groups:
                            if group.get("startHour", 0) != 0 or group.get("endHour", 0) != 0 or group.get("startMinute", 0) != 0 or group.get("endMinute", 0) != 0:
                                work_mode = group.get("workMode")
                                _LOGGER.debug("Current work mode from configured group (scheduler disabled): %s", work_mode)
                                return work_mode

                        # Last resort: use first group
                        work_mode = groups[0].get("workMode")
                        _LOGGER.debug("Current work mode (from first group, fallback): %s", work_mode)
                        return work_mode
                    else:
                        _LOGGER.warning("No scheduler groups found in API response")
                        return None
                else:
                    _LOGGER.error("Failed to get work mode. Error code: %s, Message: %s", data.get("errno"), data.get("msg"))
                    return None
        except aiohttp.ClientError as err:
            _LOGGER.error("HTTP client error when getting work mode: %s", err)
            return None
        except Exception as err:
            _LOGGER.error("Unexpected error when getting work mode: %s", err, exc_info=True)
            return None

    async def set_work_mode(self, work_mode: str) -> bool:
        """Set device work mode using scheduler."""
        _LOGGER.info("Setting work mode to: %s", work_mode)
        path = "/op/v0/device/scheduler/enable"
        timestamp = str(round(time.time() * 1000))
        signature = self._generate_signature(path, timestamp)

        headers = {
            "token": self.api_key,
            "timestamp": timestamp,
            "signature": signature,
            "lang": "en",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
        }

        # Set work mode for entire day (0-23 hours)
        # Include all required parameters based on FoxESS API requirements
        payload = {
            "deviceSN": self.device_sn,
            "groups": [{
                "enable": 1,
                "startHour": 0,
                "startMinute": 0,
                "endHour": 23,
                "endMinute": 59,
                "workMode": work_mode,
                "minSocOnGrid": 10,  # Minimum SoC when on grid
                "fdSoc": 10,  # Force discharge SoC
                "fdPwr": 0,  # Force discharge power
            }]
        }

        url = f"https://www.foxesscloud.com{path}"

        _LOGGER.debug("Setting work mode - URL: %s", url)
        _LOGGER.debug("Setting work mode - Payload: %s", payload)

        try:
            async with self.session.post(url, json=payload, headers=headers) as response:
                _LOGGER.debug("Set work mode response status: %s", response.status)
                response_text = await response.text()
                _LOGGER.debug("Set work mode response body: %s", response_text)

                response.raise_for_status()
                data = await response.json()

                if data.get("errno") == 0:
                    _LOGGER.info("Work mode successfully set to: %s", work_mode)
                    return True
                else:
                    _LOGGER.error("Failed to set work mode. Error code: %s, Message: %s", data.get("errno"), data.get("msg"))
                    return False
        except aiohttp.ClientError as err:
            _LOGGER.error("HTTP client error when setting work mode: %s", err)
            return False
        except Exception as err:
            _LOGGER.error("Unexpected error when setting work mode: %s", err, exc_info=True)
            return False


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up FoxESS Workmode from a config entry."""
    _LOGGER.info("Setting up FoxESS Workmode integration")
    api_key = entry.data["api_key"]
    device_sn = entry.data["device_sn"]
    _LOGGER.debug("Device SN: %s", device_sn)

    session = async_get_clientsession(hass)
    api = FoxESSApi(session, api_key, device_sn)

    async def async_update_data():
        """Fetch data from API."""
        _LOGGER.debug("Coordinator triggering data update")
        return await api.get_device_data()

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=async_update_data,
        update_interval=timedelta(seconds=30),  # Respect API rate limit
    )

    _LOGGER.debug("Performing initial data refresh")
    try:
        await coordinator.async_config_entry_first_refresh()
        _LOGGER.info("Initial data refresh successful")
    except Exception as err:
        _LOGGER.error("Failed to perform initial data refresh: %s", err, exc_info=True)
        return False

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "api": api,
    }

    _LOGGER.debug("Setting up platforms: %s", PLATFORMS)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _LOGGER.info("FoxESS Workmode integration setup complete")

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.info("Unloading FoxESS Workmode integration")
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
        _LOGGER.info("FoxESS Workmode integration unloaded successfully")
    else:
        _LOGGER.error("Failed to unload FoxESS Workmode integration")

    return unload_ok
