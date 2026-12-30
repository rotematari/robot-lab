# robot-lab: for the assistant

Any job with the lab's robots, cameras or sensors starts here. This file only points to the pages; the rules stand there.

1. Read [README.md](README.md), with "Who is at the robot", then every page the job needs. A motion always needs
   [tasks/move-the-arm.md](tasks/move-the-arm.md) and [setup/kuka.md](setup/kuka.md).
2. Before you start anything, tell the person at the robot in a few lines what will start, what they do themselves, and what will move. Then wait
   for their go.
3. The arm moves only by the rule in [move-the-arm.md](tasks/move-the-arm.md): you may prepare the command, and the person
   at the robot types `yes` at the program's prompt. Never type it for them, and never use `--approve-file` or `--yes` on the real arm.
4. Start the devices in the page's order, each long-running program in its own terminal, and read each expected line before the next step. If a line
   does not come, look under "Known problems", then report the exact message. Never repeat a motion that stopped or failed.
5. At the end, stop everything that you started.

Only on the workstation of the lab's owner do its private instructions set their own rule for the yes. If you have not been given such instructions,
you are not there: point 3 holds.
