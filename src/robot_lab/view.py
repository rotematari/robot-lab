"""3D view of the scene file in a browser: python -m robot_lab.view. It never contacts the robot."""
import argparse
import math

import numpy as np
import trimesh
import viser
import yourdfpy
from viser import transforms as tf
from viser.extras import ViserUrdf

from .scene import Scene, load

HOST = "127.0.0.1"  # this computer only
START_DEG = (90.0, 30.0, 0.0, -60.0, 0.0, 90.0, 0.0)  # A1..A7: an example pose, not the robot's
VIEW_FROM, VIEW_AT = (2.0, 2.3, 1.5), (-0.75, 0.35, 0.0)  # the first view: from the open side, m
UNSURE = ((220, 40, 40), 0.35)  # colour and opacity of estimated and assumed entries
# How far the wall panels are drawn; the scene holds only where their faces are.
WALL_PAST_TABLE = 0.4  # m past each end of the table's side
WALL_ABOVE_BASE = 1.2  # m
# The XELA fingertip as boxes: lowest and highest corner in the finger's frame (m), colour. x points away from the cable.
XELA_BOXES = {
    "sleeve": ((0.0, -0.0153, 0.0150), (0.0048, 0.0153, 0.0600), (25, 25, 28)),
    "body": ((0.0048, -0.0166, 0.0081), (0.0154, 0.0166, 0.0613), (170, 172, 180)),
    "ear": ((0.0154, -0.0086, 0.0081), (0.0282, 0.0086, 0.0285), (170, 172, 180)),
}


class _Arm(ViserUrdf):
    """The arm with its tool: the tool follows lbr_link_ee and the fingers follow the opening."""

    def __init__(self, server, urdf, flange, fingers, color):
        super().__init__(server, urdf, root_node_name="/arm", load_meshes=False, load_collision_meshes=True,
                         collision_mesh_color_override=color)
        self._flange, self._fingers = flange, fingers

    def update_cfg(self, configuration):
        super().update_cfg(configuration)
        T = self._urdf.get_transform("lbr_link_ee", "lbr_link_0")
        self._flange.wxyz = tf.SO3.from_matrix(T[:3, :3]).wxyz
        self._flange.position = T[:3, 3]

    def set_opening(self, opening: float):
        """Opening between the sleeve faces, in metres."""
        for finger, x in zip(self._fingers, (opening / 2, -opening / 2)):
            finger.position = (x, 0.0, finger.position[2])


def build(server: viser.ViserServer, scene: Scene) -> ViserUrdf:
    """Draw the scene and its controls; returns the arm."""
    add = server.scene
    server.initial_camera.position, server.initial_camera.look_at = VIEW_FROM, VIEW_AT
    labels = []

    def label(node, text, position=(0.0, 0.0, 0.0)):
        labels.append(add.add_label(f"{node}/label", text, position=position))

    def look(entry, color, opacity=None):
        return UNSURE if scene.sources[entry].status in ("estimated", "assumed") else (color, opacity)

    def solid(name, shape, entry, color, opacity=None, position=(0.0, 0.0, 0.0)):
        color, opacity = look(entry, color, opacity)
        return add.add_mesh_simple(name, shape.vertices, shape.faces, color=color, opacity=opacity,
                                   flat_shading=True, position=position)

    width, depth, height = scene.table_size
    cx, cy = scene.table_centre_xy
    floor = -scene.base_height - height
    solid("/table", trimesh.creation.box(extents=scene.table_size), "table", (170, 150, 120),
          position=(cx, cy, floor + height / 2))
    label("/table", "table", (0.0, depth / 2 - 0.1, height / 2))

    add.add_frame("/base", axes_length=0.2, axes_radius=0.006)
    solid("/base/plate", trimesh.creation.cylinder(radius=0.17, height=0.002), "base", (110, 110, 110),
          position=(0.0, 0.0, 0.001))
    label("/base", "robot base", (0.0, -0.17, 0.0))

    T = scene.T_base_motive
    add.add_frame("/motive", axes_length=0.3, axes_radius=0.008, origin_color=look("motive", (236, 236, 0))[0],
                  wxyz=tf.SO3.from_matrix(T[:3, :3]).wxyz, position=T[:3, 3])
    label("/motive", "Motive", (0.0, 0.0, 0.35))

    add.add_frame("/walls", show_axes=False)
    for name, (axis, face) in scene.walls.items():
        across = "xy".index(axis)
        along = 1 - across
        size, centre = [0.0, 0.0, WALL_ABOVE_BASE - floor], [0.0, 0.0, (WALL_ABOVE_BASE + floor) / 2]
        size[across], size[along] = 0.005, scene.table_size[along] + 2 * WALL_PAST_TABLE
        centre[across], centre[along] = face + math.copysign(0.0025, face), scene.table_centre_xy[along]
        solid(f"/walls/{name}", trimesh.creation.box(extents=size), "walls", (150, 160, 170), 0.35,
              position=centre)
        label(f"/walls/{name}", name, (0.0, 0.0, size[2] / 2))

    k, T = scene.cam_intrinsics, scene.T_base_cam
    add.add_frame("/camera", show_axes=False)
    add.add_camera_frustum("/camera/frustum", fov=2 * math.atan(k["height"] / (2 * k["fy"])),
                           aspect=k["width"] / k["height"], scale=0.15, color=look("zed2i", (40, 40, 40))[0],
                           wxyz=tf.SO3.from_matrix(T[:3, :3]).wxyz, position=T[:3, 3])
    label("/camera/frustum", "ZED 2i")

    tool, gripper = scene.tool, scene.tool["gripper"]
    flange = add.add_frame("/flange", show_axes=False)
    z = 0.0
    for part in ("sensone", "coupling"):
        length, radius = tool[part]["length_m"], tool[part]["radius_m"]
        solid(f"/flange/{part}", trimesh.creation.cylinder(radius=radius, height=length), "tool",
              (90, 95, 105) if part == "sensone" else (140, 140, 145), position=(0.0, 0.0, z + length / 2))
        z += length

    add.add_frame("/flange/gripper", show_axes=False, position=(0.0, 0.0, z),
                  wxyz=tf.SO3.from_z_radians(math.radians(gripper["yaw_deg"])).wxyz)

    def gripper_mesh(name, mesh, color, position=(0.0, 0.0, 0.0)):
        solid(name, trimesh.load_mesh(gripper["model"] / f"{mesh}.obj"), "tool", color, position=position)

    gripper_mesh("/flange/gripper/base", "base", (60, 60, 65))
    label("/flange/gripper/base", "SensONE, 2F-85, XELA tips", (0.0, 0.0, 0.12))
    fingers = []
    for side, turn in (("left", 0.0), ("right", math.pi)):
        name = f"/flange/gripper/{side}_finger"
        fingers.append(add.add_frame(name, show_axes=False, position=(0.0, 0.0, gripper["finger_origin_m"]),
                                     wxyz=tf.SO3.from_z_radians(turn).wxyz))
        gripper_mesh(f"{name}/finger", "finger", (60, 60, 65), position=(0.0088, 0.0, 0.0))
        for part, (low, high, color) in XELA_BOXES.items():
            low, high = np.array(low), np.array(high)
            solid(f"{name}/{part}", trimesh.creation.box(extents=high - low), "tool", color,
                  position=tuple((low + high) / 2))

    add.add_frame("/arm", show_axes=False)
    urdf = yourdfpy.URDF.load(str(scene.arm_urdf), load_meshes=False, load_collision_meshes=True,
                              build_collision_scene_graph=True)
    color, opacity = look("arm", (225, 225, 228))
    arm = _Arm(server, urdf, flange, fingers, color if opacity is None else (*color, opacity))
    label("/arm", "Med 7", (0.0, 0.0, 0.34))

    _controls(server, scene, arm, labels)
    return arm


def _controls(server, scene, arm, labels):
    gui = server.gui
    gui.add_markdown("**Arm** starts at an example pose, not the robot's.")
    joints = []
    for i, (lower, upper) in enumerate(arm.get_actuated_joint_limits().values()):
        joints.append(gui.add_slider(f"A{i + 1} (deg)", min=round(math.degrees(lower), 3),
                                     max=round(math.degrees(upper), 3), step=1.0, initial_value=START_DEG[i]))

    def pose(_=None):
        arm.update_cfg(np.radians([joint.value for joint in joints]))

    for joint in joints:
        joint.on_update(pose)

    def straighten(_):
        for joint in joints:
            joint.value = 0.0

    gui.add_button("Straight up").on_click(straighten)

    widest = scene.tool["gripper"]["max_opening_m"]
    opening = gui.add_slider("Opening (mm)", min=0.0, max=round(widest * 1000, 3), step=1.0,
                             initial_value=round(widest * 1000, 3))
    opening.on_update(lambda _: arm.set_opening(opening.value / 1000))

    groups = {"Walls": [server.scene.get_handle_by_name("/walls")],
              "Camera": [server.scene.get_handle_by_name("/camera")],
              "Motive": [server.scene.get_handle_by_name("/motive")],
              "Labels": labels}
    for text, nodes in groups.items():
        box = gui.add_checkbox(text, initial_value=True)

        def show(_, box=box, nodes=nodes):
            for node in nodes:
                node.visible = box.value

        box.on_update(show)

    gui.add_markdown("\n\n".join(f"**{name}**: {s.status}, {s.date}. {s.how}" for name, s in scene.sources.items()))

    pose()
    arm.set_opening(widest)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8095)
    args = parser.parse_args(argv)
    server = viser.ViserServer(host=HOST, port=args.port)
    build(server, load())
    print(f"Scene view: http://{HOST}:{server.get_port()}", flush=True)
    server.sleep_forever()


if __name__ == "__main__":
    main()
