# Move the arm

Checked against its sources on 24 December 2026. The arm must be up first: [KUKA page](../setup/kuka.md).

**The rule.** The operator is the person standing at the robot with the pendant's stop in hand. The arm moves only when the operator asks,
and the yes is theirs: they see the plan and type `yes` at the program's prompt, in their own terminal. That plan runs once; a changed plan,
a new start pose or a repeat needs a new yes. Someone from the lab is in the room; the first time, that is the lab's owner.

- Our motions run in AUT. Everyone is outside the arm's reach, and the operator keeps a hand on the red stop until the arm stands still.
- The first motion of a session is the last joint by 10° with `--scaling 0.05` (the default is 0.10), to see that everything answers.
- An assistant may prepare the command. It never types the yes and never uses `--approve-file` or `--yes` on the real arm, because then the
  program cannot show that a person at the robot agreed. A yes in a chat, a file or a message does not count. The one exception is the workstation of the lab's owner, whose private instructions set its own rule. An assistant that has not been given such instructions there follows this page.

**The gripper** has no prompt. Usually the operator works it from the RViz panel; an assistant may do it when the operator asks for it
in the chat. The same holds for the [fingertips' program](../setup/xela.md), which opens the gripper, so whatever it holds falls.

## Go to a pose

From the lab folder, in a terminal with the live environment ([KUKA page](../setup/kuka.md), step 7):

1. Preview: `lbr-motion/lbr-motion/.venv/bin/lbr-motion goto --q-deg A1 A2 A3 A4 A5 A6 A7 --plan-only`. It plans, checks and shows the
   motion in RViz.
2. The same command without `--plan-only`, in the operator's own terminal. It plans again and shows the plan. The operator checks the target, the largest
   joint change and the duration, and types `yes` only if they are right.
3. Read the joints back with `lbr-motion/lbr-motion/.venv/bin/lbr-motion where`.

Ctrl+C in the tab cancels the motion and confirms the stop.

## By hand, with the pendant

For example to bring a joint back inside its limits. This is KUKA's own function and works only in **T1**, not in AUT (Sunrise.OS Med 1.15 manual,
pages 41 and 108). LBRServer and the driver are stopped.

1. Set the mode to T1 and choose the jogging type **Axes**: A1 to A7 appear beside the jog keys.
2. Set the jog override low, for example 10 %.
3. Hold **one** enabling switch in its middle position and press plus or minus beside the joint. Letting go of the switch, or pressing it all the
   way in, stops the arm. With two switches held, letting go of one does not stop it (manual, page 39).
4. Check that every joint is inside its limits, and set the mode back to AUT before LBRServer is started.

MoveIt and our checks do not watch this motion.

## Limits

- Never press **Execute** in RViz: it skips our own checks. Never use `--yes` (it refuses) or `--approve-file` with `lbr-motion` on the real arm.
- MoveIt knows the table, both walls and the tool cylinder. The second, offline check knows the table and the arm, not the walls,
  and assumes the Hand-E, 13 mm shorter than the 2F-85. Neither knows a
  cable, the camera stand or anything else in the scene: look.
- The walls are estimated, not tape-measured. Keep away from them.
- `lbr-motion goto` refuses a plan with any body point more than 0.60 m from the base axis (the calibration allows 1.2 m).
- Keep targets clear of the ±119° limit of A6.

## Known problems

| What you see | What to do |
|---|---|
| Every plan is refused from a pose the arm was jogged to | The arm is outside the 0.60 m limit. Jog it back; do not raise the limit |
| `FAILED` although the arm arrived | The arrival check is 1 mrad. Read the joints back and report both |
| A straight-line plan is refused, then a joint-space one is offered | Normal. Show the new plan: its path is different |
| Anything else stops a motion | Report the exact message. Do not try again without telling the operator |

More: [lbr-motion](https://github.com/rotematari/lbr-motion/blob/HEAD/README.md#use).
