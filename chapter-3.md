# 第三章 · 开发板端应用

> 本章需要您具有基础的 Linux 开发经验。

## 系统与依赖

相机运行 **Debian 12 / AArch64**。用户可在相机上部署程序、访问网络和控制外设。登录与文件传输见[第一章](chapter-1.md#文件、终端与网络)，相机数据接口见[第二章](chapter-2.md)。

```bash
uname -m
uname -r
cat /etc/os-release
df -h /data
free -h
```

可通过 apt 安装应用所需工具，例如 Python：

```bash
sudo apt update
sudo apt install python3
```

用户应用及依赖放在独立目录，例如 `/data/share/my_app`；保留预装驱动、运行库与服务。资源余量随深度档位、SLAM 和用户任务变化，用 `top`、`free -h` 测量实际负载。开发内核模块需使用与 `uname -r` 匹配的头文件及构建配置。

Wi-Fi 与蓝牙使用标准 Linux 网络和蓝牙接口。Type-C 的主机、显示输出及独立供电方式见[首页](README.md#typec)。

## 交叉编译与部署

交叉编译使用电脑上的 AArch64 Linux 工具链，为相机生成可执行程序。

### 准备源码和工具链

1. 从 [CamBold SDK 仓库](https://github.com/camboldvision/cambold_sdk)下载源码。电脑端 Git、CMake 和 Ninja 的安装见[第一章](chapter-1.md#上位机源码编译)。
2. 从 [Arm GNU-A 10.3-2021.07 官方下载页](https://developer.arm.com/downloads/-/gnu-a/10-3-2021-07)下载 **Windows 主机、AArch64 GNU/Linux 目标**的 `aarch64-none-linux-gnu` 工具包，解压到固定目录。
3. 本节在 **Windows PowerShell** 执行。将 CMake、Ninja 所在目录加入当前终端的 `PATH`；如果按第一章默认位置安装 MSYS2，可以执行：

```powershell
$env:Path = "C:\msys64\ucrt64\bin;" + $env:Path
cmake --version
ninja --version
```

以下以 `D:/toolchains/aarch64-none-linux-gnu` 为工具链根目录。替换为实际路径后，检查编译器：

```powershell
& "D:/toolchains/aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-gcc.exe" --version
```

### 写入工具链文件并构建

新建 `board_app` 工作目录，放入 SDK 源码，并在同级创建 `toolchain.cmake`：

```text
board_app/
  toolchain.cmake
  cambold_sdk/
    CMakeLists.txt
    examples/camera.c
```

把以下内容保存为 `toolchain.cmake`：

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

在 PowerShell 中进入 **`board_app` 目录**，执行：

```powershell
cmake -S cambold_sdk -B build/board -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$PWD/toolchain.cmake" -DAARCH64_TOOLCHAIN_ROOT="D:/toolchains/aarch64-none-linux-gnu" -DCB_SDK_BACKEND=LOCAL -DCB_SDK_BUILD_EXAMPLES=ON
cmake --build build/board --parallel 4
scp .\build\board\examples\cb_camera_example cambold@192.168.1.100:/data/share/
```

将 IP 替换为相机实际地址。此示例以 SDK 自带的 `examples/camera.c` 为源码，生成 **`cb_camera_example`**。

在**相机终端**运行：

```bash
cd /data/share
chmod +x cb_camera_example
./cb_camera_example 10 1 1 0
```

参数说明见[SDK 自带示例](chapter-2.md#sdk-自带示例)。采集服务需保持运行，LOCAL 从本地通道读取数据，可与 Viewer 同时订阅。出现 `Exec format error` 时检查目标架构；出现 `Permission denied` 时检查执行权限；接口访问失败时检查服务与设备权限。

移植应用时，沿用[文件输出示例](chapter-2.md#文件输出示例)的工程结构，将 `CB_SDK_BACKEND` 设为 `LOCAL`，首次配置 CMake 时传入上述工具链文件。Windows 与板端构建使用不同目录。

## 自定义 USB 串口

相机的用户串口为 **`/dev/ttyGS2`**，Windows 将其显示为 COM 口。该通道与 SDK 独立，用户程序负责协议、消息边界、长度和校验。拔线后关闭旧句柄，重新连接时再次打开。

保存以下回显示例为 `/data/share/acm_echo.py`，确认设备未被占用后运行 `python3 /data/share/acm_echo.py`，Ctrl+C 退出：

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

在电脑端用串口工具打开对应 COM 口，设置为 115200、8N1、无流控，发送文本检查回显。波特率为工具配置值，实际吞吐量取决于 USB 链路。部署应用时，为运行用户配置设备访问权限。

## CAN、UART 与 I²C

GH1.25 10P 的方向与引脚以[首页接口图](README.md#gh125-10p)为准。接线前断开外设供电，核对设备版本、电平与参考地；异电平外设使用电平转换，RS-232 使用收发器。

| 功能 | Linux 入口 | 连接要点 |
| --- | --- | --- |
| CAN | `can0` | H、L 和参考地，总线两端终端电阻，双方波特率一致 |
| UART2 | `/dev/ttyS2` | 相机 TX 接对方 RX，RX 接 TX |
| I²C2 | `/dev/i2c-2` | 按外设手册确定电压、上拉、7 位地址及寄存器格式 |

### CAN 测试

连接能正常应答的对端，以下设为 500 kbit/s：

```bash
sudo apt install can-utils
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000
sudo ip link set can0 up
ip -details -statistics link show can0
cansend can0 123#11223344
candump can0
```

Ctrl+C 停止接收，测试后可执行 `sudo ip link set can0 down`。

### UART 测试

确认无其他程序占用，再设置双方约定的参数，例如 115200、8N1、无硬件流控：

```bash
ls -l /dev/ttyS2
sudo stty -F /dev/ttyS2 115200 raw -echo -crtscts cs8 -parenb -cstopb
```

通过串口程序收发；本地回环测试需断开外设，再短接本接口 TX 与 RX。

### I²C 测试

```bash
sudo apt install i2c-tools
ls -l /dev/i2c-2
i2cdetect -l
```

以下命令从地址为 `0x48` 的设备中，读取 8 位寄存器 `0x00` 的 1 字节数据。执行前按外设手册替换参数：

```bash
sudo i2ctransfer -y 2 w1@0x48 0x00 r1
```

## 文件路径

| 路径 | 内容 |
| --- | --- |
| `/data/share` | MTP 共享文件、用户程序、默认地图目录 |
| `/data/eeprom` | 16 KiB EEPROM，存标定与设备配置 |
| `/data/eeprom/camera_imu_calibration.yaml` | 当前设备标定 |
| `/data/eeprom/camera_config.json` | 帧率、投影方式及各投影模式的深度参数 |
| `/data/share/calibration/` | 详细标定报告，宜与对应 YAML 一并备份 |
| `/data/share/camera_imu_calibration.previous.yaml` | 最近一次保存前的标定备份 |

## 重装相机系统

重装系统会覆盖相机上的数据。请先将地图、个人文件和[标定参数](chapter-1.md#查看与备份结果)备份到电脑。

1. 在 Windows 电脑上安装重装工具包中的 USB 驱动，打开 RKDevTool。
2. 用 USB 数据线连接相机，在 Viewer 的[相机终端](chapter-1.md#终端登录)执行以下命令。

   ```bash
   sudo reboot loader
   ```

3. 等 RKDevTool 识别到 Loader 设备，选择与相机硬件版本匹配的 `.img` 文件，开始刷写。
4. 保持供电和 USB 连接。相机重启后，打开 Viewer，检查图像预览和标定参数。

## 故障现场

安装了诊断组件的固件可导出记录：

```bash
systemctl status cambold-diagnostics.service --no-pager
sudo cambold-diagnostics collect
```

使用命令输出的压缩包路径，通过 SCP 将记录复制到电脑。对外提供记录前，检查并按需隐去网络地址和设备标识。

程序报错且设备仍在线时，先导出故障记录。整机无响应时，保留供电；恢复连接后先导出记录，再清理日志。相关查询命令如下：

```bash
sudo journalctl --list-boots
sudo cambold-diagnostics previous
sudo cambold-diagnostics previous-kernel
sudo tail -n 100 /var/log/cambold-diagnostics/previous/heartbeat.log
```

`previous` 读取上一次受监控启动的记录。比较日志时，使用启动 ID 和运行时长关联事件，避免校时造成的时间偏差。
