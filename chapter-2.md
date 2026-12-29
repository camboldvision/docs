# 第二章 · SDK 开发

## 开发方式

应用包含头文件 `cb_sdk.h`，通过 CMake 链接 `CamBold::SDK`。编译时选择 USB 或 LOCAL 后端，两者提供相同的 C API。

| 后端 | 运行位置 | CMake 选项 |
| --- | --- | --- |
| USB | Windows / Linux / macOS 电脑 | `CB_SDK_BACKEND=USB` |
| LOCAL | 相机内部 Debian 12 | `CB_SDK_BACKEND=LOCAL`，构建见[第三章](chapter-3.md#交叉编译与部署) |

构建 SDK 需要 CMake 3.16 或更高版本，以及支持 C11 和 C++17 的编译器。C 工程也需在 CMake 中启用 `CXX`。Python、C# 和 Rust 应用可将 SDK 静态库封装成提供 C 接口的动态库。

## 编译示例

### SDK 自带示例

下载 [SDK 源码](https://github.com/camboldvision/cambold_sdk)，在 `cambold_sdk` 的上级目录编译并运行 `examples/camera.c`。Windows 使用 [MSYS2 UCRT64](chapter-1.md#上位机源码编译)，Linux 和 macOS 使用系统终端。运行示例前，关闭其他占用相机的程序。

本章命令以 Windows 为例。Linux 和 macOS 用户运行示例时去掉 `.exe` 后缀。macOS 的 USB 采集命令需加 [`sudo`](chapter-1.md#macos)。

```bash
cmake -S cambold_sdk -B build/sdk-usb -G Ninja -DCB_SDK_BACKEND=USB -DCB_SDK_BUILD_EXAMPLES=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/sdk-usb --parallel 4
./build/sdk-usb/examples/cb_camera_example.exe 10 1 1 0
```

示例按下表的顺序读取命令行参数。上例采集 10 秒 IMU 数据和视频。要读取 10 秒灰度校正图，可将参数改为 `10 0 0 0 1 0`。

| 参数位置 | 功能 | 取值 |
| --- | --- | --- |
| 1 | 运行时长（秒） | 省略或填 `0` 时持续运行，按 `Ctrl+C` 退出 |
| 2、3、4 | 依次控制 IMU、视频和深度输出 | `1` 开启，`0` 关闭 |
| 5 | [双目校正图](#双目校正图) | `0` 关闭，`1` 输出 GRAY8，`3` 输出 RGB24 |
| 6 | 接收 SLAM 位姿 | `1` 注册位姿回调，`0` 关闭。示例本身不会启动 SLAM |

### 文件输出示例

新建 `my_camera_app` 目录，放入 SDK 源码，并创建 `CMakeLists.txt` 和 `main.cpp`：

```text
my_camera_app/
  CMakeLists.txt
  main.cpp
  cambold_sdk/
    CMakeLists.txt
    include/cb_sdk.h
```

将以下内容保存为 `CMakeLists.txt`。使用记事本保存时，文件类型选择“所有文件”：

```cmake
cmake_minimum_required(VERSION 3.16)
project(cambold_host_example LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CB_SDK_BACKEND USB CACHE STRING "")
add_subdirectory(cambold_sdk sdk)
add_executable(cambold_example main.cpp)
target_link_libraries(cambold_example PRIVATE CamBold::SDK)
if(MINGW)
  target_link_options(cambold_example PRIVATE -static -static-libgcc -static-libstdc++)
endif()
```

展开下方代码，保存为 `main.cpp`。

<details>
<summary>main.cpp：连接、IMU、H.264 与点云文件输出</summary>

```cpp
// User example: USB discovery, asynchronous requests, image, IMU and disparity.
#include "cb_sdk.h"
#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
using namespace std::chrono_literals;

struct State {
  std::mutex mutex;
  std::condition_variable changed;
  std::map<uint64_t, int> results;
  cb_device_config config{};
  cb_stereo_status stereo{};
  std::vector<cb_stereo_mode> modes;
  std::vector<uint32_t> rates;
  bool have_config = false, have_stereo = false, collect_imu = false;
  std::vector<cb_imu_sample> imu;
};
static void on_event(const cb_event *event, void *user) {
  auto &s = *static_cast<State *>(user);
  std::lock_guard<std::mutex> guard(s.mutex);
  if (event->type == CB_EVENT_RESULT)
    s.results[event->request_id] = event->result;
  else if (event->type == CB_EVENT_DEVICE_CONFIG) {
    s.have_config = cb_decode_device_config(event->payload, event->payload_size, &s.config) == 0;
    if (s.have_config) {
      s.rates.resize(s.config.frame_rate_count); size_t count = s.rates.size();
      s.have_config = cb_decode_frame_rates(event->payload, event->payload_size, s.rates.data(), &count) == 0;
    }
  } else if (event->type == CB_EVENT_STEREO_STATUS) {
    s.have_stereo = cb_decode_stereo_status(event->payload, event->payload_size, &s.stereo) == 0;
    if (s.have_stereo) {
      s.modes.resize(s.stereo.mode_count); size_t count = s.modes.size();
      s.have_stereo = cb_decode_stereo_modes(event->payload, event->payload_size, s.modes.data(), &count) == 0;
    }
  }
  else if (event->type == CB_EVENT_IMU_BATCH && s.collect_imu) {
    cb_imu_sample samples[64];
    size_t count = 64;
    if (!cb_decode_imu_batch(event->payload, event->payload_size, samples, &count) &&
        s.imu.size() + count <= 16000)
      s.imu.insert(s.imu.end(), samples, samples + count);
  }
  s.changed.notify_all();
}
class Device {
public:
  State state;
  std::unique_ptr<cb_t, decltype(&cb_close)> host{nullptr, cb_close};
  bool stop_stereo = false, stop_imu = false;
  Device() {
    cb_config config{};
    config.callback = on_event;
    config.user = &state;
    cb_t *raw = nullptr;
    if (cb_open(&config, &raw)) throw std::runtime_error("cb_open failed");
    host.reset(raw);
    const auto deadline = std::chrono::steady_clock::now() + 15s;
    while (!cb_connected(host.get()) && std::chrono::steady_clock::now() < deadline)
      std::this_thread::sleep_for(100ms);
    if (!cb_connected(host.get())) throw std::runtime_error("Camera connection timed out");
    cb_request_device_config(host.get(), cb_next_request_id(host.get()));
    cb_request_stereo_status(host.get(), cb_next_request_id(host.get()));
    std::unique_lock<std::mutex> lock(state.mutex);
    if (!state.changed.wait_for(lock, 10s, [&] { return state.have_config && state.have_stereo; }))
      throw std::runtime_error("Device configuration timed out");
  }
  ~Device() {
    // Restore runtime output switches opened by this example.
    try {
      if (stop_stereo) request([&](uint64_t id) { return cb_set_disparity_enabled(host.get(), 0, id); });
      if (stop_imu) request([&](uint64_t id) { return cb_set_imu_output(host.get(), 0, id); });
    } catch (const std::exception &e) { std::cerr << "Cleanup: " << e.what() << '\n'; }
  }
  template <typename Send> void request(Send send) {
    const auto id = cb_next_request_id(host.get());
    const int queued = send(id);
    if (queued) throw std::runtime_error("Request submission failed: " + std::to_string(queued));
    std::unique_lock<std::mutex> lock(state.mutex);
    if (!state.changed.wait_for(lock, 15s, [&] { return state.results.count(id) != 0; }))
      throw std::runtime_error("Request completion timed out");
    const int result = state.results.at(id);
    state.results.erase(id);
    if (result) throw std::runtime_error("Device rejected request: " + std::to_string(result));
  }
};

struct H264Capture {
  std::mutex mutex;
  std::condition_variable ready;
  int skip = 15;
  uint64_t sequence = 0, timestamp = 0;
  uint32_t exposure[2]{}, width = 0, height = 0;
  std::vector<uint8_t> bytes;
};
static void on_h264(const cb_video_frame *frame, void *user) {
  auto &s = *static_cast<H264Capture *>(user);
  std::lock_guard<std::mutex> lock(s.mutex);
  if (s.skip) { --s.skip; return; }
  if (!s.bytes.empty() || !(frame->flags & CB_VIDEO_TIMESTAMP_VALID)) return;
  // The SDK owns frame->h264. Copy before returning from the callback.
  s.bytes.assign(frame->h264, frame->h264 + frame->h264_size);
  s.sequence = frame->sequence; s.timestamp = frame->timestamp_monotonic_ns;
  s.exposure[0] = frame->exposure_us[0]; s.exposure[1] = frame->exposure_us[1];
  s.width = frame->width; s.height = frame->height;
  s.ready.notify_all();
}
static void save_h264(const std::string &path) {
  H264Capture data;
  cb_video_config config{}; config.callback = on_h264; config.user = &data;
  cb_video_t *raw = nullptr;
  if (cb_video_open(&config, &raw)) throw std::runtime_error("UVC open failed");
  std::unique_ptr<cb_video_t, decltype(&cb_video_close)> uvc(raw, cb_video_close);
  char error[512]{};
  if (cb_video_start(uvc.get(), error, sizeof(error))) throw std::runtime_error(error);
  std::unique_lock<std::mutex> lock(data.mutex);
  if (!data.ready.wait_for(lock, 20s, [&] { return !data.bytes.empty(); }))
    throw std::runtime_error("UVC frame timed out");
  std::ofstream file(path, std::ios::binary);
  file.write(reinterpret_cast<const char *>(data.bytes.data()), data.bytes.size());
  if (!file) throw std::runtime_error("Cannot write H.264 file");
  std::cout << "H.264 " << data.width << 'x' << data.height << " sequence=" << data.sequence
            << " timestamp_ns=" << data.timestamp << " exposure_us=" << data.exposure[0]
            << ',' << data.exposure[1] << " file=" << path << '\n';
}
static void read_imu(Device &device, int seconds) {
  bool was_enabled;
  {
    std::lock_guard<std::mutex> lock(device.state.mutex);
    was_enabled = device.state.config.imu_output_enabled != 0;
  }
  device.stop_imu = !was_enabled;
  device.request([&](uint64_t id) { return cb_set_imu_output(device.host.get(), 1, id); });
  // Allow the newly enabled stream to drain its initial buffered records.
  std::this_thread::sleep_for(500ms);
  {
    std::lock_guard<std::mutex> lock(device.state.mutex);
    device.state.imu.clear();
    device.state.collect_imu = true;
  }
  std::this_thread::sleep_for(std::chrono::seconds(seconds));
  std::lock_guard<std::mutex> lock(device.state.mutex);
  device.state.collect_imu = false;
  if (device.state.imu.empty()) throw std::runtime_error("No IMU samples received");
  std::cout << "IMU samples=" << device.state.imu.size() << '\n';
  for (size_t i = 0; i < std::min<size_t>(10, device.state.imu.size()); ++i) {
    const auto &s = device.state.imu[i];
    std::cout << s.sequence << " timestamp_ns=" << s.timestamp_monotonic_ns
              << " accel_m_s2=" << s.accel[0] << ',' << s.accel[1] << ',' << s.accel[2]
              << " gyro_rad_s=" << s.gyro[0] << ',' << s.gyro[1] << ',' << s.gyro[2] << '\n';
  }
}
static void save_depth(Device &device, const std::string &prefix) {
  {
    std::lock_guard<std::mutex> lock(device.state.mutex);
    if (!(device.state.stereo.flags & CB_STEREO_AVAILABLE))
      throw std::runtime_error(device.state.stereo.message);
    device.stop_stereo = !(device.state.stereo.flags & CB_STEREO_ENABLED);
  }
  device.request([&](uint64_t id) { return cb_set_disparity_enabled(device.host.get(), 1, id); });
  cb_disparity frame{};
  std::vector<uint16_t> disparity, rgb;
  const auto deadline = std::chrono::steady_clock::now() + 25s;
  int result = -EAGAIN;
  while (std::chrono::steady_clock::now() < deadline) {
    result = cb_get_disparity(device.host.get(), 0, &frame, disparity.data(), disparity.size(), rgb.data(), rgb.size());
    if (!result) break;
    if (result == -ENOSPC) {
      disparity.resize(size_t(frame.width) * frame.height); rgb.resize(disparity.size());
    } else if (result != -EAGAIN) throw std::runtime_error("Disparity read failed: " + std::to_string(result));
    std::this_thread::sleep_for(20ms);
  }
  if (result) throw std::runtime_error("Disparity frame timed out");
  std::ofstream f16(prefix + ".f16", std::ios::binary), ppm(prefix + ".ppm", std::ios::binary);
  // Raw IEEE-754 binary16 samples in little-endian row-major file order.
  // Width, height, format and reconstruction parameters are in the JSON sidecar.
  ppm << "P6\n" << frame.width << ' ' << frame.height << "\n255\n";
  auto color = [](uint16_t c, int channel) -> uint8_t {
    return channel == 0 ? ((c >> 11) & 31) * 255 / 31 :
           channel == 1 ? ((c >> 5) & 63) * 255 / 63 : (c & 31) * 255 / 31;
  };
  size_t count = 0;
  for (size_t i = 0; i < disparity.size(); ++i) {
    f16.put(char(disparity[i] & 255)); f16.put(char(disparity[i] >> 8));
    for (int c = 0; c < 3; ++c) ppm.put(char(color(rgb[i], c)));
    const double d = cb_fp16_to_float(disparity[i]);
    float xyz[3];
    if (!cb_disparity_to_point(&frame,float(i%frame.width),float(i/frame.width),float(d),xyz)) {
      const double distance=std::sqrt(double(xyz[0])*xyz[0]+double(xyz[1])*xyz[1]+double(xyz[2])*xyz[2]);
      if (distance >= 0.03 && distance <= 10) ++count;
    }
  }
  std::ofstream ply(prefix + ".ply");
  ply << "ply\nformat ascii 1.0\ncomment metres; rectified left optical X right Y down Z forward\n"
      << "element vertex " << count << "\nproperty float x\nproperty float y\nproperty float z\n"
      << "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n";
  ply << std::setprecision(9);
  for (size_t i = 0; i < disparity.size(); ++i) {
    const double d = cb_fp16_to_float(disparity[i]);
    if (!std::isfinite(d) || d <= 0) continue;
    float xyz[3];
    if (cb_disparity_to_point(&frame,float(i%frame.width),float(i/frame.width),float(d),xyz)) continue;
    const double distance=std::sqrt(double(xyz[0])*xyz[0]+double(xyz[1])*xyz[1]+double(xyz[2])*xyz[2]);
    if (distance < 0.03 || distance > 10) continue;
    ply << xyz[0] << ' ' << xyz[1] << ' ' << xyz[2];
    for (int c = 0; c < 3; ++c) ply << ' ' << unsigned(color(rgb[i], c));
    ply << '\n';
  }
  std::ofstream meta(prefix + ".json");
  meta << std::setprecision(9) << "{\n  \"frame_id\": \"" << frame.frame_id
       << "\",\n  \"timestamp_monotonic_ns\": \"" << frame.timestamp_monotonic_ns
       << "\",\n  \"width\": " << frame.width << ",\n  \"height\": " << frame.height
       << ",\n  \"focal_px\": " << frame.focal_px << ",\n  \"cx\": " << frame.cx
       << ",\n  \"cy\": " << frame.cy << ",\n  \"baseline_metres\": " << frame.baseline_metres
       << ",\n  \"mode_id\": " << frame.mode_id
       << ",\n  \"projection\": " << frame.projection
       << ",\n  \"fy\": " << frame.fy
       << ",\n  \"vertical_fov_deg\": " << frame.vertical_fov_deg
       << ",\n  \"disparity_format\": " << frame.disparity_format << "\n}\n";
  if (!f16 || !ppm || !ply || !meta) throw std::runtime_error("Cannot write output files");
  std::cout << "DISPARITY " << frame.width << 'x' << frame.height << " timestamp_ns="
            << frame.timestamp_monotonic_ns << " points=" << count << " prefix=" << prefix << '\n';
}
int main(int argc, char **argv) {
  try {
    const std::string action = argc > 1 ? argv[1] : "help";
    if (action == "help" || action == "--help") {
      std::cout << "cambold_example info | imu [seconds] | image FILE.h264 | depth PREFIX\n";
      return 0;
    }
    if (action != "info" && action != "imu" && action != "image" && action != "depth")
      throw std::runtime_error("Unknown action; use --help");
    if ((action == "image" || action == "depth") && argc != 3)
      throw std::runtime_error("A file path or output prefix is required");
    Device device;
    if (action == "info") {
      std::lock_guard<std::mutex> lock(device.state.mutex);
      const auto &c = device.state.config; const auto &s = device.state.stereo;
      std::cout << "Connected\nfps=" << c.frame_rate << " imu=" << c.imu_output_enabled << " frame_rates=";
      for (uint32_t i = 0; i < c.frame_rate_count; ++i) std::cout << device.state.rates[i] << ' ';
      std::cout << "\nstereo_flags=" << s.flags << " focal_px=" << s.focal_px << " message=" << s.message << '\n';
      for (uint32_t i = 0; i < s.mode_count; ++i)
        std::cout << "mode=" << device.state.modes[i].id << ' ' << device.state.modes[i].width << 'x' << device.state.modes[i].height << " model_type=" << device.state.modes[i].model_type << " projection=" << device.state.modes[i].projection << " max_fps=" << device.state.modes[i].max_fps << '\n';
    } else if (action == "image") save_h264(argv[2]);
    else if (action == "imu") read_imu(device, argc > 2 ? std::max(1, std::min(60, std::stoi(argv[2]))) : 5);
    else save_depth(device, argv[2]);
    return 0;
  } catch (const std::exception &e) { std::cerr << e.what() << '\n'; return 1; }
}
```

</details>

在 `my_camera_app` 目录中编译并运行示例。

```bash
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
./build/cambold_example.exe info
./build/cambold_example.exe imu 5
./build/cambold_example.exe image stereo.h264
./build/cambold_example.exe depth sample
```

| 命令参数 | 输出 |
| --- | --- |
| `info` | 在终端显示当前配置、可选帧率和深度模式 |
| `imu 5` | 采集 5 秒 IMU 数据，在终端显示采样结果 |
| `image stereo.h264` | 将一帧左右拼接的双目图像保存为 `stereo.h264` |
| `depth sample` | 生成视差图 `sample.f16`（FP16）、颜色图 `sample.ppm`、元数据文件 `sample.json`（尺寸、时间戳和几何参数）和彩色点云 `sample.ply` |

程序将文件写入当前目录。`depth` 需要有效的标定参数和深度模型，点云只保留距离为 0.03～10 m 的有效点。相机按深度模式限制帧率。退出时，程序会请求关闭本次启用的 IMU 上传和深度输出。

### 多设备枚举与打开示例

沿用[文件输出示例](#文件输出示例)的 `CMakeLists.txt`，用以下代码替换 `main.cpp` 并重新编译。程序列出已连接的相机，再按设备 ID 打开指定相机。

```cpp
#include "cb_sdk.h"
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <thread>
#include <vector>

int main(int argc, char **argv)
{
    if (argc > 2) {
        std::fprintf(stderr, "Usage: %s [device_id]\n", argv[0]);
        return 1;
    }

    size_t count = 0;
    int rc = cb_enumerate_devices(nullptr, &count);
    if (rc != 0 && rc != -ENOSPC) {
        std::fprintf(stderr, "Enumeration failed: %d\n", rc);
        return 1;
    }
    if (count == 0) {
        std::puts("No camera detected.");
        return argc == 1 ? 0 : 1;
    }

    std::vector<cb_device_desc> devices(count);
    for (auto &device : devices)
        device.struct_size = sizeof(device);
    rc = cb_enumerate_devices(devices.data(), &count);
    if (rc != 0) {
        std::fprintf(stderr, "Enumeration failed: %d; run again if devices changed.\n", rc);
        return 1;
    }
    for (size_t i = 0; i < count; ++i) {
        const auto &device = devices[i];
        std::printf("%s | serial=%s | id=%s\n",
                    device.product, device.serial, device.id);
    }
    if (argc == 1) {
        std::printf("Open a listed device: %s \"device_id\"\n", argv[0]);
        return 0;
    }

    cb_open_options options{};
    options.struct_size = sizeof(options);
    options.device_id = argv[1];
    cb_t *host = nullptr;
    rc = cb_open_ex(&options, &host);
    if (rc != 0) {
        std::fprintf(stderr, "Open failed: %d\n", rc);
        return 1;
    }

    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(10);
    while (!cb_connected(host) && std::chrono::steady_clock::now() < deadline)
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    if (!cb_connected(host)) {
        char error[512]{};
        cb_get_last_error(host, error, sizeof(error));
        std::fprintf(stderr, "Connection timed out: %s\n", error);
        cb_close(host);
        return 1;
    }

    std::printf("Connected: %s\n", options.device_id);
    // Query configuration or subscribe to data here, before closing the handle.
    cb_close(host);
    return 0;
}
```

先不带参数运行，再将输出中的完整 `id` 复制到第二条命令，保留引号：

```powershell
.\build\cambold_example.exe
.\build\cambold_example.exe "device_id"
```

插拔设备后，应用需重新枚举设备，按序列号识别相机，再用本次枚举返回的 ID 打开相机。

同时连接多台相机时，为每台相机分别创建 `cb_t` 句柄。需要图像时，用 `cb_video_open_ex()` 的 `host` 关联该相机的控制句柄，确保控制与视频来自同一设备。不同设备的时间戳分别属于各自的单调时钟。

## 调用约定

![SDK 连接与关闭流程](assets/images/sdk-lifecycle.webp)

应用先将选项结构体清零。对于带 `struct_size` 字段的结构体，将该字段设为 `sizeof(结构体变量)`。调用 `cb_open()` 或 `cb_open_ex()` 建立连接后，应用可查询设备能力、设置参数和订阅数据。应用需单独创建和关闭视频句柄。

SDK 断线后会自动重连并恢复位姿订阅。应用需清除旧帧号和时间戳缓存，重新查询设备能力，恢复其他订阅和输出设置。

应用调用 `cb_next_request_id()` 生成请求号。普通控制接口返回 `0` 时，SDK 已将请求加入队列。应用按请求号查询执行结果。

| 操作 | 结果来源 |
| --- | --- |
| 普通控制 | `CB_EVENT_RESULT` |
| SLAM | JSON 的 `state.last_result` 与实际状态 |
| 标定 | 状态 JSON 的 `ok` / `error` |

| 数据 | 内存与线程规则 |
| --- | --- |
| 事件 `payload`、`text` 及视频 `h264`、`jpeg` | SDK 管理这些缓冲区。应用如需保留数据，须在回调返回前复制 |
| getter 输出缓冲 | 应用分配、释放；各容量单位见对应接口 |
| SLAM JSON | SDK 分配，用 `cb_slam_free_json()` 释放 |
| 回调 | 不同回调可并发执行。应用线程负责耗时操作和关闭句柄 |

退出前，应用先停止读取线程，再关闭视频与控制句柄。SDK 在后台接收图像、IMU、深度和状态，getter 读取本地缓存。

大多数 `int` 函数在成功时返回 0，失败时返回负错误码。字符串 getter、布尔查询和字节读取函数的返回值见各接口说明。跨平台代码应使用错误码符号比较返回值。

| 返回值 | 含义 |
| --- | --- |
| `-EAGAIN` | 暂无数据，稍后重试 |
| `-ENOSPC` | 缓冲不足；仅按接口承诺读取回填尺寸 |
| `-EINVAL` | 参数或数据格式错误 |
| `-ENOTCONN` | 连接或功能握手未就绪 |
| `-EBUSY` | 功能冲突或正在占用 |
| `-ENOENT` | 缓存中尚无对应信息 |
| `-ENOTSUP` | 当前功能不支持 |
| `CB_STEREO_CALIBRATION_ERROR`（-2001） | 标定缺失或无效 |
| `CB_STEREO_MODEL_ERROR`（-2002） | 深度资源缺失或无效 |

以下接口的 `host` 均为 `cb_open()` 或 `cb_open_ex()` 返回的句柄；`capacity` / `size` 默认以字节计，元素容量另行注明。原型与结构体布局以配套 `include/cb_sdk.h` 为准。

## 连接与设备控制 API

### cb_sdk_version

```c
const char *cb_sdk_version(void);
```

该函数返回当前链接的 SDK 版本字符串。SDK 管理该字符串，应用无需释放。

### cb_sdk_version_numbers

```c
void cb_sdk_version_numbers(int *major, int *minor, int *patch);
```

该函数分别写入主版本号、次版本号和修订号。不需要的输出参数可传 `NULL`。调用 `cb_get_device_info()` 可查询固件协议版本。

### cb_enumerate_devices

```c
int cb_enumerate_devices(cb_device_desc *out_devices, size_t *inout_count);
```

枚举所选后端可发现的设备。先传 `out_devices=NULL` 查询数量；存在设备时返回 `-ENOSPC`，没有设备时返回 0 且数量为 0。分配数组并设置各元素的 `struct_size` 后再次调用，`inout_count` 输入容量、输出实际数量。容量不足时返回 `-ENOSPC` 并回填所需数量，设备插拔期间可重新枚举。

每项包含 `id`、`serial`、`product`、`location`、VID/PID、后端和接口标志。使用 `id` 定向打开，使用序列号识别物理设备。完整代码见[多设备示例](#多设备枚举与打开示例)。

### cb_open

```c
int cb_open(const cb_config *config, cb_t **out_host);
```

创建控制句柄并启动后台连接。传入已清零的 `cb_config`，按需设置回调；成功后将句柄写入 `out_host`。应用收到连接事件或确认 `cb_connected()` 返回非零后，再操作设备。多设备应用使用 `cb_open_ex()` 明确指定目标。

### cb_open_ex

```c
int cb_open_ex(const cb_open_options *options, cb_t **out_host);
```

将 `options` 清零并设置 `struct_size`，用 `device_id` 指定枚举得到的目标 ID；`callback` / `user` 设置事件回调。VID/PID 为零时使用默认设备标识。`flags` 与 `reserved` 保持为零。

成功返回 0 表示句柄已创建，后台仍需完成连接。未指定 ID 且发现多台设备时，连接会报告需要选择设备；用事件或 `cb_get_last_error()` 读取原因。切换相机时关闭旧视频与控制句柄，再为新 ID 创建句柄。

### cb_close

```c
void cb_close(cb_t *host);
```

该函数关闭并释放控制句柄。参数可传 `NULL`。关闭顺序见[调用约定](#调用约定)。

### cb_connected

```c
int cb_connected(const cb_t *host);
```

读取控制连接状态，已连接返回非零，否则为 0。SLAM 是否就绪需查看 SLAM 状态。

### cb_refresh_connection

```c
int cb_refresh_connection(cb_t *host);
```

非阻塞地重新探测连接与能力，握手结果通过连接事件确认。

### cb_next_request_id

```c
uint64_t cb_next_request_id(cb_t *host);
```

生成新的 uint64_t 请求号，用于关联异步结果。

### cb_get_control_port

```c
int cb_get_control_port(const cb_t *host, char *out, size_t capacity);
```

成功返回不含 NUL 的字符串字节数；USB 为 `bulk-control`，LOCAL 为 `local-control`。暂无通道为 `-ENOENT`，缓冲不足为 `-ENOSPC`。

### cb_get_debug_port

```c
int cb_get_debug_port(const cb_t *host, char *out, size_t capacity);
```

调试通道打开后读取逻辑名称：`bulk-debug` 或 `local-debug`。返回值与 `cb_get_control_port()` 相同。

### cb_get_device_name

```c
int cb_get_device_name(const cb_t *host, char *out, size_t capacity);
```

复制 UTF-8 产品名称，成功返回不含 NUL 的字节数。名称在连接时刷新、断线时清空；暂无名称为 `-ENOENT`，缓冲不足为 `-ENOSPC`。

### cb_get_device_id

```c
int cb_get_device_id(const cb_t *host, char *out, size_t capacity);
```

复制当前设备 ID；尚未连接时可返回创建句柄时指定的 ID。成功返回不含 NUL 的字节数，暂无 ID 返回 `-ENOENT`，缓冲不足返回 `-ENOSPC`。该接口读取缓存。

### cb_get_device_serial

```c
int cb_get_device_serial(const cb_t *host, char *out, size_t capacity);
```

复制所连设备的序列号，成功返回不含 NUL 的字节数；暂无序列号返回 `-ENOENT`，缓冲不足返回 `-ENOSPC`。序列号可用于区分同型号的多台相机。

### cb_get_device_info

```c
int cb_get_device_info(const cb_t *host, cb_device_info *out_info);
```

将输出结构体清零并设置 `struct_size` 后调用，成功返回 0。读取缓存中的设备 ID、序列号、产品名、板卡名、后端、协议版本、能力位、IMU 采样率、视频尺寸和默认帧率。握手前部分字段可能未填入；连接后按 `capabilities` 判断可用功能，能力常量定义于 `cb_protocol.h`。

相机支持 `CB_CAP_OTA_VERSION` 时，`ota_version` 返回上次成功安装的 OTA 包版本。相机没有升级记录或不支持版本查询时，该字段为空字符串。

### cb_request_metrics

```c
int cb_request_metrics(cb_t *host, uint64_t request_id);
```

请求系统指标，结果通过 `CB_EVENT_METRICS` 返回。设备也会随低频心跳主动上报指标。

### cb_get_metrics_json

```c
int cb_get_metrics_json(const cb_t *host, char *out, size_t capacity);
```

复制最新系统指标缓存，成功返回不含 NUL 的 JSON 字节数；暂无状态为 `-ENOENT`，缓冲不足为 `-ENOSPC`。缺失字段按空值处理。

### cb_get_last_error

```c
int cb_get_last_error(const cb_t *host, char *out, size_t capacity);
```

复制最近错误，按容量截断并补 NUL，返回已复制字节数；无错误时可为空字符串。单次控制请求的结果通过对应请求事件确认。

### cb_request_device_config

```c
int cb_request_device_config(cb_t *host, uint64_t request_id);
```

请求配置及可选帧率，通过 `CB_EVENT_DEVICE_CONFIG` 返回；握手后也会自动上报。

### cb_decode_device_config

```c
int cb_decode_device_config(const uint8_t *payload, size_t payload_size, cb_device_config *out_config);
```

解码配置事件，成功填充输出；按 `valid_flags` 和 `frame_rate_count` 读取有效字段。

### cb_decode_frame_rates

```c
int cb_decode_frame_rates(const uint8_t *, size_t, uint32_t *rates, size_t *count);
```

从 `CB_EVENT_DEVICE_CONFIG` 的 payload 读取支持的帧率。`count` 输入数组容量，输出实际数量；数组为空或容量不足时返回 `-ENOSPC` 并回填所需数量。

### cb_set_imu_output

```c
int cb_set_imu_output(cb_t *host, int enable, uint64_t request_id);
```

`enable` 控制当前连接的 IMU 数据上传。`0` 表示关闭，非零值表示开启。相机开机时默认关闭上传。稠密重建期间，USB 连接的开启请求返回 `-EBUSY`，LOCAL 连接仍可接收 IMU 数据。

### cb_set_frame_rate

```c
int cb_set_frame_rate(cb_t *host, uint32_t fps, uint64_t request_id);
```

应用从相机支持的帧率列表中选择 `fps`。相机保存该设置，所有连接共用同一帧率。深度计算或 SLAM 运行期间，相机会限制可选帧率。

## 图像与 IMU

SDK 默认通过视频回调逐帧传递 H.264 数据。每帧都可以独立解码。`width` 和 `height` 表示拼接图像的总宽度和高度。解码后，应用沿图像中线将左右两幅图像分开。

```c
static void on_image(const cb_video_frame *f, void *user)
{
    /* 从 f->h264 复制 f->h264_size 字节，交给应用线程解码。 */
}

cb_video_t *video = NULL;
cb_video_config config = {0};
config.callback = on_image;
char error[256] = {0};
int rc = cb_video_open(&config, &video);
if (rc == 0) rc = cb_video_start(video, error, sizeof(error));
/* 结束时在应用线程调用 cb_video_close(video)。 */
```

应用在 `cb_config.callback` 中注册事件回调，连接相机后调用 `cb_set_imu_output()` 开启 IMU 上传。回调收到 `CB_EVENT_IMU_BATCH` 事件时，调用 `cb_decode_imu_batch()` 解析样本。

图像、IMU、深度和位姿的时间戳均来自**板端单调时钟，单位为纳秒**。图像时间对应左目曝光中点，深度保留源图像时间。应用使用时间戳关联不同数据流；相机重启后，单调时钟重新开始计时。接入 ROS 时，应用需建立设备单调时钟与 ROS 时钟的映射。

### cb_video_open

```c
int cb_video_open(const cb_video_config *config, cb_video_t **out_uvc);
```

该函数创建视频句柄。`config` 可传 `NULL`。创建成功后，调用 `cb_video_start()` 启动采集。

### cb_video_open_ex

```c
int cb_video_open_ex(const cb_video_open_options *options, cb_video_t **out_uvc);
```

应用先将 `options` 清零并设置 `struct_size`，再通过 `host` 或 `device_id` 指定相机。两者同时指定时，SDK 优先使用 `device_id`。`callback` 和 `user` 分别指定视频回调及其用户数据。`preferred_width` 和 `preferred_height` 指定期望的视频尺寸，设为 `0` 时由 SDK 选择。创建句柄后，调用 `cb_video_start()` 启动采集。

兼容 MJPEG 相机时，将 `options.flags` 设为 `CB_VIDEO_ALLOW_MJPEG`。SDK 优先选择 H.264。相机输出 MJPEG 时，回调通过 `jpeg` 和 `jpeg_size` 提供图像数据，此时 `h264` 为 `NULL`。

### cb_video_start

```c
int cb_video_start(cb_video_t *uvc, char *error, size_t error_capacity);
```

SDK 启动视频采集，成功时返回 `0`，失败时返回负错误码。`error` 接收错误信息，`error_capacity` 指定缓冲区的字节数。只需错误码时，这两个参数分别传 `NULL` 和 `0`。

### cb_video_stop

```c
void cb_video_stop(cb_video_t *uvc);
```

该函数停止采集并保留视频句柄。应用可调用 `cb_video_start()` 恢复采集。`uvc` 可传 `NULL`。

### cb_video_close

```c
void cb_video_close(cb_video_t *uvc);
```

该函数停止采集并释放视频句柄。`uvc` 可传 `NULL`。

### cb_video_running

```c
int cb_video_running(const cb_video_t *uvc);
```

视频会话运行时返回 1，否则为 0，NULL 返回 0。

### cb_decode_imu_batch

```c
int cb_decode_imu_batch(const uint8_t *payload, size_t payload_size, cb_imu_sample *out_samples, size_t *inout_sample_count);
```

调用前，将 `*inout_sample_count` 设为 `out_samples` 的元素容量。解码成功后，SDK 将实际样本数写回该参数。数组为空或容量不足时，函数返回 `-ENOSPC` 并写回所需容量。应用需在回调返回前扩容并重新解码。数据格式无效时，函数返回 `-EINVAL`。

### cb_decode_frame_meta

```c
int cb_decode_frame_meta(const uint8_t *payload, size_t payload_size, cb_frame_meta *out_frames, size_t *inout_frame_count);
```

该函数批量解码图像元数据。调用前，将 `*inout_frame_count` 设为 `out_frames` 的元素容量。解码成功后，SDK 写回实际帧数。数组为空或容量不足时，函数返回 `-ENOSPC` 并写回所需容量。应用可通过 `sequence` 将元数据与视频帧配对。

## 双目校正图

应用可以直接读取同步的左右校正图，无需开启深度计算或 UVC 视频。连接相机后，先调用 `cb_get_device_info()`，确认 `capabilities` 包含 `CB_CAP_RECTIFIED_STEREO`。

### cb_set_rectified_stereo

```c
int cb_set_rectified_stereo(cb_t *host, enum cb_rectified_format format, uint64_t request_id);
```

该函数设置左右图像的输出格式。函数返回 `0` 后，等待与 `request_id` 匹配的 `CB_EVENT_RESULT`。确认 `result` 为 `0` 后，再按新格式读取图像。格式无效时函数返回 `-EINVAL`，设备不支持时返回 `-ENOTSUP`。

| `format` | 输出 |
| --- | --- |
| `CB_RECTIFIED_GRAY8` | 8 位灰度，每个像素占 1 字节 |
| `CB_RECTIFIED_RGB24` | 每个像素占 3 字节，依次为 R、G、B |
| `CB_RECTIFIED_OFF` | 停止输出双目校正图 |

### cb_get_rectified_stereo

```c
int cb_get_rectified_stereo(cb_t *host, uint64_t after_id, cb_rectified_stereo *info,
                            uint8_t *left, size_t left_capacity,
                            uint8_t *right, size_t right_capacity);
```

该函数将最新一对完整图像复制到两个互不重叠的缓冲区。`info` 必须指向有效的 `cb_rectified_stereo` 结构体。首次读取、重连或重新启动图像流时，将 `after_id` 设为 `0`。

| 返回值 | 应用操作 |
| --- | --- |
| `0` | 处理左右图像。下次读取时将 `after_id` 设为本次的 `info->frame_id` |
| `-EAGAIN` | 暂无更新的图像对，稍后重试 |
| `-ENOSPC` | 任一缓冲区为空或容量不足。SDK 填写 `info`，两幅图像都不会复制。为左右图各分配 `info->eye_bytes` 字节，保持原来的 `after_id` 重试 |
| `-EINVAL` | 检查句柄、`info` 和两块缓冲区的地址范围 |

首次调用可将 `left` 和 `right` 都设为 `NULL`，两个容量都设为 `0`。等相机输出图像后，按 `-ENOSPC` 返回的尺寸分配内存。完整示例见 `examples/camera.c`。

### cb_decode_rectified_stereo

```c
int cb_decode_rectified_stereo(const uint8_t *payload, size_t size, cb_rectified_stereo *info,
                               const uint8_t **left, const uint8_t **right);
```

在 `CB_EVENT_RECTIFIED_STEREO` 回调中，传入事件的 `payload` 和 `payload_size`。函数成功时返回 `0`，填写 `info`，并将左右图像的只读地址写入 `*left` 和 `*right`。只读取元数据时，最后两个参数均可传 `NULL`。数据格式无效时返回 `-EINVAL`。

图像指针仅在回调期间有效。应用如需在其他线程处理图像，应在回调返回前复制每幅图的 `info->eye_bytes` 字节。

### 双目校正图的帧信息

| `cb_rectified_stereo` 字段 | 含义 |
| --- | --- |
| `frame_id`、`timestamp_monotonic_ns` | 图像对的帧号独立于 UVC 序号。时间戳对应左目曝光中点，与 IMU 共用单调时钟，单位为纳秒 |
| `format`、`width`、`height` | 输出格式和单幅图像的宽、高，尺寸单位为像素 |
| `stride`、`eye_bytes` | 每行的字节数和单幅图像的总字节数 |
| `generation`、`projection` | 校正配置版本。投影值 `0` 表示针孔投影，`1` 表示绕 X 轴的圆柱投影 |
| `fx`、`fy`、`cx`、`cy`、`baseline_m`、`vertical_fov` | 投影参数、基线长度（米）和垂直视场角（度）。针孔投影的视场角字段为 `0` |
| `body_from_left`、`body_from_right` | 从左右校正相机坐标系到 IMU 坐标系的 4 × 4 变换矩阵，按行存储，平移单位为米 |

## 深度 API

先查询深度状态，通过 `cb_decode_stereo_modes()` 读取设备支持的档位。按精度、分辨率和帧率选择 `mode_id`，停止 SLAM 并关闭深度后修改几何参数，等待确认再开启。模式及帧率规则见[第一章](chapter-1.md#深度与点云)。

应用可通过配对 getter 一次获取同帧的 **FP16 视差**和 **RGB565 校正左图**：

```cpp
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <vector>
#include "cb_sdk.h"

cb_disparity meta{};
std::vector<uint16_t> disparity, color;
uint64_t last_id = 0; // 应用保留此值，重连时清零
int rc = cb_get_disparity(camera, last_id, &meta,
    disparity.data(), disparity.size(), color.data(), color.size());
if (rc == -ENOSPC) {
    const size_t pixels = size_t(meta.width) * meta.height;
    disparity.resize(pixels); color.resize(pixels);
    rc = cb_get_disparity(camera, last_id, &meta,
        disparity.data(), disparity.size(), color.data(), color.size());
}
if (rc == 0) {
    last_id = meta.frame_id;
    for (uint32_t v = 0; v < meta.height; ++v) {
        for (uint32_t u = 0; u < meta.width; ++u) {
            size_t i = size_t(v) * meta.width + u;
            float d = cb_fp16_to_float(disparity[i]), xyz[3];
            if (!std::isfinite(d) || d <= 0 ||
                cb_disparity_to_point(&meta, float(u), float(v), d, xyz) != 0)
                continue;
            uint16_t c = color[i];
            uint8_t r = uint8_t(((c >> 11) & 31) * 255 / 31);
            uint8_t g = uint8_t(((c >> 5) & 63) * 255 / 63);
            uint8_t b = uint8_t((c & 31) * 255 / 31);
            // xyz：米；r/g/b：对应像素颜色。
        }
    }
} // -EAGAIN 时稍后再取；-ENOSPC 时扩容后重试。
```

### cb_request_stereo_status

```c
int cb_request_stereo_status(cb_t *, uint64_t request_id);
```

查询功能可用性、当前参数和模式表，通过 `CB_EVENT_STEREO_STATUS` 返回。

### cb_decode_stereo_status

```c
int cb_decode_stereo_status(const uint8_t *, size_t, cb_stereo_status *);
```

解码深度状态；用 `flags`、`error` 和 `message` 判断可用性。

### cb_decode_stereo_modes

```c
int cb_decode_stereo_modes(const uint8_t *, size_t, cb_stereo_mode *modes, size_t *count);
```

从 `CB_EVENT_STEREO_STATUS` 的 payload 读取模式数组。`count` 输入数组容量，成功后输出实际数量；数组为空或容量不足时返回 `-ENOSPC` 并回填所需数量。按 `model_type`、宽高和 `max_fps` 区分档位，向配置接口传入设备返回的 `id`。

### cb_set_disparity_enabled

```c
int cb_set_disparity_enabled(cb_t *, int enable, uint64_t request_id);
```

`enable` 非零时订阅深度，为 0 时关闭。应用通过请求结果与深度状态确认生效。开启时会按档位上限调整并保存帧率。

### cb_set_disparity_filter_enabled

```c
int cb_set_disparity_filter_enabled(cb_t *, int enable, uint64_t request_id);
```

非零时开启右目可见性与遮挡过滤，为 0 时关闭。支持运行中切换，不写入 EEPROM；开机默认开启。通过 `CB_EVENT_RESULT` 确认请求结果，并检查深度状态中的 `CB_STEREO_FILTER_SUPPORTED` 和 `CB_STEREO_FILTER_ENABLED`。

### cb_set_disparity_config

```c
int cb_set_disparity_config(cb_t *, uint32_t mode_id, float focal_px, uint64_t request_id);
```

选择水平针孔模式；`mode_id` 来自模式表，`focal_px` 为有限正数。

### cb_set_disparity_config_ex

```c
int cb_set_disparity_config_ex(cb_t *, uint32_t mode_id, float focal_px, uint32_t projection, float vertical_fov_deg, uint64_t request_id);
```

设置投影及模式；`projection` 为 0 针孔或 1 圆柱，`focal_px` 为有限正数，`vertical_fov_deg` 为有限值 30～180°，模式须与投影匹配。

### cb_set_disparity_config_with_cy

```c
int cb_set_disparity_config_with_cy(cb_t *, uint32_t mode_id, float focal_px,
                                   uint32_t projection, float vertical_fov_deg,
                                   float cy, uint64_t request_id);
```

设置水平针孔模式的纵向光心 `cy`，`projection` 传 `CB_PERSPECTIVE`。`cy` 为有限像素坐标，向下为正，可位于图像范围之外；增大可减少下方场景范围。未显式指定光心的配置接口将光心恢复到输出中心。竖直圆柱模式的自定义光心使用下节的 `with_cx` 接口。

### cb_set_disparity_config_with_cx

```c
int cb_set_disparity_config_with_cx(cb_t *, uint32_t mode_id, float focal_px,
                                   uint32_t projection, float vertical_fov_deg,
                                   float cx, uint64_t request_id);
```

设置竖直圆柱模式的水平光心 `cx`，`projection` 传 `CB_CYLINDRICAL`。`cx` 为显示旋转前输出网格中的有限像素坐标；纵向光心保持 `(output_height - 1) / 2`，纵向角度比例由 `vertical_fov_deg` 决定。修改前停止 SLAM 并关闭深度，通过请求结果和状态确认生效。

### cb_set_disparity_config_v2

```c
int cb_set_disparity_config_v2(cb_t *, const cb_disparity_config *config,
                               uint64_t request_id);
```

清零配置并设置 `struct_size`，用 `field_mask` 指定要修改的字段。支持 `CB_DISPARITY_CFG_MODE`、`FOCAL`、`PROJECTION`、`VERTICAL_FOV`、`CY`、`CX`（均带 `CB_DISPARITY_CFG_` 前缀）；未选字段沿用设备设置。模式 ID 从设备模式表读取，焦距与光心使用输出像素单位。

停止 SLAM 并关闭深度后配置。设备支持 `CB_CAP_EXTENSIBLE_STEREO_CONFIG` 时可按字段更新；旧固件回退为旧配置请求，需要提供该请求要求的完整字段，不支持的组合返回 `-ENOTSUP`。返回 0 表示排队成功，通过 `CB_EVENT_RESULT` 与 `CB_EVENT_STEREO_STATUS` 确认应用结果。视差过滤使用独立的 `cb_set_disparity_filter_enabled()`。

### cb_get_disparity

```c
int cb_get_disparity(cb_t *, uint64_t after_id, cb_disparity *, uint16_t *disparity, size_t disparity_capacity, uint16_t *rgb565, size_t rgb565_capacity);
```

复制最新完整配对帧。两个 capacity 均为 uint16_t 元素数，输出本机字节序；`after_id=0` 接受最新帧，否则要求更新帧。无更新为 `-EAGAIN`；任一平面为空或过小为 `-ENOSPC`，回填元数据且两平面均不复制。重连时重置 after_id。

### cb_decode_disparity

```c
int cb_decode_disparity(const uint8_t *, size_t, cb_disparity *, const uint8_t **disparity_le, const uint8_t **rgb565_le);
```

解码事件并借用两个小端 16 位平面的字节指针，可传 NULL 忽略某平面。指针随 payload 失效；按字节拼接 16 位值，避免未对齐访问。

### cb_fp16_to_float

```c
float cb_fp16_to_float(uint16_t bits);
```

将 binary16 位模式转为 float，包括 NaN 和无穷大；视差须过滤非有限值与非正值。

### cb_disparity_to_point

```c
int cb_disparity_to_point(const cb_disparity *, float u, float v, float disparity_px, float xyz[3]);
```

按投影将像素坐标 u/v 和视差转换为校正左目光学坐标 XYZ，单位为米。调用前确认像素位于帧内；参数或结果无效时返回 `-EINVAL`。

## SLAM API

同一时刻只有一个连接能控制 SLAM。所有连接共用相机的帧率和几何参数。

SLAM 通道就绪后，应用调用 `cb_slam_start()` 启动任务。以下示例新建地图 `office_1` 并关闭稠密重建。

```c
cb_slam_options options = {0};
options.map_name = "office_1";
options.map_mode = CB_SLAM_NEW;
options.dense_reconstruction = 0;
int rc = cb_slam_start(camera, &options);
/* 通过 JSON 确认运行状态，结束时 cb_slam_stop(camera)。 */
```

### 位姿与增量地图

SLAM 完成初始化后，默认以 **200 Hz** 输出位姿。加载已有地图时，相机在重定位成功后开始输出地图坐标系下的位姿。`state.capabilities` 包含 `multi_client_pose` 时，最多 4 个 LOCAL 连接和 1 个 USB 连接可同时接收位姿。

应用可[注册回调](#cb_slam_set_pose_callback)连续接收位姿，也可[读取最新位姿](#cb_slam_get_pose)。记录轨迹时，若 `run_id` 或 `epoch` 发生变化，应用需新建轨迹段。

应用订阅地图后，按 `map_delta.updates` 的顺序处理本批更新，再绘制地图。

| `map_delta` 操作 | 应用处理 |
| --- | --- |
| `reset` | 先清空旧显示 |
| `upsert` | 按 `id` 新增或更新关键帧；含 `p`、`q`，`clouds` 仅包含本次变化的点云图层 |
| `pose` | 更新 `id` 对应的 `p` / `q`，同时应用于该关键帧的两层点云 |
| `erase` | 删除对应关键帧及其两层点云 |

`clouds.dense` 和 `clouds.sparse` 分别保存稠密点云和稀疏点云。每层的 `count` 表示点数，`xyzrgb16` 保存 Base64 编码的点数据。解码后，每个点占 16 字节，依次为三个小端 `float32` 坐标、RGB888 颜色和一个填充字节。应用根据关键帧位姿，将点从该关键帧的 IMU 坐标系变换到地图坐标系。

某层的 `count` 为 `0` 时，应用清空该层。更新中省略的图层保留原数据。仅含 `id`、`p` 和 `q` 的更新只创建关键帧或修改其位姿。

### cb_slam_start

```c
int cb_slam_start(cb_t *, const cb_slam_options *);
```

`options` 指定地图名称、初始模式和稠密重建开关。`map_mode` 可选 `CB_SLAM_NEW`（新建地图）、`CB_SLAM_RESUME`（继续建图）或 `CB_SLAM_LOCALIZATION`（纯定位）。运行期间地图名称保持不变。加载已有地图时，相机恢复地图记录的几何参数。通道尚未就绪时，函数返回 `-ENOTCONN`。

### cb_slam_start_with_hfnet

```c
int cb_slam_start_with_hfnet(cb_t *host, const cb_slam_options *options, int use_hfnet);
```

选择本次 SLAM 运行的特征提取和跟踪方式。`options` 的用法见 [cb_slam_start](#cb_slam_start)。

| `use_hfnet` | 启动方式 |
| --- | --- |
| `1` | 使用默认的神经网络特征，与 `cb_slam_start()` 相同 |
| `0` | 在 CPU 上使用 FAST 角点、LK 光流和 ORB 词袋。稠密重建仍可使用 NPU |

应用只能在启动时选择该模式。继续建图或纯定位时，请沿用创建地图时的设置。选择 `0` 前，检查 `state.capabilities` 是否包含 `start_fast_orb`。设备不支持该模式时，函数返回 `-ENOTSUP`。传入其他模式值时，函数返回 `-EINVAL`。函数返回 `0` 后，通过 `state.last_result` 和运行状态确认启动结果。

### cb_slam_stop

```c
int cb_slam_stop(cb_t *);
```

应用调用该函数请求停止 SLAM。若本次运行更新了地图，等待 `map_saved` 变为真后再操作地图文件。全程使用纯定位模式时，原地图保持不变。

### cb_slam_save_map

```c
int cb_slam_save_map(cb_t *);
```

当 `state.capabilities` 包含 `runtime_map_save`，地图已有关键帧且 `state.map_pending_save` 为真时，应用可调用该函数保存地图。暂停后端或切换到纯定位后，应用仍可保存之前的建图结果。

保存期间，建图后端短暂暂停接收新帧，VIO 继续跟踪。地图名称、运行模式、`run_id` 和 `epoch` 保持不变。

函数返回 `0` 表示请求已入队。应用调用 `cb_slam_get_json()` 查询 `state.map_saving` 和 `state.last_result`。本次 `SAVE_MAP` 的 `status` 为 `completed`，或 `state.map_save_count` 较请求前增加，均表示保存成功。

相机首次保存后会刷新地图列表，后续保存会更新同一文件。地图再次变化时，`map_pending_save` 变为真，`map_saved` 变为假。正常停止时，相机会保存剩余更新。

| 操作结果 | 含义与处理 |
| --- | --- |
| `MAP_EMPTY` | 地图中还没有关键帧 |
| `NOT_READY` | SLAM 尚未运行，或加载地图后尚未建图 |
| `MAP_SAVE_FAILED` | 检查相机存储状态。若 SLAM 仍在运行且有待保存的更新，可重新提交请求 |

### cb_slam_set_map_mode

```c
int cb_slam_set_map_mode(cb_t *, uint32_t map_mode);
```

确认 `state.capabilities` 包含 `runtime_map_mode`。运行中传 `CB_SLAM_LOCALIZATION` 冻结地图，传 `CB_SLAM_RESUME` 恢复建图。新地图需先生成关键帧。未对齐的已有地图会等待重定位，成功后直接写入原数据库。返回 0 表示命令已入队，传 `CB_SLAM_NEW` 或其他无效值返回 `-EINVAL`。

检查 `state.last_result` 的操作结果。等待 `map_mode_pending` 清除并核对 `map_mode` 为 `localization` 或 `resume`。切换保留 `run_id` 和 `epoch`。若 `map_pending_save` 为真，停止时保留切换前的建图结果。

### cb_slam_set_processing

```c
int cb_slam_set_processing(cb_t *, int backend_enabled, int dense_reconstruction);
```

空闲时，该函数设置默认值。运行时，应用通过以下参数组合切换处理方式。

| `backend_enabled` | `dense_reconstruction` | 相机行为 |
| --- | --- | --- |
| 0 | 0 | 暂停建图后端，前端继续跟踪 |
| 1 | 0 | 稀疏建图 |
| 1 | 1 | 稠密建图 |

切换时，相机保留前端状态和已有地图。重新开启后端后，相机只处理新帧。应用需等待 `state.processing_options_pending` 变为假，核对 `state.backend_enabled` 和 `state.dense_reconstruction` 后再提交下一次请求。

### cb_slam_set_elevator

```c
int cb_slam_set_elevator(cb_t *, int enabled);
```

非零开启电梯运动估计，零关闭，默认关闭。应用可在空闲或运行中调用，通过 `state.elevator_enabled`、`elevator_options_pending` 和操作完成结果确认生效。

### cb_slam_refresh_maps

```c
int cb_slam_refresh_maps(cb_t *);
```

请求刷新地图目录，列表通过 JSON 的 `map_catalog` 读取。

### cb_slam_subscribe

```c
int cb_slam_subscribe(cb_t *, int preview, int map);
```

`preview` / `map` 非零时分别订阅跟踪图 / 地图。此接口控制数据接收，SLAM 保持运行。

### cb_slam_imu_upload_blocked

```c
int cb_slam_imu_upload_blocked(cb_t *);
```

函数返回 `1` 表示相机暂停上传 IMU 数据，返回 `0` 表示允许上传，负值表示调用失败。LOCAL 连接始终返回 `0`。USB 连接解除限制后，应用需调用 `cb_set_imu_output()` 重新开启上传。

### cb_slam_set_pose_callback

```c
typedef void (*cb_slam_pose_callback)(const cb_slam_pose *pose, void *user);
int cb_slam_set_pose_callback(cb_t *, cb_slam_pose_callback callback, void *user);
```

每个句柄可注册一个位姿回调。注册成功后，函数返回 `0`，SDK 自动订阅位姿。只接收位姿的应用无需调用 `cb_slam_start()` 或 `cb_slam_subscribe()`。

SLAM 接收线程每收到一个新的有效位姿，就按接收顺序将该位姿和注册时指定的 `user` 传给回调函数。`pose` 指针仅在回调执行期间有效。异步处理时，先复制 `*pose`，再交给应用线程处理。阻塞操作和 `cb_close()` 应在应用线程执行。

将 `callback` 设为 `NULL` 可注销回调。应用线程替换或注销回调时，函数会等待当前回调执行完毕。回调也可自行注销。注销后，应用仍可调用 `cb_slam_get_pose()` 读取位姿缓存。

### cb_slam_get_pose

```c
int cb_slam_get_pose(cb_t *, cb_slam_pose *);
```

该函数将最新的有效位姿复制到应用提供的结构体中，并保留缓存。应用轮询时，可比较 `timestamp_monotonic_ns` 判断位姿是否更新。尚无有效位姿或连接断开时，函数返回 `-EAGAIN`。

### cb_slam_get_json

```c
int cb_slam_get_json(cb_t *, char **out_json);
```

SDK 返回以 NUL 结尾的 UTF-8 状态快照，并保留待处理的图像和地图增量。`state`、`pose`、`map_catalog` 和 `descriptors` 分别表示运行状态、位姿、地图目录和字段说明。JavaScript 应用可用字符串或 `BigInt` 保存 64 位标识和时间戳。

### cb_slam_poll_json

```c
int cb_slam_poll_json(cb_t *, char **out_json);
```

该函数返回状态 JSON，并取出待处理的图像和地图增量。每个句柄由一个线程负责读取增量。其他线程可调用 `cb_slam_get_json()` 查询状态。

### cb_slam_free_json

```c
void cb_slam_free_json(char *);
```

应用调用该函数释放 `cb_slam_get_json()` 或 `cb_slam_poll_json()` 返回的字符串。每个指针只释放一次。参数可传 `NULL`。

### cb_slam_clear_view

```c
int cb_slam_clear_view(cb_t *);
```

清理本机 SDK 显示缓存，保留算法运行状态和板端地图。重新订阅并同步后可恢复显示。

## 标定 API

标定操作步骤见[第一章](chapter-1.md#相机标定)。应用应先查询当前状态，确认空闲后再启动任务。

### cb_calibration_command

```c
int cb_calibration_command(cb_t *host, enum cb_calibration_action action,
                           const cb_calibration_options *options,
                           uint64_t request_id);
```

通过 `action` 选择[标定操作](#标定操作与报告)。`CB_CALIBRATION_START_CAMERA` 使用 Triple Sphere 模型和 AprilGrid 标定板，必须传入 `options`。默认限制为 2～587 个标签，黑框边长大于 0 且不超过 2 米，间距比为 0～2。相机提供 `calibration_targets` 时，按其中的限制填写。其他操作可将 `options` 设为 `NULL`。如需选择相机模型或使用 ChArUco，请调用下方的 `cb_calibration_start_camera()`。

### cb_calibration_start_camera

```c
int cb_calibration_start_camera(cb_t *host, const cb_camera_calibration_options *options,
                                uint64_t request_id);
```

该函数启动相机与 IMU 的联合采集。先确认相机已有有效的 IMU 噪声参数，发送 `CB_CALIBRATION_ENTER` 并等待相机进入标定模式。将 `cb_camera_calibration_options` 清零，设置 `options.struct_size = sizeof(options)`，再根据标定板填写以下字段。

| 字段 | 填写方法 |
| --- | --- |
| `camera_model`、`camera_model_id` | `camera_model` 可选 `CB_CALIBRATION_TRIPLE_SPHERE` 或 `CB_CALIBRATION_KB4`。若填写 `camera_model_id`，SDK 优先使用该字符串。可选 ID 见标定状态中的 `camera_models` |
| `target_type` | 选择 `CB_TARGET_APRILGRID` 或 `CB_TARGET_CHARUCO`。`CB_TARGET_CHESSBOARD` 仅用于极线校验 |
| `rows`、`cols` | AprilGrid 填标签行列数。ChArUco 填包含外圈在内的全部方格行列数 |
| `size_metres` | AprilGrid 填单个标签黑框的外边长，ChArUco 填单个方格的边长，单位均为米 |
| `tag_spacing` | 仅用于 AprilGrid，填写相邻标签间隙与黑框边长的比值 |
| `charuco_layout` | 左上角为黑格时选 `CB_CHARUCO_TOP_LEFT_BLACK`，为标记时选 `CB_CHARUCO_TOP_LEFT_MARKER`。列数为偶数时还可选 `CB_CHARUCO_AUTO` |
| `charuco_dictionary` | 从标定状态的 `charuco_dictionaries` 中选择字典名称。留空时使用相机默认字典 |

使用 KB4 或 ChArUco 前，确认设备支持 `CB_CAP_KB4_CHARUCO`。调用 `cb_get_calibration_status()` 可读取设备支持的模型、字典和 `calibration_targets` 中的尺寸限制。以下示例使用 6 行 6 列的 AprilGrid 标定板，标签黑框边长为 35.2 毫米。

```c
cb_camera_calibration_options options = {0};
options.struct_size = sizeof(options);
options.camera_model = CB_CALIBRATION_TRIPLE_SPHERE;
options.target_type = CB_TARGET_APRILGRID;
options.rows = 6;
options.cols = 6;
options.size_metres = 0.0352;
options.tag_spacing = 0.3;
uint64_t request_id = cb_next_request_id(host);
int rc = cb_calibration_start_camera(host, &options, request_id);
```

函数返回 `0` 后，在 `CB_EVENT_CALIBRATION_STATUS` 中按 `request_id` 匹配回复，检查 JSON 的 `ok` 和 `error`。返回 `-EAGAIN` 时，等待设备更新标定状态后重试。返回 `-ENOTSUP` 时，检查设备支持的选项。返回 `-EINVAL` 时，检查结构体大小、标定板参数和布局。

### cb_get_calibration_status

```c
int cb_get_calibration_status(cb_t *host, char *json, size_t capacity);
```

复制 NUL 结尾状态 JSON，成功返回 0，不返回长度或所需容量；不足为 `-ENOSPC`。只读缓存，初始值可为 `{}`，报告分片不替换状态缓存。

### cb_get_calibration_preview

```c
int cb_get_calibration_preview(cb_t *host, uint64_t after_sequence,
                               cb_calibration_preview *info,
                               uint8_t *jpeg, size_t *jpeg_size);
```

jpeg_size 输入字节容量，成功回填元数据与实际长度；无新帧为 `-EAGAIN`，缓冲不足为 `-ENOSPC` 并回填所需大小。扩容重试时也可能到达更大帧，只有成功复制后才推进 after_sequence，首次或重连传 0。

### cb_request_calibration_report

```c
int cb_request_calibration_report(cb_t *host,
                                  enum cb_calibration_report_kind kind,
                                  uint32_t revision, uint32_t offset,
                                  uint64_t request_id);
```

按报告类型、revision 与 offset 异步读取分片，通过匹配请求号的状态事件接收。报告会持久保存；仅保留旧 YAML 的设备可读取当前参数。分片重组方法见[标定操作与报告](#标定操作与报告)。

### 标定操作与报告

| `cb_calibration_action` | 值 | 用途 |
| --- | --- | --- |
| `CB_CALIBRATION_STATUS_QUERY` | 0 | 查询状态 |
| `CB_CALIBRATION_ENTER` | 1 | 停止 SLAM 与录制后进入标定模式 |
| `CB_CALIBRATION_START_IMU` | 2 | 静态采集 |
| `CB_CALIBRATION_START_CAMERA` | 3 | 使用已有有效 IMU 噪声参数，开始联合采集 |
| `CB_CALIBRATION_SOLVE` | 4 | 求解；静态任务需 7,200 秒连续静置 |
| `CB_CALIBRATION_CANCEL` | 5 | 取消采集或求解，写入回读阶段除外 |
| `CB_CALIBRATION_LEAVE` | 6 | 任务结束或取消后退出 |

标定状态 JSON 为 `version: 1`，包含 `active`、`task`、`phase`、`step`、`error` / `warning`、观测数和进度。状态事件也承载报告分片，应用通过 JSON 中的 `ok` / `error` 判断请求结果。

普通模式支持读取以下报告：

| 类型 | 值 | 内容 |
| --- | --- | --- |
| `CB_CALIBRATION_REPORT_CURRENT` | 0 | 当前参数 |
| `CB_CALIBRATION_REPORT_JOINT` | 1 | 联合报告 |
| `CB_CALIBRATION_REPORT_IMU` | 2 | 静态报告 |

上述三类报告当前均使用 `version: 1`。状态中的 `warning` 可与成功保存结果同时出现，应用应展示提示，并结合 `phase`、`ok` / `error` 判断任务和请求状态。Viewer 中的操作及报告查看方法见[第一章](chapter-1.md#相机标定)。

首次传 `revision=0, offset=0`。匹配请求号的状态事件含 `report_chunk:{kind,revision,offset,total,data}`，每片最多 8,192 字节，报告最多 2 MiB。先解码 JSON 转义，再按 ASCII 字节追加 `data`；后续请求沿用 revision，以已收字节数为 offset，每次使用新请求号。收齐后核对 FNV-1a-32 与 revision，再解析全文。报告变化或断连时从 0 重读。

## 终端 API

USB 后端通过 Bulk 调试接口连接相机的 Linux 终端。LOCAL 后端以调用者的权限创建独立的 Shell。两种后端均保留用户 ACM 串口。应用发送命令时需在末尾添加换行符，再读取终端输出判断执行结果。

### cb_debug_open

```c
int cb_debug_open(cb_t *host, const char *port, uint32_t baudrate);
```

打开终端。`port` 可为 NULL，USB 后端也接受 `gser.0` / `bulk0`；`baudrate` 为保留参数。

### cb_debug_close

```c
void cb_debug_close(cb_t *host);
```

关闭本句柄终端，控制连接保持。

### cb_debug_write

```c
int cb_debug_write(cb_t *host, const uint8_t *data, size_t size);
```

SDK 将 `data` 中的 `size` 个字节加入发送队列。`size` 为 `0` 时，`data` 可传 `NULL`。成功时函数返回 `0`。终端未打开或连接已断开时返回 `-ENODEV`，队列空间不足时返回 `-EAGAIN`。

### cb_debug_read

```c
int cb_debug_read(cb_t *host, uint8_t *data, size_t size, int timeout_ms);
```

返回实际字节数，超时或关闭为 0，失败为负值。timeout_ms=0 轮询、正值限时等待、负值等到数据或关闭；原始字节可含终端控制序列，字符串需自行补 NUL。

### cb_set_terminal_size

```c
int cb_set_terminal_size(cb_t *host, uint16_t cols, uint16_t rows, uint64_t request_id);
```

设置字符列数 cols 与行数 rows，结果异步返回；窗口大小变化时调用。

## 数据结构与单位

### 配置与事件

| 结构 | 字段 |
| --- | --- |
| `cb_config` | `control_port` 可空，USB 自动发现、LOCAL 默认本地 socket；`control_baudrate` 保留忽略；`callback` 与 `user` 指定事件回调 |
| `cb_video_config` | `callback` 与 `user` 指定视频回调 |
| `cb_event` | `type`、`request_id`、`result`、`enabled`、`payload` / `payload_size`、可空 `text` |
| `cb_device_config` | `valid_flags`、`frame_rate`、`imu_output_enabled`、`frame_rate_count` |

事件回调签名为 `void(const cb_event*, void*)`，视频回调为 `void(const cb_video_frame*, void*)`。设备配置按 `CB_CONFIG_FRAME_RATE_VALID` / `CB_CONFIG_IMU_VALID` 判断有效字段，数组只遍历 count 项。

| `CB_EVENT_` 后缀 | 处理 |
| --- | --- |
| `CONNECTED` / `DISCONNECTED` | 重建订阅 / 清理旧缓存 |
| `RESULT` | 普通控制请求结果 |
| `METRICS` | 系统指标 JSON |
| `IMU_STATUS` / `STREAM_STATUS` | IMU 上传、采集状态 |
| `ERROR` / `SENSOR_STATUS` | 错误 / 传感器状态 |
| `FRAME_META` / `IMU_BATCH` | 用对应批次解码函数读取 |
| `DEVICE_CONFIG` / `STEREO_STATUS` | 用对应状态解码函数读取 |
| `DISPARITY` | 配对帧解码或 getter |
| `RECTIFIED_STEREO` | 用 `cb_decode_rectified_stereo()` 读取左右校正图和帧信息 |
| `CALIBRATION_STATUS` | 标定状态、执行结果或报告分片 JSON |
| `CALIBRATION_PREVIEW` | 调用 `cb_get_calibration_preview()` 读取标定预览图 |
| `EPIPOLAR_PREVIEW` | 调用 `cb_get_epipolar_preview()` 读取极线校验预览图和统计数据 |

### 视频、IMU 与深度

| 结构 | 字段与单位 |
| --- | --- |
| `cb_video_frame` | `h264` / `h264_size` 或 `jpeg` / `jpeg_size`、`sequence`、`timestamp_monotonic_ns`、`width` / `height`、`flags`、`exposure_us[2]`（左 / 右，µs） |
| `cb_imu_sample` | `sequence`、`timestamp_monotonic_ns`、`accel[3]`（m/s²）、`gyro[3]`（rad/s）、`flags`；`temperature` 当前保留无有效值 |
| `cb_frame_meta` | `sequence`、`timestamp_monotonic_ns`、`payload_size`、`width` / `height` / `stride`、`format` / `flags`，不含像素 |
| `cb_stereo_mode` | `id`、`width` / `height`、`projection`、`max_fps`、`model_type`；`network_width` / `network_height` 为网络输入尺寸 |
| `cb_stereo_status` | `flags`、`error` / `message`、`mode_id`、`mode_count`、`projection`、`focal_px`、`cx` / `cy`、`vertical_fov_deg`、`maximum_disparity`、`saved_views[2]` |
| `cb_stereo_view_settings` | `mode_id`、`focal_px`、`principal`、`vertical_fov_deg`；`principal` 在水平模式为 `cy`，竖直模式为 `cx` |
| `cb_disparity` | `generation`、`frame_id`、`timestamp_monotonic_ns`、`mode_id`、`width` / `height`、`focal_px`、`cx` / `cy`、`baseline_metres`、`disparity_format`、`projection`、`fy`、`vertical_fov_deg` |

应用通过 `CB_VIDEO_TIMESTAMP_VALID`、`CB_VIDEO_EXPOSURE_LEFT_VALID`、`CB_VIDEO_EXPOSURE_RIGHT_VALID` 判断视频时间和曝光值是否有效。

`cb_imu_sample` 提供传感器坐标系下的加速度和角速度，SDK 已完成单位换算。使用方需应用标定文件中的零偏和矩阵修正，再按安装外参转换坐标。接口不含姿态和协方差。发布 ROS `sensor_msgs/Imu` 时，若没有姿态估计，将 `orientation_covariance[0]` 设为 `-1`。图像与 IMU 的精确时间关联需使用标定得到的时间偏移。

深度状态标志包括 `CB_STEREO_AVAILABLE`、`CB_STEREO_CALIBRATION_VALID`、`CB_STEREO_MODELS_VALID`、`CB_STEREO_ENABLED`、`CB_STEREO_FILTER_SUPPORTED` 和 `CB_STEREO_FILTER_ENABLED`，可同时置位。投影为 `CB_PERSPECTIVE`（0）或 `CB_CYLINDRICAL`（1）；`CB_DISPARITY_FP16` 保存 IEEE 754 binary16 位模式。

`model_type` 为 `CB_STEREO_MODEL_STANDARD`（普通精度）、`CB_STEREO_MODEL_HIGH_ACCURACY`（高精度）、`CB_STEREO_MODEL_ULTRA_HIGH_ACCURACY`（极高精度）或 `CB_STEREO_MODEL_UNSPECIFIED`（设备未报告）。`saved_views[0]` 和 `[1]` 分别表示水平与竖直模式保存的参数。

两个平面各含 `width × height` 个 16 位元素，按帧元数据分配缓冲区。针孔模式中 `fx × B / d` 为光轴 Z，圆柱模式中为柱面半径；`fy` 分别表示像素焦距或像素 / 弧度。`generation` 变化时更新几何缓存。

### 位姿与标定数据

| 结构 | 字段与单位 |
| --- | --- |
| `cb_slam_options` | `map_name`、`map_mode`、`dense_reconstruction` |
| `cb_slam_pose` | `run_id`、`timestamp_monotonic_ns`、`frame_id`、`epoch`、`position[3]`（m）、`quaternion_xyzw[4]`（Hamilton）、`velocity[3]`（m/s） |
| `cb_calibration_options` | `tag_rows` / `tag_cols`、`tag_size_metres`、`tag_spacing` |
| `cb_camera_calibration_options` | [相机模型、标定板类型与尺寸](#cb_calibration_start_camera) |
| `cb_calibration_preview` | `width` / `height` 表示预览尺寸；其余字段为 `camera_count`、`sequence`、`timestamp_monotonic_ns` |

`cb_slam_pose` 不含位姿协方差。`frame_id` 表示关联图像的帧序号，`run_id` 区分运行会话。坐标轴方向、安装尺寸和变换公式见第一章的[坐标系](chapter-1.md#坐标系)。

### 地图坐标与定位状态

新建地图的原点和水平朝向由初始化确定，Z 轴朝上。加载地图后，定位结果沿用已保存的地图坐标系。回环和重定位可能修正当前位姿。SDK 的 `state.map_localization` 提供以下状态：

| 状态 | 含义 |
| --- | --- |
| `MAPPING` | 正在新建或继续建图 |
| `SEARCHING` | 等待在已有地图中定位 |
| `LOCALIZED` | 已获得地图匹配 |
| `ODOMETRY` | 近期缺少地图匹配，依靠 VIO 推算 |
| `DISABLED` | 后端处理已关闭 |

### 电梯状态

[电梯开关](#cb_slam_set_elevator)关闭后，系统保留已估计的位置和速度，恢复普通定位与建图。

SLAM JSON 的 `state` 可含以下字段，旧固件缺失时跳过：

| 字段 | 含义 |
| --- | --- |
| `elevator_enabled` / `elevator_active` | 功能启用 / 电梯运动处理状态 |
| `elevator_options_pending` | 电梯开关正在切换，等待帧边界应用 |
| `elevator_phase` | `normal`、`armed`、`accelerating`、`cruising`、`braking`、`stopped` |
| `elevator_displacement_m` / `elevator_velocity_m_s` / `elevator_acceleration_m_s2` | 行程位移、竖直速度、加速度 |
| `elevator_height_stddev_m` / `elevator_completed_trips` | 高度标准差 / 本次运行已确认行程数 |
| `elevator_mapping_paused` | 因电梯状态暂停添加地图数据 |

`elevator_displacement_m` 表示单次行程的竖直位移，`cb_slam_pose.position` 表示设备在地图坐标系中的位置。

### 标定噪声单位

静态标定、联合标定和 SLAM 使用 YAML 的同一组 `calib_pro.imu.noise` 参数：

| 字段 | 单位 |
| --- | --- |
| `gyroscope_noise_density` | (rad/s)/√Hz |
| `gyroscope_random_walk` | (rad/s)/√s |
| `accelerometer_noise_density` | (m/s²)/√Hz |
| `accelerometer_random_walk` | (m/s²)/√s |
| `update_rate` | Hz |

noise density 表示白噪声密度，random walk 表示零偏随机游走。对照不同工具的结果时，应使用同一段数据，统一参数定义、单位及单轴或汇总方式。

## 极线校验接口

### cb_epipolar_command

```c
int cb_epipolar_command(cb_t *, enum cb_epipolar_action, const cb_epipolar_options *,
                        uint64_t request_id);
```

极线校验复用板端标定板检测器，处理当前配置下的左右矫正图。启动前停止 SLAM、录制、深度推理并退出标定模式。通过 `cb_get_device_info()` 检查 `CB_CAP_EPIPOLAR_VALIDATION`（定义于 `cb_protocol.h`），再发送命令：

```cpp
cb_epipolar_options options{};
options.struct_size = sizeof(options);
options.tag_rows = 6;
options.tag_cols = 6;
options.tag_spacing = 0.3;
cb_epipolar_command(host, CB_EPIPOLAR_START, &options, cb_next_request_id(host));
```

命令异步执行，回复使用 `CB_EVENT_CALIBRATION_STATUS`，包含原 `request_id` 和 `channel: "epipolar"`。`cb_get_calibration_status()` 的 `epipolar` 对象提供运行状态和错误。每隔约 2 秒发送 `CB_EPIPOLAR_STATUS` 续期；15 秒未续期时，板端停止校验并恢复原采集帧率。暂停期间仍需续期。

使用 `CB_EPIPOLAR_PAUSE`、`CB_EPIPOLAR_RESUME`、`CB_EPIPOLAR_CLEAR` 和 `CB_EPIPOLAR_STOP` 控制任务。校验只统计实际角点误差，不修改标定结果，也不额外拟合图像对齐。Viewer 中的操作见[第一章](chapter-1.md#极线校验)。

### cb_get_epipolar_preview

```c
int cb_get_epipolar_preview(cb_t *, uint64_t after_sequence, cb_calibration_preview *,
                            char *json, size_t *json_size, uint8_t *jpeg, size_t *jpeg_size);
```

获取同一帧的双目 JPEG 与 JSON。两个大小参数均为输入容量、输出所需大小；JSON 大小包含末尾空字符。传入空缓冲区查询容量，按 `-ENOSPC` 返回值重新分配；`-EAGAIN` 表示没有更新。`cb_calibration_preview.width` 是左右拼接后的总宽度。`CB_EVENT_EPIPOLAR_PREVIEW` 用于通知校验预览更新。

JSON 中，`current` 和 `total` 分别是当前帧和累计统计。`points` 的元素为 `[编号,x左,y左,x右,y右,y左-y右]`。`grids[0]`、`grids[1]` 分别对应左右图，每格为 `[样本数,有符号平均误差,平均绝对误差,RMS,最大绝对误差]`，网格布局由 `columns`、`rows` 和 `cell_size` 描述。坐标和误差使用未旋转矫正图像的像素单位；无观测时应显示为空，避免将零值当作测量结果。

## 版本与许可

SDK 和 Viewer 的版本号有三段，OTA 升级包的版本号有两段。以下示例以 SDK `1.0.0` 为准。

| Viewer | OTA | 兼容性 |
| --- | --- | --- |
| `1.0.3` | `1.0` | 完全兼容，修订号不影响使用 |
| `1.2.0` | `1.1` | 主版本相同，可使用共同支持的功能 |
| `2.0.0` | `1.0` | Viewer 主版本不同，不兼容 |

编译时可通过 `cb_sdk.h` 中的 `CB_SDK_VERSION` 查看 SDK 版本。运行时可调用 `cb_sdk_version()` 或 `cb_sdk_version_numbers()` 查询版本。更新 SDK 后，使用配套的头文件和库重新编译应用。

SDK 和 Viewer 第一方代码采用 Apache-2.0，完整许可分别见源码包 `LICENSE`，第三方组件见 `cambold_sdk/THIRD_PARTY.md`。分发时保留所含组件的许可与版权文件。

站点组件许可：[Docsify](assets/vendor/docsify/LICENSE)、[Prism](assets/vendor/prism/LICENSE)。文档维护见项目 `docs/WIKI_MAINTENANCE.md`。
