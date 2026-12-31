# Ayla properties available from EcoWater devices

`ayla-iot-unofficial` is a generic Ayla Networks client: it does not define a
fixed sensor list. A device exposes whatever properties the EcoWater cloud
returns for its model and firmware, and this library maps a subset of them to
Python properties.

This document records:

1. the properties **exposed** by `ecowater-softener-test` (2.8.0),
2. properties that are **available but not exposed** yet,
3. **writable** properties (device commands),
4. an **appendix** with every property observed on a real device.

> The appendix was captured from an `EWS3500` / `eVOLUTION 500 POWER`
> (firmware `T2.5 MPC01047`, hardware `AY001MUV1`, 122 properties). Other
> models report different subsets: never assume a property exists, use
> `device.has_property()` / `device.has_any_property()`.

## 1. Exposed by the library

| Ayla property | Library property | Scale | Unit | Home Assistant entity |
|---|---|---|---|---|
| `model_description` | `model` | - | text | device model |
| `base_software_version` | `software_version` | - | text | device sw version |
| `rf_signal_strength_dbm` | `rssi` | - | dBm | - |
| `lan_ip` (device metadata) | `ip_address` | - | text | - |
| `avg_daily_use_gals` | `water_use_avg_daily` | x1 | gal | sensor |
| `gallons_used_today` | `water_use_today` | x1 | gal | sensor |
| `treated_water_avail_gals` | `water_available` | x1 | gal | sensor |
| `total_water_used_gals` / `total_outlet_water_gals` / `water_counter_gals` | `total_water_used` | x1 | gal | sensor |
| `capacity_remaining_percent` | `capacity_remaining_percentage` | /10 | % | sensor |
| `current_water_flow_gpm` | `current_water_flow` | /10 | gpm | sensor |
| `peak_water_flow_gpm` | `peak_water_flow` | /10 | gpm | sensor |
| `salt_level_tenths` | `salt_level_percentage` | `/SALT_TENTHS_MAX` x100, clamped 0-100 | % | sensor |
| `out_of_salt_estimate_days` | `out_of_salt_days`, `out_of_salt_date` | x1 | days / date | sensor |
| `salt_type_enum` | `salt_type` | 0 NaCl, else KCl | text | sensor |
| `days_since_last_regen` | `last_recharge_days`, `last_recharge_date` | x1 | days / date | sensor |
| `regen_enable_enum` | `recharge_enabled` | ==1 | bool | sensor |
| `regen_status_enum` | `recharge_status`, `recharge_scheduled`, `recharge_recharging` | 0/1/2 | text / bool | sensor |
| `regen_time_rem_secs` | `recharge_time_remaining` | x1 | s | sensor |
| `regen_time_secs` | `recharge_time_seconds`, `recharge_time` | x1 | s since midnight / time | sensor |
| `current_time_secs` | `current_time_seconds`, `current_time` | x1 | s since midnight / time | - (used to align the next recharge estimate) |
| `next_regen_date_time` / `next_regen_on_date` (other models) | `next_recharge_datetime` | parsed | date/time | sensor (when reported) |
| `current_valve_position_enum` | `valve_position` | map | text | sensor |
| `avg_days_between_regens` | `avg_days_between_recharges` | /100 | days | sensor |
| `avg_salt_per_regen_lbs` | `avg_salt_per_recharge` | /10000 | lb | sensor |
| `total_salt_use_lbs` | `total_salt_used` | /10 | lb | sensor |
| `total_regens` | `total_recharges` | x1 | count | sensor |
| `total_rock_removed_lbs` | `rock_removed` | /10 | lb | sensor |
| `rock_removed_since_rech_lbs` | `rock_removed_since_recharge` | /10000 | lb | sensor |
| `daily_avg_rock_removed_lbs` | `rock_removed_avg_daily` | /10000 | lb/day | sensor |
| `days_in_operation` | `days_in_operation` | x1 | days | sensor (diagnostic) |
| `error_code` | `error_code` | x1 | code | sensor (diagnostic) |
| `low_salt_alert` | `low_salt_alert` | ==1 | bool | binary_sensor |
| `depletion_alert` | `depletion_alert` | ==1 | bool | binary_sensor |
| `excessive_water_use_alert` | `excessive_water_use_alert` | ==1 | bool | binary_sensor |
| `flow_monitor_alert` | `flow_monitor_alert` | ==1 | bool | binary_sensor |
| `service_reminder_alert` | `service_reminder_alert` | ==1 | bool | binary_sensor |
| `error_code_alert` | `error_code_alert` | ==1 | bool | binary_sensor |
| `avg_daily_use_day_1_gals` ... `_day_7_gals` | `weekday_average_use` | mean of the seven weekday averages | gal | sensor (weekly pattern) |
| `power_outage_count` | `power_outage_count` | x1 | count | sensor (diagnostic) |
| `time_lost_events` | `time_lost_events` | x1 | count | sensor (diagnostic) |
| `days_since_last_time_loss` | `days_since_last_time_loss` | x1 | days | sensor (diagnostic) |
| `longest_rec_outage_mins` | `longest_rec_outage_mins` | x1 | min | sensor (diagnostic) |
| `operating_capacity_grains` | `operating_capacity_grains` | x1 | grains | sensor (diagnostic) |
| `max_days_between_regens` | `max_days_between_recharges` | x1 | days | sensor (diagnostic) |
| `low_salt_trip_level_days` | `low_salt_trip_level_days` | x1 | days | sensor (diagnostic) |
| `iron_level_tenths_ppm` | `iron_level_ppm` | /10 | ppm | sensor (diagnostic) |
| `flow_monitor_min_rate_gpm` | `flow_monitor_min_rate` | x1 | gpm | sensor (diagnostic) |
| `flow_monitor_trip_sec` | `flow_monitor_trip_seconds` | x1 | s | sensor (diagnostic) |
| `service_reminder_months` | `service_reminder_months` | x1 | months (-1 = off) | sensor (diagnostic) |
| `hardness_grains` | `hardness_ppm` | x17.118 | ppm | sensor (diagnostic) |
| `salt_effic_grains_per_lb` | `salt_efficiency` | x1 | grains/lb | sensor (diagnostic) |
| `efficiency_mode_enum` | `efficiency_mode` | 0 efficient, 1 auto, 2 high_capacity | text | sensor (diagnostic) |
| `average_exhaustion_percent` | `average_exhaustion_percentage` | /10 | % | sensor (diagnostic) |
| `total_untreated_water_gals` | `total_untreated_water` | x1 | gal | sensor (diagnostic) |

Valve positions: `0 service`, `1 fill`, `2 brine_slow_rinse`, `3 backwash`,
`4 fast_rinse`.

Recharge schedule: the eVOLUTION 500 POWER/EWS3500 does not report the date of
the next regeneration. It reports the day counter (`days_since_last_regen`),
the maximum days setting (`max_days_between_regens`) and the programmed
recharge time of day (`regen_time_secs`, seconds since local midnight). A
regeneration is forced when the day counter reaches the maximum, at the
programmed time; the device can still regenerate earlier when the softening
capacity runs out. Some other EcoWater/Culligan models use
`next_regen_date_time` (mapped as `next_regen_on_date` in the Ayla device
metadata); the library exposes it as `next_recharge_datetime` and the
integration uses it as the authoritative value when the device reports it,
falling back to the maximum-days estimate otherwise. Its exact format is not
documented by EcoWater, so the parser accepts ISO dates/datetimes, common
slash formats, compact dates and Unix epochs.

Conversions confirmed against the EcoWater app and the device display:

- `hardness_grains` is truncated to whole grains per gallon by the API. For a
  configured 2.2 gpg the API returns 2, the app shows `2 x 17.118 = 34.2 ppm`
  and the device display shows 38 ppm. `hardness_ppm` uses the app conversion.
- `salt_effic_grains_per_lb` is grains of hardness removed per pound of salt
  (153). The app reports 5774 because it converts to ppm and to kg
  (`153 x 17.118 x 2.2046`), even though its label says ppm/lb.
- `average_exhaustion_percent` is tenths of a percent: 851 = 85.1 %, which
  matches the app showing 14.9 % of capacity remaining at regeneration.
- `avg_daily_use_day_1 ... _7` are the averages for Sunday ... Saturday, not
  the last seven days. `avg_daily_dev_day_1 ... _7` are their deviations and
  the app shows avg + dev as "Reserved". `weekday_average_use` is the mean of
  the seven weekday averages, which is a different metric from
  `avg_daily_use_gals` (the recent daily average).

Cross-checks against the captured device, which validate the scales:
`202 regens x 3.5668 lb = 720 lb`, matching `total_salt_use_lbs`
(`7205 / 10`). `1469 days x 0.0122 lb/day = 17.9 lb`, in the same order as
`total_rock_removed_lbs` (`158 / 10 = 15.8 lb`, older data).

## 2. Available but not exposed

### Water usage history

| Property | Observed | Scale | Notes |
|---|---|---|---|
| `avg_daily_use_day_1_gals` ... `_day_7_gals` | 47, 39, 43, 38, 43, 36, 47 | x1 gal | Seven-day buffer. Indexes are a rotating buffer, not chronological: `day_1` was the newest and `day_4` to `day_7` were older. Verify before exposing. |
| `avg_daily_dev_day_1_gals` ... `_day_7_gals` | 9, 11, 15, 8, 14, 8, 12 | unknown | Deviation from the average, same rotating buffer. |

### Diagnostics

| Property | Observed | Notes |
|---|---|---|
| `rf_signal_bars` | 3 | Wi-Fi bars 0-4, redundant with `rf_signal_strength_dbm`. |
| `valve_pos_switch_enum` / `valve_motor_state_enum` / `requested_valve_pos_enum` | 1 / 0 / 0 | Valve internals. |
| `valve_pos_time_left_secs` | 0 | Seconds left in the valve movement. |
| `valve_reindex_count` | 0 | Valve reindex counter. |
| `current_cam_speed_secs` / `start_cam_speed_secs` | 26 / 25 | Cam timings. |
| `error_1_count` / `error_3_count` / `error_4_count` / `error_5_count` | 0 | Per-error counters. |
| `aux_control_state_enum` / `aux_control_type_enum` | 0 / 0 | Auxiliary control state. |
| `model_display_code` | `S25` | Short model name. |
| `build_date_code`, `build_day`, `build_fixture`, `build_sequence_number`, `build_year` | 21251, 251, 34, 20963, 2021 | Manufacturing data (2021). |
| `program_code`, `pwa_number`, `top_level_part_number`, `sales_channel`, `system_type` | 1047, 7351313, `7354311`, `EWS`, `demand softener` | Model/program identification. |

### Configuration

| Property | Observed | Notes |
|---|---|---|
| `hardness_unit_enum` | 1 | Hardness unit for the display: 1 = ppm (confirmed on the device menu). |
| `salt_sensor_auto_enum` | 1 | Automatic salt sensing. |
| `manual_regens` | 14 | Manual regenerations counter. |
| `regen_time_secs` | 7200 | Configured recharge time of day, seconds since local midnight (`7200` = 02:00). It is not a duration. |
| `backwash_secs`, `fast_rinse_secs`, `fill_secs`, `draw_secs`, `second_backwash_secs`, `second_backwash_cycles`, `rinse_type_enum` | 0, 0, 0, 0, 180, 0, 1 | Cycle timings. |
| `chem_feed_gals` / `chem_feed_tenths_secs` | 1 / 1 | Chemical feed settings. |
| `volume_unit_enum`, `weight_unit_enum`, `time_format_enum`, `language_enum`, `user_lockout_enum`, `feature_97pct_enum` | 1, 1, 1, 1, 0, 0 | Device preferences. |

### Unknown or ambiguous

| Property | Observed | Notes |
|---|---|---|
| `tlc_temp_tenths_c`, `tlc_avg_temp_tenths_c`, `tlc_tds_ppm` | 0 | Temperature/TDS inputs; appears unused without a TLC module. |
| `wtd_alert`, `wtd_monitor_enum`, `wtd_false_count`, `wtd_cloud_rate_mins` | 0 | Water treatment/distribution monitor, undocumented. |

## 3. Writable properties (commands)

These are written with `POST /apiv1/dsns/{dsn}/properties/{name}/datapoints.json`
(and `set_property_value()` in the library). They change device behaviour, so
they are not exposed by the integration:

| Property | Type | Effect |
|---|---|---|
| `advance_valve` | boolean | Advance the valve to the next regeneration step. |
| `reset_water_counter` | boolean | Reset the water counters. |
| `reset_peak_water_flow_gpm` | boolean | Reset the peak flow value. |
| `reset_error_code` | boolean | Clear the stored error code. |
| `frequent_data` | boolean | Ask the device for a fresh push (`request_frequent_update()`). |

These are available as library methods (`advance_valve()`,
`reset_water_counter()`, `reset_peak_flow()`, `reset_error_code()`) and as Home
Assistant services with the same names.

## 4. Appendix: every observed property

`exposed` = mapped by the library; `available` = can be added later;
`config` = device settings; `internal` = manufacturing/protocol data;
`writable` = command; `unknown` = semantics not confirmed.

| Property | Observed value | Status |
|---|---|---|
| `advance_valve` | 0 | writable |
| `aux_control_state_enum` | 0 | internal |
| `aux_control_type_enum` | 0 | internal |
| `average_exhaustion_percent` | 851 | exposed |
| `avg_daily_dev_day_1_gals` ... `_day_7_gals` | 9, 11, 15, 8, 14, 8, 12 | unknown |
| `avg_daily_use_day_1_gals` ... `_day_7_gals` | 47, 39, 43, 38, 43, 36, 47 | available |
| `avg_daily_use_gals` | 43 | exposed |
| `avg_days_between_regens` | 606 | exposed |
| `avg_salt_per_regen_lbs` | 35668 | exposed |
| `backwash_secs` | 0 | config |
| `base_software_version` | `T2.5 MPC01047` | exposed |
| `build_date_code` | 21251 | internal |
| `build_day` | 251 | internal |
| `build_fixture` | 34 | internal |
| `build_sequence_number` | 20963 | internal |
| `build_year` | 2021 | internal |
| `capacity_remaining_percent` | 980 | exposed |
| `chem_feed_gals` | 1 | config |
| `chem_feed_tenths_secs` | 1 | config |
| `current_cam_speed_secs` | 26 | internal |
| `current_time_secs` | 71888 | exposed |
| `current_valve_position_enum` | 0 | exposed |
| `current_water_flow_gpm` | 0 | exposed |
| `daily_avg_rock_removed_lbs` | 122 | exposed |
| `days_in_operation` | 1469 | exposed |
| `days_since_last_regen` | 6 | exposed |
| `days_since_last_time_loss` | 1407 | exposed |
| `depletion_alert` | 0 | exposed |
| `draw_secs` | 0 | config |
| `efficiency_mode_enum` | 1 | exposed |
| `error_1_count` | 0 | available |
| `error_3_count` | 0 | available |
| `error_4_count` | 0 | available |
| `error_5_count` | 0 | available |
| `error_code` | 0 | exposed |
| `error_code_alert` | 0 | exposed |
| `excessive_water_use_alert` | 0 | exposed |
| `fast_rinse_secs` | 0 | config |
| `feature_97pct_enum` | 0 | config |
| `fill_secs` | 0 | config |
| `flow_monitor_alert` | 0 | exposed |
| `flow_monitor_min_rate_gpm` | 4 | exposed |
| `flow_monitor_trip_sec` | 1200 | exposed |
| `frequent_data` | 0 | writable |
| `gallons_used_today` | 11 | exposed |
| `hardness_grains` | 2 | exposed |
| `hardness_unit_enum` | 1 | config |
| `iron_level_tenths_ppm` | 0 | exposed |
| `language_enum` | 1 | config |
| `longest_rec_outage_mins` | 1167 | exposed |
| `low_salt_alert` | 0 | exposed |
| `low_salt_trip_level_days` | 20 | exposed |
| `manual_regens` | 14 | available |
| `max_days_between_regens` | 14 | exposed |
| `model_description` | `eVOLUTION 500 POWER` | exposed |
| `model_display_code` | `S25  ` | internal |
| `model_id` | 104708 | exposed |
| `operating_capacity_grains` | 28714 | exposed |
| `out_of_salt_estimate_days` | 139 | exposed |
| `peak_water_flow_gpm` | 133 | exposed |
| `power_outage_count` | 156 | exposed |
| `program_code` | 1047 | internal |
| `pwa_number` | 7351313 | internal |
| `regen_enable_enum` | 1 | exposed |
| `regen_status_enum` | 0 | exposed |
| `regen_time_rem_secs` | 0 | exposed |
| `regen_time_secs` | 7200 | exposed |
| `requested_valve_pos_enum` | 0 | internal |
| `reset_error_code` | 0 | writable |
| `reset_peak_water_flow_gpm` | 0 | writable |
| `reset_water_counter` | 0 | writable |
| `rf_signal_bars` | 3 | available |
| `rf_signal_strength_dbm` | -55 | exposed |
| `rinse_type_enum` | 1 | config |
| `rock_removed_since_rech_lbs` | 760 | exposed |
| `sales_channel` | `EWS` | internal |
| `salt_effic_grains_per_lb` | 153 | exposed |
| `salt_level_tenths` | 40 | exposed |
| `salt_sensor_auto_enum` | 1 | config |
| `salt_type_enum` | 0 | exposed |
| `second_backwash_cycles` | 0 | config |
| `second_backwash_secs` | 180 | config |
| `service_reminder_alert` | 0 | exposed |
| `service_reminder_months` | -1 | exposed |
| `start_cam_speed_secs` | 25 | internal |
| `system_type` | `demand softener` | internal |
| `time_format_enum` | 1 | config |
| `time_lost_events` | 1 | exposed |
| `tlc_avg_temp_tenths_c` | 0 | unknown |
| `tlc_tds_ppm` | 0 | unknown |
| `tlc_temp_tenths_c` | 0 | unknown |
| `top_level_part_number` | `7354311` | internal |
| `total_outlet_water_gals` | 55728 | exposed |
| `total_regens` | 202 | exposed |
| `total_rock_removed_lbs` | 158 | exposed |
| `total_salt_use_lbs` | 7205 | exposed |
| `total_untreated_water_gals` | 31 | exposed |
| `treated_water_avail_gals` | 14091 | exposed |
| `user_lockout_enum` | 0 | config |
| `valve_motor_state_enum` | 0 | internal |
| `valve_pos_switch_enum` | 1 | internal |
| `valve_pos_time_left_secs` | 0 | available |
| `valve_reindex_count` | 0 | internal |
| `volume_unit_enum` | 1 | config |
| `water_counter_gals` | 55728 | available |
| `weight_unit_enum` | 1 | config |
| `wtd_alert` | 0 | unknown |
| `wtd_cloud_rate_mins` | 0 | unknown |
| `wtd_false_count` | 0 | unknown |
| `wtd_monitor_enum` | 0 | unknown |
