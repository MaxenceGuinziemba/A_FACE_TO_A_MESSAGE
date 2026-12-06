#!/usr/bin/env python3
"""Inspect FaceCap GLB structure — bones, meshes, positions."""
import json
from pygltflib import GLTF2

glb = GLTF2.load("/home/user/LOCAL_TEST/A_FACE_TO_A_MESSAGE/data/models/facecap.glb")

print("=== NODES ===")
for i, node in enumerate(glb.nodes):
    info = f"[{i}] {node.name}"
    if node.translation:
        info += f"  pos={[round(v,4) for v in node.translation]}"
    if node.rotation:
        info += f"  rot={[round(v,4) for v in node.rotation]}"
    if node.scale:
        info += f"  scale={[round(v,4) for v in node.scale]}"
    if node.mesh is not None:
        info += f"  MESH#{node.mesh}"
    if node.children:
        info += f"  children={node.children}"
    print(info)

print("\n=== MESHES ===")
for i, mesh in enumerate(glb.meshes):
    print(f"[{i}] {mesh.name}")
    for j, prim in enumerate(mesh.primitives):
        targets = len(prim.targets) if prim.targets else 0
        extras = ""
        if mesh.extras and 'targetNames' in mesh.extras:
            extras = f"  targets={mesh.extras['targetNames'][:5]}..."
        print(f"  primitive {j}: targets={targets}{extras}")

print("\n=== SKINS ===")
for i, skin in enumerate(glb.skins):
    print(f"[{i}] {skin.name}  joints={skin.joints[:20]}...")
    for ji in skin.joints[:30]:
        n = glb.nodes[ji]
        pos = [round(v,4) for v in n.translation] if n.translation else None
        print(f"  joint {ji}: {n.name}  pos={pos}")
