# Grab a cable

**Simulation only so far (24 December 2026): the force, speed and height below were never tried on the real gripper, and the first grab there stays with the lab's owner.** It is the way to
grab a cable in this lab, in simulation and on the robot.

## The grasp

1. **Above.** Hand open a little wider than the cable (14 mm for a 4 mm cable), 5 cm over the chosen point, pointing down, the pads closing
   across the cable.
2. **Look again, then straight down.** Read the point's place and direction again from there, then go down in a straight line.
3. **Close only on arrival.** If the hand did not reach the point (2 mm, 2° in simulation), do not close.
4. **Close slowly until the fingers stall on the cable:** 11.5 mm/s per finger, 20 N. From 14 mm this takes about 0.5 s.
5. **Check, then lift.** Wait about 0.1 s. The cable is held if the fingers stalled at an opening no wider than the cable plus 2 mm and the cable
   is between the pads. A stall at a wider opening holds nothing.

**Height on a table, with the XELA fingertips.** The fingertip's body ends 1.25 mm below the pad, so it reaches the table first. We keep it
0.25 mm up: the pad's lower edge is then 1.5 mm up, and the middle of a 4 mm cable only 0.5 mm above that edge (0.75 mm with the
body on the table). For a deeper grip the cable must already hang higher.

In that simulation, each pad sank 0.31 mm into the cable (median while held), at about 20 N, and up to 30 N while pushing it into a clip.

## On the real robot

- **Every step moves something, so every step needs the operator's yes** ([move the arm](move-the-arm.md)): the arm above, the arm down, the fingers. If the
  second look changes the target, that is a new plan. The simulated grasp goes back up and tries again by itself; here, stop and tell the operator.
- **Set the gripper's speed and force in the command.** Its driver defaults to 50 mm/s and 40 N. The grasp above is `velocity: [0.02]`, `effort: [20.0]`,
  the 2F-85's lowest settings (the 20 mm/s setting was measured at 23 mm/s of opening, 11.5 per finger). The newtons are approximate.
- The driver's result says `stalled` when the fingers stopped on something. Check the width too, then look before lifting.
- **Nothing gives the cable's place yet:** the simulation knows it exactly, and the camera must be [calibrated](calibrate-the-camera.md) first.
- `lbr-motion goto` takes joint angles and may not move in a straight line; check the path down in its preview.
- 0.25 mm above the table is less than we know the real table and fingertips to. Start higher and come down with the operator watching.

After the first real grasp, replace these numbers with the measured ones.

## In simulation

Use this grasp, not pins that lift the cable or a closing done in one step. A film draws the arm and fingers at
their simulated joints, never at the commands.
