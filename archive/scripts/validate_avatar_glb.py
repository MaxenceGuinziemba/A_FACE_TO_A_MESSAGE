"""Validate avatar GLB files for compatibility with the 3D wall.

Checks that each GLB has ARKit morph targets (52 blendshapes),
reports mesh structure, file size, and readiness for the wall.

Usage:
    python scripts/validate_avatar_glb.py                    # check all in data/models/avatars/
    python scripts/validate_avatar_glb.py path/to/avatar.glb # check a specific file
"""

import sys
from pathlib import Path
from pygltflib import GLTF2

AVATAR_DIR = Path('data/models/avatars')

ARKIT_TARGETS = [
    'browDown_L', 'browDown_R', 'browInnerUp', 'browOuterUp_L', 'browOuterUp_R',
    'cheekPuff', 'cheekSquint_L', 'cheekSquint_R',
    'eyeBlink_L', 'eyeBlink_R', 'eyeLookDown_L', 'eyeLookDown_R',
    'eyeLookIn_L', 'eyeLookIn_R', 'eyeLookOut_L', 'eyeLookOut_R',
    'eyeLookUp_L', 'eyeLookUp_R', 'eyeSquint_L', 'eyeSquint_R',
    'eyeWide_L', 'eyeWide_R',
    'jawForward', 'jawLeft', 'jawOpen', 'jawRight',
    'mouthClose', 'mouthDimple_L', 'mouthDimple_R',
    'mouthFrown_L', 'mouthFrown_R', 'mouthFunnel',
    'mouthLeft', 'mouthLowerDown_L', 'mouthLowerDown_R',
    'mouthPress_L', 'mouthPress_R', 'mouthPucker',
    'mouthRight', 'mouthRollLower', 'mouthRollUpper',
    'mouthShrugLower', 'mouthShrugUpper',
    'mouthSmile_L', 'mouthSmile_R',
    'mouthStretch_L', 'mouthStretch_R',
    'mouthUpperUp_L', 'mouthUpperUp_R',
    'noseSneer_L', 'noseSneer_R',
]

CRITICAL_TARGETS = [
    'jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker',
    'mouthStretch_L', 'mouthStretch_R', 'eyeBlink_L', 'eyeBlink_R',
    'eyeLookUp_L', 'eyeLookDown_L', 'eyeLookIn_L', 'eyeLookOut_L',
]

DIM_ORDER = ['solidarite', 'empathie', 'urgence', 'chaleur',
             'tristesse', 'espoir', 'determination', 'indignation']


def validate_glb(path):
    path = Path(path)
    if not path.exists():
        return {'path': str(path), 'error': 'File not found'}

    size_kb = path.stat().st_size / 1024
    try:
        gltf = GLTF2.load(str(path))
    except Exception as e:
        return {'path': str(path), 'error': f'Failed to parse GLB: {e}'}

    result = {
        'path': str(path),
        'size_kb': round(size_kb),
        'meshes': [],
        'morph_targets': [],
        'has_arkit': False,
        'missing_critical': [],
        'ready': False,
    }

    for i, mesh in enumerate(gltf.meshes):
        mesh_info = {'name': mesh.name or f'mesh_{i}', 'primitives': len(mesh.primitives)}
        targets = None
        if mesh.extras and isinstance(mesh.extras, dict) and 'targetNames' in mesh.extras:
            targets = mesh.extras['targetNames']
        for prim in mesh.primitives:
            if prim.extras and isinstance(prim.extras, dict) and 'targetNames' in prim.extras:
                targets = prim.extras['targetNames']
        if targets:
            mesh_info['morph_targets'] = len(targets)
            result['morph_targets'] = targets
        result['meshes'].append(mesh_info)

    found_targets = set(result['morph_targets']) if isinstance(result['morph_targets'], list) else set()
    arkit_found = found_targets & set(ARKIT_TARGETS)
    result['has_arkit'] = len(arkit_found) >= 20
    result['arkit_count'] = len(arkit_found)
    result['missing_critical'] = [t for t in CRITICAL_TARGETS if t not in found_targets]
    result['ready'] = result['has_arkit'] and len(result['missing_critical']) == 0

    return result


def print_report(result):
    path = result['path']
    if 'error' in result:
        print(f'  ❌ {path}: {result["error"]}')
        return

    status = '✅' if result['ready'] else '⚠️'
    print(f'  {status} {path}')
    print(f'     Taille : {result["size_kb"]} KB')
    print(f'     Meshes : {len(result["meshes"])}')
    for m in result['meshes']:
        mt = f', {m["morph_targets"]} morph targets' if 'morph_targets' in m else ''
        print(f'       - {m["name"]} ({m["primitives"]} primitives{mt})')
    print(f'     ARKit blendshapes : {result["arkit_count"]}/52')

    if result['missing_critical']:
        print(f'     ⚠️  Morph targets critiques manquants : {", ".join(result["missing_critical"])}')
        print(f'        → Le lip sync et les yeux ne fonctionneront pas correctement')
    if result['ready']:
        print(f'     ✅ Prêt pour le mur 3D')
    else:
        print(f'     ❌ Non compatible — télécharger avec ?morphTargets=ARKit')


def main():
    if len(sys.argv) > 1:
        files = [Path(f) for f in sys.argv[1:]]
    else:
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)
        files = sorted(AVATAR_DIR.glob('*.glb'))

    if not files:
        print('Aucun fichier GLB trouvé.')
        print(f'\nFichiers attendus dans {AVATAR_DIR}/ :')
        for dim in DIM_ORDER:
            print(f'  {dim}.glb')
        print('\nVoir le guide : docs/GUIDE_AVATARS_RPM.md')
        return

    print(f'Validation de {len(files)} fichier(s) GLB :\n')

    all_ready = True
    for f in files:
        result = validate_glb(f)
        print_report(result)
        if not result.get('ready'):
            all_ready = False
        print()

    present = {f.stem for f in files if f.suffix == '.glb'}
    missing = [d for d in DIM_ORDER if d not in present]
    if missing and len(sys.argv) <= 1:
        print(f'Modèles manquants ({len(missing)}) :')
        for d in missing:
            print(f'  - {d}.glb')
        print()

    if all_ready and not missing:
        print('🎉 Tous les modèles sont prêts ! Lance : python scripts/build_wall_3d.py')


if __name__ == '__main__':
    main()
