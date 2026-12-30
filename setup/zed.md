# ZED 2i camera

Checked against its sources on 24 December 2026. One camera on a stand looks at the arm: serial 36986215, plugged into the workstation (USB 3).

**Its position is out of date.** The one in [scene.yaml](../scene/scene.yaml) is from the calibration of 8 November, and the camera has
tilted since 16 December (note in the take of 22 December). [Calibrate](../tasks/calibrate-the-camera.md) before using positions from its images.

## Start

Only one program can open the camera at a time. Choose one:

| Need | Command (from the lab folder) |
|---|---|
| Look at the picture and the calibration board | with the live environment ([KUKA page](kuka.md), step 7): `cd hand-eye-calib/hand-eye-calib && .venv/bin/python tools/live_view.py` |
| Use it in Python, without ROS | `from zed2i import ZedCamera` ([how](https://github.com/rotematari/zed2i-stack/blob/HEAD/README.md#python-camera-class-no-ros)) |
| Record video alone | `cd zed2i-stack/zed2i-stack && uv run --no-managed-python python -m zed2i.record --out <file>.svo2 --seconds 20` |
| Record it in a take, or see it in ROS | the ROS driver, below |

```bash
cd zed2i-stack/zed2i-stack
source /opt/ros/jazzy/setup.bash && source install/setup.bash
export ROS_DOMAIN_ID=85 ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET
ros2 launch zed2i_stack camera.launch.py serial_number:=36986215
```

Start it in its own terminal: its ROS setup must not share a shell with the KUKA's.

## Limits

- Lossless video at 720p and 60 frames a second takes about 32 MB a second. In the takes of December (H.265) a file is 40 to 340 MB.
- `ZedCamera` turns automatic exposure, gain and white balance on each time it opens. `auto_exposure=False` and
  `auto_white_balance=False` only keep the camera's current setting: they do not turn an automatic mode off.
- The camera's own depth is off in `ZedCamera`.
- Needs ZED SDK 5.4.x.

## Known problems

| What you see | Cause and fix |
|---|---|
| The camera does not open | Another program holds it: close the live view, the ROS driver or ZED Explorer |
| The stand was touched | The calibration no longer holds. Report it. Do not run `hand-eye-calib startup` to check: when the camera has moved it goes straight on to a calibration, and the arm moves |
