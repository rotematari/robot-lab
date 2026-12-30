# Motive (OptiTrack motion capture)

Checked against its sources on 24 December 2026. Motive runs on its own PC and sends the position of every marker, 250 times a second, over the
campus network. A ROS driver on your computer publishes them on `/markers`.

| | |
|---|---|
| Motive PC | Motive 3.3.4.1; address `MOTIVE_PC_IP` in `lab.env` |
| Your computer, towards Motive | `MOTIVE_LOCAL_IP` in `lab.env` ([the settings file](../README.md#install)) |
| Origin | exactly on the table corner, axes along the table's sides, Z up ([scene.yaml](../scene/scene.yaml)) |
| Robot base in Motive's frame | (0.16, -0.21, 0) m, turned 180° about Z |

So a Motive point becomes a point in the robot's frame with x = 0.16 - x_motive, y = -0.21 - y_motive, z = z_motive.

## Start

1. On the Motive PC (Windows): Motive is open and the PC's Ethernet cable is connected.
2. The right calibration is loaded (ask the lab's owner which file). The ground plane must be ours: origin on the table corner, axes along the
   table's sides, Z up. Do not set a new one: it moves the origin for every later recording.
3. Check, not tried yet: a marker on the table corner reads about (0, 0, 0), with Z a little above zero because the marker's centre is above the
   table. Slid along one side of the table, only X or only Y changes.
4. Streaming on, **Multicast**, Up Axis **Z**, unlabeled markers on. Only the wanted markers are in view.
5. Start the driver, [mocap4r2](https://github.com/MOCAP4ROS2-Project), with the two addresses above. The lab's recorder starts it with
   its other streams, but it is not public yet; until then ask for the start command.
6. Once the driver runs, look at `/mocap_viz` in RViz: the marker must sit where it is on the real object. This check is good to a few centimetres.

## Limits

- The robot-to-Motive distances are given in whole centimetres, and an error of 0.5° in Motive's axes moves a point 1 m away by 9 mm.
  The December takes hint at a turn of about 1.7° and perhaps 3 cm, measured with the older origin (0.16, -0.13) and one marker on a hanging cable,
  so not settled.
- **Takes recorded before 24 December 2026 hold the older origin** in their `metadata.yaml`: use (0.16, -0.21, 0) for them.
- One marker gives one point: no shape and no orientation. A hidden marker is lost until it is seen again.
- A still marker scatters by 0.02 to 0.15 mm. Time stamps are on the workstation's clock, corrected for
  Motive's own delay; a frame reaches the recording about 5 ms after its stamp.

## Known problems

| What you see | Cause and fix |
|---|---|
| The driver connects but no markers arrive | Motive is set to Unicast. Set Multicast |
| Every marker appears twice | Motive sends each unlabeled marker in two lists. Drop the copy with `residual = -1` |
| More markers than expected | The ground-plane square or another reflection is in view (14 December). Remove it |
| `/markers` is missing from `ros2 topic list` | Stale `ros2` background process: add `--no-daemon` |
