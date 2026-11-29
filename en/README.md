<p class="hero-eyebrow">CAMBOLD · USER AND DEVELOPER DOCUMENTATION</p>

# CamBold User and Developer Documentation

<p class="hero-lead">CamBold is an open-platform stereo camera built around the RK3576 processor, with on-board neural-network dense depth estimation and stereo-inertial SLAM.</p>

<p class="hero-lead">The camera runs an accessible Debian 12 system for your own applications. On-board Wi-Fi and Bluetooth, together with CAN, UART and I²C interfaces, allow it to control peripherals directly.</p>

<div class="hero-actions"><a href="#/en/chapter-1">Getting started</a><a href="#/en/chapter-2">Develop with the SDK</a><a href="#/en/chapter-3">Develop on-board applications</a></div>

## Specifications

| Component | Specification |
| --- | --- |
| CPU | RK3576: 4 × Cortex-A72 + 4 × Cortex-A53 |
| Memory | 4 GB LPDDR4X |
| Storage | 32 GB eMMC 5.1 |
| EEPROM | 16 KB |
| Image sensors | 2 × color SC132GS |
| IMU | ICM42688, 200 Hz |
| Lenses | 200° fisheye |
| Stereo baseline | 60 mm |
| Power | 5 V, 2 A |
| Wireless | Wi-Fi 6 and Bluetooth 5.4 |
| RGB output | 2160 × 1080 at 30 fps over UVC |
| Depth output | 448 × 252 at 10 fps<br>384 × 216 at 15 fps<br>320 × 180 at 20 fps |
| Pose output | 200 Hz |

## Interfaces

CamBold provides a full-featured USB Type-C port and a GH1.25 10-pin connector.

![Camera connectors](../assets/images/接口.jpg)

### Type-C

Use a USB 2.0 or faster data cable to connect the camera to a computer. A cable
with screw locks helps keep the connection secure.

In host mode, the Type-C port accepts USB devices such as network adapters,
storage drives and hubs. It also supports DisplayPort output; an appropriate USB
dock with HDMI output can connect a monitor.

> In host mode, supply power through the GH1.25 connector or a powered USB dock.

### GH1.25 10P

Use this connector to power the camera or connect peripherals. CAN corresponds
to CAN0, TX/RX to UART2_M1, and SDA/SCL to I2C_M0. UART and I²C signals use 3.3 V levels.

> The GH1.25 connector and Type-C can supply power simultaneously; the circuit
> includes reverse-current protection. Each GH1.25 wire supports up to 1 A.
> Use both 5 V wires and both ground wires to avoid insufficient power and resets.

## Mechanical dimensions

![Mechanical dimensions](../assets/images/machenical.jpg)

## Contact

CamBold community QQ group: **1131359216**.
