# SensONE force-torque sensor

Checked against its sources on 24 December 2026. A Bota SensONE (BFT-SENS-ECAT-M8, serial SN000174) between the KUKA's flange and the gripper. It measures force,
torque, acceleration and turning rate about 1000 times a second. Bota's "Gen A" manuals do not apply to it.

## Connect

Sensor cable → Bota's power injector, port **POE**; injector **DC** ← its own 12 V supply; injector **LAN** → the USB-to-Ethernet adapter
on the workstation. Not through a network switch. The port's name is `SENSONE_PORT` in `lab.env`.
When powered, `cat /sys/class/net/<port's name>/speed` prints 100; -1 means no power or no cable.

## Start

Switch on its 12 V supply first: it is disconnected [after every use](../README.md#when-you-finish). One program can read it at a time. During a recording the recorder does. Alone:

```bash
source lab.env
cd robot-hardware/robot-hardware
.venv/bin/python3.12-ecat -m robot_hardware.bota.cli status --interface "$SENSONE_PORT"
```

`stream` prints readings and `record --output <new file> --duration 60` saves them. Use `python3.12-ecat`, a copy of Python with the right to
use the network port directly; the plain `bota-hardware` command lacks it.

## Limits

- **Nothing is zeroed.** Subtract a rest reading from the same take. The rest reading includes the gripper's weight
  and the sensor's own offset, so tens of newtons at rest are normal: about 6, 39 and 17 N on x, y and z (30 December 2026).
- Force and torque are those applied to the tool side. Axes: x is the flange's +y, y is the flange's -x, z points along the tool away from the robot.
- Noise at rest 0.06 N and 0.001 to 0.002 N·m per axis at 1 kHz.
- The sensor sends no clock; readings are stamped with the workstation's time on arrival.
- A take without the object, with the same motion, is needed to separate a light object from the gripper's own load
  (seen 24 December 2026).

## Known problems

| What you see | Cause and fix |
|---|---|
| Force along y reads about 36 N more than before | Since the tool was remounted, seen 22 December; cause unknown. It stayed constant, so changes are usable, but rest values from before and after must not be compared |
| Force along z drifts | 14.4 to 13.4 N over the evening of 22 December. Take a rest reading in every take |
| Gaps in the readings | Four takes of 16 December lost 44 to 73 % of the table's rows during the swing; the takes without a cable on 22 December lost at most 5 %. Cause not recorded. Check each take |
| Whole numbers in the thousands instead of newtons | The stored calibration is off. It was switched on for good on 15 November; read it with `settings` and tell the lab's owner: only they write to the sensor, which keeps what is written |
| Permission error on the network port | The virtual environment was rebuilt and lost `python3.12-ecat` ([two lines to restore it](https://github.com/rotematari/robot-hardware/blob/HEAD/docs/hardware-setup.md#install-and-raw-socket-rights); one needs sudo) |

More: [SensONE in the sensor guide](https://github.com/rotematari/robot-hardware/blob/HEAD/docs/hardware-setup.md#bota-sensone-over-ethercat).
