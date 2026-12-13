"""Convert a rigged GLB character into the engine's player body (fullbody.ase).

The engine skins one mesh on the CPU with 13 joints of its own (see the
GFJOINT dump below) and reads the bone weights from the vertex colours:
each colour channel holds jointID * 10 + weight (0..9), divided by 255.
The mesh has to be modelled in the engine's base pose (base.anim.util
applied to player.object: a slight running crouch, facing -y, z up).

Steps:
  1. read the GLB (nodes, skin, skinned primitives, textures);
  2. reduce each material's triangles with pymeshlab (keeps UV seams);
  3. move the mesh into the engine's base pose with the GLB's own skeleton
     (linear blend skinning, every GLB bone turned onto the engine bone it
     belongs to and its joint moved onto the engine joint);
  4. add the GLB weights per engine joint, keep the 3 largest, quantise;
  5. write fullbody.ase, its textures and fullbody.object.

Usage (python 3.12 venv with pymeshlab, numpy, pillow):
  tools/.venv-mesh/bin/python tools/glb2gf.py ~/Downloads/football_player.glb \
      --name outfield --tris 6000
Writes data/media/objects/players/glb/<name>/<name>_body.ase, .object, textures, kits.txt.
"""
import argparse
import json
import math
import os
import re
import struct
import sys
from io import BytesIO

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Engine rest pose: `GF_DUMP_JOINTS=1 ./gameplayfootball` (humanoidbase.cpp)
GF_JOINTS = [
    ("body", (0.000000, 0.000000, 0.960000), None),
    ("middle", (0.000000, 0.000000, 1.110000), 0),
    ("neck", (0.000000, -0.240033, 1.549641), 1),
    ("left_shoulder", (0.160000, -0.213421, 1.540060), 1),
    ("left_elbow", (0.352714, -0.126762, 1.286384), 3),
    ("right_shoulder", (-0.160000, -0.213421, 1.540060), 1),
    ("right_elbow", (-0.352714, -0.126762, 1.286384), 5),
    ("left_thigh", (0.087000, -0.000000, 0.950000), 0),
    ("left_knee", (0.204176, -0.197330, 0.598246), 7),
    ("left_ankle", (0.235260, 0.051037, 0.234175), 8),
    ("right_thigh", (-0.087000, -0.000000, 0.950000), 0),
    ("right_knee", (-0.204176, -0.197330, 0.598246), 10),
    ("right_ankle", (-0.235260, 0.051037, 0.234176), 11),
]
GF = {name: i for i, (name, _, _) in enumerate(GF_JOINTS)}
GF_POS = np.array([p for _, p, _ in GF_JOINTS], dtype=np.float64)


# --- GLB reading -------------------------------------------------------------------

COMPONENT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class GLB:
    def __init__(self, path):
        data = open(path, "rb").read()
        magic, _, length = struct.unpack("<III", data[:12])
        assert magic == 0x46546C67, "not a GLB file"
        off = 12
        self.json, self.bin = None, b""
        while off < length:
            clen, ctype = struct.unpack("<II", data[off:off + 8])
            chunk = data[off + 8:off + 8 + clen]
            if ctype == 0x4E4F534A:
                self.json = json.loads(chunk)
            elif ctype == 0x004E4942:
                self.bin = chunk
            off += 8 + clen
        self.j = self.json

    def accessor(self, index):
        acc = self.j["accessors"][index]
        dtype = COMPONENT[acc["componentType"]]
        width = WIDTH[acc["type"]]
        count = acc["count"]
        if "bufferView" in acc:
            view = self.j["bufferViews"][acc["bufferView"]]
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            item = np.dtype(dtype).itemsize * width
            stride = view.get("byteStride", item)
            raw = np.frombuffer(self.bin, dtype=np.uint8, count=stride * (count - 1) + item, offset=start)
            rows = np.lib.stride_tricks.as_strided(raw, shape=(count, item), strides=(stride, 1))
            out = np.frombuffer(rows.copy().tobytes(), dtype=dtype).reshape(count, width)
        else:
            out = np.zeros((count, width), dtype=dtype)
        if "sparse" in acc:
            raise NotImplementedError("sparse accessors")
        if acc.get("normalized"):
            out = out.astype(np.float64) / np.iinfo(dtype).max
        return out

    def image(self, index):
        img = self.j["images"][index]
        if "bufferView" in img:
            view = self.j["bufferViews"][img["bufferView"]]
            start = view.get("byteOffset", 0)
            return Image.open(BytesIO(self.bin[start:start + view["byteLength"]])).convert("RGBA")
        raise NotImplementedError("external images")


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    t = np.array(node.get("translation", [0, 0, 0]), dtype=np.float64)
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    s = np.array(node.get("scale", [1, 1, 1]), dtype=np.float64)
    r = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def world_matrices(glb):
    nodes = glb.j["nodes"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    worlds = [None] * len(nodes)

    def world(i):
        if worlds[i] is None:
            local = node_matrix(nodes[i])
            worlds[i] = world(parent[i]) @ local if i in parent else local
        return worlds[i]

    for i in range(len(nodes)):
        world(i)
    return worlds, parent


# --- bone naming -----------------------------------------------------------------------

def clean(name):
    name = name.split(":")[-1]
    name = re.sub(r"_\d+$", "", name)
    name = re.sub(r"^(ValveBiped_)?Bip01_?", "", name, flags=re.I)
    return name.lower().replace("_", "")


def classify(name):
    """Which engine bone a GLB bone belongs to: (role, side). Knows Mixamo,
    Sketchfab/FBX and ValveBiped names."""
    raw = name.split(":")[-1]
    raw = re.sub(r"_\d+$", "", raw)
    raw = re.sub(r"^(ValveBiped_)?Bip01_?", "", raw, flags=re.I)
    side = None
    m = re.match(r"^([LR])[_ ]", raw)
    if m:
        side = "left" if m.group(1) == "L" else "right"
        raw = raw[2:]
    n = raw.lower().replace("_", "")
    if n.startswith("left"):
        side, n = "left", n[4:]
    elif n.startswith("right"):
        side, n = "right", n[5:]
    if n in ("hips", "pelvis", "hip"):
        return "hips", None
    if n.startswith("spine") or n.startswith("chest"):
        return "spine", None
    if n.startswith("neck"):
        return "neck", None
    if n.startswith("head"):
        return ("headtip" if "end" in n or "top" in n or "front" in n else "head"), None
    if side:
        if n in ("shoulder", "clavicle"):
            return "clavicle", side
        if n in ("arm", "upperarm"):
            return "upperarm", side
        if n.startswith("forearm") or n.startswith("lowerarm"):
            return ("forearm" if n in ("forearm", "lowerarm") else "forearmtwist"), side
        if n == "hand":
            return "hand", side
        if n.startswith("hand") or n.startswith("finger"):
            return "finger", side
        if n in ("upleg", "thigh", "upperleg"):
            return "upleg", side
        if n in ("leg", "calf", "lowerleg", "shin"):
            return "leg", side
        if n == "foot":
            return "foot", side
        if n.startswith("toe"):
            return ("toetip" if "end" in n else "toe"), side
    return None, None


# engine joint that carries the weight of each GLB role
WEIGHT_TARGET = {
    "hips": lambda s: "body", "spine": lambda s: "middle", "neck": lambda s: "neck",
    "head": lambda s: "neck", "headtip": lambda s: "neck", "clavicle": lambda s: "middle",
    "upperarm": lambda s: s + "_shoulder", "forearm": lambda s: s + "_elbow",
    "hand": lambda s: s + "_elbow", "finger": lambda s: s + "_elbow", "forearmtwist": lambda s: s + "_elbow",
    "upleg": lambda s: s + "_thigh", "leg": lambda s: s + "_knee",
    "foot": lambda s: s + "_ankle", "toe": lambda s: s + "_ankle", "toetip": lambda s: s + "_ankle",
}


# --- geometry helpers ---------------------------------------------------------------------

def rotation_between(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c < -0.999999:
        axis = np.cross(a, [1, 0, 0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(a, [0, 1, 0])
        axis /= np.linalg.norm(axis)
        return 2 * np.outer(axis, axis) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def gf_tips():
    """Directions the engine mesh gives for the hand, the foot and the head,
    read from the original fullbody.ase (farthest vertex weighted to the joint)."""
    path = os.path.join(ROOT, "data/media/objects/players/models/fullbody.ase")
    text = open(path).read()
    tips = {}
    pts = {j: [] for j in range(len(GF_JOINTS))}
    for block in text.split("*GEOMOBJECT")[1:]:
        verts = [tuple(map(float, l.split()[2:5])) for l in re.findall(r"\*MESH_VERTEX\s+\d+\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+", block)]
        cols = [tuple(map(float, l.split()[2:5])) for l in re.findall(r"\*MESH_VERTCOL\s+\d+\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+", block)]
        faces = [tuple(map(int, re.search(r"\bA:\s+(\d+)\s+B:\s+(\d+)\s+C:\s+(\d+)", l).groups())) for l in re.findall(r"\*MESH_FACE\s+\d+:.*", block)]
        cfaces = [tuple(map(int, l.split()[2:5])) for l in re.findall(r"\*MESH_CFACE\s+\d+\s+\d+\s+\d+\s+\d+", block)]
        for f, cf in zip(faces, cfaces):
            for vi, ci in zip(f, cf):
                c = round(cols[ci][0] * 255)
                joint, weight = c // 10, c % 10
                if weight >= 7:
                    pts[joint].append(verts[vi])
    for joint, name in ((GF["left_elbow"], "left_hand"), (GF["right_elbow"], "right_hand"),
                        (GF["left_ankle"], "left_toe"), (GF["right_ankle"], "right_toe")):
        p = np.array(pts[joint])
        d = np.linalg.norm(p - GF_POS[joint], axis=1)
        tips[name] = p[np.argmax(d)]
    head = np.array(pts[GF["neck"]])
    tips["head"] = head[np.argmax(head[:, 2])]
    # the engine's arm meshes are named the other way round, but what counts is
    # which joint the vertex follows: the tip must lie on the joint's side
    for side, sign in (("left", 1), ("right", -1)):
        for part in ("hand", "toe"):
            t = tips[f"{side}_{part}"]
            assert t[0] * sign > 0, (side, part, t)
    return tips


# --- conversion ----------------------------------------------------------------------------

class Model:
    pass


def load_model(path):
    glb = GLB(path)
    j = glb.j
    worlds, parent = world_matrices(glb)
    skin_nodes = [i for i, n in enumerate(j["nodes"]) if "mesh" in n and "skin" in n]
    if not skin_nodes:
        sys.exit("the GLB has no skinned mesh")
    skin_index = j["nodes"][skin_nodes[0]]["skin"]
    skin = j["skins"][skin_index]
    joints = skin["joints"]
    ibm = glb.accessor(skin["inverseBindMatrices"]).astype(np.float64).reshape(-1, 4, 4).transpose(0, 2, 1)
    skin_mats = np.array([worlds[jn] @ ibm[k] for k, jn in enumerate(joints)])

    by_material = {}
    for node_index in skin_nodes:
        node = j["nodes"][node_index]
        if node["skin"] != skin_index:
            print("  skipping a mesh bound to another skin")
            continue
        for prim in j["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            a = prim["attributes"]
            pos = glb.accessor(a["POSITION"]).astype(np.float64)
            nrm = glb.accessor(a["NORMAL"]).astype(np.float64) if "NORMAL" in a else np.zeros_like(pos)
            uv = glb.accessor(a["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in a else np.zeros((len(pos), 2))
            jidx = glb.accessor(a["JOINTS_0"]).astype(np.int64)
            wts = glb.accessor(a["WEIGHTS_0"]).astype(np.float64)
            idx = glb.accessor(prim["indices"]).reshape(-1, 3).astype(np.int64) if "indices" in prim else np.arange(len(pos)).reshape(-1, 3)
            wts /= np.maximum(wts.sum(1, keepdims=True), 1e-9)
            # skinned world position in the file's default pose
            m = np.einsum("vk,vkij->vij", wts, skin_mats[jidx])
            wp = np.einsum("vij,vj->vi", m[:, :3, :3], pos) + m[:, :3, 3]
            wn = np.einsum("vij,vj->vi", m[:, :3, :3], nrm)
            entry = by_material.setdefault(prim.get("material", -1), {"pos": [], "nrm": [], "uv": [], "jidx": [], "wts": [], "idx": [], "n": 0})
            entry["idx"].append(idx + entry["n"])
            entry["n"] += len(pos)
            for k, v in (("pos", wp), ("nrm", wn), ("uv", uv), ("jidx", jidx), ("wts", wts)):
                entry[k].append(v)

    model = Model()
    model.glb = glb
    model.joint_nodes = joints
    model.joint_names = [j["nodes"][n].get("name", f"joint{k}") for k, n in enumerate(joints)]
    model.joint_world = np.array([worlds[n][:3, 3] for n in joints])
    node_to_joint = {n: k for k, n in enumerate(joints)}
    model.joint_parent = []
    for n in joints:
        p = parent.get(n)
        while p is not None and p not in node_to_joint:
            p = parent.get(p)
        model.joint_parent.append(node_to_joint.get(p, -1))
    model.parts = []
    for mat, e in by_material.items():
        part = Model()
        part.material = mat
        for k in ("pos", "nrm", "uv", "jidx", "wts", "idx"):
            setattr(part, k, np.concatenate(e[k]))
        model.parts.append(part)
    return model


def to_engine_frame(model):
    """glTF is y-up; the engine is z-up with the player facing -y."""
    conv = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)
    model.joint_world = model.joint_world @ conv.T
    for p in model.parts:
        p.pos = p.pos @ conv.T
        p.nrm = p.nrm @ conv.T
    # face -y: the toes point forward
    roles = [classify(n) for n in model.joint_names]
    feet = [k for k, r in enumerate(roles) if r[0] == "foot"]
    toes = [k for k, r in enumerate(roles) if r[0] in ("toe",)]
    fwd = np.zeros(3)
    for f in feet:
        kids = [t for t in toes if model.joint_parent[t] == f]
        if kids:
            fwd += model.joint_world[kids[0]] - model.joint_world[f]
    fwd[2] = 0
    if np.linalg.norm(fwd) < 1e-9:
        print("  warning: no toe bones, facing direction assumed")
        return
    ang = math.atan2(fwd[0], -fwd[1])  # angle from -y
    c, s = math.cos(ang), math.sin(ang)
    rz = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])  # turns fwd onto -y
    model.joint_world = model.joint_world @ rz.T
    for p in model.parts:
        p.pos = p.pos @ rz.T
        p.nrm = p.nrm @ rz.T
    # the character's left must be +x
    left = [k for k, r in enumerate(roles) if r == ("upleg", "left")]
    if left and model.joint_world[left[0]][0] < 0:
        print("  warning: left leg on -x; the model may be mirrored")


def decimate(part, target, model_size=None):
    import pymeshlab
    if len(part.idx) <= target:
        return part
    ms = pymeshlab.MeshSet()
    mesh = pymeshlab.Mesh(vertex_matrix=part.pos, face_matrix=part.idx.astype(np.int32),
                          v_normals_matrix=part.nrm, v_tex_coords_matrix=part.uv)
    ms.add_mesh(mesh)
    ms.compute_texcoord_transfer_vertex_to_wedge()
    ms.meshing_merge_close_vertices(threshold=pymeshlab.PercentageValue(0.01))
    ms.meshing_decimation_quadric_edge_collapse_with_texture(
        targetfacenum=int(target), qualitythr=0.5, extratcoordw=1.0, preserveboundary=True,
        boundaryweight=2.0, optimalplacement=True, preservenormal=True, planarquadric=True)
    m = ms.current_mesh()
    out = Model()
    out.material = part.material
    out.pos = m.vertex_matrix().astype(np.float64)
    out.idx = m.face_matrix().astype(np.int64)
    out.wedge_uv = m.wedge_tex_coord_matrix().reshape(-1, 3, 2).astype(np.float64)
    ms.compute_normal_per_vertex()
    out.nrm = ms.current_mesh().vertex_normal_matrix().astype(np.float64)
    # weights from the nearest original vertex (the mesh is in its bind pose,
    # limbs apart, so the nearest vertex belongs to the same limb)
    nearest = np.empty(len(out.pos), dtype=np.int64)
    for a in range(0, len(out.pos), 2048):
        d = ((out.pos[a:a + 2048, None, :] - part.pos[None, :, :]) ** 2).sum(-1)
        nearest[a:a + 2048] = d.argmin(1)
    out.jidx = part.jidx[nearest]
    out.wts = part.wts[nearest]
    # optimal placement can throw a vertex far off a thin part: snap any
    # vertex that left the original surface back onto its nearest original
    gap = np.linalg.norm(out.pos - part.pos[nearest], axis=1)
    size = model_size or np.linalg.norm(part.pos.max(0) - part.pos.min(0))
    stray = gap > 0.02 * size
    if stray.any():
        out.pos[stray] = part.pos[nearest[stray]]
        print(f"    {int(stray.sum())} stray vertices snapped back")
    return out


def plan_pose(model, tips):
    """Per GLB joint: rotation and new position that put the skeleton in the
    engine's base pose. Returns (R[k], old_pos[k], new_pos[k], scale)."""
    names = model.joint_names
    roles = [classify(n) for n in names]
    P = model.joint_world
    nj = len(names)

    def find(role, side=None):
        for k, r in enumerate(roles):
            if r == (role, side):
                return k
        return None

    def child_of(k, role):
        for c in range(nj):
            if model.joint_parent[c] == k and roles[c][0] == role:
                return c
        return None

    req = {}
    for side in ("left", "right"):
        for role in ("upperarm", "forearm", "hand", "upleg", "leg", "foot"):
            req[(role, side)] = find(role, side)
    for role in ("hips", "neck"):
        req[(role, None)] = find(role)
    missing = [k for k, v in req.items() if v is None]
    if missing:
        sys.exit(f"missing bones: {missing}")

    # scale: leg length (hip to ankle) onto the engine's
    leg = np.mean([np.linalg.norm(P[req[("upleg", s)]] - P[req[("leg", s)]]) +
                   np.linalg.norm(P[req[("leg", s)]] - P[req[("foot", s)]]) for s in ("left", "right")])
    gf_leg = np.linalg.norm(GF_POS[GF["left_thigh"]] - GF_POS[GF["left_knee"]]) + \
        np.linalg.norm(GF_POS[GF["left_knee"]] - GF_POS[GF["left_ankle"]])
    scale = gf_leg / leg

    spines = [k for k, r in enumerate(roles) if r[0] == "spine"]
    # order spines from the hips up
    spines.sort(key=lambda k: P[k][2])
    neck = req[("neck", None)]
    headtip = next((k for k, r in enumerate(roles) if r[0] == "headtip" and "front" not in clean(names[k])), None)
    head = find("head")
    spine_base = spines[0] if spines else req[("hips", None)]

    R = [None] * nj
    newp = [None] * nj

    def rot(old_a, old_b, new_a, new_b):
        return rotation_between(np.asarray(old_b) - np.asarray(old_a), np.asarray(new_b) - np.asarray(new_a))

    # the body's own skeleton: legs as the engine's (the animations and the
    # ball contacts are built on them), trunk and upper arms with the model's
    # proportions. The game scales the same nodes of player.object.
    G = lambda n: GF_POS[GF[n]]
    hips = req[("hips", None)]
    # trunk measured from the hip joints (between the thighs) to the neck: rigs
    # put their hips joint at different heights above the thighs
    thigh_mid = (P[req[("upleg", "left")]] + P[req[("upleg", "right")]]) / 2
    gf_thigh_mid = (G("left_thigh") + G("right_thigh")) / 2
    # up to the shoulders (upper arm joints), the same place in every rig;
    # neck bones sit anywhere from the shoulders to the base of the skull
    ua_mid = (P[req[("upperarm", "left")]] + P[req[("upperarm", "right")]]) / 2
    gf_sh_mid = (G("left_shoulder") + G("right_shoulder")) / 2
    # from the engine's middle joint to the model's shoulders, with the hips
    # placed as the engine's: the shoulders need not sit straight above the hips
    model_trunk = np.linalg.norm(gf_thigh_mid + (ua_mid - thigh_mid) * scale - G("middle"))
    k_trunk = float(np.clip(model_trunk / np.linalg.norm(gf_sh_mid - G("middle")), 0.45, 1.4))
    upper = np.mean([np.linalg.norm(P[req[("forearm", s)]] - P[req[("upperarm", s)]]) for s in ("left", "right")]) * scale
    k_upper = float(np.clip(upper / np.linalg.norm(G("left_elbow") - G("left_shoulder")), 0.55, 1.4))
    # shoulder width: the model's own (the trunk factor is only for height)
    half_width = np.linalg.norm(P[req[("upperarm", "left")]] - P[req[("upperarm", "right")]]) / 2 * scale
    k_width = float(np.clip(half_width / abs(G("left_shoulder")[0]), 0.8, 1.6))
    B = {name: GF_POS[i].copy() for i, (name, _, _) in enumerate(GF_JOINTS)}
    B["neck"] = G("middle") + k_trunk * (G("neck") - G("middle"))
    for side in ("left", "right"):
        v = k_trunk * (G(side + "_shoulder") - G("middle"))
        v[0] = k_width * (G(side + "_shoulder") - G("middle"))[0]
        B[side + "_shoulder"] = G("middle") + v
        B[side + "_elbow"] = B[side + "_shoulder"] + k_upper * (G(side + "_elbow") - G(side + "_shoulder"))
    tips = dict(tips)
    tips["head"] = B["neck"] + (tips["head"] - G("neck"))
    for side in ("left", "right"):
        tips[side + "_hand"] = B[side + "_elbow"] + (tips[side + "_hand"] - G(side + "_elbow"))
    model.skeleton = {"trunk": k_trunk, "upperarm": k_upper, "width": k_width}
    print(f"  own skeleton: trunk x{k_trunk:.3f}, upper arm x{k_upper:.3f}, shoulder width x{k_width:.3f}")

    gf = lambda n: B[n]
    b_sh_mid = (B["left_shoulder"] + B["right_shoulder"]) / 2
    # the trunk turns about the engine's middle joint, with the hips/chest
    # blend the engine itself uses (see make_bend); the model's own hips/spine
    # weights fold the waist differently and leave a belly on the shirt
    model.bend = make_bend(thigh_mid, ua_mid, thigh_mid, gf_thigh_mid, gf("middle"), b_sh_mid, scale)
    R_spine = model.bend["R_full"]
    head_end = P[headtip] if headtip is not None else (P[head] + np.array([0, 0, 0.2 / scale]) if head is not None else P[neck] + [0, 0, 0.25 / scale])
    R_neck = rot(P[neck], head_end, gf("neck"), tips["head"])
    total_spine = np.linalg.norm(P[neck] - P[spine_base]) or 1.0

    seg = {}
    for side in ("left", "right"):
        u, f, h = req[("upperarm", side)], req[("forearm", side)], req[("hand", side)]
        ul, l, ft = req[("upleg", side)], req[("leg", side)], req[("foot", side)]
        toe = child_of(ft, "toe")
        toe_end = child_of(toe, "toetip") if toe is not None else None
        toe_point = P[toe_end] if toe_end is not None else (P[toe] if toe is not None else P[ft] + [0, -0.15 / scale, -0.05 / scale])
        seg[u] = (rot(P[u], P[f], gf(side + "_shoulder"), gf(side + "_elbow")), gf(side + "_shoulder"))
        seg[f] = (rot(P[f], P[h], gf(side + "_elbow"), tips[side + "_hand"]), gf(side + "_elbow"))
        seg[ul] = (rot(P[ul], P[l], gf(side + "_thigh"), gf(side + "_knee")), gf(side + "_thigh"))
        seg[l] = (rot(P[l], P[ft], gf(side + "_knee"), gf(side + "_ankle")), gf(side + "_knee"))
        seg[ft] = (rot(P[ft], toe_point, gf(side + "_ankle"), tips[side + "_toe"]), gf(side + "_ankle"))

    # stretch each limb segment evenly along its bone so it spans the engine's
    # joints, instead of tearing the skin around the joint
    axial = [np.eye(3) for _ in range(nj)]
    def stretch(k, a_old, b_old, a_new, b_new):
        old_len = np.linalg.norm(np.asarray(b_old) - np.asarray(a_old)) * scale
        new_vec = np.asarray(b_new) - np.asarray(a_new)
        new_len = np.linalg.norm(new_vec)
        if old_len < 1e-6 or new_len < 1e-6:
            return
        f = float(np.clip(new_len / old_len, 0.75, 1.35))
        d = new_vec / new_len
        axial[k] = np.eye(3) + (f - 1) * np.outer(d, d)
    for side in ("left", "right"):
        u, f_, h = req[("upperarm", side)], req[("forearm", side)], req[("hand", side)]
        ul, l, ft = req[("upleg", side)], req[("leg", side)], req[("foot", side)]
        stretch(u, P[u], P[f_], gf(side + "_shoulder"), gf(side + "_elbow"))
        stretch(ul, P[ul], P[l], gf(side + "_thigh"), gf(side + "_knee"))
        stretch(l, P[l], P[ft], gf(side + "_knee"), gf(side + "_ankle"))
    # the trunk keeps its own length: the skeleton was built from it

    order = sorted(range(nj), key=lambda k: depth(model.joint_parent, k))
    for k in order:
        p = model.joint_parent[k]
        role = roles[k][0]
        if k in seg:
            R[k], newp[k] = seg[k]
            continue
        if role == "hips":
            # anchored at the hip joints, like the trunk (make_bend)
            R[k], newp[k] = np.eye(3), gf_thigh_mid + (P[k] - thigh_mid) * scale
            continue
        if role == "spine":
            R[k] = R_spine
            newp[k] = bend_chest(model.bend, P[k][None])[0]
            continue
        if k == neck:
            # the neck rides on the chest; only its direction is set
            R[k] = R_neck
            newp[k] = R[p] @ ((P[k] - P[p]) * scale) + newp[p]
            continue
        if role == "clavicle":
            # place the clavicle so that its upper arm lands on the engine shoulder
            side = roles[k][1]
            u = req[("upperarm", side)]
            R[k] = R[p] if p >= 0 else np.eye(3)
            if model.joint_parent[u] == k:
                newp[k] = gf(side + "_shoulder") - R[k] @ ((P[u] - P[k]) * scale)
            else:
                newp[k] = R[p] @ ((P[k] - P[p]) * scale) + newp[p]
            continue
        if p < 0:
            R[k] = np.eye(3)
            newp[k] = (P[k] - P[req[("hips", None)]]) * scale + gf("body")
            continue
        # everything else rides on its parent
        R[k] = R[p]
        newp[k] = R[p] @ ((P[k] - P[p]) * scale) + newp[p]
    # the engine's rest pose: rotation, then the even stretch along the bone
    R = [axial[k] @ R[k] for k in range(nj)]
    return R, P, np.array(newp), scale


# trunk bend profile: share of the chest's turn along the trunk (0 at the hip
# joints, 1 at the shoulders); the engine blends body and middle the same way
BEND_FROM, BEND_TO = 0.10, 0.60


def bend_share(t):
    x = np.clip((np.asarray(t) - BEND_FROM) / (BEND_TO - BEND_FROM), 0, 1)
    return x * x * (3 - 2 * x)


def axis_rotation(axis, angle):
    axis = axis / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * K @ K


def make_bend(a0, a1, hips_old, hips_new, middle_new, n1, scale):
    """The trunk as the engine bends it: a hips mapping and a chest mapping
    (the hips turned about the engine's middle joint), blended by bend_share
    along the model's trunk axis a0 -> a1. The engine undoes the turn with the
    same weights, so standing up gives back the model's own trunk."""
    u0 = (a1 - a0) / np.linalg.norm(a1 - a0)
    L0 = np.linalg.norm(a1 - a0)
    hips = lambda v: hips_new + (np.asarray(v) - hips_old) * scale
    R = rotation_between(hips(a1) - middle_new, n1 - middle_new)
    # trunk length the clamped skeleton could not match: carried by the chest
    shift = n1 - (middle_new + R @ (hips(a1) - middle_new))
    print(f"  trunk turn {np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))):.1f} deg, chest shift {np.linalg.norm(shift) * 100:.1f} cm")
    return {"a0": a0, "u0": u0, "L0": L0, "hips_old": hips_old, "hips_new": hips_new,
            "middle": middle_new, "R_full": R, "shift": shift, "scale": scale}


def bend_chest(bend, v):
    h = bend["hips_new"] + (v - bend["hips_old"]) * bend["scale"]
    return bend["middle"] + (h - bend["middle"]) @ bend["R_full"].T + bend["shift"]


def bend_points(bend, v):
    """Blended position and rotation for model-space points v (n x 3)."""
    t = (v - bend["a0"]) @ bend["u0"] / bend["L0"]
    s = bend_share(t)[:, None]
    h = bend["hips_new"] + (v - bend["hips_old"]) * bend["scale"]
    pos = (1 - s) * h + s * bend_chest(bend, v)
    Rs = (1 - s)[:, :, None] * np.eye(3)[None] + s[:, :, None] * bend["R_full"][None]
    return pos, Rs, t


def sleeve_weights(part, model):
    """Past the shoulder joint, sleeves and deltoids follow the upper arm.
    Rigs often bind the shirt there half to the chest and clavicle: in the
    T pose that is invisible, but with the arm down the sleeve stays up like
    a wing and the arm looks thin and short under it."""
    roles = [classify(n) for n in model.joint_names]
    P = model.joint_world
    nj = len(roles)
    stiff = np.array([r[0] in ("spine", "clavicle", "neck") for r in roles])
    if not hasattr(model, "arm_radius"):
        model.arm_radius = {}
    for side in ("left", "right"):
        ua = next((k for k, r in enumerate(roles) if r == ("upperarm", side)), None)
        fa = next((k for k, r in enumerate(roles) if r == ("forearm", side)), None)
        if ua is None or fa is None:
            continue
        axis = P[fa] - P[ua]
        L = np.linalg.norm(axis)
        axis = axis / L
        rel = part.pos - P[ua]
        t = rel @ axis / L
        radial = np.linalg.norm(rel - np.outer(rel @ axis, axis), axis=1)
        if side not in model.arm_radius:
            # the bare arm's radius, from all parts: vertices bound to the upper arm mid-way
            rs = []
            for q in model.parts:
                qr = q.pos - P[ua]
                qt = qr @ axis / L
                w_ua = np.zeros(len(q.pos))
                for slot in range(q.jidx.shape[1]):
                    w_ua += q.wts[:, slot] * (q.jidx[:, slot] == ua)
                m = (qt > 0.3) & (qt < 0.7) & (w_ua > 0.9)
                rs.append(np.linalg.norm(qr[m] - np.outer(qr[m] @ axis, axis), axis=1))
            rs = np.concatenate(rs) if rs else np.array([])
            model.arm_radius[side] = float(np.median(rs)) if len(rs) else 0.25 * L
        # in the arm's tube (sleeves are a little wider than the arm), past the joint
        inside = radial < 2.0 * model.arm_radius[side]
        # only skin the rig already ties to the arm a little (the sleeve); the
        # side of the chest under the armpit has none and must stay put
        w_ua = np.zeros(len(part.pos))
        for slot in range(part.jidx.shape[1]):
            w_ua += part.wts[:, slot] * (part.jidx[:, slot] == ua)
        inside &= w_ua > 0.03
        # the wing is the top of the shoulder; the underside of the sleeve
        # joins the chest at the armpit and is left to the rig's own weights
        up = np.array([0.0, 0, 1]) - axis * axis[2]
        up /= max(np.linalg.norm(up), 1e-9)
        height = (rel @ up) / model.arm_radius[side]
        hx = np.clip((height + 0.2) / 0.8, 0, 1)
        x = np.clip((t + 0.05) / 0.20, 0, 1)
        share = x * x * (3 - 2 * x) * (hx * hx * (3 - 2 * hx)) * inside
        sel = np.nonzero(share > 0)[0]
        if len(sel) == 0:
            continue
        dense = np.zeros((len(sel), nj))
        for slot in range(part.jidx.shape[1]):
            np.add.at(dense, (np.arange(len(sel)), part.jidx[sel, slot]), part.wts[sel, slot])
        moved = (dense * stiff).sum(1) * share[sel]
        dense *= np.where(stiff, 1 - share[sel][:, None], 1)
        dense[:, ua] += moved
        slots = part.jidx.shape[1]
        top = np.argsort(-dense, axis=1)[:, :slots]
        tw = np.take_along_axis(dense, top, 1)
        tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
        part.jidx[sel] = top
        part.wts[sel] = tw


def depth(parents, k):
    d = 0
    while parents[k] >= 0:
        k = parents[k]
        d += 1
    return d


def repose(part, R, oldp, newp, scale, model=None):
    R = np.array(R)
    # normals transform with the inverse transpose
    Rn = np.linalg.inv(R).transpose(0, 2, 1)
    v = part.pos
    out = np.zeros_like(v)
    nout = np.zeros_like(v)
    for slot in range(part.jidx.shape[1]):
        j = part.jidx[:, slot]
        w = part.wts[:, slot][:, None]
        local = (v - oldp[j]) * scale
        out += w * (np.einsum("vij,vj->vi", R[j], local) + newp[j])
        nout += w * np.einsum("vij,vj->vi", Rn[j], part.nrm)
    bend = getattr(model, "bend", None) if model is not None else None
    if bend is not None:
        # the trunk's share of every vertex (hips and spine bones) follows the bend
        roles = [classify(n)[0] for n in model.joint_names]
        trunk_bone = np.array([r in ("hips", "spine") for r in roles])
        tw = np.zeros(len(v))
        for slot in range(part.jidx.shape[1]):
            tw += part.wts[:, slot] * trunk_bone[part.jidx[:, slot]]
        sel = tw > 1e-4
        if sel.any():
            bpos, bR, t = bend_points(bend, v[sel])
            bn = np.einsum("vij,vj->vi", bR, part.nrm[sel])
            k = tw[sel][:, None]
            # the bones' share stays: lbs part minus its trunk-bone portion
            lbs_t = np.zeros((sel.sum(), 3))
            lbs_n = np.zeros((sel.sum(), 3))
            for slot in range(part.jidx.shape[1]):
                j = part.jidx[sel, slot]
                w = (part.wts[sel, slot] * trunk_bone[j])[:, None]
                local = (v[sel] - oldp[j]) * scale
                lbs_t += w * (np.einsum("vij,vj->vi", R[j], local) + newp[j])
                lbs_n += w * np.einsum("vij,vj->vi", Rn[j], part.nrm[sel])
            out[sel] += k * bpos - lbs_t
            nout[sel] += k * bn - lbs_n
        part.bend_t = np.full(len(v), np.nan)
        part.trunk_share = tw
        if sel.any():
            part.bend_t[sel] = t
    part.pos = out
    part.nrm = nout / np.maximum(np.linalg.norm(nout, axis=1, keepdims=True), 1e-9)


def joint_targets(model):
    """Engine joint for every GLB joint; bones the table does not know (eyes,
    twist helpers, jiggle bones) follow their nearest known ancestor."""
    roles = [classify(n) for n in model.joint_names]
    direct = [GF[WEIGHT_TARGET[r](s)] if r in WEIGHT_TARGET else -1 for r, s in roles]
    target = []
    for k in range(len(roles)):
        a = k
        while a >= 0 and direct[a] < 0:
            a = model.joint_parent[a]
        target.append(direct[a] if a >= 0 else -1)
    return np.array(target)


def engine_weights(part, model):
    target = joint_targets(model)
    nv = len(part.pos)
    acc = np.zeros((nv, len(GF_JOINTS)))
    for slot in range(part.jidx.shape[1]):
        t = target[part.jidx[:, slot]]
        w = part.wts[:, slot]
        ok = t >= 0
        np.add.at(acc, (np.nonzero(ok)[0], t[ok]), w[ok])
    # vertices only bound to unknown bones: follow the body
    acc[acc.sum(1) == 0, GF["body"]] = 1
    # the trunk: body and middle split along the same profile as the bend
    t = getattr(part, "bend_t", None)
    if t is not None:
        ok = ~np.isnan(t)
        trunk = acc[:, GF["body"]] + acc[:, GF["middle"]]
        ok &= trunk > 0
        share = bend_share(np.where(ok, t, 0))
        acc[ok, GF["middle"]] = trunk[ok] * share[ok]
        acc[ok, GF["body"]] = trunk[ok] * (1 - share[ok])
    top = np.argsort(-acc, axis=1)[:, :3]
    tw = np.take_along_axis(acc, top, 1)
    tw /= tw.sum(1, keepdims=True)
    # quantise to integers 0..9 that add up to 9 (largest remainder)
    q = np.floor(tw * 9).astype(int)
    rem = tw * 9 - q
    short = 9 - q.sum(1)
    for v in range(nv):
        for s in np.argsort(-rem[v])[:short[v]]:
            q[v, s] += 1
    q[:, 0] = np.maximum(q[:, 0], 1)
    colours = np.where(q > 0, top * 10 + q, 0)
    part.colours = colours / 255.0


# --- kit mask -------------------------------------------------------------------------------

KIT_JOINTS = {"body", "middle", "left_shoulder", "right_shoulder", "left_thigh", "right_thigh", "left_knee", "right_knee"}


def kit_mask(model, part, size, height=None):
    """L image over the texture: 255 = kit base colour (white-ish), 200 = kit
    trim colour (saturated), 0 = keep (skin, hair, boots, face...). Only texels
    on the shirt, shorts and socks (by the engine joint the triangle follows)
    are candidates."""
    from PIL import ImageDraw, ImageFilter
    kit_ids = {GF[n] for n in KIT_JOINTS}
    kit_bone = np.array([t in kit_ids for t in joint_targets(model)])
    dominant = part.jidx[np.arange(len(part.jidx)), part.wts.argmax(1)]
    height = height or size
    zone = Image.new("L", (size, height), 0)
    d = ImageDraw.Draw(zone)
    uv = part.uv
    for f in part.idx:
        if not all(kit_bone[dominant[f]]):
            continue
        pts = [(float(uv[v][0] % 1.0) * size, float(uv[v][1] % 1.0) * height) for v in f]
        d.polygon(pts, fill=255)
    zone = zone.filter(ImageFilter.MaxFilter(5))
    return zone


def classify_texels_auto(img, zone, seed=7):
    """Kit colours by clustering the shirt/shorts/socks texels: the biggest
    cluster becomes the team's primary colour (255), the second the secondary
    (200). Skin, very dark texels and small clusters (badges, text) stay."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    mx, mn = arr.max(2), arr.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    skin = (hue > 4) & (hue < 38) & (sat > 0.12) & (sat < 0.62) & (mx > 0.25)
    cand = (np.asarray(zone) > 0) & ~skin & (mx > 0.10)
    out = np.zeros(cand.shape, dtype=np.uint8)
    pix = arr[cand]
    if len(pix) < 500:
        return Image.fromarray(out, "L")
    rng = np.random.default_rng(seed)
    sample = pix[rng.choice(len(pix), min(40000, len(pix)), replace=False)]
    k = 4
    centres = [sample[rng.integers(len(sample))]]
    for _ in range(k - 1):
        d = np.min([((sample - c) ** 2).sum(1) for c in centres], axis=0)
        if d.sum() <= 0:
            centres.append(sample[rng.integers(len(sample))])
        else:
            centres.append(sample[rng.choice(len(sample), p=d / d.sum())])
    centres = np.array(centres)
    for _ in range(15):
        lab = ((sample[:, None, :] - centres[None]) ** 2).sum(-1).argmin(1)
        for c in range(k):
            if np.any(lab == c):
                centres[c] = sample[lab == c].mean(0)
    # shades of one colour (a red shirt in light and shadow) split into
    # several clusters: merge clusters whose centres are close
    alias = np.arange(k)
    merged = True
    while merged:
        merged = False
        live = [c for c in range(k) if alias[c] == c]
        for a in live:
            for b in live:
                if a < b and alias[b] == b and np.linalg.norm(centres[a] - centres[b]) < 0.22:
                    alias[alias == b] = a
                    lab = alias[lab]
                    centres[a] = sample[lab == a].mean(0)
                    merged = True
                    break
            if merged:
                break
    counts = np.bincount(lab, minlength=k)
    counts[alias != np.arange(k)] = 0
    order = np.argsort(-counts)
    codes = {order[0]: 255}
    if counts[order[1]] >= 0.12 * counts.sum():
        codes[order[1]] = 200
    d = ((pix[:, None, :] - centres[None]) ** 2).sum(-1)
    d[:, alias != np.arange(k)] = np.inf
    near = d.argmin(1)
    close = np.sqrt(d.min(1)) < 0.22
    vals = np.array([codes.get(c, 0) for c in range(k)], dtype=np.uint8)[near]
    vals[~close] = 0
    out[cand] = vals
    print("    kit colours:", ", ".join(f"#{int(c[0]*255):02x}{int(c[1]*255):02x}{int(c[2]*255):02x} {counts[i] * 100 // counts.sum()}%"
                                     + (f" -> {codes[i]}" if i in codes else "") for i, c in enumerate(centres)))
    return Image.fromarray(out, "L")


def classify_texels(img, zone):
    arr = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    mx, mn = arr.max(2), arr.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    # hue in degrees
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    z = np.asarray(zone) > 0
    base = z & (sat < 0.20) & (mx > 0.45)
    trim = z & (sat > 0.45) & (mx > 0.25) & ((hue < 18) | (hue > 330))
    out = np.zeros(z.shape, dtype=np.uint8)
    out[base] = 255
    out[trim] = 200
    return Image.fromarray(out, "L")


# --- output ---------------------------------------------------------------------------------

def material_image(model, mat, max_size):
    j = model.glb.j
    if mat < 0:
        return None
    pbr = j["materials"][mat].get("pbrMetallicRoughness", {})
    tex = pbr.get("baseColorTexture")
    factor = pbr.get("baseColorFactor")
    sg = j["materials"][mat].get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness")
    if tex is None and sg:
        tex, factor = sg.get("diffuseTexture"), sg.get("diffuseFactor")
    if tex is None:
        return None
    img = model.glb.image(j["textures"][tex["index"]]["source"])
    if factor and any(abs(f - 1) > 1e-3 for f in factor[:3]):
        arr = np.asarray(img).astype(np.float32)
        arr[..., :3] *= np.array(factor[:3])
        img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    if max(img.size) > max_size:
        k = max_size / max(img.size)
        img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
    # cut-out materials (eyelashes, hair cards) keep their alpha: the engine
    # discards texels under 12 % alpha
    if j["materials"][mat].get("alphaMode", "OPAQUE") != "OPAQUE" and np.asarray(img)[..., 3].min() < 250:
        return img
    return img.convert("RGB")


def material_is_glass(model, mat):
    """Transparent overlays (corneas, glasses) render opaque in the engine: skip them."""
    j = model.glb.j
    if mat < 0:
        return False
    m = j["materials"][mat]
    # too small to see from the stands, and heavy: eyelash cards, corneas
    if re.search(r"eyelash|cornea|tear", m.get("name", ""), re.I):
        return True
    if m.get("alphaMode", "OPAQUE") != "BLEND":
        return False
    pbr = m.get("pbrMetallicRoughness", {})
    alpha = pbr.get("baseColorFactor", [1, 1, 1, 1])[3]
    tex = pbr.get("baseColorTexture")
    if tex is not None:
        img = model.glb.image(j["textures"][tex["index"]]["source"])
        alpha *= np.asarray(img)[..., 3].mean() / 255
    return alpha < 0.45


def material_texture(model, mat, name, out_dir, max_size):
    img = material_image(model, mat, max_size)
    if img is None:
        return None
    file = f"{name}_mat{mat}.png"
    img.save(os.path.join(out_dir, file))
    return file


def fmt(x):
    return f"{x:.5f}"


def write_ase(path, parts, media_rel):
    out = ["*3DSMAX_ASCIIEXPORT\t200\n*COMMENT \"tools/glb2gf.py\"\n*SCENE {\n\t*SCENE_FILENAME \"\"\n}\n"]
    out.append(f"*MATERIAL_LIST {{\n\t*MATERIAL_COUNT {len(parts)}\n")
    for i, p in enumerate(parts):
        bitmap = f"{media_rel}/{p.texture}" if p.texture else "media/textures/white.png"
        out.append(f"""\t*MATERIAL {i} {{
		*MATERIAL_NAME "glb{i}"
		*MATERIAL_CLASS "Standard"
		*MATERIAL_AMBIENT 0.588	0.588	0.588
		*MATERIAL_DIFFUSE 0.588	0.588	0.588
		*MATERIAL_SPECULAR 0.900	0.900	0.900
		*MATERIAL_SHINE 0.100
		*MATERIAL_SHINESTRENGTH 0.010
		*MATERIAL_TRANSPARENCY 0.000
		*MATERIAL_WIRESIZE 1.000
		*MATERIAL_SHADING Blinn
		*MATERIAL_XP_FALLOFF 0.000
		*MATERIAL_SELFILLUM 0.000
		*MATERIAL_FALLOFF In
		*MATERIAL_XP_TYPE Filter
		*MAP_DIFFUSE {{
			*MAP_NAME "Map #{i}"
			*MAP_CLASS "Bitmap"
			*MAP_SUBNO 1
			*MAP_AMOUNT 1.000
			*BITMAP "{bitmap}"
			*MAP_TYPE Screen
			*BITMAP_FILTER Pyramidal
		}}
	}}
""")
    out.append("}\n")
    for i, p in enumerate(parts):
        nv, nf = len(p.pos), len(p.idx)
        # positions written once with fixed precision; the engine matches the
        # vertex colours by exact position, so duplicates must agree
        o = [f"""*GEOMOBJECT {{
	*NODE_NAME "glb_part{i}"
	*NODE_TM {{
		*NODE_NAME "glb_part{i}"
		*INHERIT_POS 0 0 0
		*INHERIT_ROT 0 0 0
		*INHERIT_SCL 0 0 0
		*TM_ROW0 1.000	0.000	0.000
		*TM_ROW1 0.000	1.000	0.000
		*TM_ROW2 0.000	0.000	1.000
		*TM_ROW3 0.000	0.000	0.000
		*TM_POS 0.000	0.000	0.000
	}}
	*MESH {{
		*TIMEVALUE 0
		*MESH_NUMVERTEX {nv}
		*MESH_NUMFACES {nf}
		*MESH_VERTEX_LIST {{
"""]
        for k, v in enumerate(p.pos):
            o.append(f"\t\t\t*MESH_VERTEX {k}\t{fmt(v[0])}\t{fmt(v[1])}\t{fmt(v[2])}\n")
        o.append("\t\t}\n\t\t*MESH_FACE_LIST {\n")
        for k, f in enumerate(p.idx):
            o.append(f"\t\t\t*MESH_FACE {k}:    A: {f[0]} B: {f[1]} C: {f[2]} AB: 1 BC: 1 CA: 1\t *MESH_SMOOTHING 1 \t*MESH_MTLID 0\n")
        uv = p.wedge_uv.reshape(-1, 2)
        o.append(f"\t\t}}\n\t\t*MESH_NUMTVERTEX {len(uv)}\n\t\t*MESH_TVERTLIST {{\n")
        for k, t in enumerate(uv):
            # glTF v runs down the image; the loader flips v
            o.append(f"\t\t\t*MESH_TVERT {k}\t{fmt(t[0])}\t{fmt(1.0 - t[1])}\t0.00000\n")
        o.append(f"\t\t}}\n\t\t*MESH_NUMTVFACES {nf}\n\t\t*MESH_TFACELIST {{\n")
        for k in range(nf):
            o.append(f"\t\t\t*MESH_TFACE {k}\t{3 * k}\t{3 * k + 1}\t{3 * k + 2}\n")
        o.append(f"\t\t}}\n\t\t*MESH_NUMCVERTEX {nv}\n\t\t*MESH_CVERTLIST {{\n")
        for k, c in enumerate(p.colours):
            o.append(f"\t\t\t*MESH_VERTCOL {k}\t{c[0]:.5f}\t{c[1]:.5f}\t{c[2]:.5f}\n")
        o.append(f"\t\t}}\n\t\t*MESH_NUMCVFACES {nf}\n\t\t*MESH_CFACELIST {{\n")
        for k, f in enumerate(p.idx):
            o.append(f"\t\t\t*MESH_CFACE {k}\t{f[0]}\t{f[1]}\t{f[2]}\n")
        o.append("\t\t}\n\t\t*MESH_NORMALS {\n")
        for k, f in enumerate(p.idx):
            a, b, c = p.pos[f[0]], p.pos[f[1]], p.pos[f[2]]
            fn = np.cross(b - a, c - a)
            fn /= max(np.linalg.norm(fn), 1e-12)
            o.append(f"\t\t\t*MESH_FACENORMAL {k}\t{fmt(fn[0])}\t{fmt(fn[1])}\t{fmt(fn[2])}\n")
            for vi in f:
                n = p.nrm[vi]
                o.append(f"\t\t\t\t*MESH_VERTEXNORMAL {vi}\t{fmt(n[0])}\t{fmt(n[1])}\t{fmt(n[2])}\n")
        o.append(f"\t\t}}\n\t}}\n\t*PROP_MOTIONBLUR 0\n\t*PROP_CASTSHADOW 1\n\t*PROP_RECVSHADOW 1\n\t*MATERIAL_REF {i}\n}}\n")
        out.append("".join(o))
    open(path, "w").write("".join(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--name", required=True, help="folder under media/objects/players/glb/")
    ap.add_argument("--tris", type=int, default=6000, help="triangle budget for the whole body")
    ap.add_argument("--texture", type=int, default=1024, help="largest texture side")
    args = ap.parse_args()

    media_rel = f"media/objects/players/glb/{args.name}"
    out_dir = os.path.join(ROOT, "data", media_rel)
    os.makedirs(out_dir, exist_ok=True)

    print("reading", args.glb)
    model = load_model(os.path.expanduser(args.glb))
    to_engine_frame(model)
    total = sum(len(p.idx) for p in model.parts)
    print(f"  {len(model.joint_names)} bones, {len(model.parts)} materials, {total} triangles")
    unknown = [n for n in model.joint_names if classify(n)[0] is None]
    if unknown:
        print("  bones without an engine joint (follow their parent):", ", ".join(unknown[:12]))

    tips = gf_tips()
    R, oldp, newp, scale = plan_pose(model, tips)
    print(f"  scale {scale:.4f}")

    # kit materials: those with most of their triangles on shirt/shorts/socks
    kit_ids = {GF[n] for n in KIT_JOINTS}
    kit_bone = np.array([t in kit_ids for t in joint_targets(model)])
    def kit_share(p):
        dom = p.jidx[np.arange(len(p.jidx)), p.wts.argmax(1)]
        return float(kit_bone[dom].mean())
    kits = []

    model_height = max(q.pos[:, 2].max() for q in model.parts) - min(q.pos[:, 2].min() for q in model.parts)
    parts = []
    for p in model.parts:
        if material_is_glass(model, p.material):
            print(f"  material {p.material}: transparent overlay, skipped")
            continue
        budget = max(200, int(args.tris * len(p.idx) / total))
        d = decimate(p, budget, model_height)
        if not hasattr(d, "wedge_uv"):
            d.wedge_uv = d.uv[d.idx]
        d.jidx = d.jidx.copy()
        d.wts = d.wts.copy()
        sleeve_weights(d, model)
        repose(d, R, oldp, newp, scale, model)
        engine_weights(d, model)
        img = material_image(model, p.material, args.texture) if kit_share(p) > 0.08 else None
        if img is not None:
            img = img.convert("RGB")
        mask = classify_texels_auto(img, kit_mask(model, p, img.width, img.height)) if img is not None else None
        if mask is not None and np.mean(np.asarray(mask) > 0) > 0.03:
            d.texture = f"{args.name}_kit{len(kits)}.png"
            img.save(os.path.join(out_dir, d.texture))
            mask_file = f"{args.name}_kit{len(kits)}_mask.png"
            mask.save(os.path.join(out_dir, mask_file))
            kits.append((d.texture, mask_file))
            share = np.asarray(mask)
            print(f"  kit mask {d.texture}: {np.mean(share == 255) * 100:.1f} % primary, {np.mean(share == 200) * 100:.1f} % secondary")
        else:
            d.texture = material_texture(model, p.material, args.name, out_dir, args.texture)
        print(f"  material {p.material}: {len(p.idx)} -> {len(d.idx)} triangles, {len(d.pos)} vertices")
        parts.append(d)

    # the engine looks colours up by exact position: equal positions in different
    # parts must carry equal weights (the first one wins), which holds because
    # both came from the same nearest original vertex... unless rounding merges
    # two different vertices; nudge such duplicates apart
    seen = {}
    for p in parts:
        for k in range(len(p.pos)):
            key = tuple(fmt(x) for x in p.pos[k])
            c = tuple(p.colours[k])
            while key in seen and seen[key] != c:
                p.pos[k] += 2e-5
                key = tuple(fmt(x) for x in p.pos[k])
            seen[key] = c

    # unique file names: the engine keys resources by file name only
    body_ase = f"{args.name}_body.ase"
    for old in ("fullbody.ase", "fullbody.object"):
        if os.path.exists(os.path.join(out_dir, old)):
            os.remove(os.path.join(out_dir, old))
    write_ase(os.path.join(out_dir, body_ase), parts, media_rel)
    # kit textures the game recolours per team: "<texture> <mask>" per line
    with open(os.path.join(out_dir, "kits.txt"), "w") as f:
        for tex, mask_file in kits:
            f.write(f"{tex} {mask_file}\n")
    open(os.path.join(out_dir, f"{args.name}_body.object"), "w").write(f"""<object>

	<geometry>
		<filename>{body_ase}</filename>
		<name>fullbody</name>
		<properties>
			<dynamic>true</dynamic>
		</properties>
	</geometry>

</object>
""")
    extras = model.glb.j.get("asset", {}).get("extras", {}) or {}
    with open(os.path.join(out_dir, "CREDITOS.txt"), "w") as f:
        f.write(f"Modelo: {extras.get('title', os.path.basename(args.glb))}\n")
        f.write(f"Autor: {extras.get('author', 'desconocido')}\n")
        f.write(f"Licencia: {extras.get('license', 'desconocida')}\n")
        f.write(f"Fuente: {extras.get('source', '-')}\n")
        f.write("Convertido con tools/glb2gf.py (pose, pesos y triangulos reducidos).\n")
    lo = min(p.pos[:, 2].min() for p in parts)
    hi = max(p.pos[:, 2].max() for p in parts)
    # the engine's own body reaches 1.82 m at height multiplier 1: scale this
    # one to the same stature, so the database heights mean the same thing
    with open(os.path.join(out_dir, f"{args.name}_body.txt"), "w") as f:
        f.write(f"trunk {model.skeleton['trunk']:.4f}\n")
        f.write(f"upperarm {model.skeleton['upperarm']:.4f}\n")
        f.write(f"width {model.skeleton['width']:.4f}\n")
        f.write(f"height {1.82 / hi:.4f}\n")
    print(f"  height factor {1.82 / hi:.3f}")
    print(f"  wrote {out_dir}/{body_ase}  (z {lo:.2f} .. {hi:.2f})")


if __name__ == "__main__":
    main()
