# 第一章 · 开箱上手

[固件升级](#固件升级) · [常见问题](#常见问题) · [硬件规格与机械尺寸](README.md)

## 1. 准备相机和电脑

用随附的 USB 数据线将相机直接连接到电脑。相机使用 **5 V** 供电，建议选择可提供 **2 A** 或更大电流的 USB 接口。

## 2. 下载并打开 Viewer

Windows 10 / 11（64 位）用户可从 [Viewer Releases](https://github.com/camboldvision/cambold_viewer/releases) 下载 `cambold_viewer.exe`。其他系统见 [Linux 与 macOS](#linux-与-macos)。

### 首次连接

1. 双击 `cambold_viewer.exe`。如果系统提示缺少 WebView2，安装 [Evergreen Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) 后重新打开 Viewer。
2. 在顶部的 **设备** 菜单中选择相机。右上角显示 **在线** 后，即可开始预览。

点击顶部的 **中文 / English** 可切换界面语言。

### 多设备选择与切换

连接多台相机时，在 **设备** 菜单中按序列号选择相机。切换相机会停止原相机的预览和录制。如果正在建图，请先保存地图。

### 连接检查

如果 Viewer 显示 **离线**，点击 **刷新设备列表**，重新选择相机。若列表中没有相机，换用一根 USB 数据线或另一个 USB 接口。

## 3. 图像预览

在 **相机** 页的 **实时预览** 区域点击 **开始预览**。若画面为空，关闭其他正在使用相机的程序，再启动预览。

### 界面布局

![Viewer 的相机页面](assets/images/viewer-camera.webp)

| 操作 | 方法 |
| --- | --- |
| 调整帧率 | 在顶部的 **帧率** 菜单中选择每秒拍摄的帧数 |
| 查看实际帧率 | 查看顶部 **图像** 旁的数值，单位为帧/秒（fps） |
| 查看 IMU 数据接收频率 | 开启 **上传 IMU 数据**，查看顶部 **IMU** 旁的数值，单位为 Hz |
| 调整画面大小 | 拖动预览区、深度图和点云之间的分隔条 |
| 录制图像和 IMU 数据 | 点击顶部的 [**录制 rosbag……**](#录制-rosbag) |

## 深度与点云

### 图像类型

| 显示区域 | 显示内容 |
| --- | --- |
| **实时预览** | 左右镜头拍摄的原始图像 |
| **校正左目彩色图** | 校正畸变后的左目图像，可在图上选点测距 |
| **视差图 · FP16** | 用颜色标出物体的远近 |
| **三维彩色点云** | 当前画面中各点的空间位置和颜色 |

### 开启深度

1. 打开 **相机** 页。若正在建图或标定，先结束当前任务。
2. 在右侧设置 **相机放置方式**。两个镜头左右排列时，选择 **水平放置 · 针孔投影**。
3. 在 **宽高比 / 分辨率** 中选择[深度输出档位](README.md#深度输出档位)，点击 **应用**。
4. 点击 **开启深度**，查看校正图、视差图和点云。修改几何参数前，先点击 **关闭深度**。

![深度参数与图像区域](assets/images/viewer-depth.webp)

### 几何参数

| 参数 | 含义与调整方法 |
| --- | --- |
| `相机放置方式` | 竖直放置时，左镜头在上，右镜头在下。选择竖直圆柱模式后，Viewer 将预览画面旋转 90° |
| `宽高比 / 分辨率` | 校正图和视差的宽 × 高，菜单显示精度类型和最高帧率。极高精度支持水平模式 448 × 256、2 fps |
| `水平焦距（像素）` | 输出图像的 `fx`。水平模式中 `fy = fx`，竖直模式的纵向角度比例由 FOV 决定 |
| `纵向光心 cy（像素）` | 水平模式使用，向下为正。增大 `cy` 可减少下方场景范围。`cx` 固定为 `(宽度 - 1) / 2` |
| `水平光心 cx（像素）` | 竖直模式使用，以显示旋转前的输出网格为准。纵向光心固定为 `(高度 - 1) / 2` |
| `垂直视场角（°）` | 竖直圆柱模式使用，范围为 30°～180° |

水平与竖直模式分别保存分辨率、焦距、光心和 FOV，切换时恢复对应设置。

如果当前帧率超过所选档位的上限，相机会自动降低帧率并保存设置。关闭深度后，可在顶部重新选择帧率。

**视差过滤** 可减少遮挡区域的错误测量。相机每次开机都会开启此功能。

### 测距与三维操作

将鼠标移到 **校正左目彩色图** 或 **视差图** 上。两张图会同时标出选中的位置，并显示深度和距离，单位为米。

视差图中，红色表示近处，蓝色表示远处，黑色表示该点没有有效读数。玻璃、反光表面、纯色墙面和物体边缘容易出现测量误差。

**距离** 是相机到所选点的直线距离。**深度** 在针孔模式下沿光轴测量，在圆柱模式下沿径向测量。

| 点云操作 | 效果 |
| --- | --- |
| 左键拖动 | 绕按下处选中的三维点旋转 |
| 右键 / 中键 / Shift + 左键拖动 | 按选中点深度平移，使该部分跟随鼠标 |
| 滚轮 | 细调缩放 |
| `复位视角` | 恢复初始视角 |
| `显示深度上限（米）` | 点云显示上限，默认 **5 m**，可手动调整 |

未选中有效点时，使用当前观察中心作为参考。

## 极线校验

极线校验用于检查左右图像中的对应点是否对齐。准备[联合标定](#准备标定板与联合采集)使用的 AprilGrid 标定板（Tag36h11，黑边宽度为两格）。

1. 停止 SLAM 和录制，退出标定模式。在 **相机** 页选择实际使用的分辨率、投影方式和焦距。
2. 在校正图区域点击 **极线校验**，填写标签行数、列数和间距比，点击 **开始校验**。
3. 改变标定板的距离和倾角，让标定板依次覆盖画面中央、四边和四角。
4. 查看左右两张误差分布图。灰色网格表示该区域尚未采样，移动标定板补充采样。彩色网格显示均方根误差。将鼠标悬停在网格上可查看样本数和各项误差。
5. 点击 **保存报告**，用浏览器打开生成的 HTML 文件。

滚动鼠标滚轮可同时缩放左右图像，拖动可平移。点击角点可查看对应位置和误差。误差单位为校正图像的像素。当前帧没有配对的角点时，界面显示 `—`。

点击 **暂停** 可检查当前结果，点击 **清空累计** 可重新采样。校验期间相机以 30 fps 采集图像并暂停深度预览。关闭校验窗口后，相机恢复原来的帧率和预览设置。

## 坐标系

### 相机与 IMU 轴向

相机和 IMU 坐标系均采用右手系，原点分别位于相机光心和 IMU 敏感中心。以下方向按图中的设备摆放方式描述。

以左相机光心为原点，IMU 中心位于右下方（+X、+Y 方向）。

![相机与 IMU 坐标轴方向](assets/images/coordinate-frames.webp)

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

![IMU 安装位置的 CAD 尺寸，单位 mm](assets/images/IMU_extrinsic.webp)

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

标定 YAML 中的 `cam0.T_cam_imu` 将 IMU 坐标变换到原始左目坐标。`T_imu_camera` 包含当前图像的矫正旋转。

机器人将机壳或底盘坐标系记为 `body`，安装外参 `T_body_imu` 将 IMU 坐标变换到该坐标系。机身位姿为：

```text
T_map_body = T_map_imu × inverse(T_body_imu)
```

## SLAM 与地图

使用 **SLAM** 可以在移动相机时绘制地图，也可以加载已有地图，查看相机在地图中的位置和朝向。

### 新建地图

1. 打开 **SLAM** 页，等待状态显示 **已就绪**。
2. 在 **运行模式** 中选择 **重新建图**，输入地图名称，例如 `office_1`。如果名称与已有地图相同，相机会在确认后备份原地图。
3. 开启 **后端处理**。需要彩色稠密地图时，开启 **稠密重建**。
4. 点击 **启动**。保持相机静止或平缓移动，等待初始化完成。
5. 在光线充足的环境中缓慢移动相机，让相邻画面保留足够的重叠区域。沿原路返回时，相机会利用重复拍到的场景校正地图。
6. 建图结束后，点击 **停止并保存**。等地图保存完成后再退出或断电。

![SLAM 页面](assets/images/viewer-slam.webp)

生成首个关键帧后，点击 **保存地图** 可保存当前进度并继续建图。

### 加载地图

1. 在 **运行模式** 中选择 **继续建图** 或 **纯定位**。前者会扩展原地图，后者只更新相机的位置和朝向。
2. 在 **已保存地图** 中选择地图。
3. 点击 **启动**，将相机对准建图时拍过的场景，缓慢移动。定位成功后，地图中会显示相机的位置和朝向。

运行中可切换这两种模式。切换到 **纯定位** 后，仍可保存此前的建图进度。

如需将地图复制到电脑，先停止 SLAM，再打开[相机共享目录](#文件、终端与网络)。地图文件名与地图名称对应，例如 `office_1.db`。

### 处理开关与显示图层

| 处理开关 | 用途 |
| --- | --- |
| 后端处理 | 关闭后暂停建图和稠密重建，相机继续跟踪位置和朝向 |
| 稠密重建 | 开启后生成彩色稠密点云。关闭后只生成稀疏点云，已有的稠密点云仍会保留。重新开启后只处理新画面 |
| 电梯运动估计 | 测量升降位移时，在电梯外开启并等待初始化完成 |

在左侧面板下方勾选要显示的图层。稀疏点云和稠密点云可同时显示。

![SLAM 左侧下方的图层和数据订阅](assets/images/viewer-slam-layers.webp)

稠密重建期间，相机会暂停向电脑发送 IMU 数据。关闭稠密重建或停止 SLAM 后，重新开启 **上传 IMU 数据** 即可恢复接收。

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

Viewer 以 **20 Hz** 记录轨迹，保留最近 **60,000 个点**（约 50 分钟）。隐藏轨迹后，Viewer 继续记录。启动新会话或点击 **清除显示** 会清空轨迹。回环校正会更新关键帧和地图点云，已记录的轨迹点保留原坐标。

地图距离单位为米，Z 轴表示竖直方向。电梯行程表示单次升降的位移，地图 Z 坐标表示相机在地图中的高度。停站确认时，系统可能校正估计高度。

## 录制 rosbag

Viewer 将双目图像和 IMU 数据保存为 ROS1 bag 文件。

1. 点击顶部的 **录制 rosbag……**，通过 **选择……** 指定电脑上的保存路径，确认磁盘空间充足。
2. 勾选要录制的数据。若 **IMU** 选项不可用，先关闭[稠密重建](#处理开关与显示图层)。
3. 点击 **开始录制**，确认录制状态后再移动相机。
4. 点击 **停止录制**。Viewer 关闭文件后，即可复制或回放。

![rosbag 录制对话框](assets/images/viewer-recording.webp)

| Topic | 数据 | frame_id |
| --- | --- | --- |
| `/camera/left/image/compressed` | 左目 JPEG，`sensor_msgs/CompressedImage` | `camera_left_optical` |
| `/camera/right/image/compressed` | 右目 JPEG，`sensor_msgs/CompressedImage` | `camera_right_optical` |
| `/imu/data` | `sensor_msgs/Imu`，加速度 m/s²、角速度 rad/s | `imu_link` |

录制使用相机端源时间戳，图像时间取曝光中点。IMU 仅提供加速度和角速度，`orientation_covariance[0] = -1`。在 ROS1 环境中，可用 `rosbag info capture.bag` 检查文件，用 `rosbag play --clock capture.bag` 回放。

## 相机标定

相机出厂时已完成标定。更换镜头、调整镜头焦距或重新装配相机后，需要重新标定。

点击 **相机标定 → 进入标定模式**，在弹窗中确认。标定期间，Viewer 会暂停接收 IMU 和 SLAM 数据。

![当前标定页面布局](assets/images/viewer-calibration.webp)

### 静态 IMU 标定

已有有效的 IMU 噪声参数时，可直接进行[联合标定](#准备标定板与联合采集)。

1. 固定相机，避免振动并保持供电稳定。
2. 点击 **开始静态采集**，连续静置至少 **120 分钟**。如果相机移动或数据中断，倒计时会重新开始。
3. 倒计时结束后，点击 **拟合并保存噪声参数**，等待保存成功。

“停止静态采集”或“取消当前任务”会丢弃本次未保存的数据，保留已有标定。

在 **查看标定结果 → IMU 静态噪声报告** 中查看六轴 Allan 曲线和噪声参数。蓝线表示实测值，绿线表示拟合值。

![静态 IMU 标定结果：陀螺仪与加速度计六轴 Allan 曲线](assets/images/viewer-imu-allan.webp)

某轴的随机游走无法独立辨识时，报告会说明原因，保存参数采用保守上界。

### 准备标定板与联合采集

联合标定使用 [Tag36h11 AprilGrid 标定板](https://github.com/ethz-asl/kalibr/wiki/calibration-targets)。按实物尺寸填写下表中的参数。

| 字段 | 默认值 | 如何填写 |
| --- | --- | --- |
| 标签行数 / 列数 | 6 / 6 | 标定板的标签行数和列数 |
| 标签黑框边长（米） | 0.0352 | 测量单个标签黑框的外边长，换算成米。例如 35.2 毫米填 `0.0352` |
| 标签间距 / 黑框边长 | 0.3 | 用相邻两个黑框之间的空白宽度除以黑框边长 |

![标定运动示范：左侧为第三视角，右侧为同步的相机视角](assets/images/calibration-motion.webp)

1. 固定标定板和两颗镜头，保持板面平整、光照均匀。
2. 填好参数，点击 **开始联合采集**。
3. 移动、倾斜相机，让角点覆盖图像各区域，观察有效观测组数与覆盖率。绿色点表示历史检测位置，覆盖率建议达到 90% 以上。
4. 分别绕三个坐标轴旋转相机，再沿三个坐标轴平移。绕 X、Y 轴旋转时，沿以标定板中心为圆心的弧线移动相机，镜头始终朝向板中心。运动过程中保持画面清晰，避免失焦、运动模糊与反光。
5. 短时间内同时平移和旋转相机，保持标定板可见。
6. 确认已采集至少 60 组有效观测和 1,000 个 IMU 样本，且 IMU 数据覆盖至少 10 秒。
7. 点击 **结束采集并开始标定**，等待相机保存标定结果。

### 查看与备份结果

在 **查看标定结果** 中选择当前参数、联合标定报告或静态噪声报告。

| 项目 | 检查方法 |
| --- | --- |
| 双目联合优化 | 查看耗时、迭代次数和结束原因。若优化达到迭代上限且相机保留了结果，结合重投影误差和极线校验结果判断是否需要重新标定 |
| 重投影误差 | 对照左右相机的均方根误差（RMS）和逐帧误差曲线，在 **最大误差帧的角点与投影** 中检查模糊、反光和角点检测偏差。误差和覆盖分布按保留的角点计算 |
| 极线角误差 | 以毫弧度（mrad）为单位，反映左右图像中对应点的角度偏差 |

求解过程中，**优化代价变化** 曲线显示计算进度。求解完成后，报告以原始图像的像素为单位显示重投影误差。

退出标定模式后，运行[极线校验](#极线校验)。更改输出分辨率或焦距后，需重新校验。

| 文件 | 位置 |
| --- | --- |
| 当前标定 | `/data/eeprom/camera_imu_calibration.yaml` |
| 上一份标定备份 | `/data/share/camera_imu_calibration.previous.yaml` |
| 联合报告 | `/data/share/calibration/joint_report.json` |
| 静态报告 | `/data/share/calibration/imu_report.json` |
| 静态累计统计，用于重新拟合 | `/data/share/calibration/imu_statistics.json` |

备份当前标定参数时，在[相机终端](#终端登录)执行以下命令，再从[共享目录](#文件、终端与网络)将 `camera_imu_calibration.backup.yaml` 复制到电脑。备份多台相机时，按相机序列号分别保存。

```bash
cp /data/eeprom/camera_imu_calibration.yaml /data/share/camera_imu_calibration.backup.yaml
```

## 固件升级

从[百度网盘](https://pan.baidu.com/s/1Wbquh7pps0Dlovj_Zvk3Ew?pwd=29xy)或 [Google Drive](https://drive.google.com/drive/folders/1Pi_fAlT-vHt8rmq340VVyDiTswFzmqAX?usp=sharing) 下载最新的 `.ota` 升级包。下图以 `C1_v1.0.ota` 为例，离线演示升级步骤。

1. 用 USB 数据线将相机连接到电脑。在 Viewer 顶部的 **设备** 菜单中选择相机，等右上角显示 **在线**。
2. 停止录制、建图或定位。如果正在标定，请等标定完成后点击 **退出标定模式**。
3. 切回 **相机** 页，点击标签栏最右侧的 **固件升级**。

   ![Viewer 标签栏右侧的固件升级按钮](assets/images/viewer-ota-entry.webp)

4. 点击 **选择 .ota 升级包…**，打开下载的文件。要查看上次升级的版本，可点击 **读取版本**。

   ![升级窗口中的读取版本和选择 .ota 升级包按钮](assets/images/viewer-ota-select.webp)

5. 核对相机序列号和 **升级包版本**，点击 **开始升级**。首次升级时，即使 **上次 OTA** 显示 **暂无记录**，也可以继续。

   ![选择升级包后，窗口显示相机序列号、升级包版本和开始升级按钮](assets/images/viewer-ota-package.webp)

6. 相机会自动重启。请保持供电和 USB 连接，等 Viewer 显示 **升级成功，相机已重新连接** 后再点击 **关闭**。

   ![升级进度达到 100%，Viewer 提示相机已重新连接](assets/images/viewer-ota-done.webp)

## 文件、终端与网络

用 USB 数据线连接相机后，在电脑的文件管理器中打开 **CamBold Cx**，即可复制地图和标定报告。macOS 用户可通过 MTP 文件传输软件或 [SCP](#wi-fi-与远程访问) 访问相机文件。

![windows_MTP](./assets/images/Windows_MTP.webp)

### 终端登录

1. 保持 USB 连接，点击 **`终端`**。
2. 在 `login:` 提示符后输入用户名 `cambold`，按回车键。
3. 在 `Password:` 提示符后输入出厂密码 `cambold`，按回车键。终端会隐藏输入的密码。
4. 终端显示 `cambold@cambold:~$` 后即可执行命令。

![Viewer Terminal 页面](assets/images/terminal.webp)

| 命令 | 用途 |
| --- | --- |
| `ls -lh /data/share` | 列出共享目录中的文件及其大小 |
| `df -h /data` | 查看存储空间 |
| `free -h` | 查看内存用量 |
| `hostname -I` | 查询相机 IP 地址 |
| `top` | 查看进程，按 `q` 退出 |
| `passwd` | 修改当前账户的密码 |
| `sudo` | 以管理员权限执行命令 |

### Wi-Fi 与远程访问

连接相机的外置天线，在 Viewer 的 **终端** 页依次执行以下命令。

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

## 上位机源码编译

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

若更新程序提示重启终端，重新打开 **MSYS2 UCRT64** 并再次运行 `pacman -Syu`。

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

`-S` 指定源码目录，`-B` 指定构建目录，`Release` 启用编译优化。`--parallel 4` 指定四个并行编译任务。内存不足时可改为 `--parallel 2`。

编译成功后，CMake 将可执行文件写入以下路径。

```text
C:\CamBold\build\viewer\cambold_viewer.exe
```

先关闭其他 Viewer，避免争用 USB 与本地预览端口。可双击生成文件，或在 UCRT64 执行：

```bash
./build/viewer/cambold_viewer.exe
```

## Linux 与 macOS

### Linux（Ubuntu / Debian 电脑）

以提供 WebKit2GTK 4.1 的 Ubuntu 22.04 / Debian 12 为例，在系统终端执行：

```bash
sudo apt update
sudo apt install build-essential git cmake ninja-build pkg-config libgtk-3-dev libwebkit2gtk-4.1-dev libavcodec-dev libavutil-dev libssl-dev
mkdir -p ~/CamBold
cd ~/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
./build/viewer/cambold_viewer
```

CMake 优先查找 WebKit2GTK 4.1。仅提供 4.0 的发行版可安装 `libwebkit2gtk-4.0-dev`。

### macOS

在终端执行以下命令，安装 Apple 命令行工具。

```bash
xcode-select --install
```

安装 [Homebrew](https://brew.sh/) 后，按安装提示运行 `brew shellenv`，再编译 Viewer。

```bash
brew install cmake ninja pkg-config ffmpeg openssl@3
mkdir -p ~/CamBold
cd ~/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release -DOPENSSL_ROOT_DIR="$(brew --prefix openssl@3)"
cmake --build build/viewer --target cambold_viewer --parallel 4
sudo ./build/viewer/cambold_viewer.app/Contents/MacOS/cambold_viewer
```

macOS 需要管理员权限才能直接访问相机的 USB 接口。运行 `sudo` 时，输入当前 Mac 用户的管理员密码。

若采集期间无法打开相机共享目录或串口，关闭 Viewer 和其他相机程序后再试。采集期间也可通过 [SCP](#wi-fi-与远程访问) 复制文件。

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| 在哪里查看版本号？ | 左上角显示 Viewer 版本。点击 **固件升级** 可查看 **上次 OTA**。如果窗口中有 **读取版本** 按钮，点击即可查询 |
| 找不到 **固件升级** 按钮 | [下载并打开新版 Viewer](#_2-下载并打开-viewer) |
| Viewer 显示在线，SLAM 无法启动 | 打开 **SLAM** 页，检查算法状态和错误提示。算法状态显示 **已就绪** 后再启动 |
| 修改深度参数时提示相机忙 | 停止 SLAM 并保存地图，退出标定模式，点击 **关闭深度**，再修改参数 |
| 有预览画面，校正图或点云为空 | 点击 **开启深度**，将镜头对准光线充足、细节丰富的物体 |
| 标定误差大 | 核对标定板尺寸与镜头固定情况，检查清晰度、覆盖率、多轴运动及报告中的误差帧，再运行极线校验 |
| 长时间使用后界面白屏或提示内存不足 | 重新打开 Viewer。如果之前正在标定，打开 **相机标定** 页查看进度 |
| SSH 连接失败 | 在 Viewer 的 **终端** 页核对 IP 地址和网络状态。刷写后若主机指纹变化，先核实设备身份 |
| USB、SSH、MTP 都无响应 | 恢复连接后[导出故障现场](chapter-3.md#故障现场) |

反馈问题时，请提供 Viewer 版本、固件版本、设备名称、操作步骤和错误信息原文。
