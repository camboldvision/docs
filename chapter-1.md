# 第一章 · 开箱上手

本章介绍相机连接、Viewer 操作和 Windows 源码编译。Linux 与 macOS 的差异见[本章末尾](#linux-与-macos)，硬件规格、接口方向和机械尺寸见[首页](README.md)。

Viewer 顶部的 **中文 / English** 按钮可切换界面语言，程序会保存选择。本章按中文界面介绍操作。文档右上角的语言按钮可切换本章的中英文版本。

## 1. 准备相机和电脑

准备 Windows 10 / 11 的 64 位电脑、相机和 USB 数据线。首次连接建议使用随附短线，将相机直接接到电脑 USB 接口。

相机使用 USB 2.0 High-Speed 传输数据，可连接 USB 2.0 或 USB 3.x 接口。

相机仅支持 **5 V** 供电，建议电源输出能力不低于 **2 A**。USB 同时承担供电和数据传输；频繁断连或重新识别设备时，先检查线材、接口与供电。

相机软件包含以下部分：

| 名称 | 运行位置 | 功能 |
| --- | --- | --- |
| CamBold Viewer（上位机） | 电脑 | 显示图像和地图、修改参数、启动相机任务 |
| 固件 / 板端服务 | 相机内部 | 采集图像与 IMU，计算深度、SLAM 和标定 |
| CamBold SDK | 用户程序 | 提供相机控制与数据接口 |

相机运行 Debian 12，Viewer 通过 USB 预览图像和控制设备。

## 2. 下载并打开 Viewer

Windows 10 / 11 预编译程序从 [Viewer Releases](https://github.com/camboldvision/cambold_viewer/releases) 下载。程序为单个可执行文件，双击运行。Linux 与 macOS 的构建方法见[本章末尾](#linux-与-macos)。

> 备用下载链接：[百度网盘](https://pan.baidu.com/s/1Wbquh7pps0Dlovj_Zvk3Ew?pwd=29xy) 提取码: 29xy

### 首次连接

1. 连接相机，等待 Windows 完成 USB 设备识别。
2. 双击 `cambold_viewer.exe`。
3. 在顶部 **`设备`** 下拉菜单选择相机；可根据产品名称后的序列号区分设备。列表未更新时，点击旁边的 **`刷新设备列表`** 按钮。
4. 观察右上角：出现 **`在线`** 表示所选相机的控制连接已建立，左上角会显示产品名称。

Viewer 使用 Microsoft Edge WebView2 显示界面。首次启动提示缺少 WebView2 时，从 [Microsoft WebView2 官方页面](https://developer.microsoft.com/en-us/microsoft-edge/webview2/)安装 **Evergreen Runtime**，再重新打开 Viewer。

### 多设备选择与切换

电脑可以同时连接多台相机，Viewer 每次连接其中一台。在顶部 `设备` 菜单选择另一台相机后，等待状态恢复 `在线`，再启动预览或其他操作。拔掉当前相机后，也可直接从列表选择剩余设备。

切换设备会停止电脑端 rosbag 录制和原设备的图像预览。切换前完成当前录制，并按需停止、保存建图任务；重新选回原设备后，可查询其标定任务状态。

Viewer 在同一 Windows 登录会话中只运行一个实例；Linux 与 macOS 按当前用户限制。再次启动时，程序会激活已有窗口。SDK 应用的多设备连接方法见[第二章](chapter-2.md#多设备枚举与打开示例)。

### 连接检查

右上角未显示 `在线` 时，依次检查：

1. 点击 `刷新设备列表`，确认已选择需要连接的相机。
2. 关闭正在占用该相机的 SDK 应用；预览打不开时，关闭 Windows“相机”等占用视频接口的程序。
3. 更换短数据线，直接接电脑，等待设备完成启动。
4. 右键 Windows 开始按钮，打开“设备管理器”，检查相机和 USB 设备是否有黄色感叹号。

固件提供标准 UVC 视频接口和 WinUSB 控制接口，两者分别使用对应驱动。手动安装驱动时选择具体接口，保留复合设备及其他接口的驱动。连接故障见[常见问题](#常见问题)。

## 3. 图像预览

相机提供标准 UVC 视频，Windows“相机”程序可直接预览。需要源时间戳、IMU 和参数控制时，使用 Viewer 或 SDK。

1. 点击上方 **`相机`** 标签。
2. 在左侧 **`实时预览`** 区域点击 **`开始预览`**。
3. 点击 **`停止预览`** 停止预览。

顶部 `图像` 显示接收帧率，`帧率`下拉菜单用于设置相机输出频率。

### 界面布局

![当前 Camera 页面布局](assets/images/viewer-camera.png)

| 位置 | 内容 | 功能说明 |
| --- | --- | --- |
| 顶部状态栏 | `CPU`、`内存`、`温度`、`大核频率`、`图像`、`IMU` | 前四项是相机端负载、内存、温度和大核频率，后两项是数据接收频率 |
| 顶部控制栏 | `设备`、`帧率`、`上传 IMU 数据`、`录制 rosbag……` | 选择相机、设置帧率、IMU 上传和电脑端录制 |
| `相机` | 原始预览、深度参数、校正图、视差和彩色点云 | 图像预览与深度测量 |
| `SLAM` | 建图、定位、地图与轨迹 | 位置估计和地图显示 |
| `相机标定` | 采集、求解与报告 | 更新相机与 IMU 标定参数 |
| `终端` | 相机内部的 Linux 终端 | 管理文件、联网或开发板端应用时使用 |

`上传 IMU 数据` 控制 IMU 数据上传，顶部 `IMU` 显示接收频率。

`帧率` 的单位是 fps，即每秒图像帧数。相机固定使用外接天线，使用无线功能前接好天线。

拖动“相机”页左右区域之间、右侧图像与点云之间的分隔条，可调整窗口比例，输出分辨率保持不变。

## 深度与点云

### 图像类型

相机校正双目图像后进行立体匹配。同一物体在左右图中的位置差称为**视差**，单位为像素。相机根据视差、焦距和双目基线计算距离，再将有效像素转换为三维点云。

| 显示区域 | 内容 |
| --- | --- |
| `实时预览` | 原始双目鱼眼图像 |
| `校正左目彩色图` | 与视差同一时刻、同一像素网格的校正左目彩色图 |
| `视差图 · FP16` | 视差伪彩，FP16 是数据存储格式 |
| `三维彩色点云` | 当前一帧的三维点云，与 SLAM 累积地图分开显示 |

### 开启深度

1. 在 `相机` 页查看右侧深度参数。如果 SLAM 或标定正在运行，先结束并保存任务；修改几何参数时应关闭深度。
2. 在 **`相机放置方式`** 选择放置方式，两颗相机左右排列时选 `水平放置 · 针孔投影`。
3. 在 **`宽高比 / 分辨率`** 中选择精度和分辨率，菜单同时显示最高帧率。
4. 水平模式调整 **`水平焦距（像素）`** 和 **`纵向光心 cy（像素）`**；竖直模式调整水平焦距、**`水平光心 cx（像素）`** 和 **`垂直视场角（°）`**。点击 **`应用`**，等待设备确认。
5. 点击 **`开启深度`**，观察校正图、视差与点云，以及实际帧率。
6. 点击 **`关闭深度`** 关闭深度。

![当前深度参数与图像区域](assets/images/viewer-depth.png)

深度计算在相机端完成，需要有效标定和模型。每个档位由精度类型、分辨率和最高帧率共同区分，完整清单见[首页](README.md#深度输出档位)。

### 几何参数

| 参数 | 含义与调整方法 |
| --- | --- |
| `相机放置方式` | 水平针孔模式中两颗相机左右排列；竖直圆柱模式中左相机在右相机上方，Viewer 将预览旋转 90° |
| `宽高比 / 分辨率` | 校正图和视差的宽 × 高，菜单显示精度类型和最高帧率；极高精度支持水平模式 448 × 256、2 fps |
| `水平焦距（像素）` | 输出图像的 `fx`；水平模式中 `fy = fx`，竖直模式的纵向角度比例由 FOV 决定 |
| `纵向光心 cy（像素）` | 水平模式使用，向下为正。增大 `cy` 可减少下方场景范围；`cx` 固定为 `(宽度 - 1) / 2` |
| `水平光心 cx（像素）` | 竖直模式使用，以显示旋转前的输出网格为准；纵向光心固定为 `(高度 - 1) / 2` |
| `垂直视场角（°）` | 竖直圆柱模式使用，范围为 30°～180° |

水平与竖直模式分别保存分辨率、焦距、光心和 FOV，切换时恢复对应设置。

开启深度时，相机将高于当前档位上限的帧率降至上限并保存；较低帧率保持不变。关闭深度后，可在顶部重新选择帧率。

`视差过滤` 根据右目可见范围和遮挡关系剔除无效匹配，可在运行中切换。开机默认开启，开关状态仅保存在内存中。

### 测距与三维操作

视差图中**红色表示近处，蓝色表示远处，黑色表示无效视差**。色标上限由设备返回，界面显示当前范围。

鼠标移到 `校正左目彩色图` 或视差图时，这两张图同步显示十字与米制读数。

针孔模式深度沿光轴计算，圆柱模式为径向深度；界面还给出到三维点的距离。无有效视差的位置没有可靠读数。玻璃、反光、无纹理表面和遮挡边缘容易缺失或误估深度，远处视差较小，距离误差通常更明显。

| 点云操作 | 效果 |
| --- | --- |
| 左键拖动 | 绕按下处选中的三维点旋转 |
| 右键 / 中键 / Shift + 左键拖动 | 按选中点深度平移，使该部分跟随鼠标 |
| 滚轮 | 细调缩放 |
| `复位视角` | 恢复初始视角 |
| `显示深度上限（米）` | 点云显示上限，默认 **5 m**，可手动调整 |

未选中有效点时，使用当前观察中心作为参考。

## 极线校验

在“相机”页的校正图区域点击 **`极线校验`**。校验使用与联合标定相同的 AprilGrid 标定板（Tag36h11、两格黑边），填写标签行数、列数和间距比；无需填写标签的物理尺寸。

1. 停止 SLAM、录制并退出标定模式，确认当前分辨率、投影和内参设置。
2. 点击 **`开始校验`**。设备临时使用 30fps 采集，暂停深度预览，在板端检测左右矫正图的角点并按编号配对。
3. 移动标定板覆盖中央、四边和四角，并改变距离与倾角。界面显示当前帧的平均绝对误差、均方根误差、最大误差和检测帧率。
4. 查看左右两幅累计误差分布图。网格颜色表示该区域的均方根误差，灰色表示未采样。鼠标悬停可查看样本数、有符号平均误差、平均绝对误差、均方根误差和最大误差；色标上限可调整。
5. 使用 **`暂停`** 检查当前结果，或点击 **`清空累计`** 重新采样。**`保存报告`** 生成包含图像、误差分布和测量数据的 HTML 文件，可用浏览器打开。

滚轮联动缩放左右图，拖动平移，点击角点查看对应位置与误差。误差单位为原始矫正图像的像素；竖直模式的画面旋转不改变测量单位。无配对角点时，当前帧误差显示为 `—`。

停止校验或关闭窗口后，设备恢复原采集帧率，Viewer 恢复此前的深度预览状态。校验不会写入 EEPROM 或修改标定结果。修改矫正参数前先停止校验，再开始新一轮采集。客户端中断超过 15 秒后，设备自动释放校验任务。

## 坐标系

### 相机与 IMU 轴向

相机和 IMU 坐标系均采用右手系，原点分别位于相机光心和 IMU 敏感中心。以下方向按图中的设备摆放方式描述。

IMU 位于左相机朝自身右侧、向下的位置；这里的右侧对应相机 +X 方向。

![相机与 IMU 坐标轴方向](assets/images/coordinate-frames.svg)

| 坐标系 | X 轴正方向 | Y 轴正方向 | Z 轴正方向 |
| --- | --- | --- | --- |
| 相机 | 朝设备自身右侧 | 朝下 | 朝镜头前方 |
| IMU | 朝设备自身左侧 | 朝下 | 朝设备后方 |

上述 IMU 轴向由相机与 IMU 的标定外参推导。`T_cam_imu` 的旋转部分将 IMU 向量变换到相机坐标系，其三列分别表示 IMU 的 X、Y、Z 轴在相机坐标系中的方向。忽略微小安装角后：

```text
R_cam_imu ≈ [ -1   0   0 ]
            [  0   1   0 ]
            [  0   0  -1 ]
```

图例表示标称轴向，精确变换使用本机标定值。

### IMU 安装位置

![IMU 安装位置的 CAD 尺寸，单位 mm](assets/images/IMU_extrinsic.jpg)

图中的尺寸以机壳表面为基准：

| 安装尺寸 | 距离（mm） |
| --- | --- |
| IMU 中心到机壳前表面 | 13.07 |
| IMU 中心到正视图右侧面 | 22.04 |
| IMU 中心到机壳底面 | 4.60 |

机器人集成时，按选定的机壳或底盘原点计算安装平移。安装孔尺寸见[首页机械参数](README.md#机械参数)。

### 位姿与坐标变换

`T_A_B` 将 B 坐标系中的点变换到 A 坐标系，多个变换从右向左依次作用于点。SLAM 输出 IMU 到地图的变换 `T_map_imu`，位置单位为米，四元数采用 Hamilton `x, y, z, w` 顺序，速度用地图坐标轴表示。

深度点采用校正左目光学坐标系。SLAM 描述符中的 `T_imu_camera` 将校正左目坐标变换到 IMU 坐标：

```text
p_map = T_map_imu × T_imu_camera × p_camera
```

标定 YAML 中的 `cam0.T_cam_imu` 将 IMU 坐标变换到原始左目坐标；`T_imu_camera` 包含当前图像的矫正旋转。

机器人将机壳或底盘坐标系记为 `body`，安装外参 `T_body_imu` 将 IMU 坐标变换到该坐标系。机身位姿为：

```text
T_map_body = T_map_imu × inverse(T_body_imu)
```

## SLAM 与地图

**SLAM** 指同步定位与建图。相机在运动过程中估计自身位姿，将不同位置的观测转换到同一坐标系，生成可保存和加载的地图。地图默认保存在`/data/share`目录。

新建地图沿用当前相机的投影方式、分辨率、帧率、焦距和光心。需要调整时，先在“相机”页设置。首次测试可选择光照正常、有纹理的室内短路线。

### 新建地图

1. 点击 **`SLAM`**。顶部 `在线` 是相机控制连接状态，SLAM 页的 **`已就绪`** 表示算法通道就绪；等待后者再启动。
2. “运行模式”选择 **“重新建图”**，地图名称填 `office_1`。名称建议使用英文、数字和下划线。
3. 开启 **“后端处理”**。**“稠密重建”**默认关闭，需要彩色稠密地图时开启。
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
| 继续建图 | 从“已保存地图”选择，必要时刷新列表 | 重定位成功后直接扩展原地图 |
| 纯定位 | 从列表选择地图 | 定位期间冻结地图，保留此前的建图更新 |

在“运行模式”中可随时切换“纯定位”和“继续建图”，跟踪保持连续。新地图生成首个关键帧后才能切换。若本次有建图更新，结束时使用“停止并保存”。换图或重新建图需先停止。

地图保存在相机 `/data/share`，例如 `office_1.db`。取回方式见[文件、终端与网络](#文件、终端与网络)。

加载地图时，相机恢复地图记录的几何配置。将相机朝向已记录且纹理明显的场景，缓慢移动并等待重定位。重定位成功后，相机输出地图坐标系中的位姿。

### 处理开关与显示图层

左侧处理开关改变相机端计算，支持运行中切换，操作后等待设备确认：

| 处理开关 | 行为 |
| --- | --- |
| 后端处理 | 关闭时同时关闭稠密重建，继续输出前端位姿并保留已有地图；重新开启后继续处理地图 |
| 稠密重建 | 关闭后继续稀疏建图，已有稠密数据保留；重新开启只处理后续新帧，不补算关闭期间深度 |
| 电梯运动估计 | 默认关闭，可随时使能或失能。需要估计升降时，在进入电梯前启用，并先在正常环境初始化 |

下方“稀疏点云”“稠密点云”“关键帧视锥”“运动轨迹”等开关控制电脑端绘制，与建图方式独立。地图已有的稀疏点云和稠密点云可以同时显示；关闭稠密重建后，已有稠密点云仍可显示。

两种点云均使用固定屏幕大小的小球显示。稀疏建图不受所选深度模型的帧率限制；独立深度预览开启时仍按深度模式限制相机帧率。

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
2. 点击顶部 **`录制 rosbag……`**，点击 **`选择……`** 选择电脑上的文件位置。
3. 按需勾选 **`图像`**（双目图像）和 **`IMU`**。
4. 点击 **`开始录制`**。程序打开所需流，确认录制状态正常后再移动。
5. 结束时点击顶部 **`停止录制`**，等待文件关闭后再退出或复制文件。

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

1. **固定标定板**，确认板面平整、尺寸准确，照明均匀。确认两颗镜头已固定，转动相机时镜头不会松动。
2. 填好参数，点击 **“开始联合采集”**。
3. 移动、倾斜相机，让角点覆盖图像各区域，观察有效观测组数与覆盖率。绿色点表示历史检测位置，覆盖率建议达到 90% 以上。
4. 然后分别执行三轴旋转与三轴平移。绕 X、Y 轴时，以标定板中心为圆心走弧线，镜头始终朝向板中心。运动过程中保持画面清晰，避免失焦、运动模糊与反光。
5. 最后执行短暂的多轴组合运动，保持标定板可见。
6. 完成覆盖和运动采集后，点击 **“结束采集并开始标定”**。求解至少需要 60 组有效观测、1,000 个 IMU 样本，且 IMU 数据跨度至少 10 秒。
7. 等待数据检查、左目、右目、双目、IMU 初始化、联合优化、校验与保存完成，写入与回读阶段不可取消。

### 查看与备份结果

普通模式下也可点击 **“查看标定结果”**，选择当前参数、联合报告或静态报告。检查覆盖、重投影误差、轨迹、IMU 残差或 Allan 曲线。

联合报告中建议依次查看：

1. **`双目联合优化`**：查看耗时、迭代次数和结束原因。达到迭代上限时，若界面提示已保留结果，先检查报告和实际校验结果，再决定是否重新标定。
2. 左右相机的 RMS、逐帧误差曲线及 **`最大误差帧的角点与投影`**：检查误差较大的画面是否存在模糊、反光或角点检测偏差。报告中的误差、覆盖分布和最大误差帧均对应保留角点。
3. 完成标定并退出标定模式，在“相机”页选择实际使用的分辨率、投影和焦距，再运行[极线校验](#极线校验)，让标定板覆盖中央、边缘与四角。

重投影误差以原始图像像素计，极线校验以当前矫正图像像素计。报告中的极线角误差以 mrad 计。分别查看各项指标；改变输出分辨率或焦距后，需要重新做极线校验。

求解期间的 **`优化代价变化`** 曲线用于查看当前阶段的计算进展。查看像素误差时，打开完成后的报告，读取对应的 RMS 与误差曲线。

| 文件 | 位置 |
| --- | --- |
| 当前标定 | `/data/eeprom/camera_imu_calibration.yaml` |
| 上一份标定备份 | `/data/share/camera_imu_calibration.previous.yaml` |
| 联合报告 | `/data/share/calibration/joint_report.json` |
| 静态报告 | `/data/share/calibration/imu_report.json` |
| 静态累计统计，用于重新拟合 | `/data/share/calibration/imu_statistics.json` |

## 文件、终端与网络

USB 连接后，电脑会识别名为 `CamBold Cx` 的 MTP 设备，用于访问相机共享目录 `/data/share`。Windows 和 Linux 可直接访问；macOS 需要 MTP 软件。修改受保护文件时，在相机终端使用 `sudo`。

![windows_MTP](./assets/images/Windows_MTP.png)

## 终端登录

1. 保持 USB 连接，点击 **`终端`**。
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

## 配置与固件

### 配置文件

帧率、当前投影方式及两种投影各自的深度参数保存在 `/data/eeprom/camera_config.json`，标定保存在同目录的 `camera_imu_calibration.yaml`。修改后等待设备确认写入。视差过滤、电梯开关和数据订阅由应用在运行时控制。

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

相机断开正常 USB 功能并进入 Loader。等 RKDevTool 识别设备后，选择匹配固件升级，期间保持供电与 USB 连接。重启后重新打开 Viewer，检查连接、预览和标定。板端服务检查见[第三章](chapter-3.md#服务与日志)。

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
| 控制连接在线，但 SLAM 不能启动 | SLAM 有独立握手，等待 READY 并查看页内错误；服务重启后可重开 Viewer |
| 深度参数应用失败、相机忙 | 保存停止 SLAM，关闭深度、退出标定，再应用；仍失败检查标定、EEPROM 与日志 |
| 原图正常，校正图或点云无数据 | 检查深度开关、标定与模型，以及当前场景有效视差 |
| 标定误差大 | 核对标定板尺寸与镜头固定情况，检查清晰度、覆盖率、多轴运动及报告中的误差帧，再运行极线校验 |
| 长时间使用后界面白屏或提示内存不足 | 重新打开 Viewer，并查询板端任务状态；标定任务在板端继续执行 |
| SSH 不通 | USB Terminal 核对 IP 和网络；刷机后指纹变化先确认设备身份 |
| USB、SSH、MTP 都无响应 | 恢复连接后[导出故障现场](chapter-3.md#故障现场) |

反馈问题请附 Viewer 与固件版本、设备名称、操作步骤、错误原文，必要时附[服务日志](chapter-3.md#服务与日志)。
