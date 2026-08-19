Pixel Lab v0.2 — Product Requirements Document
1. Product Overview

Pixel Lab v0.2 extends the existing Pixel Lab v0.1 terminal dashboard into a more capable Android experimentation and monitoring platform for a single rooted Google Pixel 3.

The application remains local-only and should continue using ADB as its primary communication mechanism.

The main goals of v0.2 are:

Live device monitoring
Historical graphs
Detailed device information
Process monitoring
Thermal sensor monitoring
Network monitoring
A reusable experiment framework
Persistent experiment results

The application should remain lightweight and easy to extend.

2. Existing v0.1 Functionality

v0.2 must preserve all working v0.1 functionality:

ADB device detection
Pixel 3 identification
Android version
Root detection
Battery percentage
Charging state
Battery temperature
CPU utilization
RAM usage
Uptime
Automatic refresh
Screenshot capture
scrcpy launching
logcat launching
ADB shell launching
Confirmed reboot
Device disconnect/reconnect handling
Local-only operation

Do not break existing functionality while adding v0.2 features.

3. Target Hardware

Initial target:

Google Pixel 3

Known environment:

Device:       Pixel 3
Android:      12
Root:         Magisk
ADB:          USB
Host:         Linux

The code should avoid hard-coding Pixel 3-specific behavior where practical.

Future Android devices should ideally work without major architectural changes.

4. UI Layout

The dashboard should evolve from a simple status screen into several logical views.

Suggested layout:

╭─────────────────────────────────────────────────────╮
│                    PIXEL LAB                        │
├─────────────────────────────────────────────────────┤
│ DEVICE                                              │
│ Pixel 3    Android 12    ADB ●    ROOT ●            │
├─────────────────────────────────────────────────────┤
│ LIVE                                                │
│ CPU       ███████░░░  23%                           │
│ RAM       ██████░░░░  58%                           │
│ Battery   █████████░  82%                           │
│ Temp                 36.2°C                         │
├─────────────────────────────────────────────────────┤
│ [M] Monitor  [I] Info  [P] Processes  [T] Thermal │
│ [N] Network  [E] Experiments  [S] Screenshot       │
├─────────────────────────────────────────────────────┤
│ Status: Connected                                   │
╰─────────────────────────────────────────────────────╯

The exact visual design is flexible.

Prefer the framework already used by v0.1 rather than introducing a second UI framework.

5. Live Monitoring
5.1 Metrics

Monitor:

CPU utilization
RAM utilization
Battery percentage
Battery temperature
Charging state
Device uptime

Additionally attempt to monitor:

Storage utilization
GPU utilization where available
Network RX
Network TX

If a metric is unavailable, display:

N/A

rather than crashing.

6. Historical Graphs

The application should maintain a rolling history of metrics.

Minimum history:

5 minutes

Preferred configurable history:

1 minute
5 minutes
15 minutes
30 minutes
1 hour

Metrics that should be graphable:

CPU
RAM
battery
battery temperature
network RX
network TX
thermal sensors

Example:

CPU %


100 ┤
 80 ┤       ╭╮
 60 ┤      ╭╯╰╮
 40 ┤  ╭───╯  ╰──╮
 20 ┤──╯          ╰──
  0 ┼────────────────
     -5m        now

Graphs should update automatically.

Do not store unlimited history in memory.

7. Device Information

Create a dedicated Device Info view.

Display, where available:

Hardware
Model
Manufacturer
Device codename
SoC/platform
CPU architecture
Number of CPU cores
RAM
Android
Android version
SDK version
Build ID
Build fingerprint
Kernel version
Security patch level
Boot
Bootloader state
Verified Boot information
Root/Magisk status
Display
Resolution
Refresh rate
Density/DPI
Storage
Total storage
Used storage
Free storage
Network
Wi-Fi interface
IP address
Connection state

Information should be collected lazily where possible instead of executing dozens of commands every refresh.

8. Process Monitor

Create a process viewer.

Example:

PROCESS MONITOR


PID      CPU     RAM      NAME
────────────────────────────────────
1823     14.2%   312 MB   system_server
4921      8.1%   185 MB   com.android...
2314      4.3%    91 MB   surfaceflinger
...

Requirements:

Sort by CPU
Sort by RAM
Search/filter process names
Refresh manually or automatically
Display PID
Display process name
Display CPU usage
Display memory usage

Do not add process-killing functionality in v0.2.

The process viewer is for observation only.

9. Thermal Monitor

Create a dedicated thermal monitoring view.

Discover Android thermal zones through:

/sys/class/thermal/

Enumerate:

thermal_zone0
thermal_zone1
thermal_zone2
...

For each sensor, attempt to determine:

Zone name
Type
Temperature
Current state

Example:

THERMAL MONITOR


ZONE                    TEMP
──────────────────────────────
battery                  36.2°C
cpu0                     42.1°C
cpu1                     41.7°C
gpu                      39.8°C
skin                     34.6°C
...

Some Android thermal zones may have obscure names.

Display the raw type alongside the interpreted name.

Example:

thermal_zone7
Type: soc-thermal
Temp: 41.2°C

Do not assume that a particular thermal zone corresponds to a particular physical component.

10. Network Monitor

Create a network monitoring view.

Display:

Interface
IP address
Connection state
RX bytes
TX bytes
RX rate
TX rate

Example:

NETWORK


Interface: wlan0
IP:        192.168.x.x
State:     UP


RX:        2.4 GB
TX:        318 MB


RX rate:   1.2 MB/s
TX rate:   184 KB/s

Use Android/Linux interface statistics where possible.

Avoid requiring root.

11. Experiment Framework

This is the major new feature of v0.2.

Pixel Lab should introduce a generic experiment architecture.

An experiment should have:

name
description
start()
stop()
update()
collect_metrics()
save_results()

The exact implementation is up to the developer, but experiments must be modular.

12. Experiment UI

Create an experiment browser:

EXPERIMENTS


> CPU Monitor
  Thermal Monitor
  Battery Discharge
  Storage Test
  Network Monitor
  Screen Test

Selecting an experiment should show:

CPU MONITOR


Description:
Monitor CPU utilization and temperature.


Duration:
[ 05:00 ]


Metrics:
✓ CPU
✓ RAM
✓ Temperature
✓ Battery


[ START ]

During execution:

CPU MONITOR
────────────────────────


Running: 02:31 / 05:00


CPU       61%
RAM       64%
TEMP      44.2°C
BATTERY   78%


[ STOP ]
13. Initial Experiments
13.1 CPU Monitor

This is an observational experiment.

Collect:

CPU utilization
RAM
temperature
battery
timestamp

No stress test is required.

13.2 Thermal Monitor

Continuously record all available thermal zones.

Output:

timestamp
zone
temperature

Allow results to be graphed after completion.

13.3 Battery Test

Monitor:

battery percentage
battery temperature
charging state
voltage if available
current if available

This experiment must not intentionally discharge or overheat the phone.

It is simply a monitoring session.

13.4 Storage Test

Perform a basic read/write benchmark only if safe.

Requirements:

Clearly warn that it writes data.
Use a temporary test file.
Delete the test file afterward.
Allow configurable test size.
Do not run by default.

A conservative default should be used.

13.5 Network Monitor

Record:

RX
TX
RX rate
TX rate
interface
timestamp

No packet injection, interception, or network attack functionality is required.

13.6 Screen Test

Monitor:

display resolution
refresh rate
screen state

Integrate with scrcpy where useful.

No automated touch testing is required yet.

14. Experiment Results

Each completed experiment should produce a local result file.

Suggested format:

experiments/
└── 2026-08-19/
    └── cpu-monitor/
        ├── metadata.json
        └── data.csv

Metadata should contain:

experiment name
start time
end time
device model
Android version
experiment configuration

Measurement data should contain timestamps.

CSV is preferred for raw measurements because it is easy to inspect with Python, spreadsheets, and other tools.

15. Experiment History

Add an experiment history view:

EXPERIMENT HISTORY


DATE                 EXPERIMENT       DURATION
───────────────────────────────────────────────
2026-08-19 11:42     CPU Monitor      05:00
2026-08-19 11:30     Thermal Monitor  10:00
2026-08-18 18:21     Battery Test     30:00

Selecting a result should display its collected metrics.

16. Safety

Pixel Lab is an experimental tool, but v0.2 should avoid unnecessary risk to the device.

Do not implement:
Automatic bootloader unlocking
Factory reset
Partition flashing
Arbitrary root commands
Automatic modification of /system
Automatic Magisk module installation
Deliberate thermal abuse
Battery over-discharge
Continuous maximum-load stress tests

Potentially destructive operations should require explicit confirmation.

17. ADB Architecture

Create a reusable ADB abstraction.

Instead of individual modules manually executing arbitrary shell strings, use a centralized interface such as:

ADBClient
├── is_connected()
├── shell()
├── root_shell()
├── get_property()
├── screenshot()
├── reboot()
├── battery()
├── processes()
├── thermal_zones()
└── network_stats()

The exact API is up to the implementation.

The abstraction should make testing possible without a physical Pixel attached.

18. Caching

Information should be classified into:

Fast-changing

Refresh frequently:

CPU
RAM
battery
temperature
network
Slow-changing

Cache until manually refreshed:

model
Android version
build fingerprint
kernel
hardware information

This reduces unnecessary ADB calls.

19. Offline/Disconnected Behavior

If the Pixel disconnects:

DEVICE DISCONNECTED


Waiting for Pixel 3...

The application must:

stop active ADB polling
retain historical data already collected
stop experiments that require the device
avoid crashing
automatically resume when the phone reconnects

If an experiment was running, mark it as interrupted rather than pretending it completed normally.

20. Logging

Pixel Lab should maintain its own application log.

Example:

logs/pixel-lab.log

Log:

startup
device connection
device disconnection
ADB failures
experiment start
experiment completion
experiment interruption
unexpected exceptions

Do not continuously dump raw logcat into the application log.

21. Configuration

Allow basic configuration through a local config file.

Potential settings:

refresh_interval
history_duration
screenshot_directory
experiment_directory
log_level

Provide sensible defaults.

The application should work without requiring configuration.

22. Testing

Add automated tests for:

ADB output parsing
battery parsing
thermal parsing
process parsing
network statistics parsing
disconnected-device behavior
experiment lifecycle
result file generation

Tests should not require a physical Pixel.

Mock ADB responses where appropriate.

23. Performance Requirements

The application should remain lightweight.

Target:

<5% host CPU during normal monitoring
no noticeable UI lag
no runaway memory usage
bounded historical data
no unnecessary ADB subprocess spawning
24. Backwards Compatibility

All v0.1 functionality must remain available.

Existing keyboard shortcuts should continue working unless there is a compelling reason to change them.

If shortcuts change, provide an on-screen help panel.

25. Future Expansion

The architecture should eventually allow:

Hardware
USB power meter
external temperature sensors
cooling fan control
physical LEDs
OLED status display
Android
APK management
package inspector
service inspector
Android settings explorer
filesystem browser
kernel information
battery-current monitoring
GPU monitoring
Automation
scheduled experiments
experiment chains
Python experiment plugins
automated screenshots
automated screen recording
Multi-device

Eventually:

PIXEL LAB


Pixel 3       ● ONLINE
Pixel 7       ● ONLINE
Test Phone    ● OFFLINE

But multi-device support is explicitly out of scope for v0.2.

26. Definition of Done

v0.2 is complete when:

 v0.1 functionality still works.
 Live CPU/RAM/battery/temperature monitoring works.
 Historical graphs work.
 Device information view works.
 Process viewer works.
 Thermal zone discovery works.
 Network monitoring works.
 Experiment framework exists.
 At least five experiments are implemented.
 Experiment results are saved locally.
 Experiment history can be viewed.
 Device disconnects do not crash the application.
 Interrupted experiments are handled correctly.
 Automated tests cover important parsing and experiment logic.
 README documents installation, usage, and architecture.
 No network-facing services are introduced.
 No dangerous/destructive automated device operations are implemented.
Guiding principle

Pixel Lab should turn the Pixel 3 into a little Android test bench, not just another phone dashboard.

v0.2 establishes the monitoring and experiment infrastructure so that future versions can get progressively more experimental without turning the codebase into a mess.