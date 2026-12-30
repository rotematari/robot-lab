# XELA fingertips

Checked against its sources on 24 December 2026. Two uSPr 2F fingertips on the 2F-85, each with 24 sensing points in a 4 × 6 grid, 7.25 mm apart. Each point
gives force in three directions. They reach the workstation through a USB-CAN adapter (`can0`); XELA's program
`xela_server` reads it and shares the values.

## Start

**The pads must touch nothing when `xela_server` starts**: it takes that moment as zero force. The command below therefore opens the
gripper fully, without asking, and **anything it holds falls**: run it only when the operator asks for it. The gripper must be activated
([KUKA page](kuka.md#gripper)).

```bash
source lbr-med-stack/live_env.sh
cd robot-hardware/robot-hardware
uv run --locked --all-extras xela-hardware start --config configs/examples/xela.toml --plot
```

It checks `can0`, opens the gripper, restarts `xela_server` and fails if any point reads more than 0.05 N. `--plot` opens the live view.
`--no-gripper` skips the opening; use it only when the pads are clear by other means. Stop the server with `pkill -INT -x xela_server`.

## Limits

- **The newtons are the server's own calibration and are not checked.** In the December takes, holding a cable with the arm still, the two pads' sums disagreed
  (-1.8 and -9.9 N) although a squeeze is equal on both. Use changes from a rest reading in the same take.
- Per point: ±0.87 N sideways, 7.35 N pressing (datasheet, default sensitivity). Three sideways channels sat at a ceiling of about 4 N in those takes.
- Noise 3 to 4 mN per channel, still or swinging with empty pads.
- The server sends about 510 messages a second, but most repeat old values. A point is updated when its reading changes: about 9 times a second at rest,
  up to about 105 under fast changes (measured 15 November 2026).
- Which real point is which simulated point has not been recorded.

## Known problems

| What you see | Cause and fix |
|---|---|
| `sensor 1 dropped`, pads flicker blue, cables seated (14 December) | The USB-CAN adapter is stuck. `ip -s link show can0`: received packets stay at 0. Unplug it and plug it into a port on the PC, not a hub, or run `sudo systemctl restart xela-can@ttyUSB1.service` (name from `systemctl status 'xela-can@*'`). The count then climbs by about 800 a second; start the server again |
| `Device "can0" does not exist` | Adapter unplugged or its service failed (`systemctl status 'xela-can@*'`): plug it in again. On a new machine, its one-time setup is missing ([xela-can](https://github.com/rotematari/robot-hardware/blob/HEAD/system/xela-can/README.md)) |
| Start fails with a point above 0.05 N | Something touches the pads |
| Start refuses to open the gripper | It is not activated, in fault or already moving. The operator activates it in the RViz panel |

More: [XELA in the sensor guide](https://github.com/rotematari/robot-hardware/blob/HEAD/docs/hardware-setup.md#xela-over-websocket).
