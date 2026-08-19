"""Tests for ADB parsing functions and device information extraction."""

from pixel_lab.adb import (
    DeviceStatus,
    get_device_status,
    parse_adb_devices_output,
    parse_device_status,
)
from pixel_lab.battery import (
    BatteryInfo,
    _parse_battery_output,
    _parse_status_code,
    _parse_temperature,
)
from pixel_lab.system import (
    _parse_meminfo,
    _parse_uptime,
    _seconds_to_uptime,
)


# --- adb.py tests ---


class TestParseDeviceStatus:
    def test_device_online(self):
        assert parse_device_status("abc123\tdevice") == "abc123"

    def test_device_offline(self):
        assert parse_device_status("abc123\toffline") == "abc123"

    def test_device_unauthorized(self):
        assert parse_device_status("abc123\tunauthorized") == "abc123"

    def test_empty_line(self):
        assert parse_device_status("") is None

    def test_header_line(self):
        assert parse_device_status("List of devices attached") is None

    def test_multiple_spaces(self):
        # Some adb output may have extra whitespace
        assert parse_device_status("abc123   device") == "abc123"


class TestParseAdbDevicesOutput:
    def test_no_devices(self):
        output = "List of devices attached\n"
        assert parse_adb_devices_output(output) == []

    def test_one_device(self):
        output = "List of devices attached\nabc123\tdevice\n"
        result = parse_adb_devices_output(output)
        assert result == [("abc123", "device")]

    def test_multiple_devices(self):
        output = (
            "List of devices attached\n"
            "abc123\tdevice\n"
            "def456\toffline\n"
        )
        result = parse_adb_devices_output(output)
        assert len(result) == 2
        assert result[0] == ("abc123", "device")
        assert result[1] == ("def456", "offline")

    def test_unauthorized_device(self):
        output = "List of devices attached\nabc123\tunauthorized\n"
        result = parse_adb_devices_output(output)
        assert result == [("abc123", "unauthorized")]


class TestGetDeviceStatus:
    def test_no_device(self):
        assert get_device_status([]) == DeviceStatus.NO_DEVICE

    def test_online(self):
        assert get_device_status([("abc", "device")]) == DeviceStatus.ONLINE

    def test_offline(self):
        assert get_device_status([("abc", "offline")]) == DeviceStatus.OFFLINE

    def test_unauthorized(self):
        assert get_device_status([("abc", "unauthorized")]) == DeviceStatus.UNAUTHORIZED

    def test_uses_first_device(self):
        devices = [("abc", "device"), ("def", "offline")]
        assert get_device_status(devices) == DeviceStatus.ONLINE


# --- battery.py tests ---


class TestParseBatteryOutput:
    def test_typical_output(self):
        output = (
            "Current Battery Service state\n"
            "  AC powered: true\n"
            "  USB powered: false\n"
            "  status: 2\n"
            "  level: 42\n"
            "  temperature: 320\n"
        )
        info = _parse_battery_output(output)
        assert info["status"] == "2"
        assert info["level"] == "42"
        assert info["temperature"] == "320"

    def test_empty_output(self):
        assert _parse_battery_output("") == {}


class TestParseStatusCode:
    def test_charging(self):
        assert _parse_status_code("2") == "Charging"

    def test_discharging(self):
        assert _parse_status_code("3") == "Discharging"

    def test_full(self):
        assert _parse_status_code("5") == "Full"

    def test_unknown_code(self):
        assert _parse_status_code("99") == "Unknown"

    def test_non_numeric(self):
        assert _parse_status_code("abc") == "Unknown"


class TestParseTemperature:
    def test_normal(self):
        assert _parse_temperature("406") == 40.6

    def test_zero(self):
        assert _parse_temperature("0") == 0.0

    def test_invalid(self):
        assert _parse_temperature("abc") == -1.0

    def test_empty(self):
        assert _parse_temperature("") == -1.0


# --- system.py tests ---


class TestParseUptime:
    def test_proc_uptime(self):
        assert _parse_uptime("12345.67 23456.78") == "3h 25m"

    def test_uptime_command(self):
        assert _parse_uptime(" 12:34:56 up 3:42, 0 users") == "3h 42m"

    def test_days(self):
        assert _parse_uptime("90000.00") == "1d 1h 0m"

    def test_empty(self):
        assert _parse_uptime("") == "Unknown"


class TestSecondsToUptime:
    def test_minutes_only(self):
        assert _seconds_to_uptime(300) == "5m"

    def test_hours_and_minutes(self):
        assert _seconds_to_uptime(5400) == "1h 30m"

    def test_days_hours_minutes(self):
        assert _seconds_to_uptime(90000) == "1d 1h 0m"

    def test_zero(self):
        assert _seconds_to_uptime(0) == "0m"


class TestParseMeminfo:
    def test_normal(self):
        output = (
            "MemTotal:        3800000 kB\n"
            "MemFree:         1000000 kB\n"
            "MemAvailable:    2100000 kB\n"
        )
        used, total = _parse_meminfo(output)
        assert total == 3.6
        assert used == 1.6

    def test_empty(self):
        used, total = _parse_meminfo("")
        assert used == 0.0
        assert total == 0.0

    def test_partial(self):
        output = "MemTotal: 3800000 kB\n"
        used, total = _parse_meminfo(output)
        assert total == 3.6
        assert used == 0.0
