# Chapter 1 · Getting started

This chapter covers camera connection, Viewer operations, and building on Windows.
See [Linux and macOS](#linux-and-macos) for platform differences. Hardware specifications,
connector orientation, and mechanical dimensions are on the [home page](README.md).

## 1. Prepare the camera and computer

Use a 64-bit Windows 10 or 11 computer, the camera, and a USB data cable. For the
first connection, use the supplied short cable and connect directly to the computer.

The camera uses a USB 2.0 High-Speed data connection.

The camera accepts **5 V only**; use a supply capable of at least **2 A**. USB
carries both power and data. If it repeatedly disconnects or re-enumerates, check
the cable, USB port, and power supply first.

| Software | Runs on | Purpose |
| --- | --- | --- |
| CamBold Viewer | Computer | Display images/maps, change settings, start camera tasks |
| Firmware / on-board services | Camera | Capture images/IMU; run depth, SLAM, and calibration |
| CamBold SDK | Your application | Control the camera and receive data |

The camera runs Debian 12. Viewer previews images and controls it over USB.

## 2. Download and open Viewer

Download the Windows executable from [Viewer Releases](https://github.com/camboldvision/cambold_viewer/releases).
Other operating systems currently require a source build. The Windows release
is a single executable: no extraction or installation is required.

### First connection

1. Connect the camera and wait for Windows to recognize its USB interfaces.
2. Open `cambold_viewer.exe`.
3. Select a camera in the top-bar **Device** menu. The serial number after the
   product name identifies each camera. Click **Refresh devices** if needed.
4. Check the upper-right status: **online** confirms the selected camera's control connection.
   The product name appears at the upper left.
5. Click **English** in the top bar if the interface starts in Chinese. The
   language button changes all pages and reports and saves the selection for
   future launches. Use the Chinese-language button to switch back.

Viewer uses Microsoft Edge WebView2. If the runtime is missing, install the **Evergreen Runtime** from
[Microsoft WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2/),
then reopen Viewer.

### Select and switch cameras

Multiple cameras can be attached to one computer. Viewer connects to one at a
time. Select another camera in **Device**, wait for **online**, then start its
preview or other operations. If the active camera is unplugged, select a
remaining camera directly from the list.

Switching stops computer-side rosbag recording and the previous camera's image
preview. Finish recording and stop/save mapping as needed before switching.
After selecting the original camera again, you can check its calibration task status.

Viewer runs one instance per Windows login session, or per user on Linux and
macOS. Launching it again activates the existing window. SDK applications can
select devices as shown in [Chapter 2](chapter-2.md#enumerate-and-open-devices-example).

### Check the connection

If the status is not online:

1. Click **Refresh devices** and select the intended camera.
2. Close SDK applications using that camera. If preview fails to open, close
   Windows Camera and other applications using its video interface.
3. Try a short data cable, connect directly, and allow the camera to boot.
4. Open Windows Device Manager and check for warning icons on camera or USB interfaces.

Firmware exposes standard UVC video and WinUSB control interfaces, each with its
own driver. If installing drivers manually, select the individual interface and
preserve the composite device's other drivers. See [Troubleshooting](#troubleshooting).

## 3. Image preview

The camera provides standard UVC video and can be viewed in Windows Camera.
Use Viewer when you also need source timestamps and IMU data.

1. Open the **Camera** tab.
2. Click **Start preview** under **Live preview**.
3. Click **Stop preview** to stop the stream.

The top-bar **Image** value is the received image rate. Change the requested rate
with **Frame rate**.

### Interface layout

![Camera page layout](../assets/images/viewer-camera.png)

| Area | Controls | Purpose |
| --- | --- | --- |
| Top status bar | CPU, Memory, Temp, Big cores, Image, IMU | Camera load, memory, temperature, big-core frequency, and received data rates |
| Top controls | Language, Device, Frame rate, IMU output, Record rosbag | Interface language, camera selection, capture rate, IMU upload, local recording |
| Camera | Raw preview, depth settings, rectified color, disparity, point cloud | Image preview and measurement |
| SLAM | Mapping, localization, maps, trajectory | Pose estimation and map display |
| Camera calibration | Capture, solve, reports | Camera and IMU calibration |
| Terminal | Camera Linux shell | Files, networking, and application development |

**IMU output** controls upload; **IMU** reports the received rate. Frame rate is
measured in fps (frames per second). Firmware uses the external antenna; connect
the antenna before using wireless features.

Drag the dividers between the preview and depth area, or between images and the
point cloud, to change their screen sizes. This does not change output resolution.

## Depth and point clouds

### Image types

The camera rectifies stereo images before matching them. The pixel offset of a
scene point between the two images is its **disparity**. Disparity, focal length,
and baseline determine distance; valid pixels can then form a 3D point cloud.

| Display | Content |
| --- | --- |
| Live preview | Original stereo fisheye images |
| Rectified left RGB | Rectified color on the same timestamp and pixel grid as disparity |
| Disparity · FP16 | False-color disparity; FP16 is its storage format |
| 3D colored point cloud | The current depth frame, separate from the accumulated SLAM map |

### Enable depth

1. Open the depth settings on the Camera page. Stop and save active SLAM or
   calibration tasks before changing geometry, and disable depth first.
2. Select **Camera use**. With lenses side by side, choose **Horizontal · Perspective**.
3. Choose accuracy and resolution under **Aspect / resolution**; each entry shows its maximum rate.
   **Ultra-high accuracy** supports horizontal perspective at 448 × 256 and 2 fps.
4. In horizontal mode, adjust **Horizontal focal (px)** and **Principal point cy (px)**.
   In vertical mode, use horizontal focal length, **Principal point cx (px)**, and
   **Vertical FOV (°)**. Click **Apply** and wait for camera confirmation.
5. Click **Enable disparity** and check rectified color, disparity, cloud, and actual rate.
6. Click **Disable disparity** to stop depth.

![Depth settings and displays](../assets/images/viewer-depth.png)

Depth is computed on the camera and requires valid calibration and model files.
Presets differ by accuracy class, resolution, and maximum rate; see the
[home page](README.md#depth-output-presets) for the full list.

### Geometry settings

| Setting | Meaning |
| --- | --- |
| Camera use | Horizontal perspective places the lenses side by side. Vertical cylindrical places the left camera above the right; Viewer rotates the preview 90°. |
| Aspect / resolution | Rectified/disparity width × height, with accuracy class and maximum rate shown in each entry. |
| Horizontal focal (px) | Output `fx`. Horizontal mode uses `fy = fx`; vertical mode derives its angular Y scale from FOV. |
| Principal point cy (px) | Horizontal mode, positive downward. Increasing `cy` removes more of the lower scene; `cx` stays at `(width - 1) / 2`. |
| Principal point cx (px) | Vertical mode, in the output grid before display rotation. The Y principal point stays at `(height - 1) / 2`. |
| Vertical FOV (°) | Vertical cylindrical mode, 30°–180°. |

Horizontal and vertical modes save resolution, focal length, principal point, and FOV independently. Switching restores the corresponding settings.

Enabling depth reduces and saves a higher camera rate to the preset limit; a lower rate stays unchanged. After disabling depth, use the top bar to select another rate.

**Disparity filtering** rejects matches outside the right camera's view or at occlusions. It can be switched during operation, defaults to enabled at boot, and is stored only in memory.

### Measurement and 3D controls

In the disparity image, **red is near, blue is far, and black is invalid**.
The device reports the color-scale limit, which is shown in the interface.

Hover over rectified color or disparity to display synchronized crosshairs and
metric readouts in both images. Perspective depth is along the optical axis;
cylindrical depth is radial. The readout also shows the 3D range. Invalid disparity
has no reliable measurement. Glass, reflections, textureless areas, occlusion
boundaries, and distant objects can produce missing or inaccurate depth.

| Action | Effect |
| --- | --- |
| Left drag | Rotate around the selected 3D point |
| Right / middle / Shift + left drag | Pan at the picked point's depth so the selected surface follows the mouse |
| Scroll | Fine zoom |
| Reset view | Restore the initial view |
| Depth limit (m) | Point-cloud display limit, **5 m** by default; adjustable |

If no valid point is selected, the current viewing center is used.

## Epipolar validation

Click **Epipolar validation** in the rectified-image area of the Camera page. Use the same AprilGrid target as joint calibration: Tag36h11 with a two-cell black border. Enter its tag rows, columns, and gap ratio. Physical tag size is not required.

1. Stop SLAM and recording, leave calibration mode, and check the selected resolution, projection, and intrinsics.
2. Click **Start validation**. The device temporarily captures at 30 fps, pauses depth preview, and detects and pairs corners by ID in its actual rectified images.
3. Move the board across the centre, edges, and corners, varying its distance and tilt. The interface shows the current frame's mean absolute error, RMS error, maximum error, and detection rate.
4. Inspect the accumulated error maps for both eyes. Cell colour represents RMS error; grey cells have no observations. Hover to inspect the sample count, signed mean, mean absolute error, RMS, and maximum error. The colour-scale limit is adjustable.
5. Use **Pause** to inspect a frame or **Clear accumulation** to restart sampling. **Save report** writes a standalone HTML file containing images, error maps, and measurement data.

Scroll to zoom both views, drag to pan, and click a corner to inspect its correspondence. Errors use native rectified pixels. Display rotation in vertical mode preserves these units. Current-frame error reads `—` when there are no matched corners.

Stopping validation or closing the window restores the previous capture rate and depth preview state. Validation does not write EEPROM or alter calibration. Stop validation before changing rectification parameters, then start a new run. The device releases the validation task after 15 seconds without a client keepalive.

## Coordinate frames

### Camera and IMU axes

Both frames are right-handed. Their origins are at the camera optical center
and the IMU sensing center, respectively. Directions refer to the device
orientation shown below.

The IMU is to the right of and below the left camera in device coordinates;
right corresponds to camera +X.

![Camera and IMU axis directions](../assets/images/coordinate-frames.en.svg)

| Frame | Positive X | Positive Y | Positive Z |
| --- | --- | --- | --- |
| Camera | Toward the device's right side | Downward | Forward, along the lens |
| IMU | Toward the device's left side | Downward | Toward the rear of the device |

The IMU directions follow from the camera–IMU calibration. The rotation block
of `T_cam_imu` maps IMU vectors into camera coordinates. Its columns are the
IMU X, Y, and Z axes expressed in the camera frame. Ignoring small mounting
angles:

```text
R_cam_imu ≈ [ -1   0   0 ]
            [  0   1   0 ]
            [  0   0  -1 ]
```

The diagram shows nominal directions; use the device's calibration for exact
transforms.

### IMU mounting position

![CAD dimensions of the IMU mounting position in mm](../assets/images/IMU_extrinsic.jpg)

The dimensions use the enclosure surfaces as references:

| Mounting dimension | Distance (mm) |
| --- | --- |
| IMU center to enclosure front surface | 13.07 |
| IMU center to enclosure right side in front view | 22.04 |
| IMU center to enclosure bottom surface | 4.60 |

For robot integration, calculate the mounting translation from the chosen
enclosure or robot-base origin. See the [mechanical dimensions](README.md#mechanical-dimensions)
for mounting holes.

### Poses and coordinate transforms

`T_A_B` maps coordinates from frame B into frame A. Apply composed transforms
from right to left. SLAM outputs the IMU-to-map transform `T_map_imu`, with
position in metres, Hamilton `x, y, z, w` quaternions, and velocity along map axes.

Depth points use the rectified left optical frame. The SLAM descriptor's
`T_imu_camera` maps this frame into the IMU frame:

```text
p_map = T_map_imu × T_imu_camera × p_camera
```

YAML `cam0.T_cam_imu` maps IMU coordinates into the original left-camera frame;
`T_imu_camera` includes the current image rectification rotation.

For an enclosure or robot-base frame named `body`, the mounting transform
`T_body_imu` maps IMU coordinates into that frame. The body pose is:

```text
T_map_body = T_map_imu × inverse(T_body_imu)
```

## SLAM and maps

**SLAM** means simultaneous localization and mapping. The camera estimates its
pose while moving and combines observations in one coordinate frame. Maps can
be saved and loaded; their default location is `/data/share`.

New maps use the current projection, resolution, frame rate, focal length, and
principal point. Configure these on the Camera page before starting. For a first
test, use a short, well-lit indoor route with visible texture.

### Create a map

1. Open **SLAM**. The top-bar online state confirms camera control; the SLAM
   page's **READY** state confirms its separate algorithm connection.
2. Select **New map** and enter a name such as `office_1`. Letters, numbers,
   and underscores are convenient.
3. Enable **Backend processing**. **Dense reconstruction** is off by default;
   enable it for a colored dense map.
4. Leave **Elevator motion estimation** off for normal indoor testing.
5. Click **Start**. Keep the camera still briefly or move smoothly with parallax
   while initialization completes.
6. Walk slowly with sufficient overlap between successive views; revisit a known area.
7. Once the first keyframe appears, click **Save map** to save progress while SLAM keeps running.
   The first save adds the map to the list. **Save status** shows the number of manual saves in this run.
   You can save again after new changes.
8. When finished, click **Stop and save** to save later changes. Wait for completion before exiting or removing power.

![SLAM page and runtime controls](../assets/images/viewer-slam.png)

**Keyframes** are representative views retained by the algorithm. **Sparse map
points** are 3D features used for localization; dense reconstruction adds colored
geometry from depth. **Loop closure** recognizes a previously visited place and
corrects the map, updating existing keyframes and point clouds together.

Keyframe selection and map-point creation depend on observation quality and
motion. Image, pose, and map update rates are independent.

### Load a map

| Mode | Selection | Map behavior |
| --- | --- | --- |
| New map | Enter a new name | Saves a new map. Reusing a name asks for confirmation and backs up the old map. |
| Resume mapping | Select a saved map and refresh the list if needed | Extends it in place after relocalization. |
| Localization only | Select a saved map | Freezes the map and retains earlier mapping work. |

Use **Operating mode** to switch between **Localization only** and **Resume mapping**
without interrupting tracking. Wait for the first keyframe on a new map.
You can save earlier mapping work after switching to localization or pausing the backend.
Localization-only runs need no save. Stop before changing maps, rebuilding, or copying the database.

Maps such as `office_1.db` live in `/data/share`. See [Files, terminal and networking](#files-terminal-and-networking)
for retrieval. Loading restores the map's camera geometry. Point toward a known,
textured scene, move slowly, and wait for relocalization. Valid poses then use
the loaded map's coordinate frame.

### Processing switches and display layers

Processing switches change computation on the camera. Wait for confirmation
after changing them; they can be used during a session.

| Switch | Behavior |
| --- | --- |
| Backend processing | Disabling also disables dense reconstruction. Frontend poses and the existing map are retained; re-enabling resumes map processing. |
| Dense reconstruction | Disabling continues sparse mapping and retains existing dense data. Re-enabling processes new frames only. |
| Elevator motion estimation | Disabled by default; can be changed while running. Enable before entering an elevator and initialize in a normal environment first. |

Sparse cloud, dense cloud, keyframe frusta, and motion trail switches affect
computer-side display independently of reconstruction mode. Existing sparse and
dense clouds can be displayed together. Disabling dense reconstruction retains
the existing dense cloud for display.

Both clouds use sphere-shaped points with a fixed screen size. Sparse mapping
does not inherit the selected depth model's rate limit. Enabling independent
depth preview still applies that depth mode's camera rate limit.
Scroll the left panel to see layers and subscriptions:

![SLAM display layers and subscriptions](../assets/images/viewer-slam-layers.png)

During dense SLAM, the USB SDK pauses its IMU upload to reduce bandwidth. You can
re-enable upload after disabling dense reconstruction or stopping SLAM. On-board
LOCAL SDK subscriptions are unaffected.

### Tracking and trajectory display

| Control or graphic | Meaning |
| --- | --- |
| Thick green frustum / yellow frusta | Live camera pose / keyframes, showing position and orientation |
| Left tracking image | Green boxes mark features associated with map landmarks |
| Motion trail | Continuous position history, useful for short movements and elevator height changes |
| Follow camera | View follows camera position and rotation |
| Reset view / Top view | Restore view / look down on the route |
| Scale bar | Scale at the current viewing-center depth |
| Data subscriptions | Receive tracking images and map clouds |
| Pause display / Clear display | Pause drawing / clear local display caches; the algorithm continues |

The motion trail records at **20 Hz**, up to **60,000 points (about 50 minutes)**.
Old points are removed automatically. Hiding it keeps recording; a new session
or Clear display resets it. **Loop closure updates keyframes and map clouds,
but does not rewrite the recorded motion trail.** The trail is for display.

Map distances use metres, with Z vertical. Elevator displacement describes one
ride; map Z is the camera's position in the map. Height may be corrected when
a stop is confirmed.

## Record a rosbag

Viewer records stereo images and IMU to **ROS1 bag** files on the computer.

1. Check available disk space.
2. Click **Record rosbag...**, then **Choose...** to select a local path.
3. Select **Images** and/or **IMU**.
4. Click **Start recording** and verify recording before moving.
5. Click **Stop recording** and wait for the file to close before exiting or copying it.

![Recording dialog](../assets/images/viewer-recording.png)

IMU recording is unavailable during USB dense SLAM, as described above.

| Topic | Data | frame_id |
| --- | --- | --- |
| `/camera/left/image/compressed` | Left JPEG, `sensor_msgs/CompressedImage` | `camera_left_optical` |
| `/camera/right/image/compressed` | Right JPEG, `sensor_msgs/CompressedImage` | `camera_right_optical` |
| `/imu/data` | `sensor_msgs/Imu`, m/s² and rad/s | `imu_link` |

Recording uses camera source timestamps, with image time at exposure midpoint.
IMU supplies acceleration and angular velocity only; `orientation_covariance[0] = -1`.
In ROS1, inspect with `rosbag info capture.bag` and replay with `rosbag play --clock capture.bag`.

## Camera calibration

Calibration determines lens intrinsics, stereo extrinsics, and camera–IMU
extrinsics. Factory calibration supports depth and SLAM. Recalibrate after
changing lenses, focus, or mechanical assembly.

Open **Camera calibration → Enter calibration mode** and confirm. Tasks continue
on the camera until completion or cancellation. Regular IMU and SLAM bulk data
are paused. Parameters live in EEPROM at `/data/eeprom/camera_imu_calibration.yaml`
and survive a system firmware flash.

![Calibration page](../assets/images/viewer-calibration.png)

### Static IMU calibration

Static noise and joint calibration update different sections of the same YAML.
**If valid IMU noise parameters are already present, proceed directly to joint calibration.**

To measure noise again:

1. Fix the camera securely, avoid vibration, and maintain stable power.
2. Click **Start stationary capture**. Keep it still for at least **120 continuous
   minutes**. The camera owns the timer; motion or missing data restarts it.
3. Click **Fit and save noise parameters** when available and wait for write/read-back success.

Stop stationary capture or Cancel current task discards unsaved capture data
and retains existing calibration.

Open **View calibration results → Static IMU noise report** to see all six Allan
plots and noise parameters. The example below is from a real camera capture;
blue is measured, green is fitted.

![Six-axis IMU Allan deviation curves](../assets/images/viewer-imu-allan.png)

If an axis's random walk cannot be identified independently, the report explains
the limitation and saves a conservative upper bound.

### Target preparation and joint capture

Use a **Tag36h11 AprilGrid**, as described in [Kalibr's target guide](https://github.com/ethz-asl/kalibr/wiki/calibration-targets).
Enter the physical target's dimensions:

| Field | Default | Meaning |
| --- | --- | --- |
| Tag rows / columns | 6 / 6 | Number of tags in each direction |
| Black tag size (m) | 0.0352 | `tagSize`, excluding white spacing |
| Tag gap / black tag size | 0.3 | `tagSpacing` |

![Calibration motion: third-person view and synchronized camera view](../assets/images/calibration-motion.gif)

1. Fix a flat, accurately sized target under uniform lighting. Secure both
   lenses so they remain fixed as the camera moves.
2. Enter its dimensions and click **Start joint capture**.
3. Move and tilt the camera to cover the image. Aim for over 90% coverage in
   both views; green dots show previous detections.
4. Perform rotations and translations along all three axes. For X/Y rotations,
   move along an arc centered on the target while keeping the camera aimed at it.
   Keep images sharp and avoid glare and motion blur.
5. Add a short period of combined multi-axis motion with the target visible.
6. Click **Finish capture and calibrate**. Solving requires at least 60 valid
   observation sets, 1,000 IMU samples, and a minimum 10-second IMU span.
7. Wait for data checks, left/right intrinsics, stereo, IMU initialization, joint
   optimization, validation, and saving. Write/read-back cannot be cancelled.

### View and back up results

Results can be read in normal mode. Select current parameters, the joint report,
or the static report under **View calibration results**. In the joint report:

1. Check **Joint stereo optimization** for duration, iteration count, and
   termination reason. If an iteration-limit warning says a result was retained,
   inspect the report and validation results before deciding whether to recalibrate.
2. Inspect each camera's RMS, per-frame errors, and **Corners and projections in
   the worst frame** for blur, glare, or corner detection errors. Error statistics,
   coverage, and the worst-frame view all use retained corners.
3. Leave calibration mode, select the intended output resolution, projection,
   and focal length on the Camera page, then run [Epipolar validation](#epipolar-validation).
   Cover the center, edges, and corners with the target.

Reprojection errors use original-image pixels. Epipolar validation uses the
current rectified-image pixels; the report's epipolar angular error uses mrad.
Read each metric in its stated unit. Repeat validation after changing output
resolution or focal length.

The **Optimization cost** plot shows progress within the current solving stage.
Read pixel RMS and error curves in the completed report.

| File | Path |
| --- | --- |
| Current calibration | `/data/eeprom/camera_imu_calibration.yaml` |
| Previous calibration | `/data/share/camera_imu_calibration.previous.yaml` |
| Joint report | `/data/share/calibration/joint_report.json` |
| Static report | `/data/share/calibration/imu_report.json` |
| Accumulated static statistics for refitting | `/data/share/calibration/imu_statistics.json` |

## Files, terminal and networking

USB exposes an MTP device named `CamBold Cx`. Windows and Linux can access it
directly; macOS requires an MTP application. It provides access to `/data/share`.
Use `sudo` when managing protected files from the camera shell.

![Windows MTP device](../assets/images/Windows_MTP.png)

## Terminal login

1. Keep USB connected and open **Terminal**.
2. At the login prompt enter **cambold**.
3. Enter the factory password **cambold**. Password characters are not displayed.
4. Type commands at the shell prompt, such as `cambold@...:~$`.

![Viewer terminal](../assets/images/terminal.png)

Run these commands individually **inside Viewer Terminal**:

```bash
ls -lh /data/share
df -h /data
free -h
hostname -I
```

They show shared files, storage, memory, and camera IP addresses. Use `top` to
view processes (`q` exits), `passwd` to change the password, and `sudo` for
administrator privileges.

### Wi-Fi and remote access

In Viewer Terminal:

```bash
nmcli device status
nmcli device wifi list
sudo nmcli --ask device wifi connect "YourWiFi"
hostname -I
```

Replace `YourWiFi`, enter its password, and note the IP. With both devices on
reachable networks, use SSH and SCP from Windows PowerShell:

```powershell
ssh cambold@192.168.1.100
```

Verify the device fingerprint on first connection and enter its account password.
Commands now run on the camera; `exit` leaves the session. To download a map,
run this on the computer:

```powershell
scp cambold@192.168.1.100:/data/share/office_1.db .
```

The final `.` means the computer's current directory. To upload:

```powershell
scp .\my_file.txt cambold@192.168.1.100:/data/share/
```

MTP is also available for direct file transfers.

## Settings and firmware

### Configuration files

Frame rate, active projection, and the separate depth settings for both projections
persist in `/data/eeprom/camera_config.json`. Calibration is stored as
`camera_imu_calibration.yaml` in the same directory. Wait for write confirmation.
Disparity filtering, the elevator switch, and data subscriptions are runtime controls.

The **16 KiB EEPROM** stores device parameters. Calibration belongs to a specific
camera; record its device identity when backing up. In the camera terminal:

```bash
cp /data/eeprom/camera_imu_calibration.yaml /data/share/camera_imu_calibration.backup.yaml
```

Copy the backup to the computer with MTP or SCP.

### Full firmware upgrade

Flashing rewrites the system. Back up maps, user files, and device calibration,
and use firmware matching the hardware revision. Use the supplied firmware,
Rockchip Windows driver, and RKDevTool package.

Install the driver, open RKDevTool, then run in the camera terminal:

```bash
sudo reboot loader
```

The camera leaves normal USB mode and enters Loader mode. Once RKDevTool detects
it, select matching firmware and keep power/USB connected throughout flashing.
After reboot, reopen Viewer and check connection, images, and calibration.

## Build from source on Windows

Build from source to modify the interface, debug, or use unreleased source changes.

### 1. Install development tools

The Windows build uses **MSYS2 UCRT64**:

| Tool | Purpose |
| --- | --- |
| Git | Download/update source |
| GCC / G++ (MinGW-w64) | Compile C/C++ into Windows executables |
| CMake | Configure the project and generate build rules |
| Ninja | Execute the build rules |

1. Download the x86_64 installer from [MSYS2](https://www.msys2.org/). This example
   uses its default location, `C:\msys64`.
2. Open **MSYS2 UCRT64** from the Start menu; check that its prompt says UCRT64.
3. Update packages:

```bash
pacman -Syu
```

If prompted to close the terminal, do so, reopen UCRT64, and repeat until updates finish.

4. Install the build tools, answering `Y` when asked:

```bash
pacman -S --needed git mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-ninja
```

5. Verify each tool:

```bash
git --version
gcc --version
g++ --version
cmake --version
ninja --version
```

Viewer uses C++ and embedded web pages. SDK/Viewer repositories bundle their
third-party source; Windows runs the interface through WebView2 Runtime.

### 2. Download sibling repositories

Continue in MSYS2 UCRT64:

```bash
mkdir -p /c/CamBold
cd /c/CamBold
git clone https://github.com/camboldvision/cambold_sdk.git
git clone https://github.com/camboldvision/cambold_viewer.git
```

`/c/CamBold` is `C:\CamBold` in Explorer. Keep this layout:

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

Viewer references the sibling `cambold_sdk`. Alternatively, choose **Code →
Download ZIP** in each repository, extract completely, and rename the directories
to match this layout.

### 3. Configure, compile and run

From `/c/CamBold`:

```bash
cd /c/CamBold
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
```

`-S` is the source directory, `-B` the build directory, and `Release` enables
release optimization. The first command configures; the second compiles. Use
`--parallel 2` instead if memory is limited. Successful configuration prints
`Configuring done` and `Generating done`; compilation should finish without
`FAILED` or `error:`. The executable is:

```text
C:\CamBold\build\viewer\cambold_viewer.exe
```

Close the running Viewer before launching the newly built executable:

```bash
./build/viewer/cambold_viewer.exe
```

## Linux and macOS

Features, map formats, and APIs are shared. Keep both repositories as siblings.

### Linux (Ubuntu / Debian computer)

For Ubuntu 22.04 / Debian 12 with WebKit2GTK 4.1:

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

Some older distributions provide `libwebkit2gtk-4.0-dev`; CMake falls back to 4.0.
If configuration disables Viewer, check GTK3 and WebKit2GTK development packages.

### macOS

> macOS support is currently incomplete and is not the recommended development platform.

Install Apple's command-line tools:

```bash
xcode-select --install
```

Install [Homebrew](https://brew.sh/) and follow its `brew shellenv` instructions:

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

Viewer uses system WebKit. Raw USB capture currently requires **sudo** and the
Mac user's administrator password. MTP and user ACM may be unavailable during
capture and can re-enumerate after release. SSH/SCP remain alternatives.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Camera online, SLAM cannot start | Wait for the separate READY handshake and read the SLAM error. Reopen Viewer after a service restart if needed. |
| Depth Apply fails / camera busy | Stop and save SLAM, disable depth, leave calibration, then apply. Check calibration, EEPROM, and logs if it persists. |
| Raw image works; rectified/cloud views are empty | Check depth enable, calibration/model availability, and valid scene disparity. |
| Large calibration errors | Check target size, lens fixation, sharpness, glare, coverage, multi-axis motion, and error frames; then run epipolar validation. |
| Viewer turns white or reports out of memory after extended use | Reopen Viewer and check the on-device task status; calibration continues on the camera. |
| SSH cannot connect | Check IP/network in USB Terminal. Verify device identity before accepting a changed fingerprint after flashing. |
| USB, SSH, and MTP all stop responding | Restore connectivity, then [export diagnostics](chapter-3.md#troubleshooting-records). |

When reporting a problem, include Viewer/firmware versions, device name, steps,
and the exact error. Include diagnostics and service logs where relevant.
