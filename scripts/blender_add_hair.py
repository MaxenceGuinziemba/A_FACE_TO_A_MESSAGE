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


# ─── Generate scalp hair as shell mesh ───
def make_scalp_hair_shell(head_obj, grp_transform, eye_center_L, eye_center_R):
    """Create hair as a displaced shell of the upper head mesh.
    Duplicates scalp faces, pushes them outward along normals — like game-ready hair caps.
    """
    import numpy as np

    eye_mid_y = (eye_center_L.y + eye_center_R.y) * 0.5
    eye_mid_x = (eye_center_L.x + eye_center_R.x) * 0.5
    eye_mid_z = (eye_center_L.z + eye_center_R.z) * 0.5

    # Work on the head mesh in grp_transform local space
    head_to_grp = grp_transform.matrix_world.inverted() @ head_obj.matrix_world

    bm_src = bmesh.new()
    bm_src.from_mesh(head_obj.data)
    bm_src.transform(head_to_grp)
    bm_src.normal_update()

    # Find bounds
    all_y = [v.co.y for v in bm_src.verts]
    all_z = [v.co.z for v in bm_src.verts]
    max_y = max(all_y)
    max_z = max(all_z)

    # Natural hairline: horizontal on forehead, curves down to ears
    max_x = max(abs(v.co.x) for v in bm_src.verts)
    forehead_y = eye_mid_y + eye_radius_est * 4.0   # higher hairline = more forehead
    ear_y = eye_mid_y + eye_radius_est * 0.5        # ears stay above eye level

    def hairline_y(x):
        """Return the minimum y for hair at position x."""
        t = abs(x) / (max_x + 0.001)
        if t < 0.3:
            # Center forehead: horizontal line, high up
            return forehead_y
        elif t < 0.5:
            # Temple transition: vertical drop
            blend = (t - 0.3) / 0.2
            return forehead_y - blend * (forehead_y - ear_y) * 0.5
        else:
            # Sides to ears: gentle curve down
            blend = (t - 0.5) / 0.5
            mid_y = forehead_y - (forehead_y - ear_y) * 0.5
            return mid_y - blend * (mid_y - ear_y)

    for v in bm_src.verts:
        min_y = hairline_y(v.co.x)
        is_scalp = v.co.y > min_y
        # Exclude face front with wider margin
        if v.co.z > max_z * 0.4 and v.co.y < forehead_y:
            is_scalp = False
        v.tag = is_scalp

    # Collect scalp faces (all verts must be tagged)
    scalp_faces = [f for f in bm_src.faces if all(v.tag for v in f.verts)]
    print(f"  Scalp faces: {len(scalp_faces)} / {len(bm_src.faces)} total")

    if not scalp_faces:
        bm_src.free()
        print("WARNING: No scalp faces found!")
        return None

    # Build new bmesh with just scalp faces, displaced outward
    # Two layers: inner shell and outer shell for volume
    bm_hair = bmesh.new()

    head_center = Vector((0, (max_y + eye_mid_y) * 0.5, sum(all_z) / len(all_z)))

    # Single tight layer flush to skull
    shell_offset = eye_radius_est * 0.12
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

    # Add short texture strands on top of the shell for hair-like appearance
    shell_verts_list = list(vert_map.values())
    random.shuffle(shell_verts_list)
    strand_count = min(600, len(shell_verts_list))
    strand_length = eye_radius_est * 0.3
    strand_thick = eye_radius_est * 0.02

    for i in range(strand_count):
        sv = shell_verts_list[i % len(shell_verts_list)]
        base_pos = sv.co.copy()
        # Direction: outward with slight random tilt
        outward = (base_pos - head_center).normalized()
        tilt = Vector((
            (random.random() - 0.5) * 0.4,
            (random.random() - 0.5) * 0.3 - 0.1,  # slight downward
            (random.random() - 0.5) * 0.4
        ))
        direction = (outward + tilt).normalized()

        length = strand_length * (0.5 + random.random() * 0.5)
        tip = base_pos + direction * length

        # Simple flat quad strand (hair card)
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

    bm_hair.normal_update()

    # Create Blender mesh object
    mesh = bpy.data.meshes.new("ScalpHair")
    bm_hair.to_mesh(mesh)
    bm_hair.free()
    bm_src.free()

    obj = bpy.data.objects.new("ScalpHair", mesh)
    bpy.context.collection.objects.link(obj)

    # Material
    mat = bpy.data.materials.new("ScalpHair_mat")
    mat.use_nodes = False
    mat.diffuse_color = (0.1, 0.07, 0.04, 1.0)
    mat.roughness = 0.78
    obj.data.materials.append(mat)

    # Parent to grp_transform
    obj.parent = grp_transform
    obj.matrix_parent_inverse.identity()

    print(f"  ScalpHair: {len(mesh.vertices)} verts, {len(mesh.polygons)} faces")
    return obj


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

print("\n=== Building scalp hair (shell mesh) ===")
hair_obj = make_scalp_hair_shell(head_obj, grp_transform, eye_L, eye_R)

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
