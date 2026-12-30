# Onboarding guide: videos 1 to 5

The text beside the videos: every command, what you should see, and the check to pass before the next video. What each part of the lab
is stands on the [background page](background.html).

On 30 December 2026 we downloaded and built the packages of part 2 from GitHub, in an empty home folder on the lab's workstation. Their
tests passed, with the mock arm's motions, and the commands of part 4 were run on the same computer. Not tried yet: a second computer, the
install of ROS 2 and the Ubuntu packages, and the camera's build. If a step fails on yours, open an issue in that package's repository with
the command and its exact output.

## 1. The whole system on one map

A motion goes from left to right, and the measurements come back to your computer:

| Machine | What runs there |
|---|---|
| Your computer | MoveIt, our motion checks, RViz, the recorder and the sensors' programs |
| Robot PC (`robot-rt`) | the driver, which exchanges a message with the cabinet 1000 times a second |
| KUKA cabinet | LBRServer, and KUKA's own control of the seven motors |
| Motive PC (Windows) | Motive, which measures the markers |

**Check.** Point at each box of the video's last picture and say what runs there.

## 2. Your computer

**First, two checks.**

```bash
lsb_release -rs     # 24.04
nvidia-smi          # lists your card; only the ZED camera needs it
```

**Install ROS 2 Jazzy and the build tools**: [steps 1 and 2 of the KUKA packages' setup page](https://github.com/rotematari/lbr_med_stack/blob/HEAD/docs/01_fresh_machine_setup.md). They bring `git` and `vcs`.

**Fetch the packages.** Video 3 explains them. The download took about 10 minutes in the lab.

```bash
mkdir -p ~/lab && cd ~/lab
git clone https://github.com/rotematari/robot-lab.git robot-lab/robot-lab
vcs import --recursive < robot-lab/robot-lab/lab.repos
cp robot-lab/robot-lab/lab.env.example lab.env
```

**Build from the bottom up**, in terminals without a Python environment: no `(.venv)` in front of the prompt. A ROS package built inside one
keeps looking for that Python. Open a new terminal for each of the four parts, so that one build does not pick up another.

1. MoveIt and the KUKA packages: `~/lab/lbr-med-stack/docs/01_fresh_machine_setup.md`, steps 3 to 6 and 8.
   In step 5 you already have the clone; run only the two `vcs` lines, in `~/lab/lbr-med-stack`.
2. The gripper's driver, and the model that RViz shows:

   ```bash
   sudo apt install -y ros-jazzy-robotiq-description
   cd ~/lab/robotiq-gripper-ros2
   source /opt/ros/jazzy/setup.bash
   rosdep install --from-paths . --ignore-src -y
   colcon build
   sudo usermod -aG dialout $USER     # for the gripper's USB cable; log out and in once
   ```

3. `lbr-motion`, which plans and checks our motions. It uses [uv](https://docs.astral.sh/uv/getting-started/installation/); its tests must pass.

   ```bash
   cd ~/lab/lbr-motion/lbr-motion
   uv venv --system-site-packages --python /usr/bin/python3
   uv sync --inexact
   PYTHONNOUSERSITE=1 uv run --inexact pytest
   ```

4. The camera, only with an NVIDIA card: `~/lab/zed2i-stack/zed2i-stack/README.md`. It is the one exception: its page builds inside its own `.venv`. Never source its setup in a terminal that has the KUKA's.

The fingertips and the wrist sensor have a one-time setup of their own, before video 9.

**Make practice the default.** Add these two lines to `~/.bashrc` and open a new terminal:

```bash
export ROS_DOMAIN_ID=86
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
```

Domain 86 is our practice channel and 85 the real robot's. `LOCALHOST` keeps what you start inside your computer. Our live scripts switch to 85
by themselves, so read a script's first lines before you run it.

**Check.** All three answer with a path inside `~/lab/lbr-med-stack/install`:

```bash
source /opt/ros/jazzy/setup.bash && source ~/lab/lbr-med-stack/install/setup.bash
ros2 pkg prefix lbr_bringup
ros2 pkg prefix med7_moveit_config
ros2 pkg prefix lbr_med_examples
```

## 3. The code and the robot harness

You fetched the packages in part 2. **The folders** find each other by their place, so leave them where `vcs` put them: `~/lab/<package>/<package>` for our own packages, and
`~/lab/<package>` for `lbr-med-stack` and `robotiq-gripper-ros2`.

**To change something in our repositories, open an issue**: what you did, what you expected, what happened. We make the change. Do not push and do
not open pull requests; in your own copy, change what you like.

**The Motive PC's address, your own address on the robot's network and the login names** are not in the repositories. You receive them, and they go into two files outside every repository: `~/lab/lab.env`
(the Motive PC, and your own address on the robot's network) and `~/.ssh/config`, in the entry `Host robot-rt`.

**`robot-lab` is the harness**: what we know about the lab, written so that you and your assistant can both work from it.

| Folder | Holds |
|---|---|
| `setup/` | one page per device: how it starts, its limits, its known problems |
| `tasks/` | one page per job, for example [moving the arm](../tasks/move-the-arm.md) |
| `scene/` | every measured position and size of the lab |

Read the page before you touch the device. When the page and the robot disagree, open an issue the same day.

**With an assistant**, open it in `~/lab/robot-lab/robot-lab` and ask for a job: "start the camera". It reads the pages, tells you what will start and
what will move, and waits. It may prepare a motion; approving it is up to you.

**Check.** Find the page that says why the arm's joint positions in ROS are not measurements: `README.md`, then the KUKA page, under "Limits".

## 4. A mock arm in RViz

The mock accepts a command and reports that it was done: no gravity, no contact. The planning and the checks are the real ones.

In each of three terminals, first:

```bash
source /opt/ros/jazzy/setup.bash && source ~/lab/lbr-med-stack/install/setup.bash
cd ~/lab/lbr-motion/lbr-motion
```

| Terminal | Command | Wait for |
|---|---|---|
| 1, the mock arm | `ros2 launch lbr_bringup mock.launch.py model:=med7` | `Configured and activated joint_trajectory_controller` |
| 2, MoveIt | `bash tools/moveit_up.sh --mock` | `table, walls and gripper confirmed in the planning scene`, and RViz |
| 3, yours | `source .venv/bin/activate; export PYTHONNOUSERSITE=1` | |

In terminal 3:

1. Where is the arm? `lbr-motion where` answers `[0.0, 25.0, 0.0, 90.0, 0.0, 0.0, 0.0]`.
2. Preview a motion of the first joint. Nothing moves.

   ```bash
   lbr-motion goto --q-deg 30 25 0 90 0 0 0 --mock --plan-only
   ```

   Read four things: the duration (`3.23 s`), the joint ranges (only A1 changes, 0 to 30), the distance to the table (`table 0.218 m`), and `checks: PASS`.
3. Run it: the same command without `--plan-only`. It plans again, shows the plan and asks `Execute exactly this move? Type 'yes':`. It ends with
   `goal SUCCEEDED`.
4. Get refused, twice:

   | Target | Answer | Why |
   |---|---|---|
   | `30 5 0 90 0 0 0` | `flange-TCP reaches 0.761 m from the base axis (> 0.60 m)` | our limit: nothing beyond 0.60 m from the base's axis |
   | `30 -60 0 90 0 0 0` | `Pilz LIN and PTP both failed or were rejected` | the gripper would end inside the table |

Do not use RViz's **Execute** button, here or on the real arm: it skips our checks. Stop with Ctrl+C in terminal 2, then in terminal 1.

**Check.** One motion that ran, one that was refused, and the reason.

## 5. Safety, and who holds the robot

- **The red button on the pendant is the emergency stop.** We run the arm in AUT, automatic mode, where nobody holds a switch: letting go of something
  stops nothing, the button does. So your hand is on it from before the `yes` until the arm stands still.
- **Stand outside the arm's reach**: with the gripper, about 1.15 m around the base. If anyone steps inside while it can move, press the button.
- **One `yes` is one motion, and you type it yourself**, never an assistant. The program shows the plan first. Read it, then look at the real space, because the program knows the table, two walls and
  the gripper, and nothing about the cable or the camera stand.
- **One person holds the robot.** Two computers can command the same arm, and no program prevents it. Ask before you start. When you finish, stop everything and [disconnect the arm and the sensors](../README.md#when-you-finish).

The full rule, with who must be in the room, is on the page [Move the arm](../tasks/move-the-arm.md). Read it before your first real motion.

**Check**, with the arm standing still and nothing connected: press the red button, see the message on the pendant, release it, clear the message.
