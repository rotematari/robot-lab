import copy
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from robot_lab.scene import SCENE_FILE, load

PACKAGES = Path(__file__).resolve().parents[3]  # the folder that holds every package


@pytest.fixture(scope="module")
def scene():
    return load()


def test_values(scene):
    assert scene.table_centre_xy == (-0.39, 0.54)
    assert scene.table_size == (1.10, 1.50, 0.745)
    assert scene.walls == {"wall_neg_y": ("y", -0.45), "wall_neg_x": ("x", -1.15)}
    assert scene.base_height == 0.0


def test_motive_is_the_table_corner(scene):
    corner = (scene.table_centre_xy[0] + scene.table_size[0] / 2,
              scene.table_centre_xy[1] - scene.table_size[1] / 2)
    assert scene.T_base_motive[:2, 3] == pytest.approx(corner, abs=1e-9)
    assert scene.T_base_motive[2, 3] == -scene.base_height
    assert scene.base_in_motive() == pytest.approx((0.16, -0.21, 0.0), abs=1e-9)
    in_base = scene.T_base_motive @ (0.5, 0.3, 0.1, 1.0)
    assert in_base[:3] == pytest.approx((-0.34, -0.51, 0.1), abs=1e-9)


def test_camera_is_the_latest_calibration(scene):
    path = PACKAGES / "hand-eye-calib/hand-eye-calib/runs/latest/calibration.yaml"
    if not path.exists():
        pytest.skip(f"no calibration run here (git-ignored folder): {path}")
    latest = yaml.safe_load(path.read_text())
    np.testing.assert_array_equal(scene.T_base_cam, latest["T_base_cam"])
    assert scene.cam_serial == latest["serial"]
    assert scene.cam_intrinsics == latest["intrinsics"]


def _scene_data():
    """The scene file as data, with its two paths made absolute so that a copy elsewhere loads."""
    data = yaml.safe_load(SCENE_FILE.read_text())
    data["arm"]["urdf"] = str((SCENE_FILE.parent / data["arm"]["urdf"]).resolve())
    gripper = data["tool"]["gripper"]
    gripper["model"] = str((SCENE_FILE.parent / gripper["model"]).resolve())
    return data


def _load_copy(data, tmp_path):
    path = tmp_path / "scene.yaml"
    path.write_text(yaml.safe_dump(data))
    return load(path)


def test_unchanged_copy_loads(tmp_path):
    _load_copy(_scene_data(), tmp_path)


def _stretch(d):
    d["zed2i"]["T_base_cam"][0][0] *= 1.001


def _wall(name, axis, face):
    return lambda d: d["walls"]["faces_m"].update({name: [axis, face]})


def _table(**values):
    return lambda d: d["table"].update(values)


def _set(*keys, value):
    def spoil(d):
        for key in keys[:-1]:
            d = d[key]
        d[keys[-1]] = value
    return spoil


BAD = {
    "missing status": ("table", lambda d: d["table"].pop("status")),
    "unknown status": ("motive", lambda d: d["motive"].update(status="guessed")),
    "missing entry": ("walls", lambda d: d.pop("walls")),
    "unknown entry": ("ceiling", lambda d: d.update(ceiling=copy.deepcopy(d["base"]))),
    "table size 0": ("table", lambda d: d["table"].update(size_m=[1.10, 0.0, 0.745])),
    "wall axis z": ("walls", lambda d: d["walls"]["faces_m"].update(wall_neg_x=["z", -1.15])),
    "NaN": ("base", lambda d: d["base"].update(above_tabletop_m=float("nan"))),
    "T_base_cam not rigid": ("zed2i", _stretch),
    "no urdf": ("arm", lambda d: d["arm"].update(urdf="no/such.urdf")),
}


# Each rule with its own message: (entry, reason, spoil).
RULES = {
    "no wall": ("walls", "at least one wall", _set("walls", "faces_m", value={})),
    "wall named table": ("walls", "wall name", _wall("table", "y", -0.45)),
    "wall named tool": ("walls", "wall name", _wall("tool", "y", -0.45)),
    "wall with an empty name": ("walls", "wall name", _wall("", "y", -0.45)),
    "wall with a number as name": ("walls", "wall name", _wall(1, "y", -0.45)),
    "wall face 0": ("walls", "must not be 0", _wall("wall_neg_x", "x", 0.0)),
    "wall in centimetres": ("walls", "at most 3 m", _wall("wall_neg_x", "x", -115)),
    "wall inside the table": ("walls", "outside the table", _wall("wall_neg_x", "x", -0.5)),
    "wall on the table's edge": ("walls", "outside the table", _wall("wall_neg_x", "x", 0.16)),
    "table too wide in x": ("table", "at most 3 m", _table(size_m=[3.1, 1.50, 0.745])),
    "table too wide in y": ("table", "at most 3 m", _table(size_m=[1.10, 3.1, 0.745])),
    "table in centimetres": ("table", "at most 3 m", _table(size_m=[1.10, 1.50, 74.5])),
    "base off the table in x": ("table", "robot base", _table(centre_xy_m=[-0.6, 0.54])),
    "base off the table in y": ("table", "robot base", _table(centre_xy_m=[-0.39, 0.9])),
    "base below the tabletop": ("base", "0 to 0.5", _set("base", "above_tabletop_m", value=-0.01)),
    "base too high": ("base", "0 to 0.5", _set("base", "above_tabletop_m", value=0.6)),
    # Booleans, each where the number it would turn into (True = 1, False = 0) is otherwise accepted.
    "boolean wall face": ("walls", "finite numbers", _wall("wall_neg_x", "x", True)),
    "boolean base height": ("base", "finite numbers", _set("base", "above_tabletop_m", value=False)),
    "boolean table size": ("table", "finite numbers", _table(size_m=[True, 1.50, 0.745])),
    "boolean yaw": ("motive", "finite numbers", _set("motive", "yaw_deg", value=True)),
    "boolean in a matrix": ("zed2i", "finite numbers", _set("zed2i", "T_base_cam", 3, 3, value=True)),
    "boolean intrinsics": ("zed2i", "finite numbers", _set("zed2i", "intrinsics", "fx", value=True)),
    "boolean tool length": ("tool", "finite numbers", _set("tool", "sensone", "length_m", value=True)),
    "boolean serial": ("zed2i", "whole number", _set("zed2i", "serial", value=True)),
}


@pytest.mark.parametrize("entry,reason,spoil", RULES.values(), ids=RULES.keys())
def test_each_rule_refuses_with_its_reason(entry, reason, spoil, tmp_path):
    data = _scene_data()
    spoil(data)
    with pytest.raises(ValueError, match=f"^{entry}: .*{reason}"):
        _load_copy(data, tmp_path)


def test_values_on_the_limits_load(tmp_path):
    data = _scene_data()
    _wall("wall_neg_x", "x", -3.0)(data)
    _table(size_m=[1.10, 1.50, 3.0])(data)
    _set("base", "above_tabletop_m", value=0.5)(data)
    assert _load_copy(data, tmp_path).base_height == 0.5


def test_walls_are_read_only(scene):
    with pytest.raises(TypeError):
        scene.walls["another"] = ("x", -2.0)
    with pytest.raises(TypeError):
        del scene.walls["wall_neg_x"]


@pytest.mark.parametrize("entry,spoil", BAD.values(), ids=BAD.keys())
def test_bad_entry_is_refused(entry, spoil, tmp_path):
    data = _scene_data()
    spoil(data)
    with pytest.raises(ValueError, match=f"^{entry}:"):
        _load_copy(data, tmp_path)


def test_loader_needs_no_viewer():
    code = "import sys, robot_lab.scene; assert 'viser' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)
