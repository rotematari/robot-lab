# Robotiq 2F-85: meshes

Converted once from the sources below for the lab's simulator, and copied here unchanged.

| File | What it is | Comes from | sha256 |
|---|---|---|---|
| `base.obj` | gripper base | MuJoCo Menagerie `robotiq_2f85`, revision `da76818e` | `02b8767808690f88e147d6cdfe7ddbba0313d3129c5fdce0ed80f5459da4366b` |
| `finger.obj` | one finger's links | same | `d2a38b5db6d9e6ef1b406ee8ea67d8f965c355114b353327d0e0d20d0865050e` |
| `LICENSE` | BSD-2-Clause, for the Menagerie meshes | MuJoCo Menagerie | `3d5edd18d1e22a17666e9bb84270171ed5ac90b192d24e0177fd171708ea2316` |

The XELA uSPr 2F fingertips are drawn as plain boxes (`XELA_BOXES` in `src/robot_lab/view.py`): XELA's drawings carry no licence.
The real shapes are in [XELA-Robotics/Drawing](https://github.com/XELA-Robotics/Drawing).
