import math

import numpy as np
import pytest
import viser
import yourdfpy
from viser import transforms as tf

from robot_lab.scene import load
from robot_lab.view import build

FINGERS = ("/flange/gripper/left_finger", "/flange/gripper/right_finger")


@pytest.fixture(scope="module")
def view():
    server = viser.ViserServer(host="127.0.0.1", port=0, verbose=False)
    scene = load()
    yield server, scene, build(server, scene)
    server.stop()


def test_everything_is_drawn(view):
    server, _, arm = view
    nodes = ["/table", "/walls/wall_neg_y", "/walls/wall_neg_x", "/motive", "/camera/frustum", "/arm",
             "/flange/sensone", "/flange/coupling", "/flange/gripper/base",
             *(f"{finger}/{part}" for finger in FINGERS for part in ("finger", "sleeve", "body", "ear"))]
    assert [n for n in nodes if server.scene.get_handle_by_name(n) is None] == []
    assert len(arm._meshes) == 8  # the collision meshes of link_0 to link_7


def test_tool_follows_the_arm(view):
    server, scene, arm = view
    model = yourdfpy.URDF.load(str(scene.arm_urdf), load_meshes=False, build_collision_scene_graph=False)
    flange = server.scene.get_handle_by_name("/flange")
    q = np.radians([90, 30, 0, -60, 0, 90, 0])

    def check():
        model.update_cfg(q)
        T = model.get_transform("lbr_link_ee", "lbr_link_0")
        assert flange.position == pytest.approx(T[:3, 3])
        assert tf.SO3(flange.wxyz).as_matrix() == pytest.approx(T[:3, :3])

    check()  # the start pose
    q[1] += math.radians(20)
    arm.update_cfg(q)
    check()


def test_fingers_meet(view):
    server, _, arm = view

    def inner_face(finger_name):
        finger = server.scene.get_handle_by_name(finger_name)
        sleeve = server.scene.get_handle_by_name(f"{finger_name}/sleeve")
        x = ((sleeve.vertices + sleeve.position) @ tf.SO3(finger.wxyz).as_matrix().T + finger.position)[:, 0]
        return x.min() if "left" in finger_name else x.max()

    arm.set_opening(0.0)
    left, right = (inner_face(f) for f in FINGERS)
    assert left == pytest.approx(0.0, abs=1e-4)
    assert right == pytest.approx(0.0, abs=1e-4)
    arm.set_opening(0.068)
    left, right = (inner_face(f) for f in FINGERS)
    assert left - right == pytest.approx(0.068, abs=1e-4)
