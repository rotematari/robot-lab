"""Load scene/scene.yaml: where things are in the real Med 7 lab, in lbr_link_0."""
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

import numpy as np
import yaml

SCENE_FILE = Path(__file__).resolve().parents[2] / "scene" / "scene.yaml"

STATUSES = ("measured", "given", "confirmed", "estimated", "assumed")
ENTRIES = {  # entry -> its values, besides status, date and how
    "table": ("size_m", "centre_xy_m"),
    "base": ("above_tabletop_m",),
    "motive": ("position_m", "yaw_deg"),
    "walls": ("faces_m",),
    "zed2i": ("serial", "T_base_cam", "intrinsics"),
    "arm": ("urdf",),
    "tool": ("sensone", "coupling", "gripper"),
}
INTRINSICS = ("fx", "fy", "cx", "cy", "width", "height")
# Limits that catch a wrong unit or sign: the collision checks trust these numbers.
MAX_TABLE_SIZE = 3.0  # m, each side
MAX_WALL_FACE = 3.0  # m from the base
MAX_BASE_HEIGHT = 0.5  # m above the tabletop
RESERVED_WALL_NAMES = ("table", "tool")  # MoveIt ids that lbr-motion already uses


@dataclass(frozen=True)
class Source:
    status: str
    date: str
    how: str


@dataclass(frozen=True, eq=False)
class Scene:
    path: Path
    table_centre_xy: tuple[float, float]
    table_size: tuple[float, float, float]
    base_height: float  # base plane above the tabletop
    walls: Mapping[str, tuple[str, float]]  # name -> (axis, face), read-only; lbr_motion.checks.WALLS
    T_base_motive: np.ndarray  # 4x4
    T_base_cam: np.ndarray  # 4x4, left optical frame
    cam_serial: int
    cam_intrinsics: dict[str, float]
    arm_urdf: Path  # absolute
    tool: dict  # as in the file, gripper model as an absolute Path
    sources: dict[str, Source]  # entry name -> where the value came from

    def base_in_motive(self) -> tuple[float, float, float]:
        R, p = self.T_base_motive[:3, :3], self.T_base_motive[:3, 3]
        return tuple(float(v) for v in -R.T @ p)


def _check(ok, entry, what):
    if not ok:
        raise ValueError(f"{entry}: {what}")


def _keys(value, keys, entry, name):
    _check(isinstance(value, dict) and set(value) == set(keys), entry, f"{name} needs exactly {', '.join(keys)}")


def _has_bool(value):
    return isinstance(value, bool) or (isinstance(value, list) and any(map(_has_bool, value)))


def _numbers(value, shape, entry, name, positive=False):
    """value as a float array of this shape, all finite (and > 0 if positive); booleans are not numbers."""
    try:
        a = None if _has_bool(value) else np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        a = None
    _check(a is not None and a.shape == shape and np.all(np.isfinite(a)), entry, f"{name} needs finite numbers")
    _check(not positive or np.all(a > 0), entry, f"{name} must be > 0")
    return a


def _number(value, entry, name, positive=False):
    return float(_numbers(value, (), entry, name, positive))


def load(path: Path = SCENE_FILE) -> Scene:
    """Read and check a scene file; ValueError, starting with the entry's name, on bad data."""
    path = Path(path)
    data = yaml.safe_load(path.read_text())
    _check(isinstance(data, dict), "scene", "not a mapping")
    for name in ("frame", *ENTRIES):
        _check(name in data, name, "entry is missing")
    for name in data:
        _check(name == "frame" or name in ENTRIES, name, "unknown entry")
    _check(data["frame"] == "lbr_link_0", "frame", "must be lbr_link_0")

    sources = {}
    for name, keys in ENTRIES.items():
        _keys(data[name], ("status", "date", "how", *keys), name, "the entry")
        status, date, how = (data[name][k] for k in ("status", "date", "how"))
        _check(status in STATUSES, name, f"status must be one of {', '.join(STATUSES)}")
        _check(date and how, name, "date and how must not be empty")
        sources[name] = Source(status, str(date), str(how))

    table, motive, zed, tool = (data[k] for k in ("table", "motive", "zed2i", "tool"))
    size = _numbers(table["size_m"], (3,), "table", "size_m", positive=True)
    centre = _numbers(table["centre_xy_m"], (2,), "table", "centre_xy_m")
    _check(np.all(size <= MAX_TABLE_SIZE), "table", f"size_m must be at most {MAX_TABLE_SIZE:g} m")
    _check(np.all(np.abs(centre) < size[:2] / 2), "table", "the robot base (0, 0) must be inside the table")
    base_height = _number(data["base"]["above_tabletop_m"], "base", "above_tabletop_m")
    _check(0 <= base_height <= MAX_BASE_HEIGHT, "base", f"above_tabletop_m must be 0 to {MAX_BASE_HEIGHT:g} m")

    yaw = math.radians(_number(motive["yaw_deg"], "motive", "yaw_deg"))
    T_base_motive = np.eye(4)
    T_base_motive[:2, :2] = [[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]]
    T_base_motive[:3, 3] = _numbers(motive["position_m"], (3,), "motive", "position_m")

    faces = data["walls"]["faces_m"]
    _check(isinstance(faces, dict), "walls", "faces_m needs name: [axis, face]")
    _check(faces, "walls", "faces_m needs at least one wall")
    walls = {}
    for name, value in faces.items():
        _check(isinstance(name, str) and name and name not in RESERVED_WALL_NAMES, "walls",
               f"wall name {name!r} must be a non-empty string other than {', '.join(RESERVED_WALL_NAMES)}")
        _check(isinstance(value, list) and len(value) == 2 and value[0] in ("x", "y"), "walls",
               f"{name} needs [axis, face] with axis x or y")
        axis, face = value[0], _number(value[1], "walls", name)
        i = "xy".index(axis)
        _check(face != 0, "walls", f"{name} face must not be 0")
        _check(abs(face) <= MAX_WALL_FACE, "walls", f"{name} face must be at most {MAX_WALL_FACE:g} m from the base")
        _check(abs(face - centre[i]) > size[i] / 2, "walls", f"{name} face must be outside the table's footprint")
        walls[name] = (axis, face)

    T_base_cam = _numbers(zed["T_base_cam"], (4, 4), "zed2i", "T_base_cam")
    R = T_base_cam[:3, :3]
    _check(np.allclose(R @ R.T, np.eye(3), rtol=0, atol=1e-6) and abs(np.linalg.det(R) - 1) <= 1e-6
           and np.allclose(T_base_cam[3], (0, 0, 0, 1), rtol=0, atol=1e-6), "zed2i", "T_base_cam is not rigid")
    _check(isinstance(zed["serial"], int) and not isinstance(zed["serial"], bool), "zed2i",
           "serial must be a whole number")
    _keys(zed["intrinsics"], INTRINSICS, "zed2i", "intrinsics")
    intrinsics = {k: _number(zed["intrinsics"][k], "zed2i", k, positive=True) for k in INTRINSICS}

    arm_urdf = (path.parent / str(data["arm"]["urdf"])).resolve()
    _check(arm_urdf.is_file(), "arm", f"urdf {arm_urdf} does not exist")

    for part in ("sensone", "coupling"):
        _keys(tool[part], ("length_m", "radius_m"), "tool", part)
        for key, value in tool[part].items():
            _number(value, "tool", f"{part} {key}", positive=True)
    gripper = tool["gripper"]
    _keys(gripper, ("model", "finger_origin_m", "max_opening_m", "yaw_deg"), "tool", "gripper")
    _number(gripper["finger_origin_m"], "tool", "finger_origin_m", positive=True)
    _number(gripper["max_opening_m"], "tool", "max_opening_m", positive=True)
    _number(gripper["yaw_deg"], "tool", "yaw_deg")
    model = (path.parent / str(gripper["model"])).resolve()
    _check(model.is_dir(), "tool", f"gripper model {model} does not exist")

    return Scene(
        path=path,
        table_centre_xy=tuple(centre.tolist()),
        table_size=tuple(size.tolist()),
        base_height=base_height,
        walls=MappingProxyType(walls),
        T_base_motive=T_base_motive,
        T_base_cam=T_base_cam,
        cam_serial=zed["serial"],
        cam_intrinsics=intrinsics,
        arm_urdf=arm_urdf,
        tool={"sensone": tool["sensone"], "coupling": tool["coupling"], "gripper": {**gripper, "model": model}},
        sources=sources,
    )
