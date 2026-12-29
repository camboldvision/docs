<p class="hero-eyebrow">CAMBOLD · 用户与开发者文档</p>

# CamBold 用户与开发者文档

<p class="hero-lead">CamBold 是一款性能强大的开放平台型双目立体相机，以高性能芯片RK3576为主控，内置基于神经网络的稠密深度估计算法，以及鲁棒高精度的双目惯导SLAM算法。</p>

<p class="hero-lead">相机运行 Debian 12，可直接部署用户程序。板载 Wi-Fi、蓝牙，提供 CAN、UART 和 I²C 接口，可连接并控制外设。</p>

<div class="hero-actions"><a href="#/chapter-1">第一次使用</a><a href="#/chapter-2">编写 SDK 程序</a><a href="#/chapter-3">开发板端应用</a></div>

## 规格参数

| 模块 | 参数 |
| --- | --- |
| CPU | RK3576，4 × Cortex-A72 + 4 × Cortex-A53 |
| 内存 | 4 GB LPDDR4X |
| 存储 | 32 GB eMMC 5.1 |
| EEPROM | 16 KiB |
| 图像传感器 | 2 × 彩色 SC132GS |
| IMU | ICM-42688，200 Hz |
| 镜头 | 200° 鱼眼镜头 |
| 双目基线 | 60 mm |
| 供电 | 5V2A |
| 无线 | Wi-Fi 6、蓝牙 5.4 |
| 原始视频 | 左右拼接 2160 × 1280，单目 1080 × 1280，最高 30 fps，UVC 输出 |
| 深度输出 | 普通精度、高精度和极高精度，档位见下表 |
| 位姿输出 | 200 Hz |

### 深度输出档位

| 精度 | 投影方式 | 分辨率（宽 × 高） | 最高帧率 |
| --- | --- | --- | --- |
| 普通精度 | 水平针孔 | 448 × 256 | 20 fps |
| 普通精度 | 水平针孔 | 512 × 288 | 15 fps |
| 普通精度 | 水平针孔 | 640 × 352 | 10 fps |
| 高精度 | 水平针孔 | 448 × 256 | 10 fps |
| 极高精度 | 水平针孔 | 448 × 256 | 2 fps |
| 普通精度 | 竖直圆柱 | 256 × 448 | 20 fps |
| 高精度 | 竖直圆柱 | 256 × 448 | 10 fps |

分辨率按显示旋转前的输出网格标示。Viewer 和 SDK 从相机查询可用档位；同一分辨率可以对应不同精度和帧率。操作步骤见[深度与点云](chapter-1.md#深度与点云)。

## 接口描述

相机提供 USB Type-C 和 GH1.25 10P 接口。

![接口描述](assets/images/接口.webp)

### TypeC

电脑连接支持 USB 2.0 及以上数据线，建议使用带螺丝锁紧的线材。

相机作为主机时，可通过 Type-C 连接 USB 网卡、U 盘和扩展坞。接口支持 DisplayPort 输出，可通过带 HDMI 输出的扩展坞连接显示器。主机模式通过 GH1.25 10P 接口或带供电输入的 USB 扩展坞供电。

### GH1.25 10P

该接口提供供电、CAN、UART 和 I²C。UART 与 I²C 信号电平为 3.3 V，Linux 设备入口和接线方法见[第三章](chapter-3.md#can、uart-与-i²c)。

GH1.25 10P 与 Type-C 可同时供电，电路具有防倒灌保护。GH1.25 线材单根线的最大供电电流为 1 A，供电时同时连接两组 5 V 和 GND。

## 机械参数

![外形与安装孔尺寸，单位 mm](assets/images/mechanical.webp)

## 联系方式

CamBold 官方交流 QQ 群：1131359216
