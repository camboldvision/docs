<p class="hero-eyebrow">CAMBOLD · 用户与开发者文档</p>

# CamBold 用户与开发者文档

<p class="hero-lead">CamBold 是一款性能强大的开放平台型双目立体相机，以高性能芯片RK3576为主控，内置基于神经网络的稠密深度估计算法，以及鲁棒高精度的双目惯导SLAM算法。</p>

<p class="hero-lead">相机内部系统开放，预装Debian 12，可通过终端自由开发功能。板载WiFi&蓝牙模块，预留CAN，UART，I2C控制接口。</p>

<div class="hero-actions"><a href="#/chapter-1">第一次使用</a><a href="#/chapter-2">编写 SDK 程序</a><a href="#/chapter-3">开发板端应用</a></div>

## 规格参数

| 模块 | 具体参数 |
| --- | --- |
| CPU | RK3576 (Cotex-A72 x 4 + Cortex-A53 x 4) |
| 内存 | LPDDR4X 4GB |
| 硬盘 | EMMC5.1 32GB |
| EEPROM | 16KB |
| CMOS | 彩色SC132GS x 2 |
| IMU | ICM42688 200Hz |
| 镜头 | 200°鱼眼镜头 |
| 双目基线 | 60 mm |
| 供电 | 5V2A |
| 无线 | WiFi6 & BT5.4 |
| RGB图 | 2160*1080@30fps@UVC |
| 深度图 | 448*252@10fps<br/>384*216@15fps<br/>320*180@20fps |
| 位姿输出 | 200HZ |

## 接口描述

CamBold 预留了两种接口：①全功能TypeC接口；②GH1.25 10P接口。如下图所示。

![接口描述](assets/images/接口.jpg)

### TypeC

日常使用时可使用USB2.0及以上的线材连接主机，建议使用带螺丝锁紧的线材。

当相机作为主机使用时，该TypeC口可接入各种USB设备，例如USB网卡，U盘，拓展坞等，此外该TypeC口还支持DP信号输出，可使用带HDMI接口的USB拓展坞驱动屏幕。

> 当相机作为主机时，相机需要通过GH1.25 10P接口进行供电，或者使用带供电接口的USB拓展坞。

### GH1.25 10P

当相机作为主机使用时，可使用该接口进行供电或控制其他外设。其中 CAN 接口对应主控的 CAN0，TX/RX 对应主控的 UART2_M1，SDA/SCL 对应主控的 I2C_M0。UART 和 I2C 的电平均为 3V3。

> GH1.25 10P 与 TypeC 可以同时供电，相机内部电路做了放倒灌处理。GH1.25线材的单根线最大供电电流是1A，因此请同时使用两组5V和GND接口进行供电，否则可能出现供电不足导致相机重启的情况。

## 机械参数

![机械参数](./assets/images/machenical.jpg)

## 联系方式

CamBold官方交流 QQ 群：1131359216
