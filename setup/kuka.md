# KUKA LBR Med 7, its robot PC and the gripper

Checked against its sources on 24 December 2026. Moving the arm: [tasks/move-the-arm.md](../tasks/move-the-arm.md).

Two machines share the work. The robot PC `robot-rt` (`ssh robot-rt`; its full name and your login go in your own `~/.ssh/config`) runs the driver, the program that exchanges
joint commands with the KUKA cabinet every millisecond. The workstation runs MoveIt, RViz, the gripper driver and
everything else. The operator ([who](../README.md#who-is-at-the-robot)) does power, the pendant and LBRServer
(the KUKA application the driver talks to). Open each long-running program in its own terminal tab, so that the operator can see it
and stop it with Ctrl+C. An assistant never runs sudo: it gives the operator the command.

Paths below start at the lab folder, the folder that holds all the packages ([layout](../README.md#install)).

## Start

**1. Nothing is left running.**

```bash
pgrep -a -f "move_group|rviz2|robotiq_gripper|lbr-motion|goto"
ssh robot-rt 'pgrep -a -f "[r]os2_control_node|[l]aunch_stationary"; ss -lun "sport = :30200"'
```

The first must print nothing; the second no driver and no program on UDP 30200. Close stale tabs, above all a motion
prompt still waiting for a yes: its plan is out of date after any reboot or jog. Ask whoever started it before stopping a leftover driver.
Only one MoveIt runs per ROS domain: 85 is the live robot, 86 the simulated one.

**2. Network.**

| Machine | Port | Address |
|---|---|---|
| Lab workstation | `enp130s0` | 192.170.10.4/24 |
| Your own computer | `ROBOT_NET_PORT` in `lab.env` | `ROBOT_NET_IP` in `lab.env`, never one of the others here |
| `robot-rt` | `enp4s0` | 192.170.10.1/24 |
| KUKA cabinet (KONI port) | | 192.170.10.2 |

```bash
ping -c1 192.170.10.1; ping -c1 192.170.10.2
ssh robot-rt ip -4 route get 192.170.10.2
```

Both answer (the cabinet only when powered), and the route shows `dev enp4s0 src 192.170.10.1`. If the computer's
address is missing: `sudo ip addr add <its address>/24 dev <its port>`.

**3. Pendant. The operator checks:**

- power on, no safety stop, **AUT** mode;
- every joint inside the driver's limits: A1, A3, A5 ±169°, A2, A4, A6 ±119°, A7 ±174°. A joint at its limit is [jogged in](../tasks/move-the-arm.md#by-hand-with-the-pendant) first;
- LBRServer's settings: remote PC 192.170.10.1, send period 1 ms, POSITION_CONTROL, POSITION;
- remote-desktop sessions to `robot-rt` are closed.

**4. Driver**, in its own tab; wait for `[pin] FRI thread ... -> CPU 2, controller loop ... -> CPU 3` (a `[pin] WARNING` means its
real-time threads are not on their own cores: stop and report it) and until `Awaiting robot heartbeat` repeats:

```bash
ssh -t robot-rt '~/lbr_med_stack/overlays/launch_stationary.sh'
```

`--record LABEL` adds the 1 kHz recorder.

**5. The operator starts LBRServer.** Read the driver's tab until `COMMANDING_ACTIVE`, with quality `EXCELLENT`. Then check its log:

```bash
ssh robot-rt 'log=$(ls -t ~/lbr_med_stack/overlays/logs/*.process.log ~/lbr_recordings/*.driver.log 2>/dev/null | head -1); echo $log; grep -c "Position not in limits" $log; grep -E "Configured and activated|Recording services|ERROR" $log | tail'
```

The file name must carry the time of this start (with `--record` it is in `~/lbr_recordings`). Expect 0 limit errors and four controllers activated: `joint_state_broadcaster`, `lbr_state_broadcaster`,
`force_torque_broadcaster`, `joint_trajectory_controller`. With `--record` also `Recording services enabled`; without it, an error that names the
recording services is normal.

**6. MoveIt, the scene and the gripper**, in its own tab:

```bash
bash lbr-motion/lbr-motion/tools/moveit_up.sh
```

Never a bare `move_group.launch.py`: it knows no table, walls or gripper. Read the tab for:

- `planning scene confirmed: table ... + walls ... + <tool> tool cylinder ... on lbr_link_ee`;
- `moveit_up: table, walls and gripper confirmed in the planning scene`;
- `robotiq_gripper ... on /dev/serial/by-id/usb-FTDI_USB_TO_RS-485_DA8BU8BB...`.

`MOUNTED_TOOL` in `lbr-motion/lbr-motion/src/lbr_motion/mounted.py` must name the gripper on the arm (now `2f85`); look at the arm if unsure.

**7. Check from the workstation.** In every live terminal, first:

```bash
source lbr-med-stack/live_env.sh
export PYTHONNOUSERSITE=1   # keeps Python packages of your home folder out of ours
lbr-motion/lbr-motion/.venv/bin/lbr-motion where
```

It sets domain 85 and lets the workstation find `robot-rt`. `where` prints the seven joint angles.

## Gripper

The Robotiq 2F-85 with the two XELA fingertips. Starting its driver (step 6) moves nothing; after power-up it must be activated once, and that
moves the fingers through their full stroke. The operator activates, opens and closes it from the RViz panel. Commands and
topics: [robotiq-gripper-ros2](https://github.com/rotematari/robotiq_gripper_ros2/blob/HEAD/README.md). One driver at a time can hold its serial port: stop the
other one, or start MoveIt with `gripper:=false`. Activating, opening and closing are motions: an assistant does them only when the operator asks.

## Stop

The reverse of the start: Ctrl+C in the MoveIt tab; the operator stops LBRServer on the pendant; then Ctrl+C in the driver tab (`-t` stops
the driver on `robot-rt`). After a robot reboot, begin again at step 1.
Then disconnect [the arm and every sensor](../README.md#when-you-finish).

## Limits

- **The joint positions in ROS are our own command, not the encoders.** This holds for `/lbr/joint_states` and for
  `measured_joint_position` in `/lbr/lbr_state`, because the driver runs with `open_loop: true`. The nearest live signal to the real
  motion is `commanded_joint_position` in `/lbr/lbr_state`, KUKA's own setpoint: within 7 ms and 0.58° of the encoders
  (measured 22 December 2026). Encoder values are only in the 1 kHz recorder's files.
- **A1 and A2 accelerate at no more than about 11 rad/s²**, whatever is commanded; the arm then runs up to 158 ms and 8.3° behind.
  A3 to A7 followed 24 to 25 rad/s² (measured 22 December 2026).
- **KUKA's external torque is wrong by about 7 N·m on A2 and A4 at rest**, because the controller does not know the gripper's weight.
  Not fixed yet (December 2026).
- Do not run a 1 kHz subscriber on `robot-rt` (for example `ros2 topic hz /lbr/joint_states`): on 8 November it helped stop LBRServer.

## Known problems

| What you see | Cause and fix |
|---|---|
| `Position not in limits for joint 'lbr_A6'`, then joint states stop | The joint is at its limit (15 November, 119.01°). Stop LBRServer and the driver, [jog it in](../tasks/move-the-arm.md#by-hand-with-the-pendant), then start again at step 1 |
| `Awaiting robot heartbeat` never ends | LBRServer not running, wrong remote PC address or route, or the KONI cable is out (22 December) |
| The arm's data stop while the driver still runs | The connection dropped and LBRServer left `COMMANDING_ACTIVE` (three times on 16 December; on 22 December just before a swing). The operator looks at the pendant; read the joints before planning again |
| `ros2 topic list` shows only `/rosout`, or misses new topics | The `ros2` background process is stale: add `--no-daemon` |
| `Command of at least one joint is out of limits`, once a second | A6 ended on its 119° limit. Plan a move away from it |
| `ros2_control` asks for a higher update rate although it is 1000 | Can mean late read cycles, not a wrong rate |
| The Kinova does not answer | `robot-rt` and the lab workstation hold the same address on its network. Harmless for the KUKA |

More: [stationary start-up](https://github.com/rotematari/lbr_med_stack/blob/HEAD/docs/05_stationary_fri_startup.md), [robot PC](https://github.com/rotematari/lbr_med_stack/blob/HEAD/docs/06_robot_pc_rt_setup.md)
(the first describes the driver on the workstation; it has run on `robot-rt` since 8 November).
