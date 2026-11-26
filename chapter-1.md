# 第一章 · 开箱上手

本章介绍相机连接、Viewer 操作和 Windows 源码编译。Linux 与 macOS 的差异见[本章末尾](#linux-与-macos)，硬件规格、接口方向和机械尺寸见[首页](README.md)。

## 1. 准备相机和电脑

准备 Windows 10 / 11 的 64 位电脑、相机和 USB 数据线。首次连接建议使用随附短线，将相机直接接到电脑 USB 接口。

> 随附的线材是 USB3.0 线材，本产品其实也支持使用 USB2.0 的线材连接。

相机仅支持 **5 V** 供电，建议电源输出能力不低于 **2 A**。USB 同时承担供电和数据传输；频繁断连或重新识别设备时，先检查线材、接口与供电。

相机软件包含以下部分：

| 名称 | 运行位置 | 功能 |
| --- | --- | --- |
| CamBold Viewer（上位机） | 电脑 | 显示图像和地图、修改参数、启动相机任务 |
| 固件 / 板端服务 | 相机内部 | 采集图像与 IMU，计算深度、SLAM 和标定 |
| CamBold SDK | 用户程序 | 提供相机控制与数据接口 |

相机运行 Debian 12，Viewer 通过 USB 预览图像和控制设备。

## 2. 下载并打开 Viewer

目前仅提供 Windows 平台的预编译版本，其他平台需要进行源码编译。最新版本的下载链接是[Viewer Releases](https://github.com/camboldvision/cambold_viewer/releases)。

程序为单文件，无需解压或安装，双击即可运行。目前仅支持 WIN10、11。

### 首次连接

1. 连接相机，等待 Windows 完成 USB 设备识别。
2. 双击 `cambold_viewer.exe`。
3. 观察右上角：出现 **`online`** 表示控制连接已建立，左上角会显示连接的产品名称。

Viewer 使用 Microsoft Edge WebView2 显示界面。程序提示缺少 WebView2 或界面空白时，从 [Microsoft WebView2 官方页面](https://developer.microsoft.com/en-us/microsoft-edge/webview2/)安装 **Evergreen Runtime**，再重新打开 Viewer。

### 连接检查

右上角未显示 `online` 时，依次检查：

1. 关闭其他 Viewer 实例、Windows“相机”及占用视频的程序。
2. 目前仅支持主机单台设备连接，如果电脑上连接了多台设备，请拔掉多余的设备。
3. 更换短数据线，直接接电脑，等待设备完成启动。
4. 右键 Windows 开始按钮，打开“设备管理器”，检查相机和 USB 设备是否有黄色感叹号。

固件提供标准 UVC 视频接口和 WinUSB 控制接口，两者分别使用对应驱动。手动安装驱动时选择具体接口，保留复合设备及其他接口的驱动。连接故障见[常见问题](#常见问题)。

## 3. 图像预览

相机图像采用标准的 UVC 协议，您可以使用 Windows 自带的`相机`程序预览图像，但这种方式无法获取图像的时间戳和IMU数据，我们建议您使用我们的上位机进行图像预览。

1. 点击上方 **`Camera`** 标签。
2. 在左侧 **`Live preview`** 区域点击 **`Start preview`**。
3. 点击 **`Stop preview`** 停止预览。

顶部 `Image` 显示实时的图像接收频率，您可以通过`Frame rate`下拉菜单切换图像频率。

### 界面布局

![当前 Camera 页面布局](assets/images/viewer-camera.png)

| 位置 | 内容 | 功能说明 |
| --- | --- | --- |
| 顶部状态栏 | `CPU`、`Memory`、`Temp`、`Big cores`、`Image`、`IMU` | 前四项是相机端负载、内存、温度和大核频率，后两项是数据接收频率 |
| 顶部控制栏 | `Frame rate`、`IMU output`、`Record rosbag...` | 帧率、IMU 上传和电脑端录制 |
| `Camera` | 原始预览、深度参数、校正图、视差和彩色点云 | 图像预览与深度测量 |
| `SLAM` | 建图、定位、地图与轨迹 | 位置估计和地图显示 |
| `相机标定` | 采集、求解与报告 | 更新相机与 IMU 标定参数 |
| `Terminal` | 相机内部的 Linux 终端 | 管理文件、联网或开发板端应用时使用 |

`IMU output` 控制 IMU 数据上传，顶部 `IMU` 显示接收频率。

`Frame rate` 的单位是 fps，即每秒图像帧数。相机固定使用外接天线，使用无线功能前接好天线。

拖动 Camera 页左右区域之间、右侧图像与点云之间的分隔条，可调整窗口比例，输出分辨率保持不变。

## 深度与点云

### 图像类型

相机校正双目图像后进行立体匹配。同一物体在左右图中的位置差称为**视差**，单位为像素。相机根据视差、焦距和双目基线计算距离，再将有效像素转换为三维点云。

| 显示区域 | 内容 |
| --- | --- |
| `Live preview` | 原始双目鱼眼图像 |
| `Rectified left RGB` | 与视差同一时刻、同一像素网格的校正左目彩色图 |
| `Disparity · FP16` | 视差伪彩，FP16 是数据存储格式 |
| `3D colored point cloud` | 当前一帧的三维点云，与 SLAM 累积地图分开显示 |

### 开启深度

1. 在 `Camera` 页查看右侧深度参数。如果 SLAM 或标定正在运行，先结束并保存任务；修改几何参数时应关闭深度。
2. 在 **`Camera use`** 选择放置方式，两颗相机左右排列时选 `Horizontal · Perspective`。
3. 在 **`Aspect / resolution`** 选择设备提供的分辨率，首次使用可保留当前档位。
4. 您可以调整 **`Horizontal focal (px)`** 与 **`Principal point cy (px)`** 两个参数调整画面的视角范围，`cx`固定为图像宽度的一半；调整参数后点击 **`Apply`**，等待确认。
5. 点击 **`Enable disparity`**，观察校正图、视差与点云，以及实际帧率。
6. 点击 **`Disable disparity`** 关闭深度。

![当前深度参数与图像区域](assets/images/viewer-depth.png)

深度计算在相机端完成，需要有效标定和深度模型。界面提示标定或模型缺失、无效时，按错误信息检查对应文件。

### 几何参数

| 参数 | 含义与调整方法 |
| --- | --- |
| `Camera use` | `Horizontal · Perspective` 为水平针孔投影；`Vertical · Cylindrical` 为竖直圆柱投影，左相机在右相机上方，预览旋转 90° |
| `Aspect / resolution` | 校正图与视差的输出尺寸，按宽 × 高标示；档位与最高帧率由设备返回 |
| `focal (px)` | 输出图像的焦距，单位像素；减小通常扩大视野，增大通常缩小视野。镜头有效范围外不会产生有效图像 |
| `Principal point cy (px)` | 输出图像纵向光心，像素坐标向下增大。增大 `cy` 可减少下方场景范围，用于避开固定车身等遮挡 |
| `Vertical FOV (°)` | 圆柱模式的垂直视场角，取值范围是 30°～180° |

深度模式各有帧率上限。开启时，若相机帧率高于上限，会降至上限并保存；已有更低帧率保持不变。关闭深度不会自动恢复较高帧率，需在顶部重新选择。

几何参数决定图像和点云的坐标，继续建图或定位时应沿用地图配置。

### 测距与三维操作

视差使用固定的 **0～192 px** 色标：**红近、蓝远，192 px 及以上为最红，黑色表示无效视差**。

鼠标移到 `Rectified left RGB` 或视差图时，这两张图同步显示十字与米制读数。

针孔模式深度沿光轴计算，圆柱模式为径向深度；界面还给出到三维点的距离。无有效视差的位置没有可靠读数。玻璃、反光、无纹理表面和遮挡边缘容易缺失或误估深度，远处视差较小，距离误差通常更明显。

| 点云操作 | 效果 |
| --- | --- |
| 左键拖动 | 绕按下处选中的三维点旋转 |
| 右键 / 中键 / Shift + 左键拖动 | 按选中点深度平移，使该部分跟随鼠标 |
| 滚轮 | 细调缩放 |
| `Reset view` | 恢复初始视角 |
| `Depth limit (m)` | 设置显示距离上限，单位米 |

未选中有效点时，使用当前观察中心作为参考。

## SLAM 与地图

**SLAM** 指同步定位与建图。相机在运动过程中估计自身位姿，将不同位置的观测转换到同一坐标系，生成可保存和加载的地图。地图默认保存在`/data/share`目录。

首次测试可选择光照正常、有纹理的室内短路线，依次完成建图、保存和加载定位。

### 新建地图

1. 点击 **`SLAM`**。顶部 `online` 是相机控制连接状态，SLAM 页的 **`READY`** 表示算法通道就绪；等待后者再启动。
2. “运行模式”选择 **“重新建图”**，地图名称填 `office_1`。名称建议使用英文、数字和下划线。
3. 开启 **“后端处理”**。稀疏建图时关闭 **“稠密重建”**，需要彩色稠密地图时开启。
4. 普通室内测试保持 **“电梯运动估计”** 关闭；升降场景的用法见[处理开关与显示图层](#处理开关与显示图层)。
5. 点击 **“启动”**。放稳片刻，或做平缓、有视差的移动，等待初始化和跟踪正常。
6. 缓慢走一段短路线，使相邻画面有足够重叠，尝试回到已经看过的位置。
7. 点击 **“停止并保存”**，等待保存完成、状态确认结束，再退出或断电。

![SLAM 页面与运行开关，图中为加载已有室内地图的示例](assets/images/viewer-slam.png)

**关键帧**是算法保留的代表帧，**稀疏地图点**是用于定位的三维特征点。稠密重建根据深度生成彩色地图。**回环**指相机识别已到过的位置并校正地图，已有关键帧和点云会随校正结果更新。

算法按观测质量和运动情况选取关键帧、创建地图点。图像、位姿和地图采用各自的更新频率。

### 加载地图

| 运行模式 | 选择方法 | 结束行为 |
| --- | --- | --- |
| 重新建图 | 填新地图名称 | 创建并保存新地图；同名重建需确认，原地图会备份 |
| 继续建图 | 从“已保存地图”选择，必要时刷新列表 | 加载并扩展原地图，停止时保存 |
| 纯定位 | 从列表选择地图 | 在现有地图中定位，不改写原地图，结束按钮为“停止定位” |

地图保存在相机 `/data/share`，例如 `office_1.db`。取回方式见[文件、终端与网络](#文件、终端与网络)。

加载地图后，Viewer 恢复对应的几何配置。将相机朝向已记录且纹理明显的场景，缓慢移动并等待重定位。重定位成功后，相机输出地图坐标系中的位姿。

### 处理开关与显示图层

左侧处理开关改变相机端计算，支持运行中切换，操作后等待设备确认：

| 处理开关 | 行为 |
| --- | --- |
| 后端处理 | 关闭时同时关闭稠密重建，继续输出前端位姿并保留已有地图；重新开启后继续处理地图 |
| 稠密重建 | 关闭后继续稀疏建图，已有稠密数据保留；重新开启只处理后续新帧，不补算关闭期间深度 |
| 电梯运动估计 | 默认关闭，可随时使能或失能。需要估计升降时，在进入电梯前启用，并先在正常环境初始化 |

下方“稀疏点云”“稠密点云”“关键帧视锥”“运动轨迹”等开关控制电脑端绘制。稀疏模式显示稀疏点云，稠密模式显示相机端处理后的稠密点云。

向下滚动左侧面板可查看显示图层与数据订阅：

![SLAM 左侧下方的图层和数据订阅](assets/images/viewer-slam-layers.png)

运行稠密 SLAM 时，上位机 SDK 将无法获取到实时的 IMU 数据，板端会停止传输 IMU 数据以减少带宽占用，关闭稠密或停止 SLAM 后可重新启用上传。板端 LOCAL SDK 不受此上传限制。

### 跟踪与轨迹显示

| 控件或图形 | 含义 |
| --- | --- |
| 绿色加粗视锥 / 黄色视锥 | 当前相机位姿 / 关键帧，视锥表示位置与朝向 |
| 左目跟踪图 | 绿色框标出已关联地图路标的特征点 |
| 运动轨迹 | 连续记录位置，适合观察短时运动和电梯高度变化 |
| 跟随相机 | 观察视角随相机位置和旋转变化 |
| 复位视角 / 俯视 | 恢复观察视角 / 从上方查看路线 |
| 比例尺 | 按当前观察中心深度估算显示尺度 |
| 数据订阅 | 控制是否接收左目跟踪图、地图点云 |
| 暂停显示 / 清除显示 | 暂停本机绘制 / 清空本机显示缓存，算法继续运行 |

Viewer 按 **20 Hz** 记录运动轨迹，最多保留 **60,000 点，约 50 分钟**，超出后删除旧点。隐藏轨迹时继续记录，新会话或“清除显示”会清空记录。连续轨迹保留记录时的位置，**回环只更新关键帧和地图点云**。轨迹记录仅用于显示。

地图距离单位为米，Z 轴表示竖直方向。电梯行程表示单次升降的位移，地图 Z 坐标表示相机在地图中的高度。停站确认时，系统可能校正估计高度。

## 录制 rosbag

Viewer 可将双目图像和 IMU 数据保存为 **ROS1 bag** 文件，供离线回放和分析。

1. 确认电脑保存目录有足够空间。
2. 点击顶部 **`Record rosbag...`**，点击 **`Choose...`** 选择电脑上的文件位置。
3. 按需勾选 **`Images`**（双目图像）和 **`IMU`**。
4. 点击 **`Start recording`**。程序打开所需流，确认录制状态正常后再移动。
5. 结束时点击顶部 **`Stop recording`**，等待文件关闭后再退出或复制文件。

![当前 rosbag 录制对话框](assets/images/viewer-recording.png)

`.bag` 保存在所选的**电脑目录**。USB 稠密 SLAM 期间无法录制 IMU 数据，详见[处理开关与显示图层](#处理开关与显示图层)。

| Topic | 数据 | frame_id |
| --- | --- | --- |
| `/camera/left/image/compressed` | 左目 JPEG，`sensor_msgs/CompressedImage` | `camera_left_optical` |
| `/camera/right/image/compressed` | 右目 JPEG，`sensor_msgs/CompressedImage` | `camera_right_optical` |
| `/imu/data` | `sensor_msgs/Imu`，加速度 m/s²、角速度 rad/s | `imu_link` |

录制使用相机端源时间戳，图像时间取曝光中点。IMU 仅提供加速度和角速度，`orientation_covariance[0] = -1`。在 ROS1 环境中，可用 `rosbag info capture.bag` 检查文件，用 `rosbag play --clock capture.bag` 回放。

## 相机标定

标定用于确定镜头内参、双目外参及相机与 IMU 的外参。出厂参数可直接用于深度与 SLAM；更换镜头、改变焦距或重新装配后，需要重新标定。

点击 **“相机标定” → “进入标定模式”**，在弹窗中确认。标定任务在相机中持续执行，直至完成或取消。标定模式下，上位机 SDK 将停止传输 IMU 数据和 SLAM 数据。

标定参数存储在`/data/eeprom/camera_imu_calibration.yaml`，即存储在板载 EEPROM 中，刷写系统固件不会影响标定结果。

![当前标定页面布局](assets/images/viewer-calibration.png)

### 静态 IMU 标定

静态噪声标定与相机联合标定分别更新 `camera_imu_calibration.yaml` 中的对应参数。**已有有效 IMU 噪声参数时，可直接进行联合标定**。

需要重测噪声时：

1. 固定相机，避免振动并保持供电稳定。
2. 点击 **“开始静态采集”**，连续静置至少 **120 分钟**。倒计时来自相机，运动或数据间断会重新计时。
3. 满足要求后点击 **“拟合并保存噪声参数”**，等待保存及回读成功。

“停止静态采集”或“取消当前任务”会丢弃本次未保存的数据，保留已有标定。

保存后，点击 **“查看标定结果”**，选择 **“IMU 静态噪声报告”**，可查看六轴 Allan 曲线和噪声参数。下图来自相机的实际采集结果，蓝色为实测曲线，绿色为拟合曲线。

![静态 IMU 标定结果：陀螺仪与加速度计六轴 Allan 曲线](assets/images/viewer-imu-allan.png)

某轴的随机游走无法独立辨识时，报告会说明原因，保存参数采用保守上界。

### 准备标定板与联合采集

目前仅支持使用 **Tag36h11 AprilGrid**标定板，具体的介绍可参考[kalibr](https://github.com/ethz-asl/kalibr/wiki/calibration-targets)。开始标定前，请按标定板实物填写以下参数：

| 字段 | 默认值 | 如何填写 |
| --- | --- | --- |
| 标签行数 / 列数 | 6 / 6 | 标定板的标签行数和列数 |
| 标签黑框边长（米） | 0.0352 | 即 tagSize |
| 标签间距 / 黑框边长 | 0.3 | 即 tagSpacing |

![标定运动示范：左侧为第三视角，右侧为同步的相机视角](assets/images/calibration-motion.gif)

1. **固定标定板**，确认板面平整、尺寸准确，照明均匀。
2. 填好参数，点击 **“开始联合采集”**。
3. 首先移动、倾斜相机，观察有效观测组数与覆盖率，绿色点表示历史检测位置，保证覆盖率在90%以上；
4. 然后分别执行三轴旋转与三轴平移。绕 X、Y 轴时，以标定板中心为圆心走弧线，镜头始终朝向板中心。运动过程中保持画面清晰，避免失焦、运动模糊与反光。
5. 最后执行短暂的多轴组合运动，保持标定板可见。
6. 完成覆盖和运动采集后，点击 **“结束采集并开始标定”**。求解至少需要 60 组有效观测、1,000 个 IMU 样本，且 IMU 数据跨度至少 10 秒。
7. 等待数据检查、左目、右目、双目、IMU 初始化、联合优化、校验与保存完成，写入与回读阶段不可取消。

### 查看与备份结果

普通模式下也可点击 **“查看标定结果”**，选择当前参数、联合报告或静态报告。检查覆盖、重投影误差、轨迹、IMU 残差或 Allan 曲线。

重投影误差表示模型预测角点与检测角点相差的像素数。检查平均值、最大值和误差帧分布；误差曲线需读取对应的历史报告。

| 文件 | 位置 |
| --- | --- |
| 当前标定 | `/data/eeprom/camera_imu_calibration.yaml` |
| 上一份标定备份 | `/data/share/camera_imu_calibration.previous.yaml` |
| 联合报告 | `/data/share/calibration/joint_report.json` |
| 静态报告 | `/data/share/calibration/imu_report.json` |
| 静态累计统计，用于重新拟合 | `/data/share/calibration/imu_statistics.json` |

## 文件、终端与网络

当相机使用 USB 线材连接电脑上，电脑上会枚举出一个名为`CamBold Cx`的 MTP 设备，在 Windows 和 Linux 平台，可以直接访问该设备，在 MacOS 平台，需要安装专门的 MTP 查看软件。

您可以通过该 MTP 设备，访问相机端的共享目录`/data/share`。如果您需要在板端操作文件，请使用`sudo`权限。

![windows_MTP](./assets/images/Windows_MTP.png)

## 终端登录

1. 保持 USB 连接，点击 **`Terminal`**。
2. 看到登录提示后，输入用户名 **`cambold`** 并回车。
3. 输入出厂密码 **`cambold`** 并回车；Linux 输入密码时不显示字符。
4. 出现 `cambold@...:~$` 一类的提示符后，输入命令。

![Viewer Terminal 页面](assets/images/terminal.png)

以下命令在 **Viewer Terminal 中**逐条运行：

```bash
ls -lh /data/share
df -h /data
free -h
hostname -I
```

这些命令依次显示相机的共享文件、存储用量、内存用量和 IP 地址。

`top` 查看进程，按 `q` 退出；`passwd` 修改当前账户密码；`sudo` 表示使用管理员权限，可能要求再次输入账户密码。

### Wi-Fi 与远程访问

依次在 **Viewer Terminal** 执行：

```bash
nmcli device status
nmcli device wifi list
sudo nmcli --ask device wifi connect "YourWiFi"
hostname -I
```

将 `YourWiFi` 换成实际网络名称，按提示输入密码并记下相机 IP。电脑与相机网络互通后，可通过 **SSH** 登录相机，通过 **SCP** 复制文件。

```powershell
ssh cambold@192.168.1.100
```

首次连接时核对并接受设备指纹，再输入相机账户密码。SSH 登录后的命令在相机上执行，输入 `exit` 可退出。取回地图时，在 Windows PowerShell 执行：

```powershell
scp cambold@192.168.1.100:/data/share/office_1.db .
```

末尾 `.` 表示电脑当前目录。上传文件时，将本地文件放在源位置，将相机路径放在目标位置：

```powershell
scp .\my_file.txt cambold@192.168.1.100:/data/share/
```

当然最简单的文件传输方式还是直接通过 MTP 进行传输。

## 配置与固件

### 配置文件

帧率与深度几何参数保存在 `/data/eeprom/camera_config.json`，标定保存在同目录的 `camera_imu_calibration.yaml`。修改后等待设备确认写入。IMU 上传、深度订阅和 SLAM 运行状态由应用控制。

EEPROM 容量为 **16 KiB**，用于保存设备参数。标定文件与相机一一对应，备份时应记录设备标识。

在相机终端备份标定：

```bash
cp /data/eeprom/camera_imu_calibration.yaml /data/share/camera_imu_calibration.backup.yaml
```

再通过 MTP / SCP 取回电脑。

### 完整固件升级

刷机会重写系统。升级前备份地图、用户文件与本机标定，并确认固件与硬件版本匹配。固件、Rockchip Windows 驱动及 RKDevTool 均使用产品提供的配套升级包。

安装配套驱动并打开 RKDevTool，再在相机终端执行：

```bash
sudo reboot loader
```

相机断开正常 USB 功能并进入 Loader。等 RKDevTool 识别设备后，选择匹配固件升级，期间保持供电与 USB 连接。重启后重新打开 Viewer，检查连接、预览和标定。只更新板端应用见[第三章](chapter-3.md#服务与日志)。

## 上位机源码编译

修改界面、调试程序或使用源码中的更新时，需要编译电脑端 Viewer / SDK。

### 1. 安装开发工具

Windows 构建环境使用 **MSYS2 UCRT64**，包含以下工具：

| 工具 | 用途 |
| --- | --- |
| Git | 下载和更新源码 |
| GCC / G++（MinGW-w64） | 编译 C / C++，生成 Windows 程序 |
| CMake | 读取工程配置并生成构建规则 |
| Ninja | 按规则执行编译 |

1. 从 [MSYS2 官网](https://www.msys2.org/)下载 x86_64 安装程序，按提示安装，以下以默认 `C:\msys64` 为例。
2. 从开始菜单打开 **MSYS2 UCRT64**，确认提示中有 `UCRT64`。本节命令均在此终端执行。
3. 更新软件包：

```bash
pacman -Syu
```

要求关闭终端时按提示关闭，再打开 **MSYS2 UCRT64**，重复执行直至本轮更新完成。

4. 安装编译工具，询问确认时输入 `Y`：

```bash
pacman -S --needed git mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-ninja
```

5. 逐条执行以下命令，确认各工具显示版本号：

```bash
git --version
gcc --version
g++ --version
cmake --version
ninja --version
```

Viewer 使用 C++ 和内嵌网页，所需第三方源码随 SDK 和 Viewer 仓库提供，运行时使用 WebView2 Runtime。

### 2. 下载两个仓库，保持同级

继续在 **MSYS2 UCRT64** 执行：

```bash
mkdir -p /c/CamBold
cd /c/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
```

`/c/CamBold` 对应资源管理器 `C:\CamBold`。下载后应为：

```text
C:\CamBold\
  cambold_sdk\
    CMakeLists.txt
    include\cb_sdk.h
    third_party\
  cambold_viewer\
    CMakeLists.txt
    src\
    ui\
    third_party\
```

Viewer 的构建配置引用同级 `cambold_sdk`，请保留上图中的目录名称和层级。

也可在 [SDK 仓库](https://github.com/camboldvision/cambold_sdk)和 [Viewer 仓库](https://github.com/camboldvision/cambold_viewer)中分别选择 **Code → Download ZIP**，完整解压后按上图重命名目录。

### 3. 配置、编译并运行

确认当前在 `/c/CamBold`：

```bash
cd /c/CamBold
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
```

`-S` 指定源码目录，`-B` 指定构建目录，`Release` 启用发布构建的编译优化。第一条 CMake 命令配置工程，第二条执行编译；`--parallel 4` 同时运行四个编译任务，内存较少时可改为 `2`。

配置成功出现 `Configuring done` 和 `Generating done`，编译结束无 `FAILED` 或 `error:`。生成文件为：

```text
C:\CamBold\build\viewer\cambold_viewer.exe
```

先关闭其他 Viewer，避免争用 USB 与本地预览端口。可双击生成文件，或在 UCRT64 执行：

```bash
./build/viewer/cambold_viewer.exe
```

## Linux 与 macOS

Linux 与 macOS 使用相同的功能、地图格式和 API，开发工具、路径和权限设置如下。两个源码仓库保持同级。

### Linux（Ubuntu / Debian 电脑）

以提供 WebKit2GTK 4.1 的 Ubuntu 22.04 / Debian 12 为例，在系统终端执行：

```bash
sudo apt update
sudo apt install build-essential git cmake ninja-build pkg-config libgtk-3-dev libwebkit2gtk-4.1-dev
mkdir -p ~/CamBold
cd ~/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
./build/viewer/cambold_viewer
```

Linux 可执行文件名为 `cambold_viewer`。部分旧发行版提供 `libwebkit2gtk-4.0-dev`，CMake 会回退查找 4.0。配置阶段提示禁用 Viewer 时，检查 GTK3 和 WebKit2GTK 开发包。

### macOS

> 目前 macOS 的适配还不完善，我们不建议使用 macOS 进行开发。

在 Terminal 安装 Apple 命令行工具：

```bash
xcode-select --install
```

完成系统安装对话框后，按 [Homebrew 官网](https://brew.sh/)安装 Homebrew，并完成末尾的 `brew shellenv` 提示，再执行：

```bash
brew install cmake ninja
mkdir -p ~/CamBold
cd ~/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
sudo ./build/viewer/cambold_viewer.app/Contents/MacOS/cambold_viewer
```

Viewer 使用系统 WebKit。**当前原始 USB 采集需要 `sudo`**，输入 Mac 当前用户的管理员密码。

SDK 用 libuvc/libusb 接收原始 JPEG 和相机时间戳。采集期间 MTP 与用户 ACM 串口可能暂时不可用，释放全部 SDK 连接后恢复，也可能重新枚举；文件可通过 SSH / SCP 传输。

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| online 但 SLAM 不能启动 | SLAM 有独立握手，等待 READY 并查看页内错误；服务重启后可重开 Viewer |
| 深度 Apply 失败、相机忙 | 保存停止 SLAM，关闭深度、退出标定，再应用；仍失败检查标定、EEPROM 与日志 |
| 原图正常，校正图或点云无数据 | 检查深度开关、标定与模型，以及当前场景有效视差 |
| 标定误差大 | 检查板尺寸、焦点、清晰度、反光、覆盖及多轴运动，再查报告误差帧 |
| SSH 不通 | USB Terminal 核对 IP 和网络；刷机后指纹变化先确认设备身份 |
| USB、SSH、MTP 都无响应 | 恢复连接后[导出故障现场](chapter-3.md#故障现场) |

反馈问题请附 Viewer 与固件版本、设备名称、操作步骤、错误原文，必要时附[服务日志](chapter-3.md#服务与日志)。
