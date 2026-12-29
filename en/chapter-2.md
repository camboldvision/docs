# Chapter 2 - SDK development

## Development options

Include `cb_sdk.h` and link `CamBold::SDK` through CMake. Select the USB or LOCAL backend at build time. Both expose the same C API.

| Backend | Runs on | CMake option |
| --- | --- | --- |
| USB | Windows / Linux / macOS host | `CB_SDK_BACKEND=USB` |
| LOCAL | Debian 12 on the camera | `CB_SDK_BACKEND=LOCAL`; see [Chapter 3](chapter-3.md#cross-compilation-and-deployment) |

Building the SDK requires CMake 3.16 or later and compilers that support C11 and C++17. Enable `CXX` in CMake even for C projects. Python, C# and Rust applications can use a shared library that wraps the static SDK library and exposes a C interface.

## Build examples

### Bundled SDK example

Download the [SDK source](https://github.com/camboldvision/cambold_sdk) and build `examples/camera.c` from the parent directory of `cambold_sdk`. Use [MSYS2 UCRT64](chapter-1.md#build-from-source-on-windows) on Windows or a system terminal on Linux and macOS. Close other applications that use the camera before running the example.

The commands in this chapter use Windows executable names. Omit `.exe` on Linux and macOS. On macOS, prefix USB capture commands with [`sudo`](chapter-1.md#macos).

```bash
cmake -S cambold_sdk -B build/sdk-usb -G Ninja -DCB_SDK_BACKEND=USB -DCB_SDK_BUILD_EXAMPLES=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/sdk-usb --parallel 4
./build/sdk-usb/examples/cb_camera_example.exe 10 1 1 0
```

The example reads the arguments in the order shown below. The command above captures IMU data and video for 10 seconds. To read rectified grayscale pairs for 10 seconds, use `10 0 0 0 1 0`.

| Position | Function | Values |
| --- | --- | --- |
| 1 | Duration in seconds | Omit or set to `0` to run until you press `Ctrl+C` |
| 2, 3, 4 | IMU, video and depth output, respectively | `1` enables each output and `0` disables it |
| 5 | [Rectified stereo images](#rectified-stereo-images) | `0` disables output, `1` selects GRAY8 and `3` selects RGB24 |
| 6 | Receive SLAM poses | `1` registers the pose callback and `0` disables it. The example does not start SLAM |

### File output example

Create `my_camera_app`, place the SDK source inside it, and create `CMakeLists.txt` and `main.cpp`:

```text
my_camera_app/
  CMakeLists.txt
  main.cpp
  cambold_sdk/
    CMakeLists.txt
    include/cb_sdk.h
```

Save the following as `CMakeLists.txt`. In Windows Notepad, select **All files** as the file type:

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

Expand the code below and save it as `main.cpp`.

<details>
<summary>main.cpp: connection, IMU, H.264 and point cloud output</summary>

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

Open the terminal described above in **`my_camera_app`**, then build and run:

```bash
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
./build/cambold_example.exe info
./build/cambold_example.exe imu 5
./build/cambold_example.exe image stereo.h264
./build/cambold_example.exe depth sample
```

| Arguments | Output |
| --- | --- |
| `info` | Print the current configuration, available frame rates and depth modes |
| `imu 5` | Capture IMU data for 5 seconds and print the samples |
| `image stereo.h264` | Save a side-by-side stereo frame to `stereo.h264` |
| `depth sample` | Save FP16 disparity to `sample.f16`, color to `sample.ppm`, dimensions, timestamp and geometry to `sample.json`, and a colored point cloud to `sample.ply` |

The program writes files to the current directory. Depth requires valid calibration and a depth model. The point cloud includes only valid points from 0.03 to 10 m. The selected depth mode limits the frame rate. On exit, the program requests that the camera disable any IMU upload and depth output it enabled.

### Enumerate and open devices example

This example lists devices, then opens a control connection to the requested
device ID. Reuse `CMakeLists.txt` from the [file output example](#file-output-example),
replace `main.cpp` with the following code, and rebuild.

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

Run without arguments first. Copy the complete `id` from the output into the
second command, keeping the quotation marks:

```powershell
.\build\cambold_example.exe
.\build\cambold_example.exe "device_id"
```

After plugging or unplugging cameras, enumerate devices again. Identify the camera by serial number and open the ID from the latest enumeration.

To connect to multiple cameras simultaneously, create a separate `cb_t` handle
for each. For images, pass the corresponding control handle through
`cb_video_open_ex()`'s `host` field to bind video and control to the same camera.
Each camera's timestamps belong to its own monotonic clock.

## Calling conventions

![SDK connection and shutdown sequence](../assets/images/sdk-lifecycle.en.webp)

Zero-initialize option structures. Structures with a `struct_size` field also
require `struct_size = sizeof(variable)`; keep reserved fields zero. Call
`cb_open()` or `cb_open_ex()` and wait for a connection before querying
capabilities, configuring or subscribing. Create and close video handles
separately.

The SDK reconnects automatically and restores the pose subscription. Clear old frame IDs and cached timestamps, query device capabilities again and restore other subscriptions and output settings.

For ordinary control requests, generate an ID with `cb_next_request_id()`. A return value of 0 means the request was queued. Match the asynchronous result by request ID:

| Operation | Result source |
| --- | --- |
| Ordinary control | `CB_EVENT_RESULT` |
| SLAM | JSON `state.last_result` and actual state |
| Calibration | Status JSON `ok` / `error` |

| Data | Memory and threading rules |
| --- | --- |
| Event `payload` / `text`, video `h264` and `jpeg` | The SDK owns these buffers. Copy the data before returning from the callback if you need to keep it |
| Getter output buffers | Allocated and released by the application; capacity units are specified per API |
| SLAM JSON | Allocated by the SDK; release with `cb_slam_free_json()` |
| Callbacks | May run concurrently; copy or enqueue data, and perform expensive work and shutdown on application threads |

Before exiting, stop application reader threads, then close video and control handles. The SDK receives images, IMU, depth and status in the background. Getters read local caches.

Most `int` functions return 0 on success and a negative error code on failure. String getters, Boolean queries and byte readers use the documented return semantics. Compare symbolic error constants in cross-platform code.

| Return value | Meaning |
| --- | --- |
| `-EAGAIN` | No data yet; retry later |
| `-ENOSPC` | Buffer too small; read returned sizes only where documented |
| `-EINVAL` | Invalid argument or data format |
| `-ENOTCONN` | Connection or feature handshake not ready |
| `-EBUSY` | Conflicting operation or resource in use |
| `-ENOENT` | Information not cached yet |
| `-ENOTSUP` | Feature not supported |
| `CB_STEREO_CALIBRATION_ERROR` (-2001) | Calibration missing or invalid |
| `CB_STEREO_MODEL_ERROR` (-2002) | Depth resources missing or invalid |

In the APIs below, `host` is returned by `cb_open()` or `cb_open_ex()`. Unless noted otherwise, `capacity` / `size` are in bytes. The matching `include/cb_sdk.h` defines the authoritative prototypes and layouts.

## Connection and device control API

### cb_sdk_version

```c
const char *cb_sdk_version(void);
```

Get the version string of the linked SDK. The SDK owns the string. Do not free it.

### cb_sdk_version_numbers

```c
void cb_sdk_version_numbers(int *major, int *minor, int *patch);
```

Read the major, minor and patch numbers. Pass `NULL` for any output you do not need. Call `cb_get_device_info()` for the firmware protocol version.

### cb_enumerate_devices

```c
int cb_enumerate_devices(cb_device_desc *out_devices, size_t *inout_count);
```

Enumerate devices discoverable by the selected backend. First pass
`out_devices=NULL` to query the count. If devices exist, return `-ENOSPC`;
otherwise return 0 with a count of 0. Allocate the array, set each element's
`struct_size`, and call again. `inout_count` is capacity on input and actual
count on success. Insufficient capacity returns `-ENOSPC` and the required
count. Enumerate again if the attached devices change.

Each entry includes `id`, `serial`, `product`, `location`, VID/PID, backend, and
interface flags. Open by `id` and identify physical cameras by serial number.
See the [complete example](#enumerate-and-open-devices-example).

### cb_open

```c
int cb_open(const cb_config *config, cb_t **out_host);
```

Create a control handle and start background connection. Pass a zero-initialized
`cb_config` and set callbacks as needed. On success, `out_host` receives the
handle. Wait for a connection event or nonzero `cb_connected()` before operating
the device. Use `cb_open_ex()` to select a target in multi-device applications.

### cb_open_ex

```c
int cb_open_ex(const cb_open_options *options, cb_t **out_host);
```

Zero-initialize `options`, set `struct_size`, and set `device_id` to the enumerated
target ID. `callback` / `user` define the event callback. Zero VID/PID values use
the default identifiers. Keep `flags` and `reserved` zero.

A return value of 0 confirms handle creation; connection completes in the
background. With multiple devices and no ID, the connection reports that an
explicit selection is required. Read events or `cb_get_last_error()` for the
reason. To switch cameras, close the previous video and control handles, then
create handles for the new ID.

### cb_close

```c
void cb_close(cb_t *host);
```

Close and release a control handle. NULL is safe. See [Calling conventions](#calling-conventions) for shutdown order.

### cb_connected

```c
int cb_connected(const cb_t *host);
```

Read control connection state: nonzero when connected, otherwise 0. Check SLAM status separately for SLAM readiness.

### cb_refresh_connection

```c
int cb_refresh_connection(cb_t *host);
```

Reprobe connection and capabilities without blocking. A connection event confirms the handshake result.

### cb_next_request_id

```c
uint64_t cb_next_request_id(cb_t *host);
```

Generate a uint64_t request ID to associate an asynchronous result with its request.

### cb_get_control_port

```c
int cb_get_control_port(const cb_t *host, char *out, size_t capacity);
```

Return the string length excluding NUL: `bulk-control` for USB or `local-control` for LOCAL. Return `-ENOENT` when unavailable or `-ENOSPC` if the buffer is too small.

### cb_get_debug_port

```c
int cb_get_debug_port(const cb_t *host, char *out, size_t capacity);
```

Read the logical name after opening the debug channel: `bulk-debug` or `local-debug`. Return semantics match `cb_get_control_port()`.

### cb_get_device_name

```c
int cb_get_device_name(const cb_t *host, char *out, size_t capacity);
```

Copy the UTF-8 product name; return its byte length excluding NUL. The name refreshes on connection and clears on disconnection. Return `-ENOENT` if unavailable or `-ENOSPC` for insufficient capacity.

### cb_get_device_id

```c
int cb_get_device_id(const cb_t *host, char *out, size_t capacity);
```

Copy the current device ID. Before connection, this may return the requested ID
used to create the handle. Return the byte length excluding NUL, `-ENOENT` if no
ID is available, or `-ENOSPC` for insufficient capacity. Reads cached data.

### cb_get_device_serial

```c
int cb_get_device_serial(const cb_t *host, char *out, size_t capacity);
```

Copy the connected device's serial number. Return the byte length excluding
NUL, `-ENOENT` if unavailable, or `-ENOSPC` for insufficient capacity. Use the
serial number to distinguish cameras of the same model.

### cb_get_device_info

```c
int cb_get_device_info(const cb_t *host, cb_device_info *out_info);
```

Zero-initialize the output and set `struct_size`. Return 0 on success. Reads
cached device ID, serial, product and board names, backend, protocol version,
capabilities, IMU sample rate, video dimensions, and default frame rate. Some
fields may be unavailable before handshake. After connection, use
`capabilities` to select supported features; constants are in `cb_protocol.h`.

On cameras with `CB_CAP_OTA_VERSION`, `ota_version` contains the version of the last successfully installed OTA package. The field is empty if the camera has no record or does not support version reporting.

### cb_request_metrics

```c
int cb_request_metrics(cb_t *host, uint64_t request_id);
```

Request system metrics, delivered through `CB_EVENT_METRICS`. The device also reports metrics with its low-frequency heartbeat.

### cb_get_metrics_json

```c
int cb_get_metrics_json(const cb_t *host, char *out, size_t capacity);
```

Copy cached system metrics; return the JSON byte length excluding NUL. Return `-ENOENT` if unavailable or `-ENOSPC` for insufficient capacity. Treat missing fields as unavailable.

### cb_get_last_error

```c
int cb_get_last_error(const cb_t *host, char *out, size_t capacity);
```

Copy the latest error, truncate to capacity and NUL-terminate. Return bytes copied; the string may be empty. Use the matching request event to confirm an individual control request's result.

### cb_request_device_config

```c
int cb_request_device_config(cb_t *host, uint64_t request_id);
```

Request configuration and supported frame rates through `CB_EVENT_DEVICE_CONFIG`. These are also reported after handshake.

### cb_decode_device_config

```c
int cb_decode_device_config(const uint8_t *payload, size_t payload_size, cb_device_config *out_config);
```

Decode a configuration event. Read valid fields according to `valid_flags` and `frame_rate_count`.

### cb_decode_frame_rates

```c
int cb_decode_frame_rates(const uint8_t *, size_t, uint32_t *rates, size_t *count);
```

Decode supported frame rates from a `CB_EVENT_DEVICE_CONFIG` payload. `count` is array capacity on input and actual count on success. A NULL or undersized array returns `-ENOSPC` and the required count.

### cb_set_imu_output

```c
int cb_set_imu_output(cb_t *host, int enable, uint64_t request_id);
```

`enable=0` disables IMU upload for this connection; nonzero enables it. Disabled at boot. USB returns `-EBUSY` if enabling during dense SLAM; LOCAL permits both.

### cb_set_frame_rate

```c
int cb_set_frame_rate(cb_t *host, uint32_t fps, uint64_t request_id);
```

Select `fps` from the device mode table. The persisted setting affects the entire device. Changes may be restricted while depth or SLAM is running.

## Images and IMU

By default, the video callback delivers independently decodable H.264 frames. `width` and `height` describe the combined stereo image. After decoding, split the image at the horizontal midpoint to get the left and right views.

```c
static void on_image(const cb_video_frame *f, void *user)
{
    /* Copy f->h264_size bytes from f->h264 for application-thread processing. */
}

cb_video_t *video = NULL;
cb_video_config config = {0};
config.callback = on_image;
char error[256] = {0};
int rc = cb_video_open(&config, &video);
if (rc == 0) rc = cb_video_start(video, error, sizeof(error));
/* Call cb_video_close(video) on an application thread during shutdown. */
```

Set the event callback in `cb_config.callback`, call `cb_set_imu_output()` to enable IMU upload after connecting, and call `cb_decode_imu_batch()` on `CB_EVENT_IMU_BATCH`. If the buffer is too small, resize using the returned count and decode again while the payload is valid.

Image, IMU, depth and pose timestamps use the **device monotonic clock, in nanoseconds**. Image time is the left exposure midpoint; depth retains source image time. Associate streams by timestamp. The clock restarts when the camera reboots. For ROS integration, establish a mapping between the device monotonic clock and the ROS clock.

### cb_video_open

```c
int cb_video_open(const cb_video_config *config, cb_video_t **out_uvc);
```

Create a separate video handle. `config` may be NULL. Call `cb_video_start()` after successful creation.

### cb_video_open_ex

```c
int cb_video_open_ex(const cb_video_open_options *options, cb_video_t **out_uvc);
```

Zero-initialize `options` and set `struct_size`. Set a connected `host` or an
explicit `device_id` to bind images to the target camera. If both are set,
`device_id` takes precedence. `callback` / `user` define the image callback.
`preferred_width` / `preferred_height` request video dimensions; zero selects
defaults. Call `cb_video_start()` after creation.

To support MJPEG cameras, set `options.flags` to `CB_VIDEO_ALLOW_MJPEG`. The SDK prefers H.264. When a camera sends MJPEG, the callback supplies the image in `jpeg` and its byte count in `jpeg_size`. The `h264` pointer is `NULL`.

### cb_video_start

```c
int cb_video_start(cb_video_t *uvc, char *error, size_t error_capacity);
```

Start video capture. The function returns `0` on success or a negative error code on failure. `error` receives the error message and `error_capacity` specifies the buffer size in bytes. Pass `NULL` and `0` to skip the message.

### cb_video_stop

```c
void cb_video_stop(cb_video_t *uvc);
```

Stop capture and retain the handle for another `cb_video_start()`. NULL is safe.

### cb_video_close

```c
void cb_video_close(cb_video_t *uvc);
```

Stop video and release the handle. NULL is safe.

### cb_video_running

```c
int cb_video_running(const cb_video_t *uvc);
```

Return 1 while the video session is running, otherwise 0. NULL returns 0.

### cb_decode_imu_batch

```c
int cb_decode_imu_batch(const uint8_t *payload, size_t payload_size, cb_imu_sample *out_samples, size_t *inout_sample_count);
```

Set `*inout_sample_count` to the capacity of `out_samples` in elements. On success, the SDK writes back the sample count. If the array is missing or too small, the function returns `-ENOSPC` and the required count. Resize the array and decode again before the callback returns. Malformed data returns `-EINVAL`.

### cb_decode_frame_meta

```c
int cb_decode_frame_meta(const uint8_t *payload, size_t payload_size, cb_frame_meta *out_frames, size_t *inout_frame_count);
```

Set `*inout_frame_count` to the capacity of `out_frames` in elements. The SDK writes back the number of decoded frames on success. If the array is missing or too small, the function returns `-ENOSPC` and the required count. Use `sequence` to match metadata with video frames.

## Rectified stereo images

You can read synchronized left and right images without enabling depth processing or UVC video. After connecting, call `cb_get_device_info()` and check that `capabilities` includes `CB_CAP_RECTIFIED_STEREO`.

### cb_set_rectified_stereo

```c
int cb_set_rectified_stereo(cb_t *host, enum cb_rectified_format format, uint64_t request_id);
```

Select the output format for both images. After the function returns `0`, wait for `CB_EVENT_RESULT` with the matching `request_id`. Check that `result` is `0` before reading images in the new format. The function returns `-EINVAL` for an invalid format and `-ENOTSUP` for an unsupported device.

| `format` | Output |
| --- | --- |
| `CB_RECTIFIED_GRAY8` | 8-bit grayscale, 1 byte per pixel |
| `CB_RECTIFIED_RGB24` | 3 bytes per pixel in R, G, B order |
| `CB_RECTIFIED_OFF` | Stop streaming rectified stereo images |

### cb_get_rectified_stereo

```c
int cb_get_rectified_stereo(cb_t *host, uint64_t after_id, cb_rectified_stereo *info,
                            uint8_t *left, size_t left_capacity,
                            uint8_t *right, size_t right_capacity);
```

The function copies the newest complete pair into two non-overlapping buffers. Pass a valid `cb_rectified_stereo` structure through `info`. Set `after_id` to `0` for the first read, after reconnecting or after restarting the stream.

| Return value | What to do |
| --- | --- |
| `0` | Process both images. Set `after_id` to the returned `info->frame_id` for the next read |
| `-EAGAIN` | No newer pair is available. Retry later |
| `-ENOSPC` | At least one buffer is missing or too small. The SDK fills `info` and skips both copies. Allocate `info->eye_bytes` bytes for each image and retry with the same `after_id` |
| `-EINVAL` | Check the handle, `info` and both buffer address ranges |

For the first call, you can pass `NULL` for both `left` and `right` and set both capacities to `0`. When a pair is available, use the size returned with `-ENOSPC` to allocate the buffers. See `examples/camera.c` for a complete example.

### cb_decode_rectified_stereo

```c
int cb_decode_rectified_stereo(const uint8_t *payload, size_t size, cb_rectified_stereo *info,
                               const uint8_t **left, const uint8_t **right);
```

In the `CB_EVENT_RECTIFIED_STEREO` callback, pass the event's `payload` and `payload_size`. On success, the function returns `0`, fills `info` and writes read-only image pointers to `*left` and `*right`. For metadata alone, pass `NULL` for both output pointers. Invalid data returns `-EINVAL`.

The image pointers expire when the callback returns. To process the images on another thread, copy `info->eye_bytes` bytes per image before returning.

### Rectified stereo metadata

| `cb_rectified_stereo` field | Meaning |
| --- | --- |
| `frame_id`, `timestamp_monotonic_ns` | The pair ID is independent of the UVC sequence number. The timestamp marks the left exposure midpoint in nanoseconds on the same monotonic clock as the IMU |
| `format`, `width`, `height` | Output format, width and height of one image in pixels |
| `stride`, `eye_bytes` | Bytes per row and total bytes per image |
| `generation`, `projection` | Rectification configuration revision and projection type. `0` selects perspective and `1` selects cylindrical projection about the X axis |
| `fx`, `fy`, `cx`, `cy`, `baseline_m`, `vertical_fov` | Projection parameters, baseline in metres and vertical field of view in degrees. The field of view is `0` for perspective projection |
| `body_from_left`, `body_from_right` | Row-major 4 × 4 transforms from the left and right rectified camera frames to the IMU frame, with translations in metres |

## Depth API

Query depth status and decode supported presets with `cb_decode_stereo_modes()`. Select a `mode_id` by accuracy, resolution, and rate. Stop SLAM and disable depth before changing geometry, then wait for confirmation before enabling it. See [Chapter 1](chapter-1.md#depth-and-point-clouds) for modes and frame-rate limits.

The paired getter retrieves **FP16 disparity** and the **RGB565 rectified left image** from the same frame:

```cpp
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <vector>
#include "cb_sdk.h"

cb_disparity meta{};
std::vector<uint16_t> disparity, color;
uint64_t last_id = 0; // Retain this value; reset on reconnection.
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
            // xyz is in metres; r/g/b are the corresponding pixel colors.
        }
    }
} // Retry later on -EAGAIN; resize and retry on -ENOSPC.
```

### cb_request_stereo_status

```c
int cb_request_stereo_status(cb_t *, uint64_t request_id);
```

Query availability, current parameters and modes through `CB_EVENT_STEREO_STATUS`.

### cb_decode_stereo_status

```c
int cb_decode_stereo_status(const uint8_t *, size_t, cb_stereo_status *);
```

Decode depth status. Use `flags`, `error` and `message` to determine availability.

### cb_decode_stereo_modes

```c
int cb_decode_stereo_modes(const uint8_t *, size_t, cb_stereo_mode *modes, size_t *count);
```

Decode the mode array from a `CB_EVENT_STEREO_STATUS` payload. `count` is array capacity on input and actual count on success. A NULL or undersized array returns `-ENOSPC` and the required count. Distinguish presets by `model_type`, dimensions, and `max_fps`; pass the device-reported `id` to configuration calls.

### cb_set_disparity_enabled

```c
int cb_set_disparity_enabled(cb_t *, int enable, uint64_t request_id);
```

Nonzero `enable` subscribes to depth; 0 disables it. Confirm through the request result and depth status. Enabling adjusts and persists frame rate according to the mode limit.

### cb_set_disparity_filter_enabled

```c
int cb_set_disparity_filter_enabled(cb_t *, int enable, uint64_t request_id);
```

Nonzero enables right-view visibility and occlusion filtering; 0 disables it. The setting can change during operation, is not written to EEPROM, and defaults to enabled at boot. Confirm the result through `CB_EVENT_RESULT` and inspect `CB_STEREO_FILTER_SUPPORTED` and `CB_STEREO_FILTER_ENABLED` in depth status.

### cb_set_disparity_config

```c
int cb_set_disparity_config(cb_t *, uint32_t mode_id, float focal_px, uint64_t request_id);
```

Select horizontal perspective mode. `mode_id` comes from the mode table; `focal_px` must be finite and positive.

### cb_set_disparity_config_ex

```c
int cb_set_disparity_config_ex(cb_t *, uint32_t mode_id, float focal_px, uint32_t projection, float vertical_fov_deg, uint64_t request_id);
```

Set projection and mode: `projection=0` for perspective or 1 for cylindrical. `focal_px` must be finite and positive; `vertical_fov_deg` must be finite and between 30 and 180 degrees. The mode must support the projection.

### cb_set_disparity_config_with_cy

```c
int cb_set_disparity_config_with_cy(cb_t *, uint32_t mode_id, float focal_px,
                                   uint32_t projection, float vertical_fov_deg,
                                   float cy, uint64_t request_id);
```

Set the vertical principal point `cy` for horizontal perspective mode, with `projection=CB_PERSPECTIVE`. `cy` is a finite pixel coordinate, positive downward, and may lie outside the image. Increasing it removes more of the lower scene. Configuration calls without an explicit principal point reset it to the output center. Use `with_cx` below for a custom vertical-cylindrical principal point.

### cb_set_disparity_config_with_cx

```c
int cb_set_disparity_config_with_cx(cb_t *, uint32_t mode_id, float focal_px,
                                   uint32_t projection, float vertical_fov_deg,
                                   float cx, uint64_t request_id);
```

Set horizontal principal point `cx` for vertical cylindrical mode, with `projection=CB_CYLINDRICAL`. `cx` is a finite pixel coordinate in the output grid before display rotation. The Y principal point stays at `(output_height - 1) / 2`; `vertical_fov_deg` sets the angular Y scale. Stop SLAM and disable depth before changing it, then confirm through the request result and status.

### cb_set_disparity_config_v2

```c
int cb_set_disparity_config_v2(cb_t *, const cb_disparity_config *config,
                               uint64_t request_id);
```

Zero-initialize the configuration, set `struct_size`, and select fields through
`field_mask`. Supported bits are `CB_DISPARITY_CFG_MODE`, `FOCAL`, `PROJECTION`,
`VERTICAL_FOV`, `CY`, and `CX`, all with the `CB_DISPARITY_CFG_` prefix. Unselected
fields retain device settings. Read mode IDs from the device's mode table;
focal length and principal points use output-image pixels.

Stop SLAM and disable depth before configuring. Devices advertising
`CB_CAP_EXTENSIBLE_STEREO_CONFIG` support partial updates. Older firmware uses
legacy requests and requires all fields needed by the corresponding request;
unsupported combinations return `-ENOTSUP`. A return value of 0 means queued.
Confirm through `CB_EVENT_RESULT` and `CB_EVENT_STEREO_STATUS`. Use the separate
`cb_set_disparity_filter_enabled()` API for disparity filtering.

### cb_get_disparity

```c
int cb_get_disparity(cb_t *, uint64_t after_id, cb_disparity *, uint16_t *disparity, size_t disparity_capacity, uint16_t *rgb565, size_t rgb565_capacity);
```

Copy the latest complete paired frame. Both capacities count uint16_t elements; output uses native byte order. `after_id=0` accepts the latest frame, otherwise a newer one is required. Return `-EAGAIN` if none. If either plane is absent or too small, return `-ENOSPC`, populate metadata and copy neither plane. Reset after_id on reconnection.

### cb_decode_disparity

```c
int cb_decode_disparity(const uint8_t *, size_t, cb_disparity *, const uint8_t **disparity_le, const uint8_t **rgb565_le);
```

Decode an event and borrow byte pointers to two little-endian 16-bit planes. Pass NULL to ignore a plane. Pointers expire with the payload. Assemble 16-bit values from bytes to avoid unaligned access.

### cb_fp16_to_float

```c
float cb_fp16_to_float(uint16_t bits);
```

Convert a binary16 bit pattern to float, including NaN and infinity. Reject nonfinite and nonpositive disparities.

### cb_disparity_to_point

```c
int cb_disparity_to_point(const cb_disparity *, float u, float v, float disparity_px, float xyz[3]);
```

Convert pixel coordinates u/v and disparity into XYZ in the rectified left optical frame, in metres, using the projection model. Check pixel bounds first. Invalid parameters or results return `-EINVAL`.

## SLAM API

One connection controls SLAM at a time. All connections share the camera's frame rate and geometry.

After the SLAM handshake, call `cb_slam_start()`. This example creates a map named `office_1` with dense reconstruction disabled.

```c
cb_slam_options options = {0};
options.map_name = "office_1";
options.map_mode = CB_SLAM_NEW;
options.dense_reconstruction = 0;
int rc = cb_slam_start(camera, &options);
/* Confirm running state through JSON; call cb_slam_stop(camera) to finish. */
```

### Pose and incremental maps

After initialization, SLAM outputs poses at **200 Hz** by default. When you load a saved map, poses in the map frame become available after relocalization. If `state.capabilities` includes `multi_client_pose`, up to 4 LOCAL connections and 1 USB connection can receive poses simultaneously.

[Register a callback](#cb_slam_set_pose_callback) for continuous updates or [read the latest pose](#cb_slam_get_pose) on demand. Start a new trajectory segment when `run_id` or `epoch` changes.

After subscribing to map updates, process each batch in `map_delta.updates` order before rendering the map.

| `map_delta` operation | Application action |
| --- | --- |
| `reset` | Clear the previous display first |
| `upsert` | Add or update the keyframe identified by `id`; includes `p`, `q`, and only the changed cloud layers in `clouds` |
| `pose` | Update `p` / `q` for `id` and apply the pose to both cloud layers |
| `erase` | Remove the keyframe and both cloud layers |

`clouds.dense` and `clouds.sparse` each contain `count` and `xyzrgb16`. `xyzrgb16` is base64 with 16 bytes per point: little-endian `float32` XYZ, RGB888 and one padding byte. Points are in that keyframe's device inertial reference frame; apply its pose for map coordinates.

The same update rules apply to every keyframe regardless of reconstruction mode or origin. Retain any layer omitted from `clouds`; a layer's `count=0` clears only that layer. Updates containing only `id`, `p`, and `q` create a keyframe or update its pose while retaining both cloud layers.

### cb_slam_start

```c
int cb_slam_start(cb_t *, const cb_slam_options *);
```

Use `options` to set the map name, initial mode and dense reconstruction switch. Set `map_mode` to `CB_SLAM_NEW` to create a map, `CB_SLAM_RESUME` to extend one or `CB_SLAM_LOCALIZATION` to localize in a saved map. The name stays fixed for the run. Loading a map restores its geometry settings. The function returns `-ENOTCONN` if the SLAM channel is not ready.

### cb_slam_start_with_hfnet

```c
int cb_slam_start_with_hfnet(cb_t *host, const cb_slam_options *options, int use_hfnet);
```

Choose the feature extraction and tracking method for this SLAM run. See [cb_slam_start](#cb_slam_start) for `options`.

| `use_hfnet` | Startup mode |
| --- | --- |
| `1` | Use the default neural network features, as in `cb_slam_start()` |
| `0` | Use FAST corners, LK optical flow and an ORB vocabulary on the CPU. Dense reconstruction can still use the NPU |

Select the mode at startup. To resume mapping or localize in a saved map, use the same setting you used to create it. Before selecting `0`, check for `start_fast_orb` in `state.capabilities`. The function returns `-ENOTSUP` if the device lacks this mode and `-EINVAL` for values other than `0` or `1`. After a return value of `0`, check `state.last_result` and the running state to confirm startup.

### cb_slam_stop

```c
int cb_slam_stop(cb_t *);
```

Request a stop. If the run updated the map, wait until `map_saved` is true before accessing map files. A localization-only run leaves the original map unchanged.

### cb_slam_save_map

```c
int cb_slam_save_map(cb_t *);
```

Check for `runtime_map_save` in `state.capabilities`. Once a keyframe exists and `state.map_pending_save` is true, call this function to save the current map. You can also save earlier mapping work after pausing the backend or switching to localization. The mapping backend briefly pauses input. VIO keeps tracking, and the map name, mode, `run_id` and `epoch` stay unchanged.

Zero means queued. Use `cb_slam_get_json()` to read `state.map_saving` and `state.last_result`. Check for a `status` of `completed` on the current `SAVE_MAP` operation or an increase in `state.map_save_count` within the same run. The map list refreshes on the first save. New mapping work sets `map_pending_save` again and clears `map_saved`. Later saves use the same file. A normal stop still saves pending updates.

| Result | Meaning and action |
| --- | --- |
| `MAP_EMPTY` | The map has no keyframes yet |
| `NOT_READY` | SLAM is idle or no mapping has taken place since the map was loaded |
| `MAP_SAVE_FAILED` | Check device storage and retry if SLAM is still running with pending changes |

### cb_slam_set_map_mode

```c
int cb_slam_set_map_mode(cb_t *, uint32_t map_mode);
```

Check for `runtime_map_mode` in `state.capabilities`. During a run, pass `CB_SLAM_LOCALIZATION` to freeze the map or `CB_SLAM_RESUME` to resume mapping. Wait for the first keyframe on a new map. Existing maps are extended in place after alignment. Zero means queued. Passing `CB_SLAM_NEW` or an invalid mode returns `-EINVAL`.

Check `state.last_result`, wait for `map_mode_pending` to clear and verify that `map_mode` is `localization` or `resume`. The `run_id` and `epoch` stay unchanged. If `map_pending_save` is true, save manually or stop normally to retain previous work.

### cb_slam_set_processing

```c
int cb_slam_set_processing(cb_t *, int backend_enabled, int dense_reconstruction);
```

While idle, this function sets the defaults. During a run, use these parameter combinations to change processing.

| `backend_enabled` | `dense_reconstruction` | Camera behavior |
| --- | --- | --- |
| 0 | 0 | Pause the mapping backend and continue frontend tracking |
| 1 | 0 | Build a sparse map |
| 1 | 1 | Build a dense map |

The camera keeps the frontend state and existing map. When the backend resumes, it processes only new frames. Wait for `state.processing_options_pending` to become false and verify `state.backend_enabled` and `state.dense_reconstruction` before submitting another change.

### cb_slam_set_elevator

```c
int cb_slam_set_elevator(cb_t *, int enabled);
```

Nonzero enables elevator motion estimation, zero disables it. Disabled by default. Call while idle or running; confirm through `state.elevator_enabled`, `elevator_options_pending` and operation result.

### cb_slam_refresh_maps

```c
int cb_slam_refresh_maps(cb_t *);
```

Request a map catalog refresh; read JSON `map_catalog`.

### cb_slam_subscribe

```c
int cb_slam_subscribe(cb_t *, int preview, int map);
```

Nonzero `preview` / `map` subscribe to tracking image / map. Data delivery changes while SLAM keeps running.

### cb_slam_imu_upload_blocked

```c
int cb_slam_imu_upload_blocked(cb_t *);
```

The function returns `1` when IMU upload is paused, `0` when upload is allowed and a negative value on error. LOCAL connections always return `0`. When the USB restriction ends, call `cb_set_imu_output()` to resume upload.

### cb_slam_set_pose_callback

```c
typedef void (*cb_slam_pose_callback)(const cb_slam_pose *pose, void *user);
int cb_slam_set_pose_callback(cb_t *, cb_slam_pose_callback callback, void *user);
```

Register one callback per handle. A successful call returns 0 and subscribes automatically. Delivery resumes after reconnection. Read-only clients can omit `cb_slam_start()` and `cb_slam_subscribe()`. Delivery begins after initialization and any required map alignment.

The SLAM worker passes each new valid pose and the registered `user` pointer to the callback in order. Copy `*pose` before returning if needed later. Avoid blocking and never call `cb_close()` inside the callback.

Pass `NULL` to unregister. Replacing or removing a callback from an application thread waits for the previous invocation to finish. A callback may unregister itself. The latest pose remains available through `cb_slam_get_pose()`.

### cb_slam_get_pose

```c
int cb_slam_get_pose(cb_t *, cb_slam_pose *);
```

Copy the latest valid pose and retain the cached value. Compare `timestamp_monotonic_ns` between calls to detect a new sample. The function returns `-EAGAIN` when the pose is unavailable or the connection has closed.

### cb_slam_get_json

```c
int cb_slam_get_json(cb_t *, char **out_json);
```

The SDK returns a NUL-terminated UTF-8 status snapshot and retains pending images and map updates. The snapshot contains the runtime state in `state`, the pose in `pose`, the list of maps in `map_catalog` and field descriptions in `descriptors`. JavaScript applications can preserve 64-bit identifiers and timestamps as strings or `BigInt` values.

### cb_slam_poll_json

```c
int cb_slam_poll_json(cb_t *, char **out_json);
```

Read the status JSON and consume pending images and map updates. Use one reader thread per handle. Other threads can call `cb_slam_get_json()` for a status snapshot.

### cb_slam_free_json

```c
void cb_slam_free_json(char *);
```

Release the string returned by `cb_slam_get_json()` or `cb_slam_poll_json()`. Free each pointer once. The function accepts `NULL`.

### cb_slam_clear_view

```c
int cb_slam_clear_view(cb_t *);
```

Clear local SDK display caches, retaining algorithm state and the on-device map. Resubscribe and synchronize to restore the display.

## Calibration API

See [Chapter 1](chapter-1.md#camera-calibration) for the workflow. Query state and confirm the device is idle before starting.

### cb_calibration_command

```c
int cb_calibration_command(cb_t *host, enum cb_calibration_action action,
                           const cb_calibration_options *options,
                           uint64_t request_id);
```

Select a [calibration action](#calibration-actions-and-reports) with `action`. `CB_CALIBRATION_START_CAMERA` uses the Triple Sphere model and an AprilGrid target and requires `options`. The default limits are 2 to 587 tags, a positive black tag edge length of up to 2 metres and a gap ratio from 0 to 2. When the camera reports `calibration_targets`, use the limits listed there. Other actions accept `NULL`. To select a camera model or use ChArUco, call `cb_calibration_start_camera()` below.

### cb_calibration_start_camera

```c
int cb_calibration_start_camera(cb_t *host, const cb_camera_calibration_options *options,
                                uint64_t request_id);
```

Start joint camera and IMU capture. Confirm that the camera has valid IMU noise parameters, send `CB_CALIBRATION_ENTER` and wait for calibration mode. Zero-initialize `cb_camera_calibration_options`, set `options.struct_size = sizeof(options)` and fill in the fields for your target.

| Field | Value |
| --- | --- |
| `camera_model`, `camera_model_id` | Set `camera_model` to `CB_CALIBRATION_TRIPLE_SPHERE` or `CB_CALIBRATION_KB4`. A nonempty `camera_model_id` takes precedence. See `camera_models` in the calibration status for available IDs |
| `target_type` | Choose `CB_TARGET_APRILGRID` or `CB_TARGET_CHARUCO`. `CB_TARGET_CHESSBOARD` is available only for epipolar validation |
| `rows`, `cols` | Count tags for AprilGrid. For ChArUco, count all squares, including the outer ring |
| `size_metres` | For AprilGrid, measure the outer edge of one black tag border. For ChArUco, measure one square edge. Enter the length in metres |
| `tag_spacing` | For AprilGrid only, divide the gap between adjacent tags by the black tag edge length |
| `charuco_layout` | Choose `CB_CHARUCO_TOP_LEFT_BLACK` for a black top-left square or `CB_CHARUCO_TOP_LEFT_MARKER` for a marker. With an even number of columns you can also use `CB_CHARUCO_AUTO` |
| `charuco_dictionary` | Select a dictionary name from `charuco_dictionaries` in the calibration status. Leave it empty to use the camera default |

Check for `CB_CAP_KB4_CHARUCO` before using KB4 or ChArUco. Call `cb_get_calibration_status()` to read the available models, dictionaries and target limits in `calibration_targets`. This example uses a 6 × 6 AprilGrid with a black tag edge length of 35.2 mm.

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

After a return value of `0`, match `CB_EVENT_CALIBRATION_STATUS` by `request_id` and check `ok` and `error` in the JSON reply. On `-EAGAIN`, wait for the camera to update its calibration status and retry. On `-ENOTSUP`, check the supported options. On `-EINVAL`, check the structure size, target dimensions and layout.

### cb_get_calibration_status

```c
int cb_get_calibration_status(cb_t *host, char *json, size_t capacity);
```

Copy NUL-terminated status JSON; return 0 on success, not length or required capacity. Insufficient capacity returns `-ENOSPC`. Reads only cache, initially possibly `{}`. Report chunks do not replace the cache.

### cb_get_calibration_preview

```c
int cb_get_calibration_preview(cb_t *host, uint64_t after_sequence,
                               cb_calibration_preview *info,
                               uint8_t *jpeg, size_t *jpeg_size);
```

jpeg_size is byte capacity on input and actual length on success. Return `-EAGAIN` if no new frame, or `-ENOSPC` with required size if too small. A larger frame may arrive during retries. Advance after_sequence only after success; use 0 initially and on reconnection.

### cb_request_calibration_report

```c
int cb_request_calibration_report(cb_t *host,
                                  enum cb_calibration_report_kind kind,
                                  uint32_t revision, uint32_t offset,
                                  uint64_t request_id);
```

Read chunks asynchronously by kind, revision and offset, through status events with matching request IDs. Reports persist. Devices retaining only older YAML can return current parameters. See [Calibration actions and reports](#calibration-actions-and-reports) for assembly.

### Calibration actions and reports

| `cb_calibration_action` | Value | Purpose |
| --- | --- | --- |
| `CB_CALIBRATION_STATUS_QUERY` | 0 | Query status |
| `CB_CALIBRATION_ENTER` | 1 | Enter after stopping SLAM and recording |
| `CB_CALIBRATION_START_IMU` | 2 | Capture static IMU data |
| `CB_CALIBRATION_START_CAMERA` | 3 | Start joint capture with valid IMU noise parameters |
| `CB_CALIBRATION_SOLVE` | 4 | Solve; static tasks require 7,200 seconds of continuous stationary capture |
| `CB_CALIBRATION_CANCEL` | 5 | Cancel capture or solving except during write/readback |
| `CB_CALIBRATION_LEAVE` | 6 | Leave after completion or cancellation |

Calibration status JSON has `version: 1`, `active`, `task`, `phase`, `step`, `error` / `warning`, counts and progress. Status events also carry chunks; inspect `ok` / `error` for request results.

Reports available in normal mode:

| Kind | Value | Content |
| --- | --- | --- |
| `CB_CALIBRATION_REPORT_CURRENT` | 0 | Current parameters |
| `CB_CALIBRATION_REPORT_JOINT` | 1 | Joint report |
| `CB_CALIBRATION_REPORT_IMU` | 2 | Static report |

All three report kinds currently use `version: 1`. A `warning` can accompany
successfully saved results. Display it and use `phase` and `ok` / `error` to
interpret task and request state. See [Chapter 1](chapter-1.md#camera-calibration)
for Viewer operations and report viewing.

Start with `revision=0, offset=0`. Matching status events contain `report_chunk:{kind,revision,offset,total,data}`. Chunks are at most 8,192 bytes; reports at most 2 MiB. Decode JSON escaping, append `data` as ASCII bytes. Keep revision, use received byte count as offset, and generate a new request ID each time. Compare assembled FNV-1a-32 with revision before parsing. Restart at 0 on report change or disconnection.

## Terminal API

USB uses the debug channel; LOCAL creates a private shell with caller permissions. Both are independent of the user ACM channel. Send a newline after commands and inspect output for results.

### cb_debug_open

```c
int cb_debug_open(cb_t *host, const char *port, uint32_t baudrate);
```

Open a terminal. `port` may be NULL; USB also accepts `gser.0` / `bulk0`. `baudrate` is reserved.

### cb_debug_close

```c
void cb_debug_close(cb_t *host);
```

Close this handle's terminal, retaining the control connection.

### cb_debug_write

```c
int cb_debug_write(cb_t *host, const uint8_t *data, size_t size);
```

Queue `size` bytes; return 0 on success, `-ENODEV` if closed or `-EAGAIN` if full. `data` may be NULL when `size=0`.

### cb_debug_read

```c
int cb_debug_read(cb_t *host, uint8_t *data, size_t size, int timeout_ms);
```

Return actual byte count, 0 on timeout or closure, or a negative error. timeout_ms=0 polls, positive limits waiting, negative waits for data or closure. Raw bytes may contain control sequences; add NUL yourself for strings.

### cb_set_terminal_size

```c
int cb_set_terminal_size(cb_t *host, uint16_t cols, uint16_t rows, uint64_t request_id);
```

Set cols columns and rows rows; result is asynchronous. Call on window resize.

## Data structures and units

### Configuration and events

| Structure | Fields |
| --- | --- |
| `cb_config` | `control_port` optional: USB autodiscovers, LOCAL uses default socket; `control_baudrate` reserved and ignored; `callback` / `user` specify event callback |
| `cb_video_config` | `callback` / `user` specify video callback |
| `cb_event` | `type`, `request_id`, `result`, `enabled`, `payload` / `payload_size`, optional `text` |
| `cb_device_config` | `valid_flags`, `frame_rate`, `imu_output_enabled`, `frame_rate_count` |

Event callback: `void(const cb_event*, void*)`; video callback: `void(const cb_video_frame*, void*)`. Check `CB_CONFIG_FRAME_RATE_VALID` / `CB_CONFIG_IMU_VALID` and iterate arrays only up to count.

| `CB_EVENT_` suffix | Handling |
| --- | --- |
| `CONNECTED` / `DISCONNECTED` | Rebuild subscriptions / clear caches |
| `RESULT` | Ordinary control result |
| `METRICS` | System metrics JSON |
| `IMU_STATUS` / `STREAM_STATUS` | IMU upload / capture state |
| `ERROR` / `SENSOR_STATUS` | Error / sensor state |
| `FRAME_META` / `IMU_BATCH` | Corresponding batch decoder |
| `DEVICE_CONFIG` / `STEREO_STATUS` | Corresponding status decoder |
| `DISPARITY` | Paired-frame decoder or getter |
| `RECTIFIED_STEREO` | Read both images and metadata with `cb_decode_rectified_stereo()` |
| `CALIBRATION_STATUS` | Status, operation result or report chunk JSON |
| `CALIBRATION_PREVIEW` | Call `cb_get_calibration_preview()` to read the calibration preview |
| `EPIPOLAR_PREVIEW` | Call `cb_get_epipolar_preview()` to read the epipolar preview and statistics |

### Video, IMU and depth

| Structure | Fields and units |
| --- | --- |
| `cb_video_frame` | `h264` / `h264_size` or `jpeg` / `jpeg_size`, `sequence`, `timestamp_monotonic_ns`, `width` / `height`, `flags`, `exposure_us[2]` (left / right, microseconds) |
| `cb_imu_sample` | `sequence`, `timestamp_monotonic_ns`, `accel[3]` (m/s2), `gyro[3]` (rad/s), `flags`; `temperature` reserved without valid value |
| `cb_frame_meta` | `sequence`, `timestamp_monotonic_ns`, `payload_size`, `width` / `height` / `stride`, `format` / `flags`; no pixels |
| `cb_stereo_mode` | `id`, `width` / `height`, `projection`, `max_fps`, `model_type`; `network_width` / `network_height` describe network input dimensions |
| `cb_stereo_status` | `flags`, `error` / `message`, `mode_id`, `mode_count`, `projection`, `focal_px`, `cx` / `cy`, `vertical_fov_deg`, `maximum_disparity`, `saved_views[2]` |
| `cb_stereo_view_settings` | `mode_id`, `focal_px`, `principal`, `vertical_fov_deg`; `principal` means `cy` in horizontal mode and `cx` in vertical mode |
| `cb_disparity` | `generation`, `frame_id`, `timestamp_monotonic_ns`, `mode_id`, `width` / `height`, `focal_px`, `cx` / `cy`, `baseline_metres`, `disparity_format`, `projection`, `fy`, `vertical_fov_deg` |

Use `CB_VIDEO_TIMESTAMP_VALID`, `CB_VIDEO_EXPOSURE_LEFT_VALID` and `CB_VIDEO_EXPOSURE_RIGHT_VALID` to check the validity of video timestamps and exposure values.

`cb_imu_sample` provides acceleration and angular velocity in sensor coordinates,
with unit conversion applied by the SDK. Apply the calibration file's bias and
matrix corrections, then transform coordinates using the mounting extrinsics.
The interface has no orientation or covariance fields. When publishing ROS
`sensor_msgs/Imu` without an orientation estimate, set
`orientation_covariance[0]` to `-1`. Use the calibrated time offset for precise
image-to-IMU association.

Flags `CB_STEREO_AVAILABLE`, `CB_STEREO_CALIBRATION_VALID`, `CB_STEREO_MODELS_VALID`, `CB_STEREO_ENABLED`, `CB_STEREO_FILTER_SUPPORTED`, and `CB_STEREO_FILTER_ENABLED` may coexist. Projection is `CB_PERSPECTIVE` (0) or `CB_CYLINDRICAL` (1). `CB_DISPARITY_FP16` stores IEEE 754 binary16 bits.

`model_type` is `CB_STEREO_MODEL_STANDARD` (standard accuracy),
`CB_STEREO_MODEL_HIGH_ACCURACY` (high accuracy),
`CB_STEREO_MODEL_ULTRA_HIGH_ACCURACY` (ultra-high accuracy), or
`CB_STEREO_MODEL_UNSPECIFIED` when not reported. `saved_views[0]` and `[1]` hold
saved horizontal and vertical settings.

Allocate each plane as `width × height` 16-bit elements from frame metadata. For perspective, `fx * B / d` gives optical-axis Z; for cylindrical projection it gives the cylinder radius. `fy` means pixels or pixels per radian, respectively. Refresh geometry caches when `generation` changes.

### Pose and calibration data

| Structure | Fields and units |
| --- | --- |
| `cb_slam_options` | `map_name`, `map_mode`, `dense_reconstruction` |
| `cb_slam_pose` | `run_id`, `timestamp_monotonic_ns`, `frame_id`, `epoch`, `position[3]` (m), `quaternion_xyzw[4]` (Hamilton), `velocity[3]` (m/s) |
| `cb_calibration_options` | `tag_rows` / `tag_cols`, `tag_size_metres`, `tag_spacing` |
| `cb_camera_calibration_options` | [Camera model, target type and dimensions](#cb_calibration_start_camera) |
| `cb_calibration_preview` | `width` / `height`: preview dimensions; other fields: `camera_count`, `sequence`, `timestamp_monotonic_ns` |

`cb_slam_pose` has no pose covariance fields. `frame_id` identifies the
associated image sequence; `run_id` identifies the run. See Chapter 1,
[Coordinate frames](chapter-1.md#coordinate-frames), for axis directions,
mounting dimensions, and transforms.

### Map frame and localization state

Initialization sets a new map's origin and horizontal heading, with Z upward.
Localization in a loaded map uses its saved frame. Loop closure and
relocalization can correct the current pose. SDK `state.map_localization`
provides these states:

| State | Meaning |
| --- | --- |
| `MAPPING` | Creating or extending a map |
| `SEARCHING` | Waiting to localize in an existing map |
| `LOCALIZED` | Map matching has succeeded |
| `ODOMETRY` | Recent map matches are unavailable; propagating with VIO |
| `DISABLED` | Backend processing is disabled |

### Elevator state

After the [elevator switch](#cb_slam_set_elevator) is disabled, estimated position and velocity are retained and ordinary localization and mapping resume.

SLAM JSON `state` may include these fields; skip those absent in older firmware:

| Field | Meaning |
| --- | --- |
| `elevator_enabled` / `elevator_active` | Feature enabled / elevator processing active |
| `elevator_options_pending` | Switch waiting for a frame boundary |
| `elevator_phase` | `normal`, `armed`, `accelerating`, `cruising`, `braking`, `stopped` |
| `elevator_displacement_m` / `elevator_velocity_m_s` / `elevator_acceleration_m_s2` | Trip displacement, vertical velocity and acceleration |
| `elevator_height_stddev_m` / `elevator_completed_trips` | Height standard deviation / confirmed trips this run |
| `elevator_mapping_paused` | Map insertion paused due to elevator state |

`elevator_displacement_m` is one trip's vertical displacement; `cb_slam_pose.position` is device position in map coordinates.

### Calibration noise units

Static calibration, joint calibration and SLAM share YAML `calib_pro.imu.noise` parameters:

| Field | Unit |
| --- | --- |
| `gyroscope_noise_density` | (rad/s)/√Hz |
| `gyroscope_random_walk` | (rad/s)/√s |
| `accelerometer_noise_density` | (m/s²)/√Hz |
| `accelerometer_random_walk` | (m/s²)/√s |
| `update_rate` | Hz |

Noise density describes white noise; random walk describes bias random walk. Compare tools using the same data, definitions, units and per-axis or aggregate convention.

## Epipolar validation API

### cb_epipolar_command

```c
int cb_epipolar_command(cb_t *, enum cb_epipolar_action, const cb_epipolar_options *,
                        uint64_t request_id);
```

The device reuses its calibration target detector on the current rectified stereo images. Stop SLAM, recording, and depth inference, and leave calibration mode before starting. Check `CB_CAP_EPIPOLAR_VALIDATION` from `cb_get_device_info()`; the capability is defined in `cb_protocol.h`.

```cpp
cb_epipolar_options options{};
options.struct_size = sizeof(options);
options.tag_rows = 6;
options.tag_cols = 6;
options.tag_spacing = 0.3;
cb_epipolar_command(host, CB_EPIPOLAR_START, &options, cb_next_request_id(host));
```

Commands are asynchronous. Replies use `CB_EVENT_CALIBRATION_STATUS`, the original `request_id`, and `channel: "epipolar"`. The `epipolar` object from `cb_get_calibration_status()` reports task state and errors. Send `CB_EPIPOLAR_STATUS` about every two seconds, including while paused. After 15 seconds without renewal, the device stops validation and restores its original capture rate.

Use `CB_EPIPOLAR_PAUSE`, `CB_EPIPOLAR_RESUME`, `CB_EPIPOLAR_CLEAR`, and `CB_EPIPOLAR_STOP` to control the task. Validation measures actual corner discrepancies without altering calibration or fitting an additional image alignment. See [Chapter 1](chapter-1.md#epipolar-validation) for Viewer operation.

### cb_get_epipolar_preview

```c
int cb_get_epipolar_preview(cb_t *, uint64_t after_sequence, cb_calibration_preview *,
                            char *json, size_t *json_size, uint8_t *jpeg, size_t *jpeg_size);
```

Get the same-frame stereo JPEG and JSON. Both size pointers are input capacities
and output required sizes; JSON size includes its trailing NUL. Query with NULL
buffers, allocate on `-ENOSPC`, and treat `-EAGAIN` as no update.
`cb_calibration_preview.width` is the combined stereo width.
`CB_EVENT_EPIPOLAR_PREVIEW` notifies the application of updated validation previews.

JSON `current` and `total` contain frame and accumulated statistics. Each `points` entry is `[id,xL,yL,xR,yR,yL-yR]`. `grids[0]` and `grids[1]` correspond to the left and right images. Each cell is `[count,signed_mean,mean_absolute_error,RMS,maximum_absolute_error]`; `columns`, `rows`, and `cell_size` describe its layout. Coordinates and errors use native rectified pixels before display rotation. Show unobserved cells as empty rather than treating their zero values as measurements.

## Version and license

The SDK and Viewer use three version numbers. OTA packages use two. These examples assume SDK `1.0.0`.

| Viewer | OTA | Compatibility |
| --- | --- | --- |
| `1.0.3` | `1.0` | Fully compatible across patch releases |
| `1.2.0` | `1.1` | Same major version, shared features available |
| `2.0.0` | `1.0` | Incompatible Viewer major version |

Check `CB_SDK_VERSION` in `cb_sdk.h` at compile time. Call `cb_sdk_version()` or `cb_sdk_version_numbers()` at runtime. Rebuild your application with matching headers and libraries after updating the SDK.

First-party SDK and Viewer code uses Apache-2.0; see each package's `LICENSE`. Third-party components: `cambold_sdk/THIRD_PARTY.md`. Retain applicable licenses and copyright files in distributions.

Site licenses: [Docsify](../assets/vendor/docsify/LICENSE), [Prism](../assets/vendor/prism/LICENSE). Maintenance: repository `docs/WIKI_MAINTENANCE.md`.
