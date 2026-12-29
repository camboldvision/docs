# Chapter 1 · Getting started

[Firmware update](#firmware-update) · [Troubleshooting](#troubleshooting) · [Hardware specifications and dimensions](README.md)

## 1. Prepare the camera and computer

Connect the camera directly to your computer with the supplied USB data cable. Use a **5 V** USB port that can supply at least **2 A**.

## 2. Download and open Viewer

On 64-bit Windows 10 or 11, download `cambold_viewer.exe` from [Viewer Releases](https://github.com/camboldvision/cambold_viewer/releases). For other systems, see [Linux and macOS](#linux-and-macos).

### First connection

1. Double-click `cambold_viewer.exe`. If Windows reports that WebView2 is missing, install the [Evergreen Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) and reopen Viewer.
2. Select your camera from the **Device** menu at the top. Wait for **online** in the upper-right corner.

Use the language switch at the top of Viewer to choose English or Chinese.

### Select and switch cameras

If you have several cameras connected, select one by serial number under **Device**. Switching cameras stops the previous preview and recording. Save your map before switching.

### Check the connection

If Viewer shows **offline**, click **Refresh devices** and select the camera again. If the camera is missing from the list, try another USB data cable or port.

## 3. Image preview

Open the **Camera** tab and click **Start preview** under **Live preview**. If the preview stays blank, close other applications using the camera and restart the preview.

### Interface layout

![Camera page layout](../assets/images/viewer-camera.webp)

| Task | Action |
| --- | --- |
| Set the frame rate | Choose a value from **Frame rate** at the top. |
| Check the actual frame rate | Read **Image** at the top in frames per second (fps). |
| Check the IMU data rate | Enable **IMU output** and read **IMU** at the top in Hz. |
| Resize the views | Drag the dividers between the preview, depth image and point cloud. |
| Record images and IMU data | Click [**Record rosbag…**](#record-a-rosbag) at the top. |

## Depth and point clouds

### Image types

| Display | Content |
| --- | --- |
| **Live preview** | Original images from the left and right cameras |
| **Rectified left RGB** | The left image after distortion correction. Point to a location to measure its distance |
| **Disparity · FP16** | Colors indicate how near or far objects are |
| **3D colored point cloud** | The position and color of each point in the current frame |

### Enable depth

1. Open the **Camera** tab. Finish any active mapping or calibration first.
2. Select the orientation under **Camera use**. For side-by-side lenses, choose **Horizontal · Perspective**.
3. Choose a [depth preset](README.md#depth-output-presets) under **Aspect / resolution** and click **Apply**.
4. Click **Enable disparity** to view the rectified image, disparity and point cloud. Click **Disable disparity** before changing geometry settings.

![Depth settings and displays](../assets/images/viewer-depth.webp)

### Geometry settings

| Setting | Meaning |
| --- | --- |
| Camera use | Horizontal perspective places the lenses side by side. Vertical cylindrical places the left camera above the right; Viewer rotates the preview 90°. |
| Aspect / resolution | Rectified/disparity width × height, with accuracy and maximum frame rate. Ultra-high accuracy supports horizontal perspective at 448 × 256 and 2 fps. |
| Horizontal focal (px) | Output `fx`. Horizontal mode uses `fy = fx`; vertical mode derives its angular Y scale from FOV. |
| Principal point cy (px) | Horizontal mode, positive downward. Increasing `cy` removes more of the lower scene; `cx` stays at `(width - 1) / 2`. |
| Principal point cx (px) | Vertical mode, in the output grid before display rotation. The Y principal point stays at `(height - 1) / 2`. |
| Vertical FOV (°) | Vertical cylindrical mode, 30°–180°. |

Horizontal and vertical modes save resolution, focal length, principal point, and FOV independently. Switching restores the corresponding settings.

If the frame rate exceeds the preset limit, the camera lowers it to the limit and saves the new rate. After disabling depth, choose another rate in the top bar.

**Disparity filtering** reduces errors near occlusions. The camera enables it at startup.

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

Use the [AprilGrid target for joint calibration](#target-preparation-and-joint-capture) to check how well corresponding points in the two images align. Use Tag36h11 tags with a two-cell black border.

1. Stop SLAM and recording and leave calibration mode. On the **Camera** tab, choose the resolution, projection and focal length you plan to use.
2. Click **Epipolar validation** in the rectified image area. Enter the tag rows, columns and gap ratio, then click **Start validation**.
3. Move the target across the center, edges and corners of the image. Vary its distance and angle.
4. Check both error maps. Move the board into any gray cells to collect samples there. The cell color shows the root mean square error. Hover over a cell to see sample counts and errors.
5. Click **Save report** and open the HTML file in a browser.

Scroll to zoom both images, drag to pan and click a corner to see its match. Errors are measured in rectified image pixels. A dash indicates that the frame has no matching corners.

Click **Pause** to inspect the current results or **Clear accumulation** to start collecting fresh samples. During validation, the camera captures images at 30 fps and pauses depth preview. Closing the validation window restores the previous frame rate and preview settings.

## Coordinate frames

### Camera and IMU axes

Both frames are right-handed. Their origins are at the camera optical center
and the IMU sensing center, respectively. Directions refer to the device
orientation shown below.

The IMU is to the right of and below the left camera in device coordinates;
right corresponds to camera +X.

![Camera and IMU axis directions](../assets/images/coordinate-frames.en.webp)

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

![CAD dimensions of the IMU mounting position in mm](../assets/images/IMU_extrinsic.webp)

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

Use **SLAM** to create a map as you move or to locate the camera on a saved map.

### Create a map

1. Open **SLAM** and wait for **READY**.
2. Under **Operating mode**, select **New map** and enter a name such as `office_1`. If you reuse a name, the camera asks for confirmation and backs up the old map.
3. Enable **Backend processing**. For a detailed color map, enable **Dense reconstruction**.
4. Click **Start**. Hold the camera still or move it gently while it initializes.
5. Move slowly in good light, keeping some of the same features in successive views. Retrace part of your route to help the camera correct the map.
6. Click **Stop and save** when finished. Wait for saving to finish before closing Viewer or removing power.

![SLAM page and runtime controls](../assets/images/viewer-slam.webp)

After the first keyframe appears, click **Save map** to save progress while mapping continues.

### Load a map

1. Under **Operating mode**, choose **Resume mapping** to extend the map or **Localization only** to track the camera on the existing map.
2. Select a map under **Saved maps**.
3. Click **Start**. Point the camera at a familiar part of the scene and move slowly until the map shows the camera’s position and orientation.

You can switch between these modes while tracking. After switching to **Localization only**, you can still save earlier mapping work.

To copy a map to your computer, stop SLAM and open the [shared folder](#files-terminal-and-networking). Each file uses the map name, for example `office_1.db`.

### Processing switches and display layers

| Switch | Behavior |
| --- | --- |
| Backend processing | Turning this off pauses mapping and dense reconstruction while the camera continues tracking position and orientation |
| Dense reconstruction | Turn this on to generate a colored dense point cloud. Turning it off keeps the existing dense cloud and generates only sparse points. Turning it on again processes only new frames |
| Elevator motion estimation | To measure vertical displacement, enable this feature outside the elevator and wait for initialization |

Choose the layers to display near the bottom of the left panel. You can display sparse and dense clouds together.

![SLAM display layers and subscriptions](../assets/images/viewer-slam-layers.webp)

During dense reconstruction, the camera pauses IMU upload to the computer. After disabling dense reconstruction or stopping SLAM, turn **IMU output** back on to resume receiving IMU data.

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

1. Click **Record rosbag...**, then **Choose...** to select a local path. Check that the computer has enough disk space.
2. Select the data to record. If **IMU** is unavailable, turn off [dense reconstruction](#processing-switches-and-display-layers).
3. Click **Start recording** and confirm that recording has started before moving the camera.
4. Click **Stop recording**. Wait for Viewer to close the file before copying or playing it.

![Recording dialog](../assets/images/viewer-recording.webp)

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
on the camera until completion or cancellation. Viewer pauses IMU and SLAM updates during calibration.

![Calibration page](../assets/images/viewer-calibration.webp)

### Static IMU calibration

If the camera already has valid IMU noise parameters, proceed to [joint calibration](#target-preparation-and-joint-capture).

1. Fix the camera securely, avoid vibration, and maintain stable power.
2. Click **Start stationary capture**. Keep it still for at least **120 continuous
   minutes**. The camera owns the timer; motion or missing data restarts it.
3. Click **Fit and save noise parameters** when available and wait for write/read-back success.

Stop stationary capture or Cancel current task discards unsaved capture data
and retains existing calibration.

Open **View calibration results → Static IMU noise report** to see the six Allan plots and noise parameters. Blue curves show measurements and green curves show fitted values.

![Six-axis IMU Allan deviation curves](../assets/images/viewer-imu-allan.webp)

If an axis's random walk cannot be identified independently, the report explains
the limitation and saves a conservative upper bound.

### Target preparation and joint capture

Use a **Tag36h11 AprilGrid**, as described in [Kalibr's target guide](https://github.com/ethz-asl/kalibr/wiki/calibration-targets).
Enter the physical target's dimensions:

| Field | Default | Meaning |
| --- | --- | --- |
| Tag rows / columns | 6 / 6 | Number of tags in each direction |
| Black tag size (m) | 0.0352 | Measure the outer edge of one black tag border. For 35.2 mm, enter `0.0352` |
| Tag gap / black tag size | 0.3 | Divide the gap between two adjacent black borders by the black tag edge length |

![Calibration motion: third-person view and synchronized camera view](../assets/images/calibration-motion.webp)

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

In **View calibration results**, select the current parameters, joint calibration report or static noise report.

| Item | What to check |
| --- | --- |
| Joint stereo optimization | Check the duration, iteration count and termination reason. If the camera retained a result after reaching the iteration limit, review reprojection errors and epipolar validation before deciding whether to recalibrate |
| Reprojection error | Compare RMS errors and per-frame curves for the left and right cameras. Check **Corners and projections in the worst frame** for blur, glare or corner detection errors. Error and coverage statistics use the retained corners |
| Epipolar angular error | This measures the angular difference between corresponding points in milliradians (mrad) |

While the solver runs, the **Optimization cost** plot shows its progress. The completed report gives reprojection errors in original image pixels.

Leave calibration mode and run [epipolar validation](#epipolar-validation). Repeat validation after changing the output resolution or focal length.

| File | Path |
| --- | --- |
| Current calibration | `/data/eeprom/camera_imu_calibration.yaml` |
| Previous calibration | `/data/share/camera_imu_calibration.previous.yaml` |
| Joint report | `/data/share/calibration/joint_report.json` |
| Static report | `/data/share/calibration/imu_report.json` |
| Accumulated static statistics for refitting | `/data/share/calibration/imu_statistics.json` |

To back up your calibration, run the following command in the [camera terminal](#terminal-login). Copy `camera_imu_calibration.backup.yaml` from the [shared folder](#files-terminal-and-networking) to your computer. Keep backups for each camera under its serial number.

```bash
cp /data/eeprom/camera_imu_calibration.yaml /data/share/camera_imu_calibration.backup.yaml
```

## Firmware update

Download the latest `.ota` package from [Google Drive](https://drive.google.com/drive/folders/1Pi_fAlT-vHt8rmq340VVyDiTswFzmqAX?usp=sharing) or [Baidu Netdisk](https://pan.baidu.com/s/1Wbquh7pps0Dlovj_Zvk3Ew?pwd=29xy). The screenshots below use `C1_v1.0.ota` in an offline demo.

1. Connect the camera to your computer with a USB data cable. In Viewer, select your camera from the **Device** menu and wait for **online** in the upper-right corner.
2. Stop any recording, mapping or localization. If calibration is in progress, wait for it to finish and click **Leave calibration mode**.
3. Return to the **Camera** tab and click **Firmware update** at the far right of the tab bar.

   ![Firmware update button at the right end of the Viewer tab bar](../assets/images/viewer-ota-entry.en.webp)

4. Click **Select .ota package…** and open the file you downloaded. To check the last installed version, click **Read version** if the button appears.

   ![Read version and Select .ota package controls in the update dialog](../assets/images/viewer-ota-select.en.webp)

5. Check the camera serial number and **Package version**, then click **Update**. On your first update, you can continue even if **Last OTA** shows **No record**.

   ![Selected package, camera serial number, package version and Update button](../assets/images/viewer-ota-package.en.webp)

6. The camera restarts automatically. Keep power and USB connected until Viewer shows **Update complete. Camera reconnected**, then click **Close**.

   ![Viewer shows 100% and confirms that the camera has reconnected](../assets/images/viewer-ota-done.en.webp)

## Files, terminal and networking

Connect the camera by USB and open **CamBold Cx** in your computer’s file manager to copy maps and calibration reports. On macOS, use an MTP file transfer app or [SCP](#wi-fi-and-remote-access).

![Windows MTP device](../assets/images/Windows_MTP.webp)

### Terminal login

1. Keep the USB cable connected and open **Terminal**.
2. At `login:`, enter the username `cambold` and press Enter.
3. At `Password:`, enter the factory password `cambold` and press Enter. The terminal hides the password.
4. Run commands when the prompt shows `cambold@cambold:~$`.

![Viewer terminal](../assets/images/terminal.webp)

| Command | Purpose |
| --- | --- |
| `ls -lh /data/share` | List shared files and their sizes |
| `df -h /data` | Check storage space |
| `free -h` | Check memory usage |
| `hostname -I` | Show the camera's IP addresses |
| `top` | View running processes. Press `q` to exit |
| `passwd` | Change the current account's password |
| `sudo` | Run a command with administrator privileges |

### Wi-Fi and remote access

Attach the external antenna. Run the following commands in Viewer Terminal.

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

## Build from source on Windows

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

Viewer expects `cambold_sdk` in a sibling directory. Keep the directory names and layout shown above.

You can also choose **Code → Download ZIP** in the [SDK repository](https://github.com/camboldvision/cambold_sdk) and the [Viewer repository](https://github.com/camboldvision/cambold_viewer). Extract both archives and rename the directories to match this layout.

### 3. Configure, compile and run

From `/c/CamBold`:

```bash
cd /c/CamBold
cmake -S cambold_viewer -B build/viewer -G Ninja -DCB_SDK_BACKEND=USB -DCMAKE_BUILD_TYPE=Release
cmake --build build/viewer --target cambold_viewer --parallel 4
```

`-S` selects the source directory, `-B` selects the build directory and `Release` enables optimization. `--parallel 4` runs four build jobs at a time. Use `--parallel 2` if memory is limited.

After a successful build, CMake writes the executable to this location.

```text
C:\CamBold\build\viewer\cambold_viewer.exe
```

Close any running copy of Viewer to release the USB connection and local preview port. Double-click the executable or run this command in UCRT64.

```bash
./build/viewer/cambold_viewer.exe
```

## Linux and macOS

Features, map formats, and APIs are shared. Keep both repositories as siblings.

### Linux (Ubuntu / Debian computer)

For Ubuntu 22.04 / Debian 12 with WebKit2GTK 4.1:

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

Some older distributions provide `libwebkit2gtk-4.0-dev`; CMake falls back to 4.0.
If configuration disables Viewer, check GTK3 and WebKit2GTK development packages.

### macOS

Install Apple's command-line tools:

```bash
xcode-select --install
```

Install [Homebrew](https://brew.sh/) and follow its `brew shellenv` instructions:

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

macOS requires administrator privileges for direct USB access. When `sudo` prompts for a password, enter your Mac administrator password.

If you cannot open the camera's shared folder or serial port during capture, close Viewer and other camera applications and try again. You can use [SCP](#wi-fi-and-remote-access) to copy files during capture.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Where can I find the version numbers? | The upper-left corner shows the Viewer version. Open **Firmware update** to see **Last OTA**. Click **Read version** if shown. |
| No **Firmware update** button | [Download and open the latest Viewer](#_2-download-and-open-viewer). |
| Camera online, SLAM cannot start | Open **SLAM** and check the status and any error messages. Wait for **Ready** before starting. |
| Camera busy when changing depth settings | Stop SLAM and save the map, leave calibration mode and click **Disable disparity** before changing the settings |
| Live preview works but the rectified image or point cloud is empty | Click **Enable disparity** and point the camera at a well-lit object with plenty of detail |
| Large calibration errors | Check target dimensions, lens mounting, focus, coverage, motion around all axes and the error frames in the report. Then run epipolar validation |
| Viewer turns white or reports low memory after extended use | Reopen Viewer. If calibration was running, open **Camera calibration** to check its progress |
| SSH cannot connect | Check IP/network in USB Terminal. Verify device identity before accepting a changed fingerprint after flashing. |
| USB, SSH, and MTP all stop responding | Restore connectivity, then [export diagnostics](chapter-3.md#troubleshooting-records). |

When reporting a problem, include the Viewer and firmware versions, the device name, the steps to reproduce the issue and the exact error message.
