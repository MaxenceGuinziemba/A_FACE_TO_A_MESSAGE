"""Generate the Three.js 3D face wall — 8 realistic faces with lip sync.

Uses a GLB model (FaceCap) with 52 ARKit morph targets for realistic
facial animation, lip sync via Web Audio API, and eye gaze tracking.
Grid: 2 rows × 4 columns. Click a face to hear the testimony.

Architecture: JS code lives in scripts/js/ (one file per feature).
This script reads them, injects data (FACES, MODEL_B64, LIPSYNC),
and assembles the final self-contained HTML.
"""

import json
import base64
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.analysis.emotion_v2 import score_dimensions_v2, compute_avatar_params_v2
import html as html_mod

DEMO_DIR = Path('data/audio/demo')
MODEL_PATH = Path('data/models/facecap_hair.glb')
OUT_PATH = DEMO_DIR / 'wall_3d.html'
JS_DIR = Path(__file__).resolve().parent / 'js'

FEMALE_VOICES = {'Vivienne', 'Denise'}
MALE_VOICES = {'Henri', 'Remy'}

DIM_META = {
    'solidarite':    {'label': 'Solidarité',    'color': '#2ecc71',
                      'skin': '#c68642', 'eyeColor': '#3b2f1e', 'hairColor': '#1a1209',
                      'hairStyle': 'braids', 'roughness': 0.55, 'scale': 1.04,
                      'morphPreset': {'jawForward': 0.7, 'cheekPuff': 0.6,
                                      'mouthSmile_L': 0.6, 'mouthSmile_R': 0.6,
                                      'mouthDimple_L': 0.3, 'mouthDimple_R': 0.3,
                                      'browOuterUp_L': 0.45, 'browOuterUp_R': 0.45,
                                      'eyeSquint_L': 0.25, 'eyeSquint_R': 0.25}},
    'empathie':      {'label': 'Empathie',      'color': '#3498db',
                      'skin': '#f5d6ba', 'eyeColor': '#4a7c59', 'hairColor': '#c4873a',
                      'hairStyle': 'curly_long', 'roughness': 0.50, 'scale': 0.92,
                      'morphPreset': {'browInnerUp': 0.8,
                                      'mouthSmile_L': 0.45, 'mouthSmile_R': 0.45,
                                      'mouthDimple_L': 0.25, 'mouthDimple_R': 0.25,
                                      'cheekSquint_L': 0.2, 'cheekSquint_R': 0.2,
                                      'eyeSquint_L': 0.25, 'eyeSquint_R': 0.25}},
    'urgence':       {'label': 'Urgence',       'color': '#e74c3c',
                      'skin': '#8d5524', 'eyeColor': '#2c1810', 'hairColor': '#0a0a0a',
                      'hairStyle': 'buzzcut', 'roughness': 0.60, 'scale': 1.08,
                      'morphPreset': {'jawForward': 0.85, 'browDown_L': 0.5, 'browDown_R': 0.5,
                                      'mouthSmile_L': 0.25, 'mouthSmile_R': 0.25,
                                      'mouthStretch_L': 0.3, 'mouthStretch_R': 0.3,
                                      'eyeSquint_L': 0.2, 'eyeSquint_R': 0.2}},
    'chaleur':       {'label': 'Chaleur',       'color': '#f39c12',
                      'skin': '#e0ac69', 'eyeColor': '#5b4c3a', 'hairColor': '#6b3a1f',
                      'hairStyle': 'flowing', 'roughness': 0.52, 'scale': 0.95,
                      'morphPreset': {'cheekPuff': 0.5, 'mouthSmile_L': 0.65, 'mouthSmile_R': 0.65,
                                      'browInnerUp': 0.3, 'mouthDimple_L': 0.4, 'mouthDimple_R': 0.4,
                                      'cheekSquint_L': 0.3, 'cheekSquint_R': 0.3,
                                      'eyeSquint_L': 0.25, 'eyeSquint_R': 0.25}},
    'tristesse':     {'label': 'Tristesse',     'color': '#9b59b6',
                      'skin': '#f1c27d', 'eyeColor': '#2a4d6e', 'hairColor': '#2c1a0e',
                      'hairStyle': 'ponytail', 'roughness': 0.48, 'scale': 0.96,
                      'morphPreset': {'mouthSmile_L': 0.2, 'mouthSmile_R': 0.2,
                                      'browInnerUp': 0.75, 'mouthClose': 0.2,
                                      'jawOpen': 0.1,
                                      'eyeSquint_L': 0.3, 'eyeSquint_R': 0.3}},
    'espoir':        {'label': 'Espoir',        'color': '#1abc9c',
                      'skin': '#d4a76a', 'eyeColor': '#6b8e5a', 'hairColor': '#0d0d0d',
                      'hairStyle': 'afro', 'roughness': 0.54, 'scale': 1.06,
                      'morphPreset': {'mouthSmile_L': 0.55, 'mouthSmile_R': 0.55,
                                      'browOuterUp_L': 0.55, 'browOuterUp_R': 0.55,
                                      'jawForward': 0.45, 'cheekPuff': 0.35,
                                      'cheekSquint_L': 0.25, 'cheekSquint_R': 0.25,
                                      'eyeSquint_L': 0.2, 'eyeSquint_R': 0.2}},
    'determination': {'label': 'Détermination', 'color': '#e67e22',
                      'skin': '#a0724a', 'eyeColor': '#3c2415', 'hairColor': '#1a0e08',
                      'hairStyle': 'cornrows', 'roughness': 0.58, 'scale': 0.91,
                      'morphPreset': {'browDown_L': 0.6, 'browDown_R': 0.6,
                                      'mouthSmile_L': 0.3, 'mouthSmile_R': 0.3,
                                      'jawForward': 0.8,
                                      'mouthPress_L': 0.35, 'mouthPress_R': 0.35,
                                      'eyeSquint_L': 0.25, 'eyeSquint_R': 0.25}},
    'indignation':   {'label': 'Indignation',   'color': '#c0392b',
                      'skin': '#c8956c', 'eyeColor': '#4a3728', 'hairColor': '#3d2b1a',
                      'hairStyle': 'undercut', 'roughness': 0.56, 'scale': 1.01,
                      'morphPreset': {'browDown_L': 0.4, 'browDown_R': 0.35,
                                      'mouthSmile_L': 0.2, 'mouthSmile_R': 0.2,
                                      'noseSneer_L': 0.35, 'noseSneer_R': 0.35,
                                      'jawForward': 0.3, 'mouthShrugLower': 0.25,
                                      'eyeSquint_L': 0.25, 'eyeSquint_R': 0.25}},
}

DIM_ORDER = ['solidarite', 'empathie', 'urgence', 'chaleur',
             'tristesse', 'espoir', 'determination', 'indignation']

with open(DEMO_DIR / 'messages.json') as f:
    messages = json.load(f)
with open(DEMO_DIR / 'generation_log.json') as f:
    gen_log = json.load(f)

log_map = {r['id']: r for r in gen_log if r['status'] == 'ok'}

LIPSYNC_PATH = DEMO_DIR / 'lipsync_data.json'
lipsync_data = {}
if LIPSYNC_PATH.exists():
    with open(LIPSYNC_PATH) as f:
        lipsync_data = json.load(f)

faces_data = []
audio_elements = []

for dim in DIM_ORDER:
    for m in messages:
        if m['dominant_dim'] == dim and m['id'] in log_map:
            scores = score_dimensions_v2(m['text'])
            params = compute_avatar_params_v2(scores)

            audio_path = log_map[m['id']]['output_path']
            audio_stem = Path(audio_path).stem
            with open(audio_path, 'rb') as af:
                audio_b64 = base64.b64encode(af.read()).decode('utf-8')

            meta = DIM_META[dim]
            voice_name = log_map[m['id']]['voice_name']
            gender = 'F' if voice_name in FEMALE_VOICES else 'M'
            faces_data.append({
                'dim': dim,
                'label': meta['label'],
                'color': meta['color'],
                'skin': meta['skin'],
                'eyeColor': meta['eyeColor'],
                'hairColor': meta['hairColor'],
                'hairStyle': meta['hairStyle'],
                'gender': gender,
                'roughness': meta['roughness'],
                'scaleVar': meta['scale'],
                'face': {
                    'eyebrows': round(params.get('face_eyebrows', 0.0), 3),
                    'mouth':    round(params.get('face_mouth', 0.0), 3),
                    'eyes':     round(params.get('face_eyes', 0.7), 3),
                    'gaze':     round(params.get('face_gaze', 0.5), 3),
                },
                'text': html_mod.escape(m['text']),
                'voice': log_map[m['id']]['voice_name'],
                'audioStem': audio_stem,
                'morphPreset': meta.get('morphPreset', {}),
            })
            audio_elements.append(
                f'<audio id="audio-{dim}" preload="auto">'
                f'<source src="data:audio/mpeg;base64,{audio_b64}" type="audio/mpeg">'
                f'</audio>'
            )
            break

faces_json = json.dumps(faces_data, ensure_ascii=False)
lipsync_json = json.dumps(lipsync_data, ensure_ascii=False)
audio_html = '\n'.join(audio_elements)

with open(MODEL_PATH, 'rb') as mf:
    model_b64 = base64.b64encode(mf.read()).decode('utf-8')

# ─── Read JS modules ───
JS_MODULES = [
    'lipsync.js',   # MOUTH_TARGETS, VISEME_MAP, spectralState, analyzeSpectrum, updateViseme
    'audio.js',     # lerp, audioCtx, analyser, connectAudio
    'eyes.js',      # applyEmotion, makeEyeDiscMaterial
    'hair.js',      # createHair (18 styles)
    'gaze.js',      # webcam tracking, MediaPipe, webcamActive/GazePoint globals
    'setup.js',     # scene, camera, renderer, GLB loading, buildFaces
    'animation.js', # interaction handlers, animate loop, startInteraction
]

js_code_parts = []
for module_name in JS_MODULES:
    module_path = JS_DIR / module_name
    with open(module_path) as jf:
        js_code_parts.append(f'// ══════ {module_name} ══════\n' + jf.read())

js_combined = '\n\n'.join(js_code_parts)

# ─── Assemble HTML ───
html_content = f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>A Face to a Message</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 100%; height: 100%; overflow: hidden; background: #1a1210; }}
canvas {{ display: block; }}

#overlay {{
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  pointer-events: none;
  z-index: 10;
}}

#title {{
  position: fixed;
  top: 24px;
  width: 100%;
  text-align: center;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  font-size: 20px;
  font-weight: 300;
  letter-spacing: 6px;
  text-transform: uppercase;
  color: rgba(255,228,196,0.5);
  z-index: 11;
  pointer-events: none;
  transition: opacity 0.6s;
}}

#subtitle {{
  position: fixed;
  top: 54px;
  width: 100%;
  text-align: center;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  font-size: 11px;
  color: rgba(255,228,196,0.25);
  z-index: 11;
  pointer-events: none;
}}

#textPanel {{
  position: fixed;
  bottom: 0; left: 0; right: 0;
  background: linear-gradient(to top, rgba(26,18,16,0.95) 60%, transparent);
  padding: 60px 40px 32px;
  transform: translateY(100%);
  transition: transform 0.5s cubic-bezier(0.16, 1, 0.3, 1);
  z-index: 20;
  pointer-events: auto;
  max-height: 45vh;
  overflow-y: auto;
}}
#textPanel.visible {{ transform: translateY(0); }}

#textPanel .badge {{
  display: inline-block;
  padding: 5px 16px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
  color: white;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  margin-bottom: 14px;
}}

#textPanel .testimony {{
  font-family: Georgia, 'Times New Roman', serif;
  font-style: italic;
  font-size: 16px;
  line-height: 1.9;
  color: rgba(255,255,255,0.75);
  max-width: 760px;
}}

#textPanel .meta {{
  margin-top: 12px;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  font-size: 11px;
  color: rgba(255,255,255,0.25);
}}

#textPanel .close {{
  position: absolute;
  top: 16px; right: 24px;
  background: none; border: none;
  color: rgba(255,255,255,0.4);
  font-size: 24px;
  cursor: pointer;
  pointer-events: auto;
}}
#textPanel .close:hover {{ color: white; }}

#hint {{
  position: fixed;
  bottom: 20px;
  width: 100%;
  text-align: center;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  font-size: 11px;
  color: rgba(255,255,255,0.15);
  z-index: 11;
  pointer-events: none;
  transition: opacity 0.6s;
}}

#footer {{
  position: fixed;
  bottom: 6px;
  width: 100%;
  text-align: center;
  font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
  font-size: 9px;
  color: rgba(255,255,255,0.08);
  z-index: 11;
  pointer-events: none;
}}
</style>
</head>
<body>

<div id="title">A Face to a Message</div>
<div id="subtitle">Donner un visage aux messages</div>

<div id="textPanel">
  <button class="close" onclick="stopAll()">&times;</button>
  <div class="badge" id="panelBadge"></div>
  <div class="testimony" id="panelText"></div>
  <div class="meta" id="panelMeta"></div>
</div>

<div id="hint">Cliquez sur un visage</div>
<div id="footer">T&eacute;l&eacute;com Paris &middot; Mus&eacute;e de l&#39;immigration</div>

<button id="webcamBtn" style="position:fixed;bottom:50px;right:20px;z-index:100;background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.2);color:white;padding:8px 16px;border-radius:8px;cursor:pointer;font-size:12px;font-family:'Segoe UI',sans-serif;backdrop-filter:blur(8px);transition:all 0.3s">Activer webcam</button>
<video id="webcamVideo" autoplay playsinline muted style="display:none"></video>
<canvas id="webcamCanvas" style="display:none"></canvas>
<div id="webcamPreview" style="position:fixed;bottom:90px;right:20px;width:160px;height:120px;border-radius:10px;overflow:hidden;border:2px solid rgba(255,255,255,0.15);display:none;z-index:100">
  <canvas id="previewCanvas" width="160" height="120" style="width:100%;height:100%"></canvas>
  <div id="webcamStatus" style="position:absolute;top:4px;left:8px;font-size:9px;color:#4ade80;font-family:'Segoe UI',sans-serif;text-shadow:0 1px 3px black"></div>
</div>

<div id="dwellRing" style="position:fixed;pointer-events:none;z-index:90;display:none;transform:translate(-50%,-50%)">
  <svg width="120" height="120" viewBox="0 0 120 120">
    <circle cx="60" cy="60" r="52" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="4"/>
    <circle id="dwellArc" cx="60" cy="60" r="52" fill="none" stroke="#4ade80" stroke-width="4"
      stroke-linecap="round" stroke-dasharray="327" stroke-dashoffset="327"
      transform="rotate(-90 60 60)" style="transition:stroke-dashoffset 0.1s linear"/>
  </svg>
  <div id="dwellLabel" style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);color:white;font-size:13px;font-family:'Segoe UI',sans-serif;text-shadow:0 2px 6px black;white-space:nowrap"></div>
</div>

{audio_html}

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/js/loaders/GLTFLoader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils/camera_utils.js" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/face_mesh.js" crossorigin="anonymous"></script>
<script>
"use strict";

// ─── Injected data ───
const FACES = {faces_json};
const MODEL_B64 = "{model_b64}";
const LIPSYNC = {lipsync_json};

// ─── Layout constants ───
const COLS = 4, ROWS = 2;
const SPACING_X = 3.2, SPACING_Y = 3.6;
const OFFSET_X = -(COLS - 1) * SPACING_X / 2;
const OFFSET_Y = (ROWS - 1) * SPACING_Y / 2 - 0.3;

// ─── Feature modules ───
{js_combined}

// ─── Bootstrap ───
buildFaces(startInteraction);
</script>
</body>
</html>'''

with open(OUT_PATH, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f'3D Wall generated: {OUT_PATH}')
print(f'  {len(faces_data)} faces')
print(f'  {len(JS_MODULES)} JS modules assembled')
print(f'  File size: {os.path.getsize(OUT_PATH)/1024:.0f} KB')
