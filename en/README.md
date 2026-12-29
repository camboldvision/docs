<p class="hero-eyebrow">CAMBOLD · USER AND DEVELOPER DOCUMENTATION</p>

# CamBold User and Developer Documentation

<p class="hero-lead">CamBold is an open-platform stereo camera based on the RK3576 processor. It provides on-board dense depth estimation, stereo-inertial SLAM, and joint camera–IMU calibration.</p>

<p class="hero-lead">The camera runs Debian 12 and can run your own applications. On-board Wi-Fi, Bluetooth, CAN, UART, and I²C support networking and peripheral control.</p>

<div class="hero-actions"><a href="#/en/chapter-1">Getting started</a><a href="#/en/chapter-2">Develop with the SDK</a><a href="#/en/chapter-3">Develop on-board applications</a></div>

## Specifications

| Component | Specification |
| --- | --- |
| CPU | RK3576: 4 × Cortex-A72 + 4 × Cortex-A53 |
| Memory | 4 GB LPDDR4X |
| Storage | 32 GB eMMC 5.1 |
| EEPROM | 16 KiB |
| Image sensors | 2 × color SC132GS |
| IMU | ICM-42688, 200 Hz |
| Lenses | 200° fisheye |
| Stereo baseline | 60 mm |
| Power | 5 V, supply rated for at least 2 A |
| Wireless | Wi-Fi 6, Bluetooth 5.4, external antenna |
| Raw video | 2160 × 1280 side by side, 1080 × 1280 per eye, up to 30 fps over UVC |
| Depth output | Standard, high and ultra-high accuracy; presets below |
| Pose output | 200 Hz |

### Depth output presets

| Accuracy | Projection | Resolution (width × height) | Maximum rate |
| --- | --- | --- | --- |
| Standard | Horizontal perspective | 448 × 256 | 20 fps |
| Standard | Horizontal perspective | 512 × 288 | 15 fps |
| Standard | Horizontal perspective | 640 × 352 | 10 fps |
| High | Horizontal perspective | 448 × 256 | 10 fps |
| Ultra-high | Horizontal perspective | 448 × 256 | 2 fps |
| Standard | Vertical cylindrical | 256 × 448 | 20 fps |
| High | Vertical cylindrical | 256 × 448 | 10 fps |

Dimensions refer to the output grid before display rotation. Viewer and SDK query available presets from the camera. The same resolution can have different accuracy and frame-rate settings. See [Depth and point clouds](chapter-1.md#depth-and-point-clouds).

## Interfaces

The camera provides USB Type-C and GH1.25 10-pin connectors.

![Camera connectors](../assets/images/接口.webp)

### Type-C

Connect to a computer with a USB 2.0 or faster data cable. A cable with screw locks helps secure the connection.

In host mode, Type-C accepts USB network adapters, storage drives, and hubs. DisplayPort output supports a monitor through a dock with HDMI output. Supply power through GH1.25 or a USB dock with a power input.

### GH1.25 10P

This connector provides power, CAN, UART, and I²C. UART and I²C signals use 3.3 V levels. See [Chapter 3](chapter-3.md#can-uart-and-i2c) for Linux device paths and wiring.

GH1.25 and Type-C can supply power simultaneously through reverse-current protection. Each GH1.25 wire supports up to 1 A; connect both 5 V wires and both ground wires when powering the camera.

## Mechanical dimensions

![Enclosure and mounting-hole dimensions in mm](../assets/images/mechanical.webp)

## Contact

CamBold community QQ group: **1131359216**.
