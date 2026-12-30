"""Atelier de sculpture : transforme le modèle MPFB en buste d'argile modelable.

Entrée : data/models/mpfb.glb (corps complet, 66 formes de visage).
Sortie : wall/assets/bust.bin, un paquet compact lu par wall/js/sculpture.js.

Étapes :
  1. souder les sommets, couper le buste sous les clavicules ;
  2. subdiviser (Loop) pour une surface lisse à l'échelle du mur ;
  3. modeler les sourcils et calculer l'occlusion (creux sombres) ;
  4. créer les formes d'identité : des champs de déformation définis dans
     l'espace, appliqués de la même façon à la tête, aux cheveux et aux dents ;
  5. sculpter les coiffures comme des coques autour du crâne.

Usage : python -m src.wall sculpt
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/models/mpfb.glb"
OUTPUT = ROOT / "wall/assets/bust.bin"

_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16,
           5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


# ── Lecture du GLB ──────────────────────────────────────────────────────────

class Glb:
    def __init__(self, path: Path):
        raw = path.read_bytes()
        json_len = struct.unpack_from("<I", raw, 12)[0]
        self.doc = json.loads(raw[20:20 + json_len])
        self.blob = raw[20 + json_len + 8:]

    def _view(self, index, offset, dtype, count):
        start = self.doc["bufferViews"][index].get("byteOffset", 0) + offset
        return np.frombuffer(self.blob, dtype, count, start)

    def accessor(self, index: int) -> np.ndarray:
        a = self.doc["accessors"][index]
        dtype, width = _DTYPES[a["componentType"]], _WIDTHS[a["type"]]
        data = np.zeros((a["count"], width), dtype)
        if "bufferView" in a:
            data = self._view(a["bufferView"], a.get("byteOffset", 0), dtype,
                              a["count"] * width).reshape(-1, width).copy()
        if "sparse" in a:
            s = a["sparse"]
            idx = self._view(s["indices"]["bufferView"], s["indices"].get("byteOffset", 0),
                             _DTYPES[s["indices"]["componentType"]], s["count"])
            data[idx] = self._view(s["values"]["bufferView"], s["values"].get("byteOffset", 0),
                                   dtype, s["count"] * width).reshape(-1, width)
        return data

    def mesh(self, name: str):
        """Renvoie (positions, triangles, {cible: deltas})."""
        mesh = next(m for m in self.doc["meshes"] if m["name"] == name)
        prim = mesh["primitives"][0]
        pos = self.accessor(prim["attributes"]["POSITION"]).astype(np.float64)
        tri = self.accessor(prim["indices"]).reshape(-1, 3).astype(np.int64)
        names = mesh.get("extras", {}).get("targetNames", [])
        targets = {n: self.accessor(t["POSITION"]).astype(np.float64)
                   for n, t in zip(names, prim.get("targets", []))}
        return pos, tri, targets


# ── Outils de maillage ──────────────────────────────────────────────────────
# Les maillages voyagent en (stack, tri) : stack[0] = positions,
# stack[1:] = deltas des cibles. Toute opération linéaire s'applique au tout.

def weld(stack, tri):
    _, first, inverse = np.unique(np.round(stack[0], 5), axis=0,
                                  return_index=True, return_inverse=True)
    tri = inverse.ravel()[tri]
    ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
    return stack[:, first], tri[ok]


def compact(stack, tri):
    used, inverse = np.unique(tri, return_inverse=True)
    return stack[:, used], inverse.reshape(-1, 3), used


def largest_component(stack, tri):
    parent = np.arange(stack.shape[1])
    for _ in range(200):
        low = parent[tri].min(axis=1)
        new = parent.copy()
        for k in range(3):
            np.minimum.at(new, tri[:, k], low)
        if np.array_equal(new, parent):
            break
        parent = new
    labels, counts = np.unique(parent[tri[:, 0]], return_counts=True)
    keep = parent[tri[:, 0]] == labels[counts.argmax()]
    return compact(stack, tri[keep])[:2]


def clip(stack, tri, level):
    """Garde level > 0, en coupant proprement les triangles à cheval."""
    inside = level > 0
    n_in = inside[tri].sum(axis=1)
    out = [tri[n_in == 3]]
    extra, cache, count = [], {}, stack.shape[1]

    def cut(a, b):
        nonlocal count
        key = (min(a, b), max(a, b))
        if key not in cache:
            t = level[a] / (level[a] - level[b])
            extra.append(stack[:, a] * (1 - t) + stack[:, b] * t)
            cache[key] = count
            count += 1
        return cache[key]

    new = []
    for t in tri[(n_in == 1) | (n_in == 2)]:
        flags = inside[t]
        k = int(np.argmax(flags)) if flags.sum() == 1 else int(np.argmin(flags))
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        if flags.sum() == 1:
            new.append((a, cut(a, b), cut(a, c)))
        else:
            ab, ac = cut(a, b), cut(a, c)
            new += [(ab, b, c), (ab, c, ac)]
    if new:
        out.append(np.array(new))
        stack = np.concatenate([stack, np.stack(extra, axis=1)], axis=1)
    return compact(stack, np.concatenate(out))[:2]


def edges_of(tri):
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    unique, inverse, counts = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    return unique, inverse.ravel(), counts


def loop_subdivide(stack, tri):
    n = stack.shape[1]
    edges, inverse, counts = edges_of(tri)
    opposite = np.concatenate([tri[:, 2], tri[:, 0], tri[:, 1]])
    border = counts != 2

    opp_sum = np.zeros((stack.shape[0], len(edges), 3))
    for k in range(stack.shape[0]):
        np.add.at(opp_sum[k], inverse, stack[k, opposite])
    ends = stack[:, edges[:, 0]] + stack[:, edges[:, 1]]
    odd = np.where(border[None, :, None], ends * 0.5, ends * 0.375 + opp_sum * 0.125)

    valence = np.bincount(edges.ravel(), minlength=n)
    ring = np.zeros_like(stack)
    for k in range(stack.shape[0]):
        np.add.at(ring[k], edges[:, 0], stack[k, edges[:, 1]])
        np.add.at(ring[k], edges[:, 1], stack[k, edges[:, 0]])
    beta = np.where(valence == 3, 3 / 16, 3 / (8 * np.maximum(valence, 1)))
    even = stack * (1 - valence * beta)[None, :, None] + ring * beta[None, :, None]

    b_edges = edges[counts == 1]
    b_verts = np.unique(edges[border])
    b_ring, b_val = np.zeros_like(stack), np.zeros(n)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(b_val, b_edges[:, a], 1)
        for k in range(stack.shape[0]):
            np.add.at(b_ring[k], b_edges[:, a], stack[k, b_edges[:, b]])
    even[:, b_verts] = stack[:, b_verts]
    smooth = b_verts[b_val[b_verts] == 2]
    even[:, smooth] = stack[:, smooth] * 0.75 + b_ring[:, smooth] * 0.125

    e01, e12, e20 = (inverse.reshape(3, -1) + n)
    a, b, c = tri.T
    tri = np.concatenate([np.stack(t, 1) for t in
                          ((a, e01, e20), (b, e12, e01), (c, e20, e12), (e01, e12, e20))])
    return np.concatenate([even, odd], axis=1), tri


def vertex_normals(pos, tri):
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    face = np.cross(b - a, c - a)
    normals = np.zeros_like(pos)
    for k in range(3):
        np.add.at(normals, tri[:, k], face)
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


def smooth_field(values, tri, rounds):
    edges, _, _ = edges_of(tri)
    degree = np.bincount(edges.ravel(), minlength=len(values))
    for _ in range(rounds):
        acc = np.zeros_like(values)
        np.add.at(acc, edges[:, 0], values[edges[:, 1]])
        np.add.at(acc, edges[:, 1], values[edges[:, 0]])
        values = 0.5 * values + 0.5 * acc / np.maximum(degree, 1)
    return values


def ambient_occlusion(pos, tri, normals, directions=160, size=220):
    """Occlusion par sommet : cartes de profondeur vues de nombreuses directions."""
    rng = np.random.default_rng(3)
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    samples = [pos]
    for _ in range(6):
        u, v = rng.random((2, len(tri), 1))
        flip = u + v > 1
        u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
        samples.append(a + u * (b - a) + v * (c - a))
    cloud = np.concatenate(samples)

    k = np.arange(directions) + 0.5
    phi, theta = np.arccos(1 - 2 * k / directions), np.pi * (1 + 5 ** 0.5) * k
    dirs = np.stack([np.cos(theta) * np.sin(phi), np.cos(phi), np.sin(theta) * np.sin(phi)], 1)
    light, weight = np.zeros(len(pos)), np.zeros(len(pos))
    for d in dirs:
        side = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0])
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        uv = cloud @ np.stack([side, up], 1)
        low = uv.min(0)
        cell = (uv.max(0) - low).max() / (size - 1)
        ij = ((uv - low) / cell).astype(int)
        key = ij[:, 0] * size + ij[:, 1]
        depth = np.full(size * size, -np.inf)
        np.maximum.at(depth, key, cloud @ d)
        lit = pos @ d >= depth[key[:len(pos)]] - cell * 2.5
        w = np.maximum(normals @ d, 0)
        light += lit * w
        weight += w
    return light / np.maximum(weight, 1e-9)


# ── Repères du visage ───────────────────────────────────────────────────────

class Landmarks:
    def __init__(self, head, eyes):
        left = eyes[eyes[:, 0] > 0]
        self.eye = (left.min(0) + left.max(0)) / 2
        self.eye_radius = float((left.max(0) - left.min(0))[:2].mean() / 2)
        self.eye[2] = left[:, 2].max() - self.eye_radius
        ey = self.eye[1]
        front = head[np.abs(head[:, 0]) < 0.004]
        band = front[(front[:, 1] < ey - 0.02) & (front[:, 1] > ey - 0.06)]
        self.nose = band[band[:, 2].argmax()].copy()
        self.nose[0] = 0
        top = head[np.abs(head[:, 0]) < 0.02]
        self.top = float(top[:, 1].max())
        skull = head[head[:, 1] > ey]
        self.back = float(skull[:, 2].min())
        self.center = np.array([0.0, ey + 0.02, (self.back + self.nose[2] - 0.02) / 2])
        self.half_width = float(np.abs(skull[skull[:, 1] > ey + 0.035][:, 0]).max())


def bump(d2):
    return np.exp(-0.5 * d2)


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def identity_fields(lm: Landmarks):
    """Champs de déformation (mètres) qui distinguent une personne d'une autre."""
    ex, ey, ez = lm.eye
    nx, ny, nz = lm.nose
    mouth_y, chin_y = ny - 0.031, ny - 0.068
    cz = lm.center[2]

    def g(p, c, s, mirror=False):
        c, s = np.asarray(c, float), np.asarray(s, float)
        w = bump((((p - c) / s) ** 2).sum(1))
        if mirror:
            m = c * [-1, 1, 1]
            w = np.maximum(w, bump((((p - m) / s) ** 2).sum(1)))
        return w

    def head_only(p):
        return step(p[:, 1], chin_y - 0.055, chin_y + 0.015)

    def vec(p, x=0.0, y=0.0, z=0.0):
        out = np.zeros_like(p)
        out[:, 0], out[:, 1], out[:, 2] = x, y, z
        return out

    side = lambda p: np.tanh(p[:, 0] / 0.012)

    def noise(seed):
        rng = np.random.default_rng(seed)
        waves = rng.normal(size=(14, 3)) * 28
        phase, amp = rng.random(14) * 6.28, rng.normal(size=(14, 3)) * 0.0011

        def raw(p):
            return (np.sin(p @ waves.T + phase) @ amp) * head_only(p)[:, None]

        def field(p):
            # Surtout symétrique : un visage humain ne l'est jamais tout à fait.
            flip = np.array([-1, 1, 1])
            here, there = raw(p), raw(p * flip) * flip
            return (here + there) * 0.55 + (here - there) * 0.13
        return field

    def crease(p, start, end, width):
        """Distance signée à un pli : > 0 du côté de l'oreille."""
        q = np.stack([np.abs(p[:, 0]), p[:, 1]], 1)
        a, b = np.array(start), np.array(end)
        t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        d = q - (a + t[:, None] * (b - a))
        side_of = (b - a)[0] * d[:, 1] - (b - a)[1] * d[:, 0]
        strength = np.sin(np.pi * np.clip(0.12 + 0.8 * t, 0, 1)) * (p[:, 2] > nz - 0.075)
        return np.linalg.norm(d, axis=1) * np.sign(side_of) / width, strength

    def aging(p):
        """La cinquantaine, la soixantaine : la matière descend et se plisse."""
        fold, fs = crease(p, (0.0185, ny + 0.004), (0.0325, mouth_y - 0.006), 0.0030)
        line, ls = crease(p, (0.0285, mouth_y - 0.006), (0.0305, mouth_y - 0.024), 0.0026)
        bag = g(p, (ex, ey - 0.0150, nz - 0.026), (0.0120, 0.0034, 0.016), True)
        under = g(p, (ex - 0.002, ey - 0.0215, nz - 0.026), (0.0130, 0.0028, 0.016), True)
        z = (-0.0021 * bump(fold ** 2) + 0.0022 * bump(((fold - 2.4) / 1.5) ** 2)) * fs
        z += (-0.0013 * bump(line ** 2) + 0.0010 * bump(((line - 2.2) / 1.3) ** 2)) * ls
        z += 0.0012 * bag - 0.0016 * under
        x = -0.0036 * g(p, (0.047, ny - 0.008, nz - 0.048), (0.013, 0.018, 0.022), True)
        x += 0.0036 * g(p, (0.043, chin_y + 0.016, nz - 0.040), (0.014, 0.011, 0.022), True)
        y = -0.0028 * g(p, (0.052, chin_y + 0.018, nz - 0.040), (0.013, 0.015, 0.024), True)
        y -= 0.0020 * g(p, (0.042, ey + 0.014, nz - 0.030), (0.012, 0.0065, 0.016), True)
        lips = g(p, (0, mouth_y, nz - 0.013), (0.020, 0.0085, 0.014))
        return vec(p, x=side(p) * x, y=y, z=z - 0.0011 * lips)

    def steady(field):
        """Autour des yeux, une déformation devient un simple déplacement, égal des
        deux côtés : les paupières gardent leur dessin et les regards s'alignent."""
        angle = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        ring = np.stack([np.cos(angle), np.sin(angle) * 0.7, np.full(12, 0.75)], 1) * lm.eye_radius * 1.1
        flip = np.array([-1, 1, 1])
        left, right = field(lm.eye + ring).mean(0), field((lm.eye + ring) * flip).mean(0) * flip
        rigid = (left + right) / 2

        def wrapped(p):
            out = field(p)
            for sign in (1, -1):
                mirror = np.array([sign, 1, 1])
                d = np.linalg.norm((p - lm.eye * mirror) * [0.92, 1, 0.8], axis=1)
                w = (1 - step(d, lm.eye_radius * 1.30, lm.eye_radius * 2.4))[:, None]
                out = out * (1 - w) + rigid * mirror * w
            return out
        return wrapped

    neck = lambda p: 1 - step(p[:, 1], chin_y - 0.03, chin_y + 0.03)
    fields = {
        "faceWide": lambda p: vec(p, x=p[:, 0] * 0.085 * head_only(p)),
        "faceLong": lambda p: vec(p, y=(p[:, 1] - ey) * 0.10 * head_only(p) * (p[:, 1] < ey)
                                  + (p[:, 1] - ey) * 0.03 * (p[:, 1] >= ey)),
        "jawWide": lambda p: vec(p, x=side(p) * 0.0085 * g(p, (0.05, mouth_y - 0.012, cz + 0.035),
                                                         (0.028, 0.026, 0.045), True)),
        "chinStrong": lambda p: vec(p, y=-0.005 * g(p, (0, chin_y, nz - 0.02), (0.022, 0.016, 0.022)),
                                    z=0.0065 * g(p, (0, chin_y + 0.004, nz - 0.02), (0.020, 0.016, 0.022))),
        "cheekbones": lambda p: vec(p, x=side(p) * 0.0045 * g(p, (0.05, ey - 0.026, nz - 0.045), (0.018, 0.012, 0.026), True),
                                    z=0.004 * g(p, (0.045, ey - 0.026, nz - 0.035), (0.016, 0.011, 0.022), True)),
        "cheekFull": lambda p: vec(p, x=side(p) * 0.0085 * g(p, (0.046, ny - 0.018, nz - 0.042), (0.020, 0.022, 0.030), True),
                                   z=0.004 * g(p, (0.036, ny - 0.018, nz - 0.03), (0.016, 0.020, 0.020), True)),
        "browRidge": lambda p: vec(p, z=0.0058 * g(p, (0.024, ey + 0.017, nz - 0.022), (0.026, 0.0085, 0.022), True)),
        "eyesDeep": lambda p: vec(p, z=-0.0032 * g(p, (ex, ey, ez), (0.022, 0.016, 0.03), True)),
        "eyesWide": lambda p: vec(p, x=side(p) * 0.0028 * g(p, (ex, ey, ez), (0.020, 0.018, 0.035), True)),
        "noseLong": lambda p: vec(p, y=-0.0042 * g(p, (0, ny, nz - 0.004), (0.014, 0.012, 0.018)),
                                  z=0.0062 * g(p, (0, ny + 0.004, nz - 0.002), (0.0115, 0.017, 0.018))),
        "noseWide": lambda p: vec(p, x=side(p) * 0.0040 * g(p, (0.012, ny - 0.003, nz - 0.013), (0.0085, 0.010, 0.013), True)),
        "noseBridge": lambda p: vec(p, z=0.0052 * g(p, (0, ny + 0.022, nz - 0.012), (0.0085, 0.010, 0.016))),
        "noseUp": lambda p: vec(p, y=0.0042 * g(p, (0, ny - 0.001, nz), (0.010, 0.0085, 0.012))),
        "lipsFull": lambda p: vec(p, z=0.0034 * g(p, (0, mouth_y, nz - 0.013), (0.019, 0.0095, 0.014)),
                                  y=0.0016 * np.tanh((p[:, 1] - mouth_y) / 0.004)
                                  * g(p, (0, mouth_y, nz - 0.013), (0.017, 0.010, 0.014))),
        "mouthWide": lambda p: vec(p, x=side(p) * 0.0036 * g(p, (0.024, mouth_y, nz - 0.022), (0.012, 0.010, 0.018), True)),
        "skullTall": lambda p: vec(p, y=0.011 * step(p[:, 1], ey + 0.02, lm.top)),
        "skullBack": lambda p: vec(p, z=-0.012 * step(-p[:, 2], -cz, -lm.back) * step(p[:, 1], ny - 0.03, ey + 0.03)),
        "earsBig": lambda p: vec(p, x=side(p) * 0.0052 * g(p, (lm.half_width + 0.004, ey - 0.018, cz - 0.004), (0.010, 0.026, 0.022), True)),
        "neckThick": lambda p: vec(p, x=p[:, 0] * 0.13 * neck(p) * bump(((p[:, 0]) / 0.075) ** 2 * 0.6),
                                   z=(p[:, 2] - cz) * 0.10 * neck(p) * bump(((p[:, 0]) / 0.075) ** 2 * 0.6)),
        "age": aging,
        "handA": noise(11), "handB": noise(23), "handC": noise(37),
    }
    return {name: field if name == "age" else steady(field) for name, field in fields.items()}


# ── Coiffures ───────────────────────────────────────────────────────────────

def hair_shell(head, lm, style, n_theta=150, n_rows=46):
    """Coque sculptée autour du crâne, décrite en coordonnées sphériques.

    theta = 0 face au visiteur ; la rangée 0 est au sommet, la dernière à l'ourlet.
    """
    center = lm.center
    rel = head - center
    r = np.linalg.norm(rel, axis=1)
    unit = rel / r[:, None]

    theta = np.linspace(-np.pi, np.pi, n_theta, endpoint=False)
    front = np.cos(theta)
    ab = np.abs(theta)
    # Angle polaire de l'ourlet : front haut, tempes, autour de l'oreille, nuque.
    knots = np.array([0.0, 0.45, 0.80, 1.10, 1.45, 1.75, 2.10, 2.60, np.pi])
    hem = np.interp(ab, knots, style["hem"])
    hem = np.convolve(np.tile(hem, 3), np.hanning(11) / np.hanning(11).sum(), "same")[n_theta:2 * n_theta]
    if "part" in style:
        hem = hem - style["part"] * np.exp(-((theta - 0.35) / 0.35) ** 2)

    if not style.get("curl"):
        # Naissance des cheveux irrégulière : des mèches, pas un bord de casque.
        jag = 0.030 * np.sin(theta * 7 + 1.3) + 0.014 * np.sin(theta * 13 + style["seed"])
        hem = hem + jag * np.clip(0.35 + front, 0, 1)
    s = np.linspace(0, 1, n_rows)
    phi = 0.001 + (hem[None] - 0.001) * s[:, None]
    th = np.broadcast_to(theta, phi.shape)
    dirs = np.stack([np.sin(phi) * np.sin(th), np.cos(phi), np.sin(phi) * np.cos(th)], -1)
    flat = dirs.reshape(-1, 3)

    # Rayon du crâne dans chaque direction (sans les oreilles), lissé.
    skull = np.empty(len(flat))
    not_ear = (np.abs(rel[:, 0]) < lm.half_width + 0.001) | (rel[:, 1] > 0.02)
    u, rr = unit[not_ear], r[not_ear]
    for i in range(0, len(flat), 400):
        w = np.exp((flat[i:i + 400] @ u.T - 1) * 900)
        skull[i:i + 400] = (w @ rr) / np.maximum(w.sum(1), 1e-30)
    skull = skull.reshape(phi.shape)

    rng = np.random.default_rng(style["seed"])
    volume = style["volume"](phi, th, s[:, None])
    # Mèches : sillons taillés dans le sens de la chute, irréguliers.
    flow = th + style.get("twist", 0.5) * phi + 0.10 * np.sin(phi * 3.1 + th * 2)
    strands = np.zeros_like(phi)
    for f, a in ((13, 0.45), (23, 0.32), (41, 0.23)):
        strands += a * np.sin(f * flow + rng.random() * 6.28 + 0.9 * np.sin(phi * 4 + f))
    if style.get("curl"):
        strands = np.zeros_like(phi)
        blobs = rng.normal(size=(420, 3))
        blobs[:, 1] = np.abs(blobs[:, 1]) - 0.55 * rng.random(420)
        blobs /= np.linalg.norm(blobs, axis=1, keepdims=True)
        near = (flat @ blobs.T).max(1).reshape(phi.shape)
        strands = np.clip(1 - np.arccos(np.clip(near, -1, 1)) / 0.13, 0, 1) ** 0.6 * 2 - 0.9
    thickness = volume + style["carve"] * strands * np.minimum(1, s[:, None] * 5)
    # Vers le front et les tempes, la masse s'amincit jusqu'à naître de la peau.
    # Les coupes longues (sleek=0) gardent leur épaisseur sur les côtés.
    face_side = np.clip(0.5 + 0.75 * front, 0, 1)
    thin = np.maximum(face_side, style.get("sleek", 1.0))[None]
    start = 0.50 + 0.12 * (1 - face_side[None])
    along = np.clip((s[:, None] - start) / (1 - start), 0, 1)
    round_off = np.sqrt(np.clip(1 - along ** 2.2, 0, 1)) if style.get("curl") else 1 - along ** 1.5
    thickness = thickness * (1 - thin * (1 - round_off))
    # L'ourlet rentre dans la tête pour fermer la forme.
    edge = 1 - step(s[:, None], 0.94, 1.0)
    thickness = np.maximum(thickness, 0.0008) * edge - 0.006 * (1 - edge)

    outer = center + dirs * (skull + thickness)[..., None]
    inner = center + dirs * (skull - 0.007)[..., None]
    pos, flatpos = outer.reshape(-1, 3), inner.reshape(-1, 3)

    def grid(rows, cols, offset=0):
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols), indexing="ij")
        a = offset + i * cols + j
        b = offset + i * cols + (j + 1) % cols
        c, d = a + cols, b + cols
        return np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3),
                               np.stack([b, c, d], -1).reshape(-1, 3)])

    return pos, grid(n_rows, n_theta), flatpos - pos


def hair_bun(lm, style, rows=30, cols=48):
    center, radius = np.array(style["bun"][:3]) + lm.center, style["bun"][3]
    v, w = np.meshgrid(np.linspace(0, np.pi, rows), np.linspace(0, 2 * np.pi, cols, endpoint=False), indexing="ij")
    ball = np.stack([np.sin(v) * np.sin(w), np.cos(v), np.sin(v) * np.cos(w)], -1)
    twist = w * 6 + v * 4
    size = radius * (1 + 0.06 * np.sin(twist) + 0.025 * np.sin(twist * 2.1 + 1))
    pos = (center + ball * size[..., None]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols), indexing="ij")
    a, b = i * cols + j, i * cols + (j + 1) % cols
    c, d = a + cols, b + cols
    tri = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
    return pos, tri, (center * 0.7 + lm.center * 0.3) - pos


def hair_styles():
    top = lambda phi: np.cos(np.clip(phi, 0, np.pi / 2))
    back = lambda th: 0.5 - 0.5 * np.cos(th)
    fronts = lambda th: 0.5 + 0.5 * np.cos(th)
    # Angles d'ourlet : face, …, tempe, oreille, …, nuque.
    short_hem = [1.00, 1.03, 1.12, 1.34, 1.46, 1.66, 2.00, 2.18, 2.22]
    return {
        "meche": dict(seed=2, hem=short_hem, carve=0.0032, twist=1.3, part=0.07,
                      volume=lambda p, t, s: 0.011 + 0.012 * top(p) * (0.7 + 0.3 * np.sin(t + 0.6))
                      + 0.007 * fronts(t)),
        "boucles": dict(seed=3, hem=[0.98, 1.01, 1.10, 1.36, 1.52, 1.76, 2.04, 2.22, 2.26], carve=0.0050, curl=True,
                        volume=lambda p, t, s: 0.021 + 0.008 * top(p) + 0.005 * back(t)),
        "rond": dict(seed=4, hem=[0.96, 0.99, 1.08, 1.40, 1.64, 1.88, 2.08, 2.20, 2.24], carve=0.0036, curl=True,
                     volume=lambda p, t, s: 0.043 + 0.006 * top(p) + 0.004 * back(t)),
        "carre": dict(seed=5, hem=[0.98, 1.04, 1.30, 2.00, 2.28, 2.36, 2.40, 2.42, 2.42], carve=0.0023, twist=0.12, part=0.06, sleek=0.0,
                      volume=lambda p, t, s: 0.012 + 0.005 * top(p) + 0.013 * step(p, 1.0, 1.9) * (1 - 0.7 * fronts(t))),
        # Cheveux tirés : le crâne est taillé, seul le chignon est ajouté.
        "chignon": dict(bun=(0, 0.058, -0.112, 0.033)),
        "haut": dict(bun=(0, 0.122, -0.044, 0.033)),
    }


# ── Assemblage ──────────────────────────────────────────────────────────────

class Packer:
    """Écrit un en-tête JSON suivi de tableaux alignés sur 4 octets."""

    def __init__(self):
        self.chunks, self.size = [], 0

    def add(self, array):
        raw = np.ascontiguousarray(array).tobytes()
        ref = {"offset": self.size, "length": int(array.size), "type": array.dtype.name}
        raw += b"\0" * (-len(raw) % 4)
        self.chunks.append(raw)
        self.size += len(raw)
        return ref

    def mesh(self, pos, tri, targets, attributes=None):
        assert len(pos) < 65536
        morphs = []
        for name, delta in targets.items():
            moved = np.flatnonzero(np.abs(delta).max(1) > 2e-5)
            scale = float(np.abs(delta).max()) or 1.0
            morphs.append({"name": name, "scale": scale / 32767,
                           "index": self.add(moved.astype(np.uint16)),
                           "delta": self.add(np.round(delta[moved] / scale * 32767).astype(np.int16))})
        return {"position": self.add(pos.astype(np.float32)), "index": self.add(tri.astype(np.uint16)),
                "attributes": {k: self.add(np.round(np.clip(v, 0, 1) * 255).astype(np.uint8))
                               for k, v in (attributes or {}).items()},
                "morphs": morphs}

    def write(self, path, header):
        head = json.dumps(header, separators=(",", ":")).encode()
        head += b" " * (-len(head) % 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(struct.pack("<I", len(head)) + head + b"".join(self.chunks))


def build(source: Path = SOURCE, output: Path = OUTPUT) -> dict:
    glb = Glb(source)
    pos, tri, targets = glb.mesh("base")
    names = list(targets)
    stack, tri = weld(np.stack([pos, *targets.values()]), tri)

    eyes, _, _ = glb.mesh("high-poly")
    lm = Landmarks(stack[0], eyes)

    # Coupe du buste : une courbe qui descend au centre et arrondit les épaules.
    p = stack[0]
    chin_y = lm.nose[1] - 0.068
    cut = chin_y - 0.165 + 1.3 * np.abs(p[:, 0]) ** 1.6 + 0.35 * np.maximum(0, -(p[:, 2] - lm.center[2]) - 0.03)
    stack, tri = clip(stack, tri, p[:, 1] - cut)
    stack, tri = largest_component(stack, tri)
    stack, tri = loop_subdivide(stack, tri)
    pos, normals = stack[0], vertex_normals(stack[0], tri)

    # Sourcils modelés en relief : ils suivent donc toutes les expressions.
    ex, ey, _ = lm.eye
    x = np.abs(pos[:, 0])
    t = np.clip((x - 0.013) / 0.040, 0, 1)
    line = ey + 0.0185 + 0.0055 * np.sin(t * 2.4) - 0.004 * t ** 3
    height = 0.0036 * (1 - 0.55 * t)
    brow = bump(((pos[:, 1] - line) / height) ** 2) * step(x, 0.009, 0.015) * (1 - step(x, 0.047, 0.056))
    brow *= pos[:, 2] > lm.eye[2] - 0.02
    stack[0] = pos = pos + normals * (brow * 0.0017)[:, None]
    normals = vertex_normals(pos, tri)

    # Cheveux ras et tirés : taillés dans le crâne, avec une naissance progressive.
    rel = pos - lm.center
    theta = np.arctan2(rel[:, 0], rel[:, 2])
    phi = np.arccos(np.clip(rel[:, 1] / np.linalg.norm(rel, axis=1), -1, 1))
    knots = [0.0, 0.45, 0.80, 1.05, 1.30, 1.50, 1.75, 2.10, np.pi]
    line = np.interp(np.abs(theta), knots, [1.00, 0.99, 1.02, 1.34, 1.66, 1.52, 1.98, 2.16, 2.20])
    line += 0.022 * np.sin(theta * 17 + 1) + 0.016 * np.sin(theta * 29)
    ear = (np.abs(pos[:, 0]) > lm.half_width - 0.002) & (rel[:, 1] < 0.004)
    scalp = smooth_field((1 - step(phi, line - 0.10, line + 0.03)) * ~ear, tri, 2)

    d = np.stack([np.abs(pos[:, 0]) - ex, pos[:, 1] - ey, pos[:, 2] - lm.eye[2]], 1)
    gap = np.abs(np.linalg.norm(d, axis=1) - lm.eye_radius * 1.03)
    lash = (1 - step(gap, 0.0007, 0.0021)) * (d[:, 2] > 0) * (0.30 + 0.70 * step(d[:, 1], -0.001, 0.0025))

    occlusion = smooth_field(ambient_occlusion(pos, tri, normals), tri, 2)
    fade = step(pos[:, 1], pos[:, 1].min() + 0.004, pos[:, 1].min() + 0.095)

    fields = identity_fields(lm)
    # Bord des paupières : l'œil doit suivre ce contour quand l'orbite change.
    def rim(sign):
        d = pos - lm.eye * [sign, 1, 1]
        r = np.linalg.norm(d, axis=1)
        return pos[(r < lm.eye_radius * 1.22) & (d[:, 2] > lm.eye_radius * 0.35)]

    packer = Packer()
    head_targets = {n: stack[i + 1] for i, n in enumerate(names) if np.abs(stack[i + 1]).max() > 1e-4}
    head_targets |= {f"id_{n}": f(pos) for n, f in fields.items()}
    head_targets["id_crop"] = normals * (scalp * (0.0055 + 0.0035 * np.clip(np.cos(phi), 0, 1)))[:, None]
    header = {
        "eye": {"center": lm.eye.tolist(), "radius": lm.eye_radius},
        "center": lm.center.tolist(), "top": lm.top, "nose": lm.nose.tolist(),
        "bottom": float(pos[:, 1].min()), "chin": float(chin_y),
        "head": packer.mesh(pos, tri, head_targets,
                            {"occlusion": occlusion, "brow": brow, "fade": fade, "scalp": scalp, "lash": lash}),
        "eyeFields": {n: [f(rim(sign)).mean(0).round(6).tolist() for sign in (1, -1)]
                      for n, f in fields.items()},
    }

    for part, name in (("teeth", "teeth_base"), ("tongue", "tongue01")):
        ppos, ptri, ptargets = glb.mesh(name)
        pstack, ptri = weld(np.stack([ppos, *ptargets.values()]), ptri)
        merged = dict(zip(ptargets, pstack[1:]))
        merged |= {f"id_{n}": f(pstack[0]) for n, f in fields.items()}
        header[part] = packer.mesh(pstack[0], ptri, merged)

    header["hair"] = {}
    for name, style in hair_styles().items():
        hpos, htri, collapse = hair_bun(lm, style) if "bun" in style else hair_shell(pos, lm, style)
        htargets = {f"id_{n}": f(hpos) for n, f in fields.items()}
        htargets["collapse"] = collapse
        header["hair"][name] = packer.mesh(hpos, htri, htargets)

    packer.write(output, header)
    return {"vertices": len(pos), "triangles": len(tri), "expressions": len(names),
            "identity": len(fields), "hair": len(header["hair"]), "bytes": output.stat().st_size}


if __name__ == "__main__":
    print(build())
