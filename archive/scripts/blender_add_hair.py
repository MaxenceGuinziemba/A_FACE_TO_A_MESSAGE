#!/usr/bin/env python3
"""
Blender script: Add eyebrows and eyelashes to FaceCap GLB.

Usage: blender --background --python scripts/blender_add_hair.py

Reads data/models/facecap.glb, adds hair geometry, exports data/models/facecap_hair.glb
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix
from pathlib import Path

random.seed(42)

BASE = Path(__file__).resolve().parent.parent
INPUT_GLB = str(BASE / "data" / "models" / "facecap.glb")
OUTPUT_GLB = str(BASE / "data" / "models" / "facecap_hair.glb")

# ─── Clean scene ───
bpy.ops.wm.read_factory_settings(use_empty=True)

# ─── Import GLB ───
bpy.ops.import_scene.gltf(filepath=INPUT_GLB)
print(f"Imported: {INPUT_GLB}")

# ─── Find head mesh (the one with shape keys) ───
head_obj = None
for obj in bpy.data.objects:
    if obj.type == 'MESH' and obj.data.shape_keys and len(obj.data.shape_keys.key_blocks) > 10:
        head_obj = obj
        print(f"Found head mesh: {obj.name} with {len(obj.data.shape_keys.key_blocks)} shape keys")
        break

if not head_obj:
    print("ERROR: No head mesh with shape keys found!")
    for obj in bpy.data.objects:
        print(f"  {obj.name} type={obj.type}", end="")
        if obj.type == 'MESH':
            print(f" verts={len(obj.data.vertices)} shapekeys={obj.data.shape_keys is not None}", end="")
        print()
    raise SystemExit(1)

# ─── Find grp_transform and eye positions in its local space ───
grp_transform = None
for obj in bpy.data.objects:
    if obj.name == 'grp_transform':
        grp_transform = obj
        break

if not grp_transform:
    raise SystemExit("ERROR: grp_transform not found!")

grp_inv = grp_transform.matrix_world.inverted()

# Eye positions: use grp_eyeLeft/Right local positions (direct children of grp_transform)
eye_L = None
eye_R = None
for obj in bpy.data.objects:
    name = obj.name
    if name == 'grp_eyeLeft':
        eye_L = Vector(obj.location)  # local position within grp_transform
        print(f"Left eye (grp_transform local): {eye_L}")
    elif name == 'grp_eyeRight':
        eye_R = Vector(obj.location)
        print(f"Right eye (grp_transform local): {eye_R}")

if not eye_L or not eye_R:
    raise SystemExit("ERROR: eye groups not found!")

# ─── Analyze head mesh vertices in grp_transform space ───
depsgraph = bpy.context.evaluated_depsgraph_get()
head_eval = head_obj.evaluated_get(depsgraph)
mesh_data = head_eval.to_mesh()

# Convert head vertices to grp_transform local space
head_to_grp = grp_inv @ head_obj.matrix_world
verts_local = [head_to_grp @ v.co for v in mesh_data.vertices]

print(f"Head mesh in grp_transform space: {len(verts_local)} vertices")
print(f"  X range: {min(v.x for v in verts_local):.4f} to {max(v.x for v in verts_local):.4f}")
print(f"  Y range: {min(v.y for v in verts_local):.4f} to {max(v.y for v in verts_local):.4f}")
print(f"  Z range: {min(v.z for v in verts_local):.4f} to {max(v.z for v in verts_local):.4f}")

# Use grp_transform-local coords from here on
verts_world = verts_local

# ─── Find vertices near each eye for surface sampling ───
def find_eye_contour_verts(eye_center, all_verts, all_normals, radius_min, radius_max, z_min_offset=-0.02):
    """Find vertices forming the contour around an eye."""
    results = []
    for i, (v, n) in enumerate(zip(all_verts, all_normals)):
        dx = v.x - eye_center.x
        dy = v.y - eye_center.y
        dist_2d = math.sqrt(dx*dx + dy*dy)
        if radius_min <= dist_2d <= radius_max and v.z >= eye_center.z + z_min_offset:
            angle = math.atan2(dy, dx)
            results.append({'pos': v.copy(), 'normal': n.copy(), 'angle': angle, 'dist': dist_2d, 'idx': i})
    return results

eye_dist = (eye_L - eye_R).length
eye_radius_est = eye_dist * 0.15
print(f"Eye distance: {eye_dist:.4f}, estimated eye radius: {eye_radius_est:.4f}")

# ─── Create hair strand as mesh ───
def create_hair_strand(base_pos, direction, length, thickness, curl=0.0, segments=4):
    """Create a single hair strand as a thin tube mesh."""
    verts = []
    faces = []
    sides = 3  # triangular cross-section for efficiency

    for seg in range(segments + 1):
        t = seg / segments
        # Position along strand with curl
        pos = base_pos + direction * (length * t)
        pos.z += curl * t * t  # quadratic curl outward
        pos.y += curl * 0.3 * t * t  # slight upward curl

        # Cross section
        thick = thickness * (1.0 - t * 0.6)  # taper toward tip
        for s in range(sides):
            angle = s / sides * math.pi * 2
            # Perpendicular to direction
            perp1 = direction.cross(Vector((0, 0, 1)))
            if perp1.length < 0.001:
                perp1 = direction.cross(Vector((0, 1, 0)))
            perp1.normalize()
            perp2 = direction.cross(perp1).normalized()
            offset = perp1 * math.cos(angle) * thick + perp2 * math.sin(angle) * thick
            verts.append(pos + offset)

    for seg in range(segments):
        for s in range(sides):
            s_next = (s + 1) % sides
            i0 = seg * sides + s
            i1 = seg * sides + s_next
            i2 = (seg + 1) * sides + s
            i3 = (seg + 1) * sides + s_next
            faces.append((i0, i1, i3, i2))

    return verts, faces


def build_hair_mesh(strands, name, color):
    """Combine many strands into one mesh object."""
    all_verts = []
    all_faces = []
    offset = 0

    for strand in strands:
        base, direction, length, thickness, curl = strand
        sv, sf = create_hair_strand(base, direction, length, thickness, curl)
        for f in sf:
            all_faces.append(tuple(i + offset for i in f))
        all_verts.extend(sv)
        offset += len(sv)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(all_verts, [], all_faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    # Material
    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = False
    mat.diffuse_color = (*color, 1.0)
    mat.roughness = 0.9
    obj.data.materials.append(mat)

    # Parent to grp_transform — vertices already in its local space
    obj.parent = grp_transform
    obj.matrix_parent_inverse.identity()

    return obj


# ─── Generate eyebrow strands ───
def make_eyebrow(eye_center, is_left, brow_color):
    strands = []
    brow_width = eye_radius_est * 4.0
    brow_height_offset = eye_radius_est * 0.8
    brow_z_offset = eye_radius_est * 2.8

    hair_count = 55
    rows = 3
    hair_length = eye_radius_est * 0.5
    hair_thickness = eye_radius_est * 0.03

    for h in range(hair_count):
        t = h / (hair_count - 1)
        for row in range(rows):
            row_offset = (row - (rows - 1) * 0.5) * eye_radius_est * 0.06

            # Position along brow arch
            bx = eye_center.x + (t - 0.5) * brow_width
            arch = math.sin(t * math.pi) * eye_radius_est * 0.5
            tilt = ((1 - t) if is_left else t) * eye_radius_est * 0.15
            by = eye_center.y + brow_height_offset + arch + tilt + row_offset

            # Snap to head surface at (bx, by) then add small offset
            best_dist_2d = 999
            best_z = eye_center.z
            for v in verts_world:
                dx = v.x - bx
                dy = v.y - by
                d2 = math.sqrt(dx*dx + dy*dy)
                if d2 < best_dist_2d:
                    best_dist_2d = d2
                    best_z = v.z
            bz = best_z + eye_radius_est * 0.35

            base = Vector((bx, by, bz))

            # Direction: angled outward and slightly up
            angle = 1.3 + (t - 0.5) * ((-0.5) if is_left else 0.5)
            jitter_x = (random.random() - 0.5) * 0.3
            jitter_y = (random.random() - 0.5) * 0.2
            dx = math.cos(angle + jitter_x) * ((-1) if is_left else 1)
            dy = math.sin(angle + jitter_y)
            direction = Vector((dx, dy, 0.1)).normalized()

            length = hair_length * (0.6 + random.random() * 0.8)
            thickness = hair_thickness * (0.6 + random.random() * 0.8)
            curl = random.random() * 0.001

            strands.append((base, direction, length, thickness, curl))

    return strands


# ─── Generate eyelash strands ───
def make_upper_lashes(eye_center, is_left, lash_color):
    strands = []
    lash_count = 55
    lash_length = eye_radius_est * 0.5
    lash_thickness = eye_radius_est * 0.015

    for i in range(lash_count):
        t = (i + 0.5) / lash_count
        angle = math.pi * (0.0 + t * 1.0)

        bx = eye_center.x + math.cos(angle) * eye_radius_est * 1.0
        by = eye_center.y + math.sin(angle) * eye_radius_est * 0.8

        # Snap to nearest surface
        best_dist = 999
        best_z = eye_center.z
        for v in verts_world:
            dx = v.x - bx
            dy = v.y - by
            d = math.sqrt(dx*dx + dy*dy)
            if d < best_dist and v.z > eye_center.z - 0.01:
                best_dist = d
                best_z = v.z

        bz = best_z + eye_radius_est * 0.1 if best_dist < eye_radius_est * 3 else eye_center.z + eye_radius_est * 1.5
        base = Vector((bx, by, bz))

        # Direction: outward from eye center, flat (no z arch)
        outX = math.cos(angle)
        outY = math.sin(angle)
        curl_amount = 0.003 + random.random() * 0.004
        direction = Vector((outX * 0.3, outY * 0.7 + 0.5, 0.0)).normalized()

        length = lash_length * (0.5 + 0.5 * math.sin(t * math.pi)) * (0.7 + random.random() * 0.6)
        thickness = lash_thickness * (0.7 + random.random() * 0.6)

        strands.append((base, direction, length, thickness, curl_amount))

    return strands


def make_lower_lashes(eye_center, is_left, lash_color):
    strands = []
    lash_count = 35
    lash_length = eye_radius_est * 0.3
    lash_thickness = eye_radius_est * 0.01

    for i in range(lash_count):
        t = (i + 0.5) / lash_count
        angle = -math.pi * (0.0 + t * 1.0)

        bx = eye_center.x + math.cos(angle) * eye_radius_est * 1.0
        by = eye_center.y + math.sin(angle) * eye_radius_est * 0.64

        best_dist = 999
        best_z = eye_center.z
        for v in verts_world:
            dx = v.x - bx
            dy = v.y - by
            d = math.sqrt(dx*dx + dy*dy)
            if d < best_dist and v.z > eye_center.z - 0.02:
                best_dist = d
                best_z = v.z

        bz = best_z + eye_radius_est * 0.1 if best_dist < eye_radius_est * 3 else eye_center.z + eye_radius_est * 1.5
        base = Vector((bx, by, bz))

        outX = math.cos(angle)
        outY = math.sin(angle)
        direction = Vector((outX * 0.2, outY * 0.7 - 0.3, 0.2)).normalized()

        length = lash_length * (0.6 + random.random() * 0.8)
        thickness = lash_thickness * (0.6 + random.random() * 0.8)

        strands.append((base, direction, length, thickness, 0.001))

    return strands


# ─── Shared: prepare head bmesh + scalp detection ───
def prepare_head_bmesh(head_obj, grp_transform, eye_center_L, eye_center_R):
    """Return (bm_src, scalp_faces, head_center, bounds_dict) in grp_transform space."""
    eye_mid_y = (eye_center_L.y + eye_center_R.y) * 0.5

    head_to_grp = grp_transform.matrix_world.inverted() @ head_obj.matrix_world
    bm_src = bmesh.new()
    bm_src.from_mesh(head_obj.data)
    bm_src.transform(head_to_grp)
    bm_src.normal_update()

    all_y = [v.co.y for v in bm_src.verts]
    all_z = [v.co.z for v in bm_src.verts]
    max_y = max(all_y)
    max_z = max(all_z)
    min_y = min(all_y)
    max_x = max(abs(v.co.x) for v in bm_src.verts)

    head_center = Vector((0, (max_y + eye_mid_y) * 0.5, sum(all_z) / len(all_z)))

    bounds = {
        'eye_mid_y': eye_mid_y,
        'max_y': max_y, 'min_y': min_y,
        'max_z': max_z,
        'max_x': max_x,
        'head_center': head_center,
    }
    return bm_src, bounds


def tag_scalp(bm_src, bounds, forehead_mult, ear_mult, front_z_ratio=0.4):
    """Tag scalp vertices with a hairline curve. Returns list of scalp faces."""
    eye_mid_y = bounds['eye_mid_y']
    max_x = bounds['max_x']
    max_z = bounds['max_z']
    forehead_y = eye_mid_y + eye_radius_est * forehead_mult
    ear_y = eye_mid_y + eye_radius_est * ear_mult

    def hairline_y(x):
        t = abs(x) / (max_x + 0.001)
        if t < 0.3:
            return forehead_y
        elif t < 0.5:
            blend = (t - 0.3) / 0.2
            return forehead_y - blend * (forehead_y - ear_y) * 0.5
        else:
            blend = (t - 0.5) / 0.5
            mid_y = forehead_y - (forehead_y - ear_y) * 0.5
            return mid_y - blend * (mid_y - ear_y)

    for v in bm_src.verts:
        is_scalp = v.co.y > hairline_y(v.co.x)
        if v.co.z > max_z * front_z_ratio and v.co.y < forehead_y:
            is_scalp = False
        v.tag = is_scalp

    return [f for f in bm_src.faces if all(v.tag for v in f.verts)]


def build_shell(bm_hair, scalp_faces, head_center, shell_offset):
    """Add a displaced shell layer to bm_hair. Returns vert_map."""
    vert_map = {}
    for face in scalp_faces:
        new_verts = []
        for v in face.verts:
            if v.index not in vert_map:
                outward = (v.co - head_center).normalized()
                displaced = v.co + outward * shell_offset
                new_v = bm_hair.verts.new(displaced)
                vert_map[v.index] = new_v
            new_verts.append(vert_map[v.index])
        try:
            bm_hair.faces.new(new_verts)
        except ValueError:
            pass
    return vert_map


def add_texture_strands(bm_hair, vert_map, head_center, strand_count, strand_length, strand_thick, gravity_y=-0.1, tilt_amount=0.4):
    """Add flat quad strands on top of shell for texture."""
    shell_verts = list(vert_map.values())
    random.shuffle(shell_verts)
    count = min(strand_count, len(shell_verts))
    for i in range(count):
        sv = shell_verts[i % len(shell_verts)]
        base_pos = sv.co.copy()
        outward = (base_pos - head_center).normalized()
        tilt = Vector((
            (random.random() - 0.5) * tilt_amount,
            (random.random() - 0.5) * tilt_amount * 0.7 + gravity_y,
            (random.random() - 0.5) * tilt_amount
        ))
        direction = (outward + tilt).normalized()
        length = strand_length * (0.5 + random.random() * 0.5)
        tip = base_pos + direction * length

        perp = direction.cross(Vector((0, 1, 0)))
        if perp.length < 0.001:
            perp = direction.cross(Vector((1, 0, 0)))
        perp.normalize()
        half_w = strand_thick * (0.5 + random.random() * 0.5)

        v0 = bm_hair.verts.new(base_pos - perp * half_w)
        v1 = bm_hair.verts.new(base_pos + perp * half_w)
        v2 = bm_hair.verts.new(tip + perp * half_w * 0.3)
        v3 = bm_hair.verts.new(tip - perp * half_w * 0.3)
        try:
            bm_hair.faces.new([v0, v1, v2, v3])
        except ValueError:
            pass


def add_long_strands(bm_hair, vert_map, head_center, count, length_base, thickness, segments=6, gravity=-0.5, side_filter=None):
    """Add longer curved strands (for feminine styles)."""
    shell_verts = list(vert_map.values())
    if side_filter == 'back':
        shell_verts = [v for v in shell_verts if v.co.z < head_center.z]
    elif side_filter == 'sides':
        shell_verts = [v for v in shell_verts if abs(v.co.x) > head_center.x + 1.0]
    random.shuffle(shell_verts)
    count = min(count, len(shell_verts) * 3)

    for i in range(count):
        sv = shell_verts[i % len(shell_verts)]
        base_pos = sv.co.copy()
        outward = (base_pos - head_center).normalized()

        # Build multi-segment curved strand
        pts = [base_pos]
        seg_len = length_base / segments * (0.7 + random.random() * 0.6)
        cur_dir = (outward + Vector((
            (random.random() - 0.5) * 0.3,
            gravity * 0.3,
            (random.random() - 0.5) * 0.3
        ))).normalized()

        for s in range(segments):
            t = (s + 1) / segments
            # Gravity increases along strand
            cur_dir = (cur_dir + Vector((0, gravity * 0.15 * t, 0))).normalized()
            # Slight wave
            wave = math.sin(t * math.pi * 2 + random.random() * math.pi) * 0.1
            cur_dir.x += wave * 0.05
            pts.append(pts[-1] + cur_dir * seg_len)

        # Build tube along points
        for s in range(len(pts) - 1):
            p0, p1 = pts[s], pts[s + 1]
            seg_dir = (p1 - p0).normalized()
            perp = seg_dir.cross(Vector((0, 0, 1)))
            if perp.length < 0.001:
                perp = seg_dir.cross(Vector((0, 1, 0)))
            perp.normalize()
            taper = 1.0 - (s / len(pts)) * 0.5
            hw = thickness * taper

            v0 = bm_hair.verts.new(p0 - perp * hw)
            v1 = bm_hair.verts.new(p0 + perp * hw)
            v2 = bm_hair.verts.new(p1 + perp * hw * 0.9)
            v3 = bm_hair.verts.new(p1 - perp * hw * 0.9)
            try:
                bm_hair.faces.new([v0, v1, v2, v3])
            except ValueError:
                pass


def finalize_hair_mesh(bm_hair, bm_src, name, grp_transform):
    """Create Blender object from bmesh, parent to grp_transform."""
    bm_hair.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm_hair.to_mesh(mesh)
    bm_hair.free()
    bm_src.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = False
    mat.diffuse_color = (0.1, 0.07, 0.04, 1.0)
    mat.roughness = 0.78
    obj.data.materials.append(mat)

    obj.parent = grp_transform
    obj.matrix_parent_inverse.identity()

    print(f"  {name}: {len(mesh.vertices)} verts, {len(mesh.polygons)} faces")
    return obj


# ─── 6 hairstyle generators ───

def make_hair_long(head_obj, grp_transform, eye_L, eye_R):
    """Féminin: cheveux longs — shell plaqué + gros blocs tombants."""
    bm_src, bounds = prepare_head_bmesh(head_obj, grp_transform, eye_L, eye_R)
    scalp_faces = tag_scalp(bm_src, bounds, forehead_mult=3.5, ear_mult=-1.5)
    bm_hair = bmesh.new()
    hc = bounds['head_center']

    # Shell plaqué au crâne
    vm = build_shell(bm_hair, scalp_faces, hc, eye_radius_est * 0.12)

    # Gros blocs de cheveux longs qui tombent tout autour (sauf le visage)
    # Filtrer les verts : arrière + côtés seulement
    back_side_verts = {k: v for k, v in vm.items() if v.co.z < bounds['max_z'] * 0.3}
    if not back_side_verts:
        back_side_verts = vm

    add_long_strands(bm_hair, back_side_verts, hc,
                     count=80,
                     length_base=eye_radius_est * 8.0,
                     thickness=eye_radius_est * 0.15,
                     segments=10,
                     gravity=-0.8)

    return finalize_hair_mesh(bm_hair, bm_src, "Hair_long", grp_transform)


# ─── Build all hair ───
brow_color = (0.1, 0.07, 0.04)
lash_color = (0.06, 0.04, 0.02)

print("\n=== Building eyebrows ===")
left_brow = make_eyebrow(eye_L, is_left=True, brow_color=brow_color)
right_brow = make_eyebrow(eye_R, is_left=False, brow_color=brow_color)
all_brow_strands = left_brow + right_brow
brow_obj = build_hair_mesh(all_brow_strands, "Eyebrows", brow_color)
print(f"  Eyebrows: {len(all_brow_strands)} strands, {len(brow_obj.data.vertices)} verts")

print("\n=== Building upper lashes ===")
left_up = make_upper_lashes(eye_L, is_left=True, lash_color=lash_color)
right_up = make_upper_lashes(eye_R, is_left=False, lash_color=lash_color)
all_up = left_up + right_up
up_obj = build_hair_mesh(all_up, "UpperLashes", lash_color)
print(f"  Upper lashes: {len(all_up)} strands, {len(up_obj.data.vertices)} verts")

print("\n=== Building lower lashes ===")
left_lo = make_lower_lashes(eye_L, is_left=True, lash_color=lash_color)
right_lo = make_lower_lashes(eye_R, is_left=False, lash_color=lash_color)
all_lo = left_lo + right_lo
lo_obj = build_hair_mesh(all_lo, "LowerLashes", lash_color)
print(f"  Lower lashes: {len(all_lo)} strands, {len(lo_obj.data.vertices)} verts")

# ─── Import multiple hair styles ───
# Per-style tuning: extra_y shifts up/down, extra_z shifts front/back, scale_mult adjusts width
HAIR_SOURCES = [
    {"file": str(BASE / "src" / "avatar" / "Personnage" / "model-3.glb"), "filter": "hair",
     "extra_y": 1.1, "extra_z": -6.8, "scale_mult": 1.0},
    {"file": str(BASE / "src" / "avatar" / "cheveux " / "hair-3.glb"), "filter": None,
     "extra_y": 1.5, "extra_z": -11.0, "scale_mult": 0.93},
    {"file": str(BASE / "src" / "avatar" / "cheveux " / "hair.glb"), "filter": None,
     "extra_y": 2.0, "extra_z": -2.0, "scale_mult": 1.0},
    {"file": str(BASE / "src" / "avatar" / "cheveux " / "hair-2.glb"), "filter": None,
     "extra_y": 2.0, "extra_z": -2.0, "scale_mult": 1.0},
    {"file": str(BASE / "src" / "avatar" / "cheveux " / "anime_style_short_hair.glb"), "filter": None,
     "extra_y": 3.5, "extra_z": -3.0, "scale_mult": 1.0},
    {"file": str(BASE / "src" / "avatar" / "cheveux " / "ported_hair.glb"), "filter": "model_mesh",
     "extra_y": 2.0, "extra_z": -5.0, "scale_mult": 1.0},
]
 
head_width = 19.03
head_top_y = 13.85

for style_idx, src in enumerate(HAIR_SOURCES):
    if not Path(src["file"]).exists():
        print(f"\n  SKIP style {style_idx}: {src['file']} not found")
        continue

    print(f"\n=== Importing hair style {style_idx}: {Path(src['file']).name} ===")

    existing_objs = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=src["file"])
    new_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in existing_objs]

    # Find mesh(es) to use
    source_meshes = []
    for obj in new_objs:
        if obj.type != 'MESH':
            continue
        if src["filter"]:
            if src["filter"] in obj.name.lower():
                source_meshes.append(obj)
        else:
            source_meshes.append(obj)

    if not source_meshes:
        print(f"  No meshes found, skipping")
        for obj in new_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        continue

    for m in source_meshes:
        print(f"  Mesh: {m.name}, {len(m.data.vertices)} verts")

    # Combine into one bmesh
    bm_combined = bmesh.new()
    for hobj in source_meshes:
        bm_temp = bmesh.new()
        bm_temp.from_mesh(hobj.data)
        bm_temp.transform(hobj.matrix_world)
        for v in bm_temp.verts:
            bm_combined.verts.new(v.co)
        bm_combined.verts.ensure_lookup_table()
        voffset = len(bm_combined.verts) - len(bm_temp.verts)
        for f in bm_temp.faces:
            try:
                bm_combined.faces.new([bm_combined.verts[voffset + v.index] for v in f.verts])
            except (ValueError, IndexError):
                pass
        bm_temp.free()

    # Rotate Z-up → Y-up (Blender imports GLB as Z-up)
    bm_combined.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))

    # Get bounds
    all_co = [v.co for v in bm_combined.verts]
    bx_min = min(v.x for v in all_co); bx_max = max(v.x for v in all_co)
    by_min = min(v.y for v in all_co); by_max = max(v.y for v in all_co)
    bz_min = min(v.z for v in all_co); bz_max = max(v.z for v in all_co)
    hair_w = bx_max - bx_min
    print(f"  After rotation: X[{bx_min:.3f},{bx_max:.3f}] Y[{by_min:.3f},{by_max:.3f}] Z[{bz_min:.3f},{bz_max:.3f}]")

    # Scale to head width with per-style multiplier
    sm = src.get("scale_mult", 1.0)
    sf = (head_width / hair_w if hair_w > 0.001 else 30.0) * sm
    bm_combined.transform(Matrix.Scale(sf, 4))

    # Recalc after scale
    all_co = [v.co for v in bm_combined.verts]
    nx_min = min(v.x for v in all_co); nx_max = max(v.x for v in all_co)
    ny_min = min(v.y for v in all_co); ny_max = max(v.y for v in all_co)
    nz_min = min(v.z for v in all_co); nz_max = max(v.z for v in all_co)

    # Position with per-style offsets
    ox = -(nx_min + nx_max) / 2
    oy = head_top_y - ny_max + src.get("extra_y", 1.0)
    oz = -(nz_min + nz_max) / 2 + src.get("extra_z", -5.0)
    bm_combined.transform(Matrix.Translation(Vector((ox, oy, oz))))

    final_co = [v.co for v in bm_combined.verts]
    print(f"  Final: X[{min(v.x for v in final_co):.2f},{max(v.x for v in final_co):.2f}] Y[{min(v.y for v in final_co):.2f},{max(v.y for v in final_co):.2f}] Z[{min(v.z for v in final_co):.2f},{max(v.z for v in final_co):.2f}]")

    mesh_name = f"hair_{style_idx}"
    new_mesh = bpy.data.meshes.new(mesh_name)
    bm_combined.to_mesh(new_mesh)
    bm_combined.free()

    hair_obj = bpy.data.objects.new(mesh_name, new_mesh)
    bpy.context.collection.objects.link(hair_obj)
    hair_obj.parent = grp_transform
    hair_obj.matrix_parent_inverse.identity()

    print(f"  {mesh_name}: {len(new_mesh.vertices)} verts, {len(new_mesh.polygons)} faces")

    # Cleanup
    for obj in new_objs:
        bpy.data.objects.remove(obj, do_unlink=True)

# ─── Export GLB ───
head_eval.to_mesh_clear()

print(f"\n=== Exporting to {OUTPUT_GLB} ===")
bpy.ops.export_scene.gltf(
    filepath=OUTPUT_GLB,
    export_format='GLB',
    export_apply=False,
    export_animations=False,
)
print("Done!")
