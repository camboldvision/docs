# Chapter 3 - On-device application development

> This chapter assumes basic Linux development experience.

## System and dependencies

The camera runs **Debian 12 / AArch64**. Deploy applications, access networks and control peripherals directly on the device. See [Chapter 1](chapter-1.md#files-terminal-and-networking) for login and file transfer and [Chapter 2](chapter-2.md) for camera data APIs.

```bash
uname -m
uname -r
cat /etc/os-release
df -h /data
free -h
```

Install tools with apt, for example Python:

```bash
sudo apt update
sudo apt install python3
```

Keep applications and dependencies in a separate directory, such as `/data/share/my_app`. Retain preinstalled drivers, runtime libraries and services. Available resources depend on depth mode, SLAM and your application; measure with `top` and `free -h`. Kernel modules require headers and build configuration matching `uname -r`.

Wi-Fi and Bluetooth use standard Linux networking and Bluetooth interfaces. See the [home page](README.md#type-c) for Type-C host, display output and independent power options.

## Cross-compilation and deployment

Cross-compilation uses an AArch64 Linux toolchain on the computer to build executables for the camera.

### Prepare source and toolchain

1. Download [CamBold SDK](https://github.com/camboldvision/cambold_sdk). See [Chapter 1](chapter-1.md#build-from-source-on-windows) for Git, CMake and Ninja installation.
2. Download `aarch64-none-linux-gnu` for a **Windows host and AArch64 GNU/Linux target** from the [official Arm GNU-A 10.3-2021.07 page](https://developer.arm.com/downloads/-/gnu-a/10-3-2021-07), and extract it to a permanent directory.
3. Run this section's commands in **Windows PowerShell**. Add CMake and Ninja to `PATH`. For the default MSYS2 location from Chapter 1:

```powershell
$env:Path = "C:\msys64\ucrt64\bin;" + $env:Path
cmake --version
ninja --version
```

This example uses `D:/toolchains/aarch64-none-linux-gnu` as the toolchain root. Substitute your path and check the compiler:

```powershell
& "D:/toolchains/aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-gcc.exe" --version
```

### Create the toolchain file and build

Create `board_app`, place the SDK source inside it, and add `toolchain.cmake` alongside the SDK directory:

```text
board_app/
  toolchain.cmake
  cambold_sdk/
    CMakeLists.txt
    examples/camera.c
```

Save the following as `toolchain.cmake`:

```cmake
# Portable toolchain for an AArch64 Linux target. Set the installation root at configure time.
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(AARCH64_TOOLCHAIN_ROOT "" CACHE PATH "aarch64-none-linux-gnu toolchain installation")
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES AARCH64_TOOLCHAIN_ROOT)
if(NOT AARCH64_TOOLCHAIN_ROOT)
  message(FATAL_ERROR "Set AARCH64_TOOLCHAIN_ROOT to your compiler installation")
endif()
if(CMAKE_HOST_WIN32)
  set(_suffix .exe)
else()
  set(_suffix "")
endif()
set(_prefix "${AARCH64_TOOLCHAIN_ROOT}/bin/aarch64-none-linux-gnu-")
set(CMAKE_C_COMPILER "${_prefix}gcc${_suffix}")
set(CMAKE_CXX_COMPILER "${_prefix}g++${_suffix}")
set(CMAKE_AR "${_prefix}ar${_suffix}")
set(CMAKE_RANLIB "${_prefix}ranlib${_suffix}")
set(CMAKE_STRIP "${_prefix}strip${_suffix}")
set(CMAKE_FIND_ROOT_PATH "${AARCH64_TOOLCHAIN_ROOT}/aarch64-none-linux-gnu/libc")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
```

In PowerShell, change to **`board_app`** and run:

```powershell
cmake -S cambold_sdk -B build/board -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$PWD/toolchain.cmake" -DAARCH64_TOOLCHAIN_ROOT="D:/toolchains/aarch64-none-linux-gnu" -DCB_SDK_BACKEND=LOCAL -DCB_SDK_BUILD_EXAMPLES=ON
cmake --build build/board --parallel 4
scp .\build\board\examples\cb_camera_example cambold@192.168.1.100:/data/share/
```

Replace the IP with your camera's address. This builds the SDK's `examples/camera.c` as **`cb_camera_example`**.

Run in the **camera terminal**:

```bash
cd /data/share
chmod +x cb_camera_example
./cb_camera_example 10 1 1 0
```

See [Bundled SDK example](chapter-2.md#bundled-sdk-example) for arguments. Keep the capture service running. LOCAL reads the local channel and can subscribe alongside Viewer. For `Exec format error`, check the architecture; for `Permission denied`, check execute permission. If API access fails, check services and permissions.

For your application, reuse the [File output example](chapter-2.md#file-output-example) structure, set `CB_SDK_BACKEND` to `LOCAL`, and pass the toolchain file at the first CMake configure. Use separate build directories for Windows and camera builds.

## Custom USB serial port

The user serial device is **`/dev/ttyGS2`**, shown as a COM port on Windows. Independent of the SDK, it requires your application to define the protocol, boundaries, lengths and checksums. Close old handles after unplugging and reopen on reconnection.

Save this echo example as `/data/share/acm_echo.py`. Confirm the device is unused, then run `python3 /data/share/acm_echo.py`; Ctrl+C exits:

```python
import os
import termios
import tty

fd = os.open('/dev/ttyGS2', os.O_RDWR | os.O_NOCTTY)
old = termios.tcgetattr(fd)
try:
    tty.setraw(fd)
    while True:
        data = os.read(fd, 4096)
        if not data:
            break
        pending = memoryview(data)
        while pending:
            n = os.write(fd, pending)
            pending = pending[n:]
except KeyboardInterrupt:
    pass
finally:
    termios.tcsetattr(fd, termios.TCSANOW, old)
    os.close(fd)
```

Open the corresponding COM port with 115200 baud, 8N1 and no flow control; send text to check the echo. Baud rate is a terminal-tool setting; actual throughput depends on USB. Grant the runtime user device access when deploying.

## CAN, UART and I2C

Use the [connector diagram](README.md#gh125-10p) for GH1.25 10P orientation and pin assignments. Disconnect peripheral power before wiring. Check device revision, levels and common ground. Use level conversion for other voltages and a transceiver for RS-232.

| Function | Linux device | Connection notes |
| --- | --- | --- |
| CAN | `can0` | H, L and reference ground; termination at both ends; matching bit rates |
| UART2 | `/dev/ttyS2` | Camera TX to peer RX; camera RX to peer TX |
| I2C2 | `/dev/i2c-2` | Follow peripheral specifications for voltage, pull-ups, 7-bit address and registers |

### CAN test

Connect a peer that acknowledges frames. This example uses 500 kbit/s:

```bash
sudo apt install can-utils
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000
sudo ip link set can0 up
ip -details -statistics link show can0
cansend can0 123#11223344
candump can0
```

Press Ctrl+C to stop receiving. After testing, run `sudo ip link set can0 down`.

### UART test

Check that the port is unused, then configure agreed settings, for example 115200 baud, 8N1 and no hardware flow control:

```bash
ls -l /dev/ttyS2
sudo stty -F /dev/ttyS2 115200 raw -echo -crtscts cs8 -parenb -cstopb
```

Use a serial application to send and receive. For local loopback, disconnect external equipment, then short this connector's TX and RX.

### I2C test

```bash
sudo apt install i2c-tools
ls -l /dev/i2c-2
i2cdetect -l
```

This command reads one byte from 8-bit register `0x00` on device `0x48`. Substitute parameters from the peripheral manual:

```bash
sudo i2ctransfer -y 2 w1@0x48 0x00 r1
```

## File locations

| Path | Content |
| --- | --- |
| `/data/share` | MTP files, user applications and default map directory |
| `/data/eeprom` | 16 KiB EEPROM for calibration and configuration |
| `/data/eeprom/camera_imu_calibration.yaml` | Current calibration |
| `/data/eeprom/camera_config.json` | Persistent configuration |
| `/data/share/calibration/` | Detailed reports; back up with matching YAML |
| `/data/share/camera_imu_calibration.previous.yaml` | Calibration before the latest save |

## Services and logs

| Service | Function |
| --- | --- |
| `stereo-imu-capture.service` | Camera/IMU capture, depth processing, SDK transport |
| `soc-uvc-broker.service` | UVC video output |
| `rkaiq_3A.service` | Camera image processing and exposure control |
| `cambold_calibration.service` | Static IMU and joint camera–IMU calibration |
| `cambold_slam.service` | Localization, mapping, and map management |
| `eeprom-utfs.service` | EEPROM parameter-file access |
| `cambold-launcher.service` | Packaged application loading |
| `cambold-diagnostics.service` | Fault recording and diagnostic export |

Check service state and records from the current boot in the camera terminal:

```bash
systemctl status stereo-imu-capture.service cambold_calibration.service cambold_slam.service --no-pager
sudo journalctl -u stereo-imu-capture.service -u cambold_calibration.service -u cambold_slam.service -b -n 100 --no-pager
```

Query runtime state and task errors through Viewer or the SDK. Service records
show process startup, exit, and restarts. Substitute other service names in the
commands to inspect them.

Before updating on-device applications, stop and save SLAM and finish calibration and recording. Replace programs, configuration, and models using the matching update package. Model directories contain indexes and shared data files; copy the complete set. Restart the affected service and check images, connection, and task state.

## Troubleshooting records

Firmware with diagnostic components can export records:

```bash
systemctl status cambold-diagnostics.service --no-pager
sudo cambold-diagnostics collect
```

Use SCP to copy the archive from the printed path. Review network addresses and device identifiers and redact them as needed before sharing.

If an application reports an error while the device is online, export records
first. If the whole device becomes unresponsive, keep power connected. After
connectivity returns, export diagnostics before clearing logs. Useful queries:

```bash
sudo journalctl --list-boots
sudo cambold-diagnostics previous
sudo cambold-diagnostics previous-kernel
sudo tail -n 100 /var/log/cambold-diagnostics/previous/heartbeat.log
```

`previous` reads the previous monitored boot. Associate events by boot ID and uptime to avoid clock-synchronization errors.
