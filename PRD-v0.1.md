Pixel Lab v0.1 — Product Requirements Document
1. Product Overview

Pixel Lab is a local Linux application for monitoring and controlling a single rooted Google Pixel 3 connected over ADB.

The project is intended as a fun Android homelab/experimentation platform, not a commercial phone farm. The first version should focus on reliable device monitoring, screenshots, scrcpy integration, and safe experimentation.

Goals
Monitor the Pixel 3 from a Linux PC.
Display useful device information in real time.
Provide convenient access to common ADB functions.
Integrate with scrcpy.
Detect ADB disconnections/reconnections gracefully.
Establish a clean architecture that can later support additional experiments.
Non-goals for v0.1
Supporting multiple phones.
Cloud connectivity.
Remote access over the Internet.
Automated monetization/farming.
Arbitrary root command execution from the UI.
Persistent changes to the Pixel.
Automatic APK installation.
Complex Android management.
2. Target Environment
Host
Linux
Python 3.10+
ADB / Android SDK Platform Tools
scrcpy
Device
Google Pixel 3
Android 12
USB ADB connection
Rooted with Magisk
Root access available through:
adb shell su -c id

Expected root identity:

uid=0(root)
3. Core User Experience

When Pixel Lab starts, it should automatically look for an ADB-connected device.

Example:

╭────────────────────────────────────────────╮
│                 PIXEL LAB                  │
│                  v0.1                      │
├────────────────────────────────────────────┤
│ DEVICE                                     │
│   Model       Pixel 3                     │
│   Android     12                          │
│   ADB         ● ONLINE                    │
│   Root        ● YES                       │
│                                            │
│ POWER                                      │
│   Battery     12%                         │
│   Status      Charging                    │
│   Temperature 40.6 °C                     │
│                                            │
│ SYSTEM                                     │
│   CPU         23%                         │
│   RAM         2.1 / 3.7 GB                │
│   Uptime      3h 42m                      │
├────────────────────────────────────────────┤
│ [S] Screenshot   [V] scrcpy   [L] Logcat  │
│ [R] Reboot      [T] Terminal  [Q] Quit    │
╰────────────────────────────────────────────╯

The exact visual design is flexible, but the application should be compact, readable, and suitable for leaving open on a desktop.

4. Functional Requirements
4.1 ADB Detection

On startup:

Execute adb devices.
Detect connected Android devices.
If exactly one device is connected, select it automatically.
Display its connection status.
Handle:
device
offline
unauthorized
no device

Example:

ADB ● ONLINE

If disconnected:

ADB ● OFFLINE
Waiting for device...

The application must not crash when the phone is unplugged.

5. Device Information

Retrieve and display:

Identity
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release

Expected:

Model: Pixel 3
Android: 12
Root

Run:

adb shell su -c id

Determine whether root is available.

Display:

Root: ● YES

or:

Root: ● NO

Root detection should not cause the application to fail if Magisk/root access is unavailable.

6. Battery Monitoring

Retrieve battery information using:

adb shell dumpsys battery

At minimum display:

Battery percentage
Charging status
Battery temperature

Android reports temperature in tenths of a degree Celsius.

Example:

temperature: 406

must be displayed as:

40.6 °C

Charging status should be converted into human-readable text.

Example:

status: 2

→

Charging
7. CPU Monitoring

Display an approximate CPU utilization percentage.

The implementation may use /proc/stat or another reliable Android-compatible method.

The UI should show something like:

CPU: 23%

CPU monitoring should not consume excessive resources.

8. RAM Monitoring

Display:

Used RAM
Total RAM
Optional percentage

Example:

RAM: 2.1 / 3.7 GB

Use Android's available memory information where practical.

9. Uptime

Display device uptime.

Example:

Uptime: 3h 42m

Do not require root.

10. Automatic Refresh

The dashboard should refresh approximately once per second.

Requirements:

UI must remain responsive.
A slow ADB command must not freeze the entire interface.
Failed commands should show an error state rather than crash.
Avoid unnecessarily spawning large numbers of ADB processes every refresh.

Architecture should make it possible to adjust the refresh interval later.

11. Screenshot

Provide a dashboard action:

[S] Screenshot

When triggered:

Capture the Android framebuffer through ADB.
Save the PNG to a local directory.
Generate a timestamped filename.

Example:

screenshots/
└── 2026-08-19_11-32-04.png

Use:

adb exec-out screencap -p

Do not save the screenshot to / on the Android device.

The screenshot should be saved directly on the host computer.

12. scrcpy Integration

Provide:

[V] Start scrcpy

Launching this action should start:

scrcpy

against the connected Pixel.

If scrcpy is already running, do not unnecessarily launch another instance.

If scrcpy is unavailable, display a clear error:

scrcpy not found.
Install scrcpy and try again.

The Pixel Lab dashboard itself should remain usable while scrcpy is running.

13. Logcat

Provide:

[L] Logcat

This should open a log viewer or launch a separate terminal/window displaying:

adb logcat

For v0.1, a separate terminal process is acceptable.

Future versions can integrate logcat directly into the dashboard.

14. Reboot

Provide:

[R] Reboot

Before rebooting, require confirmation.

Example:

Reboot Pixel 3?


[Y] Yes
[N] Cancel

Use ADB's normal reboot command rather than requiring root:

adb reboot

After reboot, Pixel Lab should automatically detect the device once ADB becomes available again.

15. Terminal / Shell

Provide:

[T] Terminal

For v0.1, this should launch a normal interactive ADB shell in a separate terminal.

Example:

adb shell

Do not implement an arbitrary root shell embedded inside the dashboard.

If root access is needed, the user can explicitly execute:

adb shell
su

This keeps privileged functionality outside the application's automated UI.

16. Keyboard Controls

Recommended controls:

Key	Action
S	Screenshot
V	Start scrcpy
L	Logcat
T	ADB shell
R	Reboot
Q	Quit
↑/↓	Navigate if required
Enter	Activate selected action

Buttons should also be clickable if the chosen TUI framework supports it.

17. Error Handling

The application must handle:

No device
ADB ● OFFLINE


No Pixel detected.
Connect the phone via USB.
Unauthorized device
ADB ● UNAUTHORIZED


Unlock the Pixel and accept
the USB debugging prompt.
Device disconnected during operation

Do not crash.

Instead:

Pixel disconnected.


Waiting for ADB...
Root unavailable
Root: ● NO

The rest of the dashboard should continue functioning.

Command failure

Show a concise error without dumping a huge traceback into the UI.

Detailed exceptions should optionally be written to a local log file.

18. Project Structure

Suggested structure:

pixel-lab/
├── README.md
├── pyproject.toml
├── src/
│   └── pixel_lab/
│       ├── __init__.py
│       ├── main.py
│       ├── adb.py
│       ├── device.py
│       ├── battery.py
│       ├── system.py
│       ├── screenshot.py
│       ├── scrcpy.py
│       ├── logcat.py
│       └── ui.py
├── screenshots/
├── logs/
└── tests/

The exact structure may be modified if the implementation framework benefits from a different organization.

19. Technology Requirements

Preferred:

Python
asyncio or equivalent non-blocking architecture
rich or textual for terminal UI
Standard-library subprocess for ADB interaction

Avoid unnecessary dependencies.

All external dependencies must be documented in pyproject.toml.

20. Security Requirements

Pixel Lab is a local-only application.

It must:

Never expose ADB over the network.
Never create an Internet-facing server.
Never automatically execute arbitrary commands supplied by external input.
Avoid silently executing commands as root.
Clearly identify operations that affect the device.
Require confirmation for destructive actions such as rebooting.

ADB commands should be constructed from controlled arguments rather than unsafe shell string concatenation wherever possible.

21. Performance Requirements

The dashboard should:

Start in under ~2 seconds under normal conditions.
Refresh without visible lag.
Remain responsive while ADB commands execute.
Avoid excessive CPU usage on the host.
Avoid repeatedly collecting expensive Android diagnostic information unnecessarily.
22. Future Roadmap

These are not required for v0.1, but the architecture should leave room for them.

v0.2 — Better Monitoring
GPU utilization
storage usage
network traffic
Wi-Fi information
screen resolution/refresh rate
thermal zones
process list
installed package list
live graphs
v0.3 — Experiment Runner

Create predefined experiments such as:

Experiments


[ ] CPU stress
[ ] GPU stress
[ ] Network monitor
[ ] Battery discharge test
[ ] Thermal test
[ ] Screen recording test
[ ] Storage benchmark

Each experiment should have explicit start/stop controls.

v0.4 — Physical Lab Integration

Potential hardware:

USB-C dock
cooling fan
temperature sensor
physical status LEDs
OLED status display
power monitoring
v0.5 — Multi-device Support

Eventually allow:

Pixel Lab


Pixel 3       ● ONLINE
Pixel 7       ● ONLINE
Another Phone ● OFFLINE

But do not build multi-device functionality now.

23. Definition of Done — v0.1

v0.1 is complete when:

 Application launches successfully on Linux.
 Pixel 3 is automatically detected through ADB.
 Model and Android version are displayed.
 Root status is detected.
 Battery percentage is displayed.
 Charging state is displayed.
 Battery temperature is displayed correctly.
 CPU utilization is displayed.
 RAM usage is displayed.
 Uptime is displayed.
 Dashboard refreshes automatically.
 Screenshot can be captured to the host.
 scrcpy can be launched.
 logcat can be launched.
 ADB shell can be launched.
 Reboot requires confirmation.
 Disconnecting the phone doesn't crash the application.
 Reconnecting the phone restores monitoring.
 No network server is exposed.
 README contains installation and usage instructions.
 Basic tests exist for ADB parsing and device information.
24. Development Philosophy

Pixel Lab should be treated as an experimental Android homelab project.

Prioritize:

Reliability
Safety
Simple architecture
Easy experimentation
Good terminal UX

Do not over-engineer v0.1.

The goal is to get a single rooted Pixel 3 into a really nice controllable lab node, then progressively add increasingly ridiculous experiments.