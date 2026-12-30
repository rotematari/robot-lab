# Calibrate the camera and the arm

Checked against its sources on 24 December 2026. The arm shows a printed board to the ZED from about 40 poses, and the program computes where the camera stands
in the robot's frame. **The arm moves**, so this runs only when the operator, the person at the robot with the stop in hand, asks for it.

The operator does two things: check that the board is in the picture, and approve the planned poses once, by typing `yes` themself
([the rule](move-the-arm.md)). An assistant can prepare the rest.
Not run since 8 November, when the Hand-E was mounted. The 2F-85 is on now: before the sweep, check that the board plate is bolted
to the SensONE's side pad and that nothing sticks out past the 0.09 m tool radius in `configs/real.yaml`.

## Steps

Every terminal starts with the live environment ([KUKA page](../setup/kuka.md), step 7). Commands start at `hand-eye-calib/hand-eye-calib` in the lab folder.

1. **Driver.** Steps 1 to 5 of the [KUKA page](../setup/kuka.md). `ros2 topic list` must show `/lbr/joint_states`.
2. **Picture.** `.venv/bin/python tools/live_view.py`. The operator confirms that the board is in the frame (green corners). If the
   program cannot read the board, it will tilt the wrist or go to the search pose **without asking again**, so the operator must
   hold the stop from here on. Go on only after the operator confirms both, the board and the stop. Then close the view: only one
   program can open the camera.
3. **MoveIt.** Step 6 of the KUKA page. Then the pose frames, in another tab:
   `rviz2 -d configs/sweep.rviz --ros-args -r __node:=rviz_sweep`. Never press Execute.
4. **Plan.** In the operator's own terminal:

   ```bash
   mkdir -p runs && (time PYTHONUNBUFFERED=1 .venv/bin/hand-eye-calib calibrate --config configs/real.yaml; echo "EXIT: $?") 2>&1 | tee runs/calibrate-<date>.log
   ```

   Planning takes about 2 minutes. Short search moves can come first, without a question: the hand is on the stop from here. Wait for the question about the sweep, `EXIT:` or `Traceback`. Lines with `goal refused, trying the next` are normal.
5. **Approve once.** The operator checks the number of poses, the estimated camera position and the frames shown in RViz, and whether the
   prompt mentions an escape move from the start. Only then do they type
   `yes`, which covers the whole sweep. Any other answer declines, and nothing moves.
6. **Result.** The arm runs the poses, and the program saves and publishes the camera's position until Ctrl+C. Report the error (RMS) against the 1.5 px limit, the run
   folder and the time. A rejected run is kept and `runs/latest` does not change.
7. **After an accepted run**, copy `serial`, `T_base_cam` and `intrinsics` from `runs/latest/calibration.yaml` into
   [scene.yaml](../scene/scene.yaml), set its `status`, `date` and `how`, and run `uv run --extra view pytest` in `robot-lab/robot-lab`.
8. **Stop.** Ctrl+C in the calibration's tab and in `rviz_sweep`'s, then the [KUKA page](../setup/kuka.md#stop). Close the tabs.

## Limits

- Never `--yes` (the program refuses it) and never `--approve-file` on the real arm. If a step stops, report the exact message and do not repeat a motion without telling the operator.
- `hand-eye-calib startup` reuses the last result when the tag on the table shows that the camera has not moved; otherwise it calibrates at once. Treat it
  as a calibration: only when the operator asks, after steps 1 to 3, with the same `--config`.
- Repeatability, the touch test and the drift check have never been run on the real robot
  ([run sheet](https://github.com/rotematari/hand-eye-calib/blob/HEAD/docs/real-robot-runsheet.md)).
