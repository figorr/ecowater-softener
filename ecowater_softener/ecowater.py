import datetime
import logging
import re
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

VALVE_POSITIONS = {
    0: "service",
    1: "fill",
    2: "brine_slow_rinse",
    3: "backwash",
    4: "fast_rinse",
}

# Efficiency modes offered by the device menu.
EFFICIENCY_MODES = {
    0: "efficient",
    1: "auto",
    2: "high_capacity",
}

# 1 grain per US gallon = 17.118 ppm (mg/L of CaCO3).
HARDNESS_PPM_PER_GRAIN = 17.118

# The total water counter is reported under different names depending on the model.
TOTAL_WATER_USED_PROPERTIES = (
    "total_water_used_gals",
    "total_outlet_water_gals",
    "water_counter_gals",
)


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


def _time_from_seconds(seconds: Optional[int]) -> Optional[datetime.time]:
    """Convert seconds since midnight to a time, or None when out of range."""
    if seconds is None or not 0 <= seconds < 86400:
        return None
    return datetime.time(
        hour=seconds // 3600,
        minute=(seconds % 3600) // 60,
        second=seconds % 60,
    )


def _datetime_from_epoch(number: float) -> Optional[datetime.datetime]:
    """Parse Unix seconds, milliseconds, microseconds or nanoseconds."""
    if number <= 0 or number != number:
        return None
    factor = 1.0
    if number >= 1e17:
        factor = 1e9
    elif number >= 1e14:
        factor = 1e6
    elif number >= 1e11:
        factor = 1e3
    try:
        return datetime.datetime.fromtimestamp(
            number / factor, tz=datetime.timezone.utc
        )
    except (OverflowError, OSError, ValueError):
        return None


def _datetime_from_compact(
    number: int, recharge_time_seconds: Optional[int]
) -> Optional[datetime.datetime]:
    """Parse YYYYMMDD or YYYYMMDDHHMMSS."""
    text = str(abs(number))
    try:
        if len(text) == 8:
            date = datetime.datetime.strptime(text, "%Y%m%d").date()
            recharge_time = _time_from_seconds(recharge_time_seconds)
            return datetime.datetime.combine(
                date, recharge_time or datetime.time.min
            )
        if len(text) == 14:
            return datetime.datetime.strptime(text, "%Y%m%d%H%M%S")
    except ValueError:
        return None
    return None


def _parse_next_regen(
    value: Any, recharge_time_seconds: Optional[int]
) -> Optional[datetime.datetime]:
    """Parse the next_regen_date_time property used by other models.

    The format is not documented by EcoWater, so ISO dates/datetimes,
    compact dates, common slash formats and Unix epochs are accepted. A
    date without a time is combined with the programmed recharge time.
    """
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        number = float(value)
        if number != number:
            return None
        if number.is_integer() and len(str(abs(int(number)))) in (8, 14):
            return _datetime_from_compact(int(number), recharge_time_seconds)
        return _datetime_from_epoch(number)

    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None

    numeric = re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text)
    if numeric:
        number = float(text)
        if number.is_integer() and len(str(abs(int(number)))) in (8, 14):
            return _datetime_from_compact(int(number), recharge_time_seconds)
        return _datetime_from_epoch(number)

    date_only = re.fullmatch(r"(\d{4})[-/](\d{2})[-/](\d{2})", text)
    if date_only:
        try:
            date = datetime.date(
                int(date_only.group(1)),
                int(date_only.group(2)),
                int(date_only.group(3)),
            )
        except ValueError:
            return None
        recharge_time = _time_from_seconds(recharge_time_seconds)
        return datetime.datetime.combine(date, recharge_time or datetime.time.min)

    compact = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", text)
    if compact:
        try:
            date = datetime.date(
                int(compact.group(1)), int(compact.group(2)), int(compact.group(3))
            )
        except ValueError:
            return None
        recharge_time = _time_from_seconds(recharge_time_seconds)
        return datetime.datetime.combine(date, recharge_time or datetime.time.min)

    compact_datetime = re.fullmatch(
        r"(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})", text
    )
    if compact_datetime:
        try:
            return datetime.datetime.strptime(text, "%Y%m%d%H%M%S")
        except ValueError:
            return None

    normalized = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    for candidate in (normalized, text.replace(" ", "T", 1)):
        try:
            return datetime.datetime.fromisoformat(candidate)
        except ValueError:
            pass

    for fmt in (
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
    ):
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            pass

    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            date = datetime.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        recharge_time = _time_from_seconds(recharge_time_seconds)
        return datetime.datetime.combine(date, recharge_time or datetime.time.min)
    return None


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

    def _write_flag(self, property_name: str) -> None:
        """Write a boolean command to the device."""
        if not self.has_property(property_name):
            raise ValueError(f"The device does not expose {property_name}")
        self.set_property_value(property_name, True)
        _LOGGER.debug("Sent %s to the device", property_name)

    def advance_valve(self) -> None:
        """Advance the valve to the next regeneration step.

        This can start or advance a regeneration cycle, which uses water and
        salt. Call it only with the user's explicit confirmation.
        """
        self._write_flag("advance_valve")

    def reset_water_counter(self) -> None:
        """Reset the water counters of the device."""
        self._write_flag("reset_water_counter")

    def reset_peak_flow(self) -> None:
        """Reset the peak water flow value."""
        self._write_flag("reset_peak_water_flow_gpm")

    def reset_error_code(self) -> None:
        """Clear the stored error code."""
        self._write_flag("reset_error_code")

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

    def _flag(self, property_name: str) -> Optional[bool]:
        """Return a 0/1 property as a boolean, or None if it is missing."""
        value = _to_int(self._raw(property_name))
        if value is None:
            return None
        return value == 1

    def has_property(self, property_name: str) -> bool:
        """Return True when the device reported this property in the last update.

        Use it to build capabilities: only create sensors for properties the
        device actually exposes.
        """
        properties_full = getattr(self, "properties_full", None)
        if not properties_full:
            return False
        return property_name in properties_full

    def has_any_property(self, *property_names: str) -> bool:
        """Return True when the device reports at least one of the properties."""
        return any(self.has_property(name) for name in property_names)

    def property_age(self, property_name: str) -> Optional[float]:
        """Return the seconds since the device last reported a property.

        Returns None when the property is missing or its timestamp cannot be
        parsed.
        """
        properties_full = getattr(self, "properties_full", None)
        if not properties_full:
            return None
        updated = properties_full.get(property_name, {}).get("data_updated_at")
        if not updated:
            return None
        try:
            timestamp = datetime.datetime.strptime(updated, "%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError):
            return None
        timestamp = timestamp.replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        return max(0.0, (now - timestamp).total_seconds())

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

    @property
    def total_water_used(self) -> Optional[float]:
        """Total water treated by the softener, under any of its known names."""
        for name in TOTAL_WATER_USED_PROPERTIES:
            value = self._num(name)
            if value is not None:
                return value
        return None

    @property
    def total_untreated_water(self) -> Optional[float]:
        """Total water that bypassed the softener."""
        return self._num("total_untreated_water_gals")

    @property
    def capacity_remaining_percentage(self) -> Optional[float]:
        return self._num("capacity_remaining_percent", divisor=10)

    @property
    def weekday_average_use(self) -> Optional[float]:
        """Average water used per weekday.

        The API stores one average per day of the week (Sunday to Saturday),
        not the last seven days. This is the mean of those seven values.
        """
        values = [
            self._num("avg_daily_use_day_%d_gals" % day) for day in range(1, 8)
        ]
        present = [value for value in values if value is not None]
        if not present:
            return None
        return _tidy(round(sum(present) / len(present), 2))

    @property
    def avg_daily_use_7d(self) -> Optional[float]:
        """Deprecated alias for weekday_average_use (kept since 2.4.0)."""
        return self.weekday_average_use

    # Water flow
    @property
    def current_water_flow(self) -> Optional[float]:
        return self._num("current_water_flow_gpm", divisor=10)

    @property
    def peak_water_flow(self) -> Optional[float]:
        return self._num("peak_water_flow_gpm", divisor=10)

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

    @property
    def rock_removed_since_recharge(self) -> Optional[float]:
        return self._num("rock_removed_since_rech_lbs", divisor=10000)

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
    def valve_position(self) -> Optional[str]:
        value = _to_int(self._raw("current_valve_position_enum"))
        if value is None:
            return None
        return VALVE_POSITIONS.get(value)

    @property
    def recharge_time_remaining(self) -> Optional[float]:
        """Seconds left in the current regeneration cycle."""
        return self._num("regen_time_rem_secs")

    @property
    def avg_days_between_recharges(self) -> Optional[float]:
        return self._num("avg_days_between_regens", divisor=100)

    @property
    def avg_salt_per_recharge(self) -> Optional[float]:
        return self._num("avg_salt_per_regen_lbs", divisor=10000)

    @property
    def total_salt_used(self) -> Optional[float]:
        return self._num("total_salt_use_lbs", divisor=10)

    @property
    def total_recharges(self) -> Optional[int]:
        return _to_int(self._raw("total_regens"))

    @property
    def last_recharge_days(self) -> Optional[int]:
        return _to_int(self._raw("days_since_last_regen"))

    @property
    def last_recharge_date(self) -> Optional[datetime.date]:
        days = self.last_recharge_days
        if days is None:
            return None
        return datetime.date.today() - datetime.timedelta(days=days)

    @property
    def recharge_time_seconds(self) -> Optional[int]:
        """Configured recharge time as seconds since local midnight.

        ``regen_time_secs`` is the time of day programmed on the softener, not
        a duration: 7200 means 02:00. Values outside a day are ignored.
        """
        value = _to_int(self._raw("regen_time_secs"))
        if value is None or not 0 <= value < 86400:
            return None
        return value

    @property
    def recharge_time(self) -> Optional[datetime.time]:
        """Configured recharge time of day, or None when not reported."""
        return _time_from_seconds(self.recharge_time_seconds)

    @property
    def next_recharge_datetime(self) -> Optional[datetime.datetime]:
        """Next regeneration reported by devices that expose it.

        Some EcoWater/Culligan models report ``next_regen_date_time`` (also
        seen as ``next_regen_on_date`` in Ayla metadata). The eVOLUTION 500
        POWER does not, so this is None there and callers should estimate the
        date from the maximum days setting instead.
        """
        for name in ("next_regen_date_time", "next_regen_on_date"):
            parsed = _parse_next_regen(self._raw(name), self.recharge_time_seconds)
            if parsed is not None:
                return parsed
        return None

    # Diagnostics
    @property
    def current_time_seconds(self) -> Optional[int]:
        """Device clock as seconds since local midnight."""
        value = _to_int(self._raw("current_time_secs"))
        if value is None or not 0 <= value < 86400:
            return None
        return value

    @property
    def current_time(self) -> Optional[datetime.time]:
        """Device clock time of day, or None when not reported."""
        return _time_from_seconds(self.current_time_seconds)

    @property
    def days_in_operation(self) -> Optional[int]:
        return _to_int(self._raw("days_in_operation"))

    @property
    def error_code(self) -> Optional[int]:
        return _to_int(self._raw("error_code"))

    @property
    def power_outage_count(self) -> Optional[int]:
        return _to_int(self._raw("power_outage_count"))

    @property
    def time_lost_events(self) -> Optional[int]:
        return _to_int(self._raw("time_lost_events"))

    @property
    def days_since_last_time_loss(self) -> Optional[int]:
        return _to_int(self._raw("days_since_last_time_loss"))

    @property
    def longest_rec_outage_mins(self) -> Optional[int]:
        return _to_int(self._raw("longest_rec_outage_mins"))

    # Configuration (read-only)
    @property
    def operating_capacity_grains(self) -> Optional[int]:
        return _to_int(self._raw("operating_capacity_grains"))

    @property
    def max_days_between_recharges(self) -> Optional[int]:
        return _to_int(self._raw("max_days_between_regens"))

    @property
    def low_salt_trip_level_days(self) -> Optional[int]:
        return _to_int(self._raw("low_salt_trip_level_days"))

    @property
    def iron_level_ppm(self) -> Optional[float]:
        return self._num("iron_level_tenths_ppm", divisor=10)

    @property
    def flow_monitor_min_rate(self) -> Optional[float]:
        return self._num("flow_monitor_min_rate_gpm")

    @property
    def flow_monitor_trip_seconds(self) -> Optional[int]:
        return _to_int(self._raw("flow_monitor_trip_sec"))

    @property
    def service_reminder_months(self) -> Optional[int]:
        return _to_int(self._raw("service_reminder_months"))

    @property
    def hardness_ppm(self) -> Optional[float]:
        """Configured hardness in ppm.

        The API reports whole grains per gallon, so this applies the same
        conversion as the EcoWater app. The device display keeps one decimal
        and can show a slightly different value.
        """
        grains = self._num("hardness_grains")
        if grains is None:
            return None
        return round(grains * HARDNESS_PPM_PER_GRAIN, 1)

    @property
    def salt_efficiency(self) -> Optional[int]:
        """Grains of hardness removed per pound of salt."""
        return _to_int(self._raw("salt_effic_grains_per_lb"))

    @property
    def efficiency_mode(self) -> Optional[str]:
        value = _to_int(self._raw("efficiency_mode_enum"))
        if value is None:
            return None
        return EFFICIENCY_MODES.get(value)

    @property
    def average_exhaustion_percentage(self) -> Optional[float]:
        return self._num("average_exhaustion_percent", divisor=10)

    # Alerts (0/1 in the API)
    @property
    def low_salt_alert(self) -> Optional[bool]:
        return self._flag("low_salt_alert")

    @property
    def depletion_alert(self) -> Optional[bool]:
        return self._flag("depletion_alert")

    @property
    def excessive_water_use_alert(self) -> Optional[bool]:
        return self._flag("excessive_water_use_alert")

    @property
    def flow_monitor_alert(self) -> Optional[bool]:
        return self._flag("flow_monitor_alert")

    @property
    def service_reminder_alert(self) -> Optional[bool]:
        return self._flag("service_reminder_alert")

    @property
    def error_code_alert(self) -> Optional[bool]:
        return self._flag("error_code_alert")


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
