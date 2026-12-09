import datetime
import logging
from typing import Any, Optional

import ayla_iot_unofficial

from .const import (
    APP_ID,
    APP_SECRET,
    SALT_TENTHS_MAX,
    UPDATE_PROPERTY,
)

# Setup the logger
_LOGGER = logging.getLogger(__name__)

# Enum values used by the Ecowater API
SALT_TYPE_NaCl = 0
RECHARGE_STATUS_NONE = 0
RECHARGE_STATUS_SCHEDULED = 1
RECHARGE_STATUS_RECHARGING = 2


def _to_number(value: Any) -> Optional[float]:
    """Convert a raw property value to a number, or None if it is not one."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> Optional[int]:
    """Convert a raw property value to an int, or None if it is not one."""
    number = _to_number(value)
    if number is None:
        return None
    try:
        return int(number)
    except (OverflowError, ValueError):
        return None


def _tidy(value: Optional[float]) -> Optional[float]:
    """Return whole numbers as int so sensors do not show '12.0'."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


class EcowaterDevice(ayla_iot_unofficial.device.Device):
    # Class level default: devices coming from the Ayla API never run
    # EcowaterDevice.__init__ (the class is swapped with setattr), so instance
    # attributes set there would not exist.
    _last_api_call_successful: Optional[datetime.datetime] = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Store date and time from the last successful connection to API
        self._last_api_call_successful = None

    def update(self, property_list=None):
        """Fetch the current properties from the Ayla API.

        Exceptions are deliberately not swallowed: the Home Assistant
        coordinator needs them to mark the update as failed instead of
        silently serving stale data.
        """
        result = super().update(property_list)
        self._last_api_call_successful = datetime.datetime.now(datetime.timezone.utc)
        _LOGGER.debug("Successful API connection at %s", self._last_api_call_successful)
        return result

    def request_frequent_update(self) -> None:
        """Ask the softener to push a fresh set of properties.

        This performs a POST against the device, and the cloud may take a
        while to reflect the change, so it must never be part of the regular
        poll. Call it explicitly (for example from a manual refresh).
        """
        self.ayla_api.self_request(
            "post",
            self.set_property_endpoint(UPDATE_PROPERTY),
            json={"datapoint": {"value": 1}},
        )
        _LOGGER.debug("Requested a frequent data update from the device")

    def _raw(self, property_name: str) -> Any:
        """Return a raw property value or None when the device lacks it."""
        property_values = getattr(self, "property_values", None)
        if property_values is None:
            return None
        try:
            return property_values[property_name]
        except (KeyError, TypeError):
            return None

    def _num(self, property_name: str, divisor: Optional[float] = None):
        """Return a numeric property value (optionally divided), or None."""
        number = _to_number(self._raw(property_name))
        if number is None:
            return None
        if divisor:
            number = number / divisor
        return _tidy(number)

    def has_property(self, property_name: str) -> bool:
        """Return True when the device reported this property in the last update.

        Use it to build capabilities: only create sensors for properties the
        device actually exposes.
        """
        properties_full = getattr(self, "properties_full", None)
        if not properties_full:
            return False
        return property_name in properties_full

    # API Info
    @property
    def last_api_call_successful(self) -> Optional[datetime.datetime]:
        """Date and time of the last successful API call, or None."""
        return self._last_api_call_successful

    @property
    def status(self) -> str:
        """Return 'online' if the last API call succeeded, 'offline' if not."""
        if self._last_api_call_successful:
            return "online"
        return "offline"

    # Device Info
    @property
    def model(self) -> Optional[str]:
        return self._raw("model_description")

    @property
    def software_version(self) -> Optional[str]:
        return self._raw("base_software_version")

    @property
    def ip_address(self) -> Optional[str]:
        return getattr(self, "_device_ip_address", None)

    @property
    def rssi(self) -> Optional[float]:
        return self._num("rf_signal_strength_dbm")

    # Water
    @property
    def water_use_avg_daily(self) -> Optional[float]:
        return self._num("avg_daily_use_gals")

    @property
    def water_use_today(self) -> Optional[float]:
        return self._num("gallons_used_today")

    @property
    def water_available(self) -> Optional[float]:
        return self._num("treated_water_avail_gals")

    # Water flow
    @property
    def current_water_flow(self) -> Optional[float]:
        return self._num("current_water_flow_gpm", divisor=10)

    # Salt
    @property
    def salt_level_percentage(self) -> Optional[float]:
        tenths = self._num("salt_level_tenths")
        if tenths is None:
            return None

        model_id = self._raw("model_id")
        capacity = None
        if model_id is not None:
            capacity = SALT_TENTHS_MAX.get(str(model_id))
        if not capacity:
            _LOGGER.debug("Unknown salt capacity for model_id %s", model_id)
            return None

        percentage = (tenths * 100) / capacity
        return round(max(0.0, min(100.0, percentage)), 1)

    @property
    def out_of_salt_days(self) -> Optional[int]:
        return _to_int(self._raw("out_of_salt_estimate_days"))

    @property
    def out_of_salt_date(self) -> Optional[datetime.date]:
        days = self.out_of_salt_days
        if days is None:
            return None
        return datetime.date.today() + datetime.timedelta(days=days)

    @property
    def salt_type(self) -> Optional[str]:
        value = _to_int(self._raw("salt_type_enum"))
        if value is None:
            return None
        return "NaCl" if value == SALT_TYPE_NaCl else "KCl"

    # Rock
    @property
    def rock_removed_avg_daily(self) -> Optional[float]:
        return self._num("daily_avg_rock_removed_lbs", divisor=10000)

    @property
    def rock_removed(self) -> Optional[float]:
        return self._num("total_rock_removed_lbs", divisor=10)

    # Recharge
    @property
    def recharge_status(self) -> Optional[str]:
        value = _to_int(self._raw("regen_status_enum"))
        if value is None:
            return None
        return {
            RECHARGE_STATUS_NONE: "None",
            RECHARGE_STATUS_SCHEDULED: "Scheduled",
            RECHARGE_STATUS_RECHARGING: "Recharging",
        }.get(value)

    @property
    def recharge_enabled(self) -> Optional[bool]:
        value = _to_int(self._raw("regen_enable_enum"))
        if value is None:
            return None
        return value == 1

    @property
    def recharge_scheduled(self) -> Optional[bool]:
        value = _to_int(self._raw("regen_status_enum"))
        if value is None:
            return None
        return value == RECHARGE_STATUS_SCHEDULED

    @property
    def recharge_recharging(self) -> Optional[bool]:
        value = _to_int(self._raw("regen_status_enum"))
        if value is None:
            return None
        return value == RECHARGE_STATUS_RECHARGING

    @property
    def last_recharge_days(self) -> Optional[int]:
        return _to_int(self._raw("days_since_last_regen"))

    @property
    def last_recharge_date(self) -> Optional[datetime.date]:
        days = self.last_recharge_days
        if days is None:
            return None
        return datetime.date.today() - datetime.timedelta(days=days)


class EcowaterAccount:
    def __init__(self, username: str, password: str) -> None:
        self.ayla_api = ayla_iot_unofficial.new_ayla_api(username, password, APP_ID, APP_SECRET)
        self.ayla_api.sign_in()

    def get_devices(self) -> list:
        devices = self.ayla_api.get_devices()

        # Filter for Ecowater devices
        devices = [
            device
            for device in devices
            if (device._oem_model_number or "").startswith("EWS")
        ]

        # Convert devices to EcowaterDevice Class
        for device in devices:
            setattr(device, "__class__", EcowaterDevice)

        return devices
