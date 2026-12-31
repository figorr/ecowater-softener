# Ecowater Softener

ecowater-softener-test is a Python library for collecting information from Ecowater water softeners.

## Installation

Use the package manager [pip](https://pip.pypa.io/en/stable/) to install the library.

```bash
pip install ecowater-softener-test
```

## Usage

Liquids are measured in **US Gallons**, liquid speeds are measured in **US Gallons per Minute (gpm)**, and weights are measured in **Pounds (lbs)**

Importing the library

```python
import ecowater_softener
```

### Account

Initialize Ecowater account using username and password credentials

```python
ecowater_account = ecowater_softener.EcowaterAccount('username', 'password')
```

### Devices

Retrieve a list of all devices associated with the Ecowater account

```python
devices = ecowater_account.get_devices()
```

Access the first device from the list of devices

```python
device = devices[0]
```

Get / Update the devices values (Needs to be ran before accessing data or the data will return None)

```python
device.update()
```

### API Info

Get the date and time of the last successful API connection (datetime.datetime)

```python
last_api_call_successful = device.last_api_call_successful
```

Get the status from the API

```python
status = device.status
```

### Device Info

Get the device model (string)

```python
model = device.model
```

Get the device serial number (string)

```python
serial_number = device.serial_number
```

Get the device software version (string)

```python
software_version = device.software_version
```

Get the signal strength (rssi) (integer)

```python
rssi = device.rssi
```

Get the device ip address (string)

```python
ip_address = device.ip_address
```

### Water

Get the average daily water usage (integer)

```python
water_use_avg_daily = device.water_use_avg_daily
```

Get the amount of water used today (integer)

```python
water_use_today = device.water_use_today
```

Get the current amount of available water (integer)

```python
water_available = device.water_available
```

Get the total amount of water treated by the device (integer). The API reports
it as `total_water_used_gals`, `total_outlet_water_gals` or `water_counter_gals`
depending on the model.

```python
total_water_used = device.total_water_used
```

Get the total amount of water that bypassed the softener (integer)

```python
total_untreated_water = device.total_untreated_water
```

Get the remaining capacity as a percentage (float)

```python
capacity_remaining = device.capacity_remaining_percentage
```

Get the average water used per weekday (integer). The API stores one value per
day of the week (Sunday to Saturday, not the last seven days); this is their
mean.

```python
weekday_average_use = device.weekday_average_use
```

### Water Flow

Get the current water flow rate (float)

```python
current_water_flow = device.current_water_flow
```

Get the peak water flow rate (float)

```python
peak_water_flow = device.peak_water_flow
```

### Salt

Get the current salt level as a percentage (float)

```python
salt_level_percentage = device.salt_level_percentage
```

Get the number of days until the device runs out of salt (integer)

```python
out_of_salt_days = device.out_of_salt_days
```

Get the estimated date when the device will run out of salt (datetime.date)

```python
out_of_salt_date = device.out_of_salt_date
```

Get the salt type, either "NaCl" or "KCl" (string)

```python
salt_type = device.salt_type
```

### Rock

Get the average amount of rock removed daily (float)

```python
rock_removed_avg_daily = device.rock_removed_avg_daily
```

Get the total amount of rock removed by the device over its lifetime (float)

```python
rock_removed = device.rock_removed
```

Get the amount of rock removed since the last regeneration (float)

```python
rock_removed_since_recharge = device.rock_removed_since_recharge
```

### Recharge

Get the recharge status, either "None", "Scheduled", or "Recharging" (string)

```python
recharge_status = device.recharge_status
```

Check if recharge is enabled (boolean)

```python
recharge_enabled = device.recharge_enabled
```

Check if a recharge is scheduled (boolean)

```python
recharge_scheduled = device.recharge_scheduled
```

Check if recharging currently (boolean)

```python
recharge_recharging = device.recharge_recharging
```

Get the number of days since the last recharge was performed (integer)

```python
last_recharge_days = device.last_recharge_days
```

Get the date of the last recharge (datetime.date)

```python
last_recharge_date = device.last_recharge_date
```

Get the current valve position: `service`, `fill`, `brine_slow_rinse`,
`backwash` or `fast_rinse` (string)

```python
valve_position = device.valve_position
```

Get the seconds left in the current regeneration cycle (float)

```python
recharge_time_remaining = device.recharge_time_remaining
```

Get the programmed recharge time of day as `datetime.time` and as seconds
since local midnight. The API reports `regen_time_secs` as the time of day
(7200 means 02:00), not as a regeneration duration.

```python
recharge_time = device.recharge_time
recharge_time_seconds = device.recharge_time_seconds
```

Some models report the next regeneration directly through
`next_regen_date_time` (also accepted as `next_regen_on_date`). It is parsed
as ISO date/datetime, common slash formats, compact dates or Unix epoch; a
date without a time is combined with `recharge_time`. The property is `None`
on models that do not expose it (including the eVOLUTION 500 POWER):

```python
next_recharge_datetime = device.next_recharge_datetime
```

When the device does not report it, the date can be estimated from
`last_recharge_days`, `max_days_between_recharges` and `recharge_time`: the
softener is forced to regenerate when it reaches the maximum number of days
without a regeneration, at the programmed recharge time. It may still
regenerate earlier when the softening capacity runs out.

Get the average number of days between regenerations (float)

```python
avg_days_between_recharges = device.avg_days_between_recharges
```

Get the average salt used per regeneration in pounds (float)

```python
avg_salt_per_recharge = device.avg_salt_per_recharge
```

Get the total salt used by the device in pounds (float)

```python
total_salt_used = device.total_salt_used
```

Get the total number of regenerations (integer)

```python
total_recharges = device.total_recharges
```

### Diagnostics

Get the device clock as `datetime.time` and as seconds since local midnight

```python
current_time = device.current_time
current_time_seconds = device.current_time_seconds
```

Get the number of days the device has been running (integer)

```python
days_in_operation = device.days_in_operation
```

Get the current error code (integer)

```python
error_code = device.error_code
```

Get the number of power outages recorded by the device (integer)

```python
power_outage_count = device.power_outage_count
```

Get the number of clock loss events (integer)

```python
time_lost_events = device.time_lost_events
```

Get the number of days since the device lost its clock (integer)

```python
days_since_last_time_loss = device.days_since_last_time_loss
```

Get the longest recorded outage in minutes (integer)

```python
longest_rec_outage_mins = device.longest_rec_outage_mins
```

### Configuration (read-only)

Get the working capacity in grains (integer)

```python
operating_capacity_grains = device.operating_capacity_grains
```

Get the maximum days between regenerations (integer)

```python
max_days_between_recharges = device.max_days_between_recharges
```

Get the low salt threshold in days (integer)

```python
low_salt_trip_level_days = device.low_salt_trip_level_days
```

Get the iron level in ppm (float)

```python
iron_level_ppm = device.iron_level_ppm
```

Get the flow monitor minimum rate in gpm and its trip time in seconds

```python
flow_monitor_min_rate = device.flow_monitor_min_rate
flow_monitor_trip_seconds = device.flow_monitor_trip_seconds
```

Get the service reminder interval in months (-1 means disabled)

```python
service_reminder_months = device.service_reminder_months
```

Get the configured hardness in ppm (float). The API reports whole grains per
gallon; this applies the same conversion as the EcoWater app.

```python
hardness_ppm = device.hardness_ppm
```

Get the salt efficiency in grains of hardness per pound of salt (integer)

```python
salt_efficiency = device.salt_efficiency
```

Get the efficiency mode: `efficient`, `auto` or `high_capacity` (string)

```python
efficiency_mode = device.efficiency_mode
```

Get the average exhaustion of the capacity as a percentage (float)

```python
average_exhaustion_percentage = device.average_exhaustion_percentage
```

### Alerts

Every alert is `True`, `False` or `None` when the device does not report it.

```python
low_salt_alert = device.low_salt_alert
depletion_alert = device.depletion_alert
excessive_water_use_alert = device.excessive_water_use_alert
flow_monitor_alert = device.flow_monitor_alert
service_reminder_alert = device.service_reminder_alert
error_code_alert = device.error_code_alert
```

### Capabilities

Not every model reports every property. Check before using a value:

```python
if device.has_property("capacity_remaining_percent"):
    ...

if device.has_any_property("total_water_used_gals", "total_outlet_water_gals"):
    ...
```

### Commands

These methods write to the device. They are never called by `update()`.

```python
device.advance_valve()        # starts or advances a regeneration (uses water and salt)
device.reset_water_counter()
device.reset_peak_flow()
device.reset_error_code()
device.request_frequent_update()
```

### Data freshness

Properties are not all pushed at the same cadence. `property_age()` returns the
seconds since the device last reported a property, or `None` when it is missing:

```python
age = device.property_age("gallons_used_today")
```

Some properties (daily usage, device clock, remaining regeneration time) are
only refreshed when the client asks for a frequent update with
`request_frequent_update()`.

See [docs/ayla-properties.md](docs/ayla-properties.md) for the full list of
properties reported by EcoWater devices, including those not exposed by the
library yet.






## Credits

-   [Kyle Johnson](https://github.com/kylejohnson) for his work on using python to interface with Ecowater water softeners. Most of this libraries code was originally built upon code which he wrote. You can read his article regarding scraping data from Ecowater water softeners at https://gnulnx.net/2020/02/18/ecowater-api-scraping/
-   [@rewardone](https://github.com/rewardone) for creating [ayla-iot-unofficial](https://github.com/rewardone/ayla-iot-unofficial) which is used to fetch the data
-   [Jeff Rescignano](https://github.com/JeffResc) for creating [sharkiq](https://github.com/JeffResc/sharkiq) which [ayla-iot-unofficial](https://github.com/rewardone/ayla-iot-unofficial) is based on.

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

## License

[MIT](https://choosealicense.com/licenses/mit/)
