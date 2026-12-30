# Robot Lab

How to work with the lab's KUKA LBR Med 7, its gripper, cameras and sensors: a page for each device and
each job, and one file with every position and size of the real lab. Install first, then read only the
pages the job needs.

## Install

Ubuntu 24.04 with ROS 2 Jazzy, `git`, [uv](https://docs.astral.sh/uv/) and `vcs` (`sudo apt install python3-vcstool`).
The packages find each other by their place, so keep this layout:

```bash
mkdir -p ~/lab && cd ~/lab
git clone https://github.com/rotematari/robot-lab.git robot-lab/robot-lab
vcs import --recursive < robot-lab/robot-lab/lab.repos
cp robot-lab/robot-lab/lab.env.example lab.env
```

`~/lab` is the "lab folder" of the pages; any other name works. Each package's README says how to build and
test it. `lab.env` holds the addresses that are not in the repositories: fill it in with the values you
were given, and run `source ~/lab/lab.env` where a page uses one. Never commit it.

Something wrong or missing? Open an issue in the package's repository on GitHub: what you did, what you expected,
what happened. Pull requests are not used.

## Pages

| Job | Page |
|---|---|
| Start here as a new student | [onboarding/guide.md](onboarding/guide.md): from an empty computer to the mock arm; [onboarding/background.html](onboarding/background.html): what each part of the lab is (open it in a browser) |
| Move the arm, and the rule for the yes | [tasks/move-the-arm.md](tasks/move-the-arm.md) |
| Grab a cable (simulation only so far) | [tasks/grab-a-cable.md](tasks/grab-a-cable.md) |
| Calibrate the camera against the arm | [tasks/calibrate-the-camera.md](tasks/calibrate-the-camera.md) |

| Device | Page: how to start it, its limits, its known problems |
|---|---|
| KUKA Med 7, robot PC, gripper | [setup/kuka.md](setup/kuka.md) |
| ZED 2i camera | [setup/zed.md](setup/zed.md) |
| Motive motion capture | [setup/motive.md](setup/motive.md) |
| XELA fingertips | [setup/xela.md](setup/xela.md) |
| SensONE force-torque sensor | [setup/sensone.md](setup/sensone.md) |

| Scene and code | Holds |
|---|---|
| [scene/scene.yaml](scene/scene.yaml) | every position and size of the real lab, in metres in the robot base frame `lbr_link_0`, each with how sure we are: table, base height, Motive frame, walls, ZED 2i, arm model, tool on the flange |
| [scene/models/](scene/models/robotiq_2f85_xela/PROVENANCE.md) | gripper meshes, with their sources |
| `src/robot_lab/` | the loader (`scene.py`) and the 3D view (`view.py`) |

The programs stay in their own packages.

## Who is at the robot

- **The operator is the person standing at the robot with the stop in hand**, and runs it: power, the pendant, LBRServer, the gripper, and sudo on
  their own computer. The yes to a motion follows [its own rule](tasks/move-the-arm.md).
- The camera calibration is a task a student does when the lab's owner gives it to them.
- These stay with the lab's owner: the first grab of a cable on the real robot, and writing settings to the SensONE.

## When you finish

Nothing stays connected or powered after the work (the lab's owner, 30 December 2026).

1. Stop the programs first, in [the KUKA page's order](setup/kuka.md#stop), and the sensors' programs.
2. Then the operator disconnects every device, each from its USB port or from its power:

| Device | Disconnect |
|---|---|
| KUKA Med 7 | its power |
| Gripper, XELA fingertips, ZED 2i | their USB cables |
| SensONE | its 12 V supply |

Next time, connect them again before you start: a device without power or cable looks like a fault in the software.

## Keep the pages true

- A page holds what is needed at the robot and links to the rest. When a page and the robot disagree, correct the page the same day.
- A new device or job gets its page when it is first used, and a line above.
- A mistake becomes a check in the program where possible, otherwise a line under "Known problems" of the device it concerns.

## Look at the scene

From this folder:

```bash
uv run --extra view python -m robot_lab.view
```

Open the address it prints (`http://127.0.0.1:8095`; `--port` picks another). It works with the robot off:
it never contacts the robot, and the arm's pose is set by the sliders. Entries that are estimated or
assumed are red and see-through. The live robot stays in RViz.

## Load it in code

```python
from robot_lab.scene import load
scene = load()
print(scene.table_size, scene.base_in_motive(), scene.sources["walls"].status)
```

The loader needs only numpy and PyYAML. It raises `ValueError`, naming the entry, on bad data.

## Change or add an entry

1. Edit `scene/scene.yaml`.
2. Fill `status` (`measured`, `given`, `confirmed`, `estimated` or `assumed`), `date` and `how` (one sentence).
3. A new entry also needs its name and values in `ENTRIES` in `src/robot_lab/scene.py`, and drawing in
   `view.py`.
4. Run the tests: `uv run --extra view pytest`.

The tests state today's numbers (`test_values`, `test_motive_is_the_table_corner`), so a deliberate change of
the table, walls, base height or Motive frame updates them too. The Motive origin is on the tabletop: if the
base height changes, change the z of `motive.position_m` with it.

`lbr-motion` reads the table, walls and base height from this file for its collision checks and for MoveIt. A change
here changes where the real arm may go; the tests that pin the numbers in both packages must be updated with it.

Recordings read Motive's position from this file too. If Motive's origin ever moves, a table rebuilt from an older take gets the new
position; the take's own metadata holds the one used when it was recorded.

The camera entry is a copy from [hand-eye-calib](https://github.com/rotematari/hand-eye-calib/blob/HEAD/README.md), and a test fails when it differs.
After a new accepted calibration, copy `serial`, `T_base_cam` and `intrinsics` from
`runs/latest/calibration.yaml`. The test is skipped on a checkout without that run.

## Not here yet

- The page on recording data: the recorder is not a lab package yet.
- Pages for the Kinova, GelSight, DIGIT and simulation: written when first used.

## Licence

Apache-2.0 (see [LICENSE](LICENSE)). Copyright 2026 Rotem Atari.
The gripper meshes in `scene/models/` are MuJoCo Menagerie's, under their own [licence](scene/models/robotiq_2f85_xela/LICENSE).
