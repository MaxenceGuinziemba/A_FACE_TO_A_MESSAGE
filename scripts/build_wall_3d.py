"""Generate the Three.js 3D face wall — 8 realistic faces with lip sync.

Uses a GLB model (FaceCap) with 52 ARKit morph targets for realistic
facial animation, lip sync via Web Audio API, and eye gaze tracking.
Grid: 2 rows × 4 columns. Click a face to hear the testimony.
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
MODEL_PATH = Path('data/models/facecap.glb')
OUT_PATH = DEMO_DIR / 'wall_3d.html'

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

const FACES = {faces_json};
const MODEL_B64 = "{model_b64}";
const LIPSYNC = {lipsync_json};

// Available hair styles (16): flowing, afro, buzzcut, braids, straight, bun, bob, dreads,
//   mohawk, curly_short, ponytail, cornrows, pixie, faux_hawk, twists, undercut, curly_long, spiky
// Hair color palette: black (#0a0a0a), dark_brown (#1a0e08), brown (#3b2314), auburn (#6b3a1f),
//   chestnut (#5c3a1e), caramel (#c4873a), blonde (#c4a44a), dark_blonde (#8b6914),
//   ginger (#a0522d), silver (#8a8a8a), platinum (#d4cfc4)

// ─── Spectral lip sync: frequency bands → morph targets ───
const MOUTH_TARGETS = ['jawOpen','mouthOpen','mouthClose','mouthFunnel','mouthPucker',
  'mouthStretch_L','mouthStretch_R','mouthPress_L','mouthPress_R',
  'mouthShrugUpper','mouthShrugLower','mouthRollLower','mouthSmile_L','mouthSmile_R'];

// Smoothed spectral band values (persist across frames)
const spectralState = {{
  energy: 0, low: 0, mid: 0, high: 0, sibilant: 0,
  prevEnergy: 0, energyDelta: 0,
  jawOpen: 0, mouthOpen: 0, mouthClose: 0, funnel: 0, pucker: 0, stretch: 0,
  press: 0, shrugUp: 0, rollLow: 0,
}};

function analyzeSpectrum() {{
  if (!analyser) return spectralState;
  analyser.getByteFrequencyData(freqData);

  const nyquist = audioCtx.sampleRate / 2;
  const binHz = nyquist / freqData.length;

  // Extract energy in frequency bands
  function bandEnergy(loHz, hiHz) {{
    const loBin = Math.max(1, Math.floor(loHz / binHz));
    const hiBin = Math.min(freqData.length - 1, Math.ceil(hiHz / binHz));
    let sum = 0;
    for (let i = loBin; i <= hiBin; i++) sum += freqData[i];
    return sum / ((hiBin - loBin + 1) * 255);
  }}

  // Raw band energies
  const rawEnergy = bandEnergy(80, 5000);
  const rawLow = bandEnergy(200, 800);     // F1: jaw opening, vowel height
  const rawMid = bandEnergy(800, 2500);     // F2: front/back, lip rounding
  const rawHigh = bandEnergy(2500, 5000);   // consonant energy, sibilants
  const rawSibilant = bandEnergy(4000, 8000); // S, SH, F sounds

  // Smooth with different time constants per band
  const s = spectralState;
  s.energy = lerp(s.energy, Math.min(1, rawEnergy * 2.5), 0.3);
  s.low = lerp(s.low, Math.min(1, rawLow * 2.8), 0.25);
  s.mid = lerp(s.mid, Math.min(1, rawMid * 3.0), 0.28);
  s.high = lerp(s.high, Math.min(1, rawHigh * 3.5), 0.22);
  s.sibilant = lerp(s.sibilant, Math.min(1, rawSibilant * 4.0), 0.2);

  // Detect energy transients (plosives B/P/M cause sudden dips then bursts)
  s.energyDelta = s.energy - s.prevEnergy;
  s.prevEnergy = s.energy;

  // Phonetic ratios determine mouth SHAPE, not just open/close
  const midRatio = s.mid / (s.low + 0.001);   // high = front vowel, low = back vowel
  const highRatio = s.high / (s.energy + 0.001); // high = consonant-heavy
  const lowDominant = s.low / (s.energy + 0.001); // high = open vowel

  // Plosive detection: energy drops sharply then rebounds (M, B, P, T, D)
  const isPlosive = s.energyDelta < -0.08 || (s.energy > 0.1 && s.energy < 0.25 && highRatio > 0.5);

  // Jaw + mouth opening: only for vowels (low-frequency dominant)
  // Consonants and plosives should NOT open the jaw
  const vowelness = Math.max(0, lowDominant - 0.3) * 2;
  s.jawOpen = lerp(s.jawOpen, isPlosive ? 0 : s.low * 0.3 * vowelness, 0.35);
  s.mouthOpen = lerp(s.mouthOpen, isPlosive ? 0 : s.low * 0.22 * vowelness, 0.3);

  // Mouth CLOSE: plosives (B/P/M) and low-energy consonants
  s.mouthClose = lerp(s.mouthClose, isPlosive ? 0.5 : (s.energy > 0.05 && highRatio > 0.6 ? 0.25 : 0), 0.3);

  // Lip rounding (OU, O, U): low F2/F1 ratio = back vowel → funnel + pucker
  const isRounded = midRatio < 0.9 && s.energy > 0.15;
  s.funnel = lerp(s.funnel, isRounded ? (1 - midRatio) * s.energy * 0.7 : 0, 0.25);
  s.pucker = lerp(s.pucker, isRounded ? (1 - midRatio) * s.energy * 0.5 : 0, 0.22);

  // Lip stretch (I, É, E): high F2/F1 ratio = front vowel → stretch wide
  const isStretched = midRatio > 1.2 && s.energy > 0.15;
  s.stretch = lerp(s.stretch, isStretched ? (midRatio - 1) * s.energy * 0.5 : 0, 0.25);

  // Fricatives/sibilants (S, CH, F, V): barely open, lip tension
  s.press = lerp(s.press, s.sibilant * 0.5, 0.2);
  s.shrugUp = lerp(s.shrugUp, s.high * 0.35, 0.22);
  s.rollLow = lerp(s.rollLow, s.sibilant * 0.3, 0.2);

  return s;
}}

// ─── Scene ───
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(0, 0, 14);

const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false }});
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setClearColor(0x1a1210, 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.5;
document.body.appendChild(renderer.domElement);

// ─── Warm, welcoming lighting ───
scene.add(new THREE.AmbientLight(0x3d2e28, 1.0));
const keyLight = new THREE.DirectionalLight(0xffe8d0, 0.8);
keyLight.position.set(2, 4, 6);
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x8b6b4a, 0.4);
fillLight.position.set(-3, 1, 4);
scene.add(fillLight);
const rimLight = new THREE.DirectionalLight(0x6b4a3a, 0.25);
rimLight.position.set(0, -2, -3);
scene.add(rimLight);

// ─── Layout ───
const COLS = 4, ROWS = 2;
const SPACING_X = 3.2, SPACING_Y = 3.6;
const OFFSET_X = -(COLS - 1) * SPACING_X / 2;
const OFFSET_Y = (ROWS - 1) * SPACING_Y / 2 - 0.3;

const faceGroups = [];
const faceLights = [];
const faceMeshes = [];
const hoverTargets = [];
const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2(0, 0);
const mouseWorld = new THREE.Vector3(0, 0, 0);
let webcamActive = false;
let webcamFaceX = 0, webcamFaceY = 0;
let webcamGazeX = 0, webcamGazeY = 0;
let webcamHeadYaw = 0, webcamHeadPitch = 0;
let webcamDepth = 1.0;
let webcamGazePointX = 0, webcamGazePointY = 0;

(function initWebcam() {{
  const btn = document.getElementById('webcamBtn');
  const video = document.getElementById('webcamVideo');
  const preview = document.getElementById('webcamPreview');
  const previewCanvas = document.getElementById('previewCanvas');
  const previewCtx = previewCanvas.getContext('2d');
  const statusEl = document.getElementById('webcamStatus');
  let faceMesh = null;
  let mpCamera = null;

  const sm = {{
    faceX: 0, faceY: 0,
    gazeX: 0, gazeY: 0,
    headYaw: 0, headPitch: 0,
    depth: 1.0,
    gazePointX: 0, gazePointY: 0
  }};

  function estimateHeadPose(lm) {{
    const noseTip = lm[1];
    const chin = lm[152];
    const foreheadL = lm[21];
    const foreheadR = lm[251];
    const leftEyeOuter = lm[33];
    const rightEyeOuter = lm[263];

    const faceCenterX = (foreheadL.x + foreheadR.x) / 2;
    const faceCenterY = (foreheadL.y + chin.y * 0.3 + foreheadR.y) / 2;
    const faceW = Math.abs(rightEyeOuter.x - leftEyeOuter.x);
    const faceH = Math.abs(chin.y - ((foreheadL.y + foreheadR.y) / 2));

    let yaw = 0, pitch = 0;
    if (faceW > 0.01) {{
      const noseOffX = (noseTip.x - faceCenterX) / faceW;
      yaw = -Math.asin(Math.max(-1, Math.min(1, noseOffX * 2.5)));
    }}
    if (faceH > 0.01) {{
      const verticalCenter = (foreheadL.y + foreheadR.y) / 2 + faceH * 0.38;
      const noseOffY = (noseTip.y - verticalCenter) / faceH;
      pitch = -Math.asin(Math.max(-1, Math.min(1, noseOffY * 2.0)));
    }}

    const ipd = Math.sqrt(
      Math.pow(rightEyeOuter.x - leftEyeOuter.x, 2) +
      Math.pow(rightEyeOuter.y - leftEyeOuter.y, 2)
    );
    const refIPD = 0.12;
    const depth = Math.max(0.3, Math.min(3.0, refIPD / Math.max(ipd, 0.01)));

    return {{ yaw: yaw, pitch: pitch, depth: depth, cx: faceCenterX, cy: faceCenterY }};
  }}

  function estimateIrisGaze(lm) {{
    const L_IRIS = [468, 469, 470, 471, 472];
    const R_IRIS = [473, 474, 475, 476, 477];
    const L_EYE_H = [33, 133];
    const L_EYE_V = [159, 145];
    const R_EYE_H = [362, 263];
    const R_EYE_V = [386, 374];

    function eyeGaze(irisIds, hIds, vIds) {{
      let icx = 0, icy = 0;
      for (let j = 0; j < irisIds.length; j++) {{
        icx += lm[irisIds[j]].x;
        icy += lm[irisIds[j]].y;
      }}
      icx /= irisIds.length;
      icy /= irisIds.length;

      const ecx = (lm[hIds[0]].x + lm[hIds[1]].x) / 2;
      const ecy = (lm[vIds[0]].y + lm[vIds[1]].y) / 2;
      const ew = Math.abs(lm[hIds[1]].x - lm[hIds[0]].x);
      const eh = Math.abs(lm[vIds[1]].y - lm[vIds[0]].y);

      if (ew < 0.005 || eh < 0.005) return {{ x: 0, y: 0, open: 0 }};

      const gx = (icx - ecx) / (ew * 0.45);
      const gy = (icy - ecy) / (eh * 0.55);
      const openness = eh / ew;
      return {{ x: gx, y: gy, open: openness }};
    }}

    const left = eyeGaze(L_IRIS, L_EYE_H, L_EYE_V);
    const right = eyeGaze(R_IRIS, R_EYE_H, R_EYE_V);

    const avgOpen = (left.open + right.open) / 2;
    const wL = left.open > 0.15 ? 1 : 0;
    const wR = right.open > 0.15 ? 1 : 0;
    const wTotal = wL + wR;
    if (wTotal === 0) return {{ x: 0, y: 0 }};

    return {{
      x: -((left.x * wL + right.x * wR) / wTotal),
      y: -((left.y * wL + right.y * wR) / wTotal)
    }};
  }}

  btn.addEventListener('click', async () => {{
    if (webcamActive) {{
      webcamActive = false;
      if (mpCamera) mpCamera.stop();
      video.srcObject && video.srcObject.getTracks().forEach(t => t.stop());
      video.srcObject = null;
      preview.style.display = 'none';
      btn.textContent = 'Activer webcam';
      btn.style.borderColor = 'rgba(255,255,255,0.2)';
      return;
    }}
    try {{
      statusEl.textContent = 'Chargement...';
      statusEl.style.color = '#fbbf24';
      preview.style.display = 'block';
      btn.textContent = 'Chargement...';
      btn.style.borderColor = '#fbbf24';

      faceMesh = new FaceMesh({{
        locateFile: (file) => {{
          return 'https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/' + file;
        }}
      }});
      faceMesh.setOptions({{
        maxNumFaces: 1,
        refineLandmarks: true,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5
      }});

      faceMesh.onResults((results) => {{
        previewCtx.clearRect(0, 0, 160, 120);
        previewCtx.drawImage(results.image, 0, 0, 160, 120);

        if (results.multiFaceLandmarks && results.multiFaceLandmarks.length > 0) {{
          const lm = results.multiFaceLandmarks[0];

          const head = estimateHeadPose(lm);
          const iris = estimateIrisGaze(lm);

          const alpha = 0.35;
          sm.faceX = sm.faceX * (1 - alpha) + (-(head.cx * 2 - 1)) * alpha;
          sm.faceY = sm.faceY * (1 - alpha) + (-(head.cy * 2 - 1)) * alpha;
          sm.headYaw = sm.headYaw * 0.6 + head.yaw * 0.4;
          sm.headPitch = sm.headPitch * 0.6 + head.pitch * 0.4;
          sm.depth = sm.depth * 0.8 + head.depth * 0.2;
          sm.gazeX = sm.gazeX * 0.4 + iris.x * 0.6;
          sm.gazeY = sm.gazeY * 0.4 + iris.y * 0.6;

          const headGazeX = Math.sin(sm.headYaw);
          const headGazeY = Math.sin(sm.headPitch);
          const combinedGazeX = headGazeX * 0.65 + sm.gazeX * 0.35;
          const combinedGazeY = headGazeY * 0.65 + sm.gazeY * 0.35;

          const wallW = (COLS - 1) * SPACING_X;
          const wallH = (ROWS - 1) * SPACING_Y;
          const gazeRayX = sm.faceX * wallW * 0.5 + combinedGazeX * wallW * 0.8;
          const gazeRayY = sm.faceY * wallH * 0.4 + combinedGazeY * wallH * 0.6;

          sm.gazePointX = sm.gazePointX * 0.5 + gazeRayX * 0.5;
          sm.gazePointY = sm.gazePointY * 0.5 + gazeRayY * 0.5;

          webcamFaceX = sm.faceX;
          webcamFaceY = sm.faceY;
          webcamGazeX = sm.gazeX;
          webcamGazeY = sm.gazeY;
          webcamHeadYaw = sm.headYaw;
          webcamHeadPitch = sm.headPitch;
          webcamDepth = sm.depth;
          webcamGazePointX = sm.gazePointX;
          webcamGazePointY = sm.gazePointY;

          statusEl.textContent = 'Tracking OK';
          statusEl.style.color = '#4ade80';

          const nx = (1 - head.cx) * 160;
          const ny = head.cy * 120;
          previewCtx.strokeStyle = '#4ade80';
          previewCtx.lineWidth = 2;
          previewCtx.beginPath();
          previewCtx.arc(nx, ny, 6, 0, Math.PI * 2);
          previewCtx.stroke();

          const irisLc = lm[468];
          const irisRc = lm[473];
          previewCtx.fillStyle = '#3b82f6';
          previewCtx.beginPath(); previewCtx.arc((1-irisLc.x)*160, irisLc.y*120, 3, 0, Math.PI*2); previewCtx.fill();
          previewCtx.beginPath(); previewCtx.arc((1-irisRc.x)*160, irisRc.y*120, 3, 0, Math.PI*2); previewCtx.fill();

          const gpx = (1 - (sm.gazePointX / wallW + 0.5)) * 160;
          const gpy = (0.5 - sm.gazePointY / wallH) * 120;
          previewCtx.fillStyle = '#f43f5e';
          previewCtx.beginPath(); previewCtx.arc(
            Math.max(2, Math.min(158, gpx)),
            Math.max(2, Math.min(118, gpy)),
            4, 0, Math.PI * 2
          ); previewCtx.fill();

        }} else {{
          statusEl.textContent = 'Pas de visage';
          statusEl.style.color = '#ef4444';
          webcamFaceX *= 0.95;
          webcamFaceY *= 0.95;
          webcamGazeX *= 0.9;
          webcamGazeY *= 0.9;
          webcamGazePointX *= 0.95;
          webcamGazePointY *= 0.95;
        }}
      }});

      await faceMesh.initialize();

      mpCamera = new Camera(video, {{
        onFrame: async () => {{
          if (webcamActive) await faceMesh.send({{ image: video }});
        }},
        width: 320,
        height: 240
      }});
      await mpCamera.start();
      webcamActive = true;
      btn.textContent = 'Couper webcam';
      btn.style.borderColor = '#4ade80';
    }} catch(e) {{
      btn.textContent = 'Erreur webcam';
      btn.style.borderColor = '#ef4444';
      console.error('Webcam/FaceMesh error:', e);
    }}
  }});
}})();

function lerp(a, b, t) {{ return a + (b - a) * t; }}

// ─── Web Audio lip sync ───
let audioCtx = null;
let analyser = null;
let freqData = null;
let activeSource = null;

function initAudio() {{
  if (audioCtx) return;
  audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = 1024;
  analyser.smoothingTimeConstant = 0.3;
  freqData = new Uint8Array(analyser.frequencyBinCount);
  analyser.connect(audioCtx.destination);
}}

function connectAudio(audioEl) {{
  initAudio();
  if (activeSource) {{
    try {{ activeSource.disconnect(); }} catch(e) {{}}
  }}
  if (!audioEl._sourceNode) {{
    audioEl._sourceNode = audioCtx.createMediaElementSource(audioEl);
  }}
  audioEl._sourceNode.connect(analyser);
  activeSource = audioEl._sourceNode;
}}

function getAmplitude() {{
  return spectralState.energy;
}}

// ─── Apply emotion to morph targets ───
function applyEmotion(mesh, fp, restingInfluences) {{
  const d = mesh.morphTargetDictionary;
  if (!d) return;

  const r = new Float32Array(mesh.morphTargetInfluences.length);

  if (fp.eyebrows > 0) {{
    if (d['browOuterUp_L'] !== undefined) r[d['browOuterUp_L']] = fp.eyebrows * 0.6;
    if (d['browOuterUp_R'] !== undefined) r[d['browOuterUp_R']] = fp.eyebrows * 0.6;
  }} else {{
    if (d['browDown_L'] !== undefined) r[d['browDown_L']] = -fp.eyebrows * 0.5;
    if (d['browDown_R'] !== undefined) r[d['browDown_R']] = -fp.eyebrows * 0.5;
    if (d['browInnerUp'] !== undefined) r[d['browInnerUp']] = -fp.eyebrows * 0.3;
  }}

  if (fp.mouth > 0) {{
    if (d['mouthSmile_L'] !== undefined) r[d['mouthSmile_L']] = fp.mouth * 0.5;
    if (d['mouthSmile_R'] !== undefined) r[d['mouthSmile_R']] = fp.mouth * 0.5;
  }} else {{
    if (d['mouthFrown_L'] !== undefined) r[d['mouthFrown_L']] = -fp.mouth * 0.5;
    if (d['mouthFrown_R'] !== undefined) r[d['mouthFrown_R']] = -fp.mouth * 0.5;
  }}

  if (fp.eyes < 0.3) {{
    if (d['eyeSquint_L'] !== undefined) r[d['eyeSquint_L']] = (0.3 - fp.eyes) * 0.8;
    if (d['eyeSquint_R'] !== undefined) r[d['eyeSquint_R']] = (0.3 - fp.eyes) * 0.8;
  }} else if (fp.eyes > 0.5) {{
    if (d['eyeWide_L'] !== undefined) r[d['eyeWide_L']] = (fp.eyes - 0.5) * 1.5;
    if (d['eyeWide_R'] !== undefined) r[d['eyeWide_R']] = (fp.eyes - 0.5) * 1.5;
  }}

  for (let i = 0; i < r.length; i++) restingInfluences[i] = r[i];
}}

// ─── Eye disc material (flat circle with sclera + iris + pupil) ───
function makeEyeDiscMaterial(irisColorHex, skinColorHex) {{
  const irisCol = new THREE.Color(irisColorHex);
  const skinCol = new THREE.Color(skinColorHex || '#c68642');
  return new THREE.ShaderMaterial({{
    uniforms: {{
      irisColor: {{ value: irisCol }},
      gazeOffset: {{ value: new THREE.Vector2(0, 0) }},
      skinColor: {{ value: skinCol }},
    }},
    transparent: true,
    side: THREE.DoubleSide,
    vertexShader: `
      varying vec2 vUv;
      void main() {{
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }}
    `,
    fragmentShader: `
      uniform vec3 irisColor;
      uniform vec2 gazeOffset;
      uniform vec3 skinColor;
      varying vec2 vUv;

      void main() {{
        vec2 center = vec2(0.5) + gazeOffset * 0.15;
        vec2 uv = vUv - center;
        float dist = length(uv);

        // Outer edge: soft fade
        float outerAlpha = smoothstep(0.50, 0.42, dist);
        if (outerAlpha < 0.01) discard;

        // Sclera — blanc pur partout
        vec3 col = vec3(1.0);
        // Pas de blend vers la couleur peau — tout blanc

        // Iris (taille naturelle)
        float irisMask = smoothstep(0.24, 0.20, dist);
        vec3 irisCol = mix(irisColor * 0.3, irisColor * 1.3, smoothstep(0.22, 0.08, dist));
        col = mix(col, irisCol, irisMask);

        // Limbal ring
        float limbal = smoothstep(0.24, 0.22, dist) * smoothstep(0.19, 0.21, dist);
        col = mix(col, irisColor * 0.15, limbal * 0.7);

        // Pupil
        float pupilMask = smoothstep(0.09, 0.06, dist);
        col = mix(col, vec3(0.02), pupilMask);

        // Specular highlight
        float spec = smoothstep(0.035, 0.0, length(uv - vec2(0.05, 0.05)));
        col = mix(col, vec3(1.0), spec * 0.35);

        // Subtle shading
        col *= 0.9 + 0.1 * (1.0 - dist * 2.0);

        gl_FragColor = vec4(col, outerAlpha);
      }}
    `,
  }});
}}

// ─── Procedural hair (8 unique styles) ───
function createHair(style, hairColorHex, emotionColor) {{
  const g = new THREE.Group();
  const hc = new THREE.Color(hairColorHex);
  const hl = hc.clone().lerp(new THREE.Color(emotionColor), 0.1);
  const dk = hc.clone().multiplyScalar(0.7);

  const mat  = new THREE.MeshStandardMaterial({{ color: hc, roughness: 0.78, metalness: 0.03, depthWrite: true }});
  const matH = new THREE.MeshStandardMaterial({{ color: hl, roughness: 0.72, metalness: 0.03, depthWrite: true }});
  const matD = new THREE.MeshStandardMaterial({{ color: dk, roughness: 0.82, metalness: 0.02, depthWrite: true }});

  // yFloor: strands cannot go below this y in hair-local space
  // prevents hair from clipping through the face
  const yFloor = 0.0;

  function tube(points, radius, segs) {{
    const clamped = points.map(p => [p[0], Math.max(p[1], yFloor), p[2]]);
    const curve = new THREE.CatmullRomCurve3(clamped.map(p => new THREE.Vector3(...p)));
    return new THREE.TubeGeometry(curve, segs || 12, radius, 8, false);
  }}

  function addMesh(geo, material, pos, rot, scl) {{
    const m = new THREE.Mesh(geo, material);
    if (pos) m.position.set(pos[0], Math.max(pos[1], yFloor), pos[2]);
    if (rot) m.rotation.set(...rot);
    if (scl) m.scale.set(...scl);
    m.renderOrder = 1;
    g.add(m);
    return m;
  }}

  // Shared skull cap (base for most styles)
  function addCap(r, cutoff, yOff) {{
    const geo = new THREE.SphereGeometry(r || 1.06, 24, 16, 0, Math.PI*2, 0, cutoff || Math.PI*0.52);
    addMesh(geo, mat, [0, yOff || 0.12, -0.03]);
  }}

  if (style === 'flowing') {{
    // ── Long wavy flowing hair (strands fall to sides and back, not face) ──
    addCap(1.1, Math.PI*0.42, 0.15);
    for (let i = 0; i < 14; i++) {{
      const angle = (i / 14) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.85 + Math.random() * 0.2;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const len = 1.5 + Math.random() * 1.0;
      const wavAmp = 0.1 + Math.random() * 0.12;
      const wavFreq = 2 + Math.random() * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.1) {{
        pts.push([
          sx * (1 + t * 0.1) + Math.sin(t * wavFreq * Math.PI) * wavAmp,
          0.2 - t * len,
          sz - t * 0.2 + Math.cos(t * wavFreq * Math.PI) * wavAmp * 0.3
        ]);
      }}
      addMesh(tube(pts, 0.06 + Math.random() * 0.05, 16), i % 3 === 0 ? matH : mat);
    }}
    addMesh(new THREE.SphereGeometry(0.8, 12, 10), mat, [0, -0.2, -0.7], null, [1.2, 1.0, 0.9]);

  }} else if (style === 'afro') {{
    // ── Big voluminous afro (centered above head, not covering face) ──
    addMesh(new THREE.IcosahedronGeometry(1.35, 2), mat, [0, 0.5, -0.2]);
    addMesh(new THREE.IcosahedronGeometry(1.4, 1), matH, [0, 0.55, -0.25], null, [1.0, 0.95, 1.0]);
    addMesh(new THREE.IcosahedronGeometry(1.2, 2), matD, [0, 0.4, -0.15], null, [1.05, 1.05, 1.0]);
    for (let i = 0; i < 10; i++) {{
      const a = (i / 10) * Math.PI * 1.5 + Math.PI * 0.25;
      const r = 1.15 + Math.random() * 0.15;
      addMesh(new THREE.SphereGeometry(0.25 + Math.random() * 0.15, 8, 6), i % 2 === 0 ? mat : matH,
        [Math.sin(a) * r, 0.5 + Math.random() * 0.3, -Math.abs(Math.cos(a)) * r * 0.6 - 0.1]);
    }}

  }} else if (style === 'buzzcut') {{
    // ── Ultra-short buzz cut (masculine) ──
    // Tight cap barely above skull
    const capGeo = new THREE.SphereGeometry(1.04, 32, 20, 0, Math.PI*2, 0, Math.PI*0.5);
    addMesh(capGeo, mat, [0, 0.1, -0.02]);
    // Subtle texture bumps on top
    for (let i = 0; i < 20; i++) {{
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.4;
      const r = 1.05;
      const bx = r * Math.sin(phi) * Math.cos(a);
      const by = r * Math.cos(phi) + 0.1;
      const bz = r * Math.sin(phi) * Math.sin(a) - 0.02;
      const bump = new THREE.SphereGeometry(0.04 + Math.random() * 0.03, 4, 4);
      addMesh(bump, matD, [bx, by, bz]);
    }}
    // Hairline edges (very thin strips on sides)
    for (const s of [-1, 1]) {{
      addMesh(new THREE.BoxGeometry(0.06, 0.4, 0.4), matD, [s * 0.98, 0.0, -0.15]);
    }}

  }} else if (style === 'braids') {{
    // ── Box braids (fall to sides and back only) ──
    addCap(1.08, Math.PI*0.45, 0.18);
    const braidStarts = [
      [-0.8, 0.3, 0.0], [-0.9, 0.2, -0.3], [-0.7, 0.1, -0.6],
      [0.8, 0.3, 0.0], [0.9, 0.2, -0.3], [0.7, 0.1, -0.6],
      [-0.4, 0.4, -0.5], [0, 0.45, -0.6], [0.4, 0.4, -0.5],
      [-0.5, 0.15, -0.75], [0, 0.2, -0.8], [0.5, 0.15, -0.75],
      [-0.3, 0.5, -0.2], [0.3, 0.5, -0.2],
    ];
    for (let b = 0; b < braidStarts.length; b++) {{
      const [bx, by, bz] = braidStarts[b];
      const braidLen = 1.6 + Math.random() * 0.8;
      const twist = 3 + Math.random() * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {{
        const wobble = 0.05 * Math.sin(t * twist * Math.PI);
        pts.push([
          bx * (1 + t * 0.1) + wobble,
          by - t * braidLen,
          bz - t * 0.2 + wobble * 0.3
        ]);
      }}
      addMesh(tube(pts, 0.065, 18), b % 3 === 0 ? matH : (b % 3 === 1 ? mat : matD));
      if (Math.random() > 0.5) {{
        const tip = pts[pts.length - 1];
        const beadMat = new THREE.MeshStandardMaterial({{ color: new THREE.Color(emotionColor), roughness: 0.3, metalness: 0.4 }});
        addMesh(new THREE.SphereGeometry(0.05, 6, 6), beadMat, tip);
      }}
    }}

  }} else if (style === 'straight') {{
    // ── Long straight hair with side part (sides + back only) ──
    addCap(1.08, Math.PI*0.42, 0.15);
    for (let i = 0; i < 18; i++) {{
      const angle = (i / 18) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.9;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const sideFactor = sx > -0.2 ? 1.3 : 1.0;
      const len = (1.6 + Math.random() * 0.4) * sideFactor;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.1) {{
        pts.push([
          sx * (1 + t * 0.05),
          0.2 - t * len,
          sz - t * 0.1
        ]);
      }}
      addMesh(tube(pts, 0.055 + Math.random() * 0.03, 14), i % 4 === 0 ? matH : mat);
    }}
    addMesh(new THREE.SphereGeometry(1.1, 16, 10, 0, Math.PI*2, 0, Math.PI*0.48),
      matH, [0, 0.18, -0.1], null, [1.0, 1.0, 1.05]);

  }} else if (style === 'bun') {{
    // ── High bun / chignon ──
    addCap(1.06, Math.PI*0.40, 0.12);
    for (let i = 0; i < 10; i++) {{
      const angle = (i / 10) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.7;
      const pts = [
        [Math.sin(angle) * r, 0.1, -Math.abs(Math.cos(angle)) * r * 0.5],
        [Math.sin(angle) * r * 0.4, 0.7, -0.3],
        [0, 1.1, -0.35],
      ];
      addMesh(tube(pts, 0.05, 10), i % 2 === 0 ? mat : matD);
    }}
    addMesh(new THREE.TorusGeometry(0.28, 0.15, 12, 16), mat, [0, 1.2, -0.35], [Math.PI*0.3, 0, 0]);
    addMesh(new THREE.SphereGeometry(0.25, 12, 10), matH, [0, 1.25, -0.38]);
    for (const s of [-1, 1]) {{
      const pts = [
        [s * 0.75, 0.3, 0.1],
        [s * 0.82, -0.1, 0.0],
        [s * 0.75, -0.4, -0.05],
      ];
      addMesh(tube(pts, 0.025, 8), matH);
    }}

  }} else if (style === 'bob') {{
    // ── Structured bob cut (sides + back, short bangs stay above eyes) ──
    addCap(1.1, Math.PI*0.42, 0.15);
    for (let i = 0; i < 20; i++) {{
      const angle = (i / 20) * Math.PI * 1.7 + Math.PI * 0.15;
      const r = 0.9;
      const sx = Math.sin(angle) * r;
      const sz = -Math.abs(Math.cos(angle)) * r;
      const len = 0.9 + Math.abs(sz) * 0.3;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.12) {{
        const curl = t > 0.7 ? (t - 0.7) * 1.2 : 0;
        pts.push([
          sx * (1 - curl * 0.2),
          0.2 - t * len,
          sz - t * 0.05 + curl * 0.1
        ]);
      }}
      addMesh(tube(pts, 0.05, 10), i % 3 === 0 ? matH : mat);
    }}
    // Short bangs (stay above eyebrow level, z clamped forward but high)
    for (let i = 0; i < 6; i++) {{
      const bx = -0.4 + (i / 5) * 0.8;
      const pts = [
        [bx, 0.6, 0.4],
        [bx + 0.03, 0.45, 0.5],
        [bx + 0.05, 0.35, 0.48],
      ];
      addMesh(tube(pts, 0.04, 8), i % 2 === 0 ? mat : matH);
    }}

  }} else if (style === 'dreads') {{
    // ── Dreadlocks (fall to sides + back) ──
    addCap(1.06, Math.PI*0.45, 0.14);
    const lockRoots = [];
    for (let i = 0; i < 16; i++) {{
      const a = (i / 16) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.85 + Math.random() * 0.15;
      lockRoots.push([Math.sin(a) * r, 0.2 + Math.random() * 0.2, -Math.abs(Math.cos(a)) * r * 0.6]);
    }}
    for (let i = 0; i < lockRoots.length; i++) {{
      const [lx, ly, lz] = lockRoots[i];
      const len = 1.4 + Math.random() * 1.2;
      const thickness = 0.07 + Math.random() * 0.04;
      const twistAmp = 0.08 + Math.random() * 0.08;
      const twistFreq = 2 + Math.random() * 3;
      const gravity = 0.15 + Math.random() * 0.2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.07) {{
        pts.push([
          lx * (1 - t * gravity) + Math.sin(t * twistFreq * Math.PI * 2) * twistAmp,
          ly - t * len,
          lz * (1 - t * gravity * 0.5) + Math.cos(t * twistFreq * Math.PI * 2) * twistAmp * 0.7
        ]);
      }}
      addMesh(tube(pts, thickness, 20), i % 3 === 0 ? matH : (i % 3 === 1 ? mat : matD));
    }}

  }} else if (style === 'mohawk') {{
    // ── Mohawk: shaved sides, tall central ridge ──
    // Shaved sides
    for (const s of [-1, 1]) {{
      const sideGeo = new THREE.SphereGeometry(1.03, 16, 10,
        s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.5);
      addMesh(sideGeo, matD, [0, 0.1, -0.02], null, [1, 1, 1]);
    }}
    // Central ridge — multiple overlapping spikes
    for (let i = 0; i < 12; i++) {{
      const z = -0.6 + (i / 11) * 1.3;
      const height = 0.4 + Math.sin((i / 11) * Math.PI) * 0.5;
      const pts = [
        [0, 0.3, z],
        [0, 0.3 + height * 0.5, z - 0.05],
        [0, 0.3 + height, z - 0.1],
      ];
      addMesh(tube(pts, 0.12 - i * 0.003, 8), i % 2 === 0 ? mat : matH);
    }}

  }} else if (style === 'curly_short') {{
    // ── Short curly hair ──
    addCap(1.07, Math.PI*0.40, 0.13);
    // Tight curls as small torus knots scattered on the scalp
    for (let i = 0; i < 35; i++) {{
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.45;
      const r = 1.08;
      const cx = r * Math.sin(phi) * Math.cos(a);
      const cy = r * Math.cos(phi) + 0.12;
      const cz = r * Math.sin(phi) * Math.sin(a) - 0.02;
      const curlGeo = new THREE.TorusGeometry(0.06 + Math.random() * 0.04, 0.025, 6, 8);
      addMesh(curlGeo, i % 3 === 0 ? matH : mat, [cx, cy, cz],
        [Math.random() * Math.PI, Math.random() * Math.PI, 0]);
    }}

  }} else if (style === 'ponytail') {{
    // ── High ponytail (gathered back, tail falls behind) ──
    addCap(1.08, Math.PI*0.42, 0.14);
    for (let i = 0; i < 8; i++) {{
      const a = (i / 8) * Math.PI * 1.5 + Math.PI * 0.25;
      const r = 0.6;
      const pts = [
        [Math.sin(a) * r, 0.1, -Math.abs(Math.cos(a)) * r * 0.4],
        [Math.sin(a) * r * 0.3, 0.6, -0.4],
        [0, 0.8, -0.6],
      ];
      addMesh(tube(pts, 0.04, 8), mat);
    }}
    for (let i = 0; i < 10; i++) {{
      const spread = (i / 10 - 0.5) * 0.35;
      const wavPhase = Math.random() * Math.PI * 2;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {{
        pts.push([
          spread + Math.sin(t * 3 + wavPhase) * 0.05,
          0.8 - t * 2.0,
          -0.6 - t * 0.6 + Math.cos(t * 2 + wavPhase) * 0.04
        ]);
      }}
      addMesh(tube(pts, 0.04, 14), i % 3 === 0 ? matH : mat);
    }}
    addMesh(new THREE.TorusGeometry(0.14, 0.04, 8, 12),
      new THREE.MeshStandardMaterial({{ color: new THREE.Color(emotionColor), roughness: 0.3 }}),
      [0, 0.75, -0.6], [Math.PI * 0.4, 0, 0]);

  }} else if (style === 'cornrows') {{
    // ── Cornrows: tight parallel rows front-to-back ──
    addCap(1.04, Math.PI * 0.42, 0.12);
    const numRows = 7;
    for (let r = 0; r < numRows; r++) {{
      const rx = -0.55 + (r / (numRows - 1)) * 1.1;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.08) {{
        const ridgeY = Math.sin(t * 8 * Math.PI) * 0.012;
        pts.push([
          rx * (1 - t * 0.2),
          0.5 - t * 0.15 + ridgeY,
          0.3 - t * 1.2
        ]);
      }}
      addMesh(tube(pts, 0.055, 18), r % 2 === 0 ? mat : matD);
    }}
    for (let r = 0; r < numRows; r++) {{
      const rx = -0.55 + (r / (numRows - 1)) * 1.1;
      const pts = [
        [rx * 0.8, 0.35, -0.9],
        [rx * 0.6, 0.0, -1.0],
        [rx * 0.5, -0.3, -0.95],
      ];
      addMesh(tube(pts, 0.04, 8), r % 2 === 0 ? matH : mat);
    }}

  }} else if (style === 'pixie') {{
    // ── Pixie cut: very short, textured, feminine ──
    addCap(1.08, Math.PI*0.40, 0.14);
    for (let i = 0; i < 25; i++) {{
      const a = Math.random() * Math.PI * 1.5 + Math.PI * 0.25;
      const phi = Math.random() * Math.PI * 0.4;
      const r = 1.06;
      const sx = r * Math.sin(phi) * Math.cos(a);
      const sy = r * Math.cos(phi) + 0.14;
      const sz = r * Math.sin(phi) * Math.sin(a);
      const len = 0.12 + Math.random() * 0.15;
      const dir = Math.random() > 0.5 ? 1 : -1;
      const pts = [
        [sx, sy, Math.min(sz, 0.3)],
        [sx + dir * 0.04, sy + len * 0.6, Math.min(sz + 0.02, 0.35)],
        [sx + dir * 0.06, sy + len, Math.min(sz + 0.04, 0.38)],
      ];
      addMesh(tube(pts, 0.03, 6), i % 3 === 0 ? matH : mat);
    }}
    // Side-swept bang (stays above eyes)
    for (let i = 0; i < 5; i++) {{
      const bx = -0.2 + i * 0.1;
      const pts = [
        [bx, 0.6, 0.35],
        [bx + 0.25, 0.5, 0.4],
        [bx + 0.4, 0.4, 0.38],
      ];
      addMesh(tube(pts, 0.035, 8), matH);
    }}

  }} else if (style === 'faux_hawk') {{
    // ── Faux hawk: textured volume on top, faded sides ──
    // Faded sides
    for (const s of [-1, 1]) {{
      addMesh(new THREE.SphereGeometry(1.03, 12, 8, s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.45),
        matD, [0, 0.08, -0.02]);
    }}
    // Textured volume on top — taller than buzzcut, shorter than mohawk
    for (let i = 0; i < 18; i++) {{
      const z = -0.5 + (i / 17) * 1.1;
      const height = 0.2 + Math.sin((i / 17) * Math.PI) * 0.3;
      const spread = 0.15 + Math.sin((i / 17) * Math.PI) * 0.1;
      const xOff = (Math.random() - 0.5) * spread;
      const pts = [
        [xOff, 0.25, z],
        [xOff * 0.8, 0.25 + height * 0.6, z],
        [xOff * 0.5, 0.25 + height, z - 0.05],
      ];
      addMesh(tube(pts, 0.06, 6), i % 3 === 0 ? matH : mat);
    }}

  }} else if (style === 'twists') {{
    // ── Two-strand twists ──
    addCap(1.06, Math.PI*0.40, 0.14);
    for (let i = 0; i < 20; i++) {{
      const a = (i / 20) * Math.PI * 2;
      const r = 0.85;
      const sx = Math.sin(a) * r;
      const sz = Math.cos(a) * r * 0.7;
      const len = 0.8 + Math.random() * 0.6;
      const tFreq = 4 + Math.random() * 3;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.06) {{
        const twist = 0.04 * Math.sin(t * tFreq * Math.PI * 2);
        pts.push([
          sx * (1 - t * 0.1) + twist,
          0.2 - t * len,
          sz * (1 - t * 0.1) + twist * 0.7
        ]);
      }}
      addMesh(tube(pts, 0.05, 20), i % 2 === 0 ? mat : matH);
    }}

  }} else if (style === 'undercut') {{
    // ── Undercut: long on top swept back, shaved sides ──
    // Shaved sides (very short)
    for (const s of [-1, 1]) {{
      addMesh(new THREE.SphereGeometry(1.03, 12, 8, s > 0 ? 0 : Math.PI, Math.PI, 0, Math.PI * 0.48),
        matD, [0, 0.08, -0.02]);
    }}
    // Long top strands swept backward
    for (let i = 0; i < 14; i++) {{
      const bx = -0.5 + (i / 13) * 1.0;
      const pts = [
        [bx, 0.55, 0.6],
        [bx * 0.9, 0.65, 0.2],
        [bx * 0.8, 0.55, -0.3],
        [bx * 0.7, 0.4, -0.7],
      ];
      addMesh(tube(pts, 0.06, 12), i % 3 === 0 ? matH : mat);
    }}

  }} else if (style === 'curly_long') {{
    // ── Long curly / coily hair (sides + back) ──
    addCap(1.1, Math.PI*0.42, 0.16);
    for (let i = 0; i < 20; i++) {{
      const a = (i / 20) * Math.PI * 1.6 + Math.PI * 0.2;
      const r = 0.9;
      const sx = Math.sin(a) * r;
      const sz = -Math.abs(Math.cos(a)) * r * 0.7;
      const len = 1.3 + Math.random() * 0.6;
      const curlR = 0.07 + Math.random() * 0.05;
      const curlFreq = 5 + Math.random() * 4;
      const pts = [];
      for (let t = 0; t <= 1; t += 0.05) {{
        pts.push([
          sx * (1 + t * 0.12) + Math.sin(t * curlFreq * Math.PI * 2) * curlR,
          0.2 - t * len,
          sz - t * 0.15 + Math.cos(t * curlFreq * Math.PI * 2) * curlR
        ]);
      }}
      addMesh(tube(pts, 0.04, 24), i % 3 === 0 ? matH : (i % 3 === 1 ? mat : matD));
    }}
    addMesh(new THREE.SphereGeometry(1.1, 12, 10), matH, [0, 0.3, -0.2], null, [1.05, 0.9, 1.0]);

  }} else if (style === 'spiky') {{
    // ── Spiky punk hair ──
    addCap(1.05, Math.PI * 0.45, 0.12);
    // Random spikes shooting up and outward
    for (let i = 0; i < 22; i++) {{
      const a = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI * 0.35;
      const r = 1.0;
      const bx = r * Math.sin(phi) * Math.cos(a);
      const by = r * Math.cos(phi) + 0.12;
      const bz = r * Math.sin(phi) * Math.sin(a);
      const spikeLen = 0.3 + Math.random() * 0.4;
      const outward = 0.3 + Math.random() * 0.2;
      const pts = [
        [bx, by, bz],
        [bx * (1 + outward * 0.5), by + spikeLen * 0.6, bz * (1 + outward * 0.3)],
        [bx * (1 + outward), by + spikeLen, bz * (1 + outward * 0.5)],
      ];
      addMesh(tube(pts, 0.04, 6), i % 3 === 0 ? matH : mat);
    }}
  }}

  return g;
}}

// ─── Decode base64 GLB model ───
function b64ToArrayBuffer(b64) {{
  const bin = atob(b64);
  const buf = new ArrayBuffer(bin.length);
  const view = new Uint8Array(buf);
  for (let i = 0; i < bin.length; i++) view[i] = bin.charCodeAt(i);
  return buf;
}}

const loader = new THREE.GLTFLoader();

const loadingDiv = document.createElement('div');
loadingDiv.style.cssText = 'position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:rgba(255,255,255,0.3);font:16px sans-serif;z-index:100';
loadingDiv.textContent = 'Chargement des visages...';
document.body.appendChild(loadingDiv);

const modelBuffer = b64ToArrayBuffer(MODEL_B64);
loader.parse(modelBuffer, '', (gltf) => {{
  loadingDiv.remove();

  const templateScene = gltf.scene;
  templateScene.updateMatrixWorld(true);

  FACES.forEach((data, index) => {{
    const col = index % COLS;
    const row = Math.floor(index / COLS);
    const x = OFFSET_X + col * SPACING_X;
    const y = OFFSET_Y - row * SPACING_Y;

    const group = new THREE.Group();
    group.position.set(x, y, 0);
    group.userData = {{ dim: data.dim, index, data, baseX: x, baseY: y }};

    const color = new THREE.Color(data.color);

    const clone = templateScene.clone(true);
    const baseScale = 1.4 * (data.scaleVar || 1.0);
    clone.scale.setScalar(baseScale);
    clone.rotation.x = 0.05;

    const skinColor = new THREE.Color(data.skin || '#d4a76a');
    const eyeColorVal = new THREE.Color(data.eyeColor || '#3b2f1e');
    const roughness = data.roughness || 0.55;

    const meshInfo = {{ head: null, teeth: null, eyes: [], eyeShaderMeshes: [], restingInfluences: null }};

    clone.traverse((child) => {{
      if (child.isMesh) {{
        child.material = child.material.clone();

        const name = (child.name || '').toLowerCase();
        const parentName = (child.parent && child.parent.name || '').toLowerCase();
        const isEyeball = parentName === 'eyeleft' || parentName === 'eyeright'
          || parentName === 'grp_eyeleft' || parentName === 'grp_eyeright'
          || name === 'eyeleft' || name === 'eyeright';
        const isTeeth = name.includes('teeth') || name.includes('tooth');

        if (isEyeball) {{
          child.visible = false;
          meshInfo.eyeShaderMeshes.push(child);
        }} else if (isTeeth) {{
          child.material.emissive = color.clone();
          child.material.emissiveIntensity = 0.01;
          meshInfo.teeth = child;
        }} else {{
          child.material.color = skinColor.clone();
          child.material.roughness = roughness;
          child.material.metalness = 0.02;
          child.material.emissive = color.clone();
          child.material.emissiveIntensity = 0.03;
        }}

        if (child.morphTargetDictionary) {{
          meshInfo.head = child;
          meshInfo.restingInfluences = new Float32Array(child.morphTargetInfluences.length);
          applyEmotion(child, data.face, meshInfo.restingInfluences);
          // Apply morph preset for facial diversity
          if (data.morphPreset) {{
            const dict = child.morphTargetDictionary;
            for (const [name, val] of Object.entries(data.morphPreset)) {{
              if (dict[name] !== undefined) {{
                meshInfo.restingInfluences[dict[name]] = Math.min(1, (meshInfo.restingInfluences[dict[name]] || 0) + val);
              }}
            }}
          }}
          for (let i = 0; i < meshInfo.restingInfluences.length; i++) {{
            child.morphTargetInfluences[i] = meshInfo.restingInfluences[i];
          }}
        }}
      }}

      if (child.name === 'eyeLeft' || child.name === 'eyeRight') {{
        meshInfo.eyes.push(child);
      }}
    }});

    group.add(clone);

    // Add flat eye discs positioned at the eye socket openings
    const eyeDiscGeo = new THREE.CircleGeometry(0.14, 32);
    meshInfo.eyeDiscs = [];
    for (const eyeMesh of meshInfo.eyes) {{
      const worldPos = new THREE.Vector3();
      eyeMesh.getWorldPosition(worldPos);
      clone.worldToLocal(worldPos);
      const eyeDisc = new THREE.Mesh(
        eyeDiscGeo,
        makeEyeDiscMaterial(data.eyeColor || '#3b2f1e', data.skin || '#c68642')
      );
      eyeDisc.position.copy(worldPos);
      eyeDisc.position.z += 0.13;
      eyeDisc.renderOrder = 1;
      clone.add(eyeDisc);
      meshInfo.eyeDiscs.push(eyeDisc);
      meshInfo.eyeShaderMeshes.push(eyeDisc);
    }}

    // Add eyebrows and eyelashes around eye discs
    const browColor = new THREE.Color(data.hairColor || '#1a1209');
    const lashColor = browColor.clone().multiplyScalar(0.7);
    for (const disc of meshInfo.eyeDiscs) {{
      const ep = disc.position;
      const isLeft = ep.x > 0;
      const side = isLeft ? 1 : -1;

      // ── Eyebrow (thick arc above eye) ──
      const browPts = [];
      for (let t = 0; t <= 1; t += 0.05) {{
        const x = (t - 0.5) * 0.22 * side;
        const arch = Math.sin(t * Math.PI) * 0.04 + (isLeft ? t : 1 - t) * 0.015;
        browPts.push(new THREE.Vector3(ep.x + x, ep.y + 0.11 + arch, ep.z + 0.02));
      }}
      const browCurve = new THREE.CatmullRomCurve3(browPts);
      const browTube = new THREE.TubeGeometry(browCurve, 16, 0.012, 5, false);
      const browMesh = new THREE.Mesh(browTube, new THREE.MeshStandardMaterial({{
        color: browColor, roughness: 0.9, metalness: 0.0
      }}));
      browMesh.renderOrder = 2;
      clone.add(browMesh);

      // ── Upper eyelashes (thin lines along top of eye disc) ──
      const lashGroup = new THREE.Group();
      const lashCount = 8;
      for (let i = 0; i < lashCount; i++) {{
        const t = (i + 0.5) / lashCount;
        const angle = (t - 0.5) * 2.8 + Math.PI * 0.5;
        const lx = ep.x + Math.cos(angle) * 0.095 * side;
        const ly = ep.y + Math.sin(angle) * 0.095;
        const tipX = lx + Math.cos(angle) * 0.025 * side;
        const tipY = ly + Math.sin(angle) * 0.025 + 0.008;
        const lashPts = [
          new THREE.Vector3(lx, ly, ep.z + 0.02),
          new THREE.Vector3(tipX, tipY, ep.z + 0.015),
        ];
        const lashCurve = new THREE.CatmullRomCurve3(lashPts);
        const lashTube = new THREE.TubeGeometry(lashCurve, 4, 0.004, 3, false);
        const lashMesh = new THREE.Mesh(lashTube, new THREE.MeshStandardMaterial({{
          color: lashColor, roughness: 0.8
        }}));
        lashGroup.add(lashMesh);
      }}
      lashGroup.renderOrder = 2;
      clone.add(lashGroup);
    }}

    // Add hair — compute position from actual head geometry
    if (meshInfo.head) {{
      meshInfo.head.geometry.computeBoundingBox();
      const bb = meshInfo.head.geometry.boundingBox;
      const headTop = bb.max.y;
      const headCenterZ = (bb.max.z + bb.min.z) * 0.5;
      const headWidth = bb.max.x - bb.min.x;

      const hair = createHair(data.hairStyle || 'buzzcut', data.hairColor || '#1a1209', data.color);
      const hairScale = headWidth * 0.37;
      hair.scale.setScalar(hairScale);
      hair.position.set(0, headTop * baseScale * 0.92, headCenterZ * baseScale * 0.15);
      clone.add(hair);
    }}

    // Hit target for raycasting
    const hitGeo = new THREE.SphereGeometry(1.2, 16, 16);
    const hitMat = new THREE.MeshBasicMaterial({{ visible: false }});
    const hitMesh = new THREE.Mesh(hitGeo, hitMat);
    hitMesh.userData = {{ dim: data.dim, index }};
    group.add(hitMesh);
    hoverTargets.push(hitMesh);

    // Halo light
    const haloLight = new THREE.PointLight(color, 0.5, 6);
    haloLight.position.set(x, y, -2.5);
    scene.add(haloLight);
    faceLights.push(haloLight);

    // Rim accent light
    const accent = new THREE.PointLight(color, 0.15, 3);
    accent.position.set(x, y + 0.6, -1);
    scene.add(accent);

    scene.add(group);
    faceGroups.push(group);
    faceMeshes.push(meshInfo);
  }});

  // ─── Interaction ───
  let currentDim = null;
  let activeIndex = -1;

  function onMouseMove(e) {{
    mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
    mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;

    const v = new THREE.Vector3(mouse.x, mouse.y, 0.5);
    v.unproject(camera);
    const dir = v.sub(camera.position).normalize();
    const dist = -camera.position.z / dir.z;
    mouseWorld.copy(camera.position).add(dir.multiplyScalar(dist));

    camera.position.x = mouse.x * 0.6;
    camera.position.y = mouse.y * 0.4;
    camera.lookAt(0, 0, 0);
  }}

  window.stopAll = function() {{
    if (currentDim) {{
      const audio = document.getElementById('audio-' + currentDim);
      if (audio) {{ audio.pause(); audio.currentTime = 0; }}
    }}
    document.getElementById('textPanel').classList.remove('visible');
    document.getElementById('hint').style.opacity = '1';
    faceLights.forEach(l => {{ l.intensity = 0.5; }});
    currentDim = null;
    activeIndex = -1;
  }};

  function playFace(data, idx) {{
    window.stopAll();
    currentDim = data.dim;
    activeIndex = idx;

    document.getElementById('panelBadge').style.background = data.color;
    document.getElementById('panelBadge').textContent = data.label;
    document.getElementById('panelText').innerHTML = '\\u275D ' + data.text + ' \\u275E';
    document.getElementById('panelMeta').textContent = 'Voix : ' + data.voice;
    document.getElementById('textPanel').classList.add('visible');
    document.getElementById('hint').style.opacity = '0';

    faceLights[idx].intensity = 1.5;

    const audio = document.getElementById('audio-' + data.dim);
    connectAudio(audio);
    audio.currentTime = 0;
    audio.play();
    audio.onended = () => window.stopAll();
  }}

  function onClick(e) {{
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(hoverTargets);
    if (hits.length > 0) {{
      const dim = hits[0].object.userData.dim;
      const idx = hits[0].object.userData.index;
      if (currentDim === dim) window.stopAll();
      else playFace(FACES[idx], idx);
    }}
  }}

  // ── Dwell-to-speak: regard webcam fixé 3s → déclenche la parole ──
  let dwellIdx = -1;
  let dwellStart = 0;
  const DWELL_MS = 1500;
  const DWELL_RADIUS = 2.5;

  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('click', onClick);
  window.addEventListener('resize', () => {{
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  }});

  // ─── Animation ───
  const clock = new THREE.Clock();

  function animate() {{
    requestAnimationFrame(animate);
    const t = clock.getElapsedTime();

    let speakerPos = null;
    if (activeIndex >= 0) {{
      speakerPos = new THREE.Vector3();
      faceGroups[activeIndex].getWorldPosition(speakerPos);
    }}

    // Update spectral analysis once per frame
    if (activeIndex >= 0) analyzeSpectrum();
    const amplitude = spectralState.energy;

    faceGroups.forEach((group, i) => {{
      const isActive = i === activeIndex;
      const info = faceMeshes[i];
      const baseX = group.userData.baseX;
      const baseY = group.userData.baseY;

      // ── Breathing ──
      const breathe = Math.sin(t * 0.8 + i * 0.7) * 0.01;
      group.scale.setScalar(1 + breathe);

      // ── Float ──
      group.position.y = baseY + Math.sin(t * 0.5 + i * 1.1) * 0.025;

      // ── Morph target animation ──
      if (info.head && info.head.morphTargetDictionary) {{
        const d = info.head.morphTargetDictionary;
        const inf = info.head.morphTargetInfluences;
        const rest = info.restingInfluences;

        // Reset to resting pose (skip mouth targets when speaking)
        const mouthTargets = isActive ? new Set(MOUTH_TARGETS.map(n => d[n]).filter(v => v !== undefined)) : null;
        for (let j = 0; j < inf.length; j++) {{
          if (mouthTargets && mouthTargets.has(j)) continue;
          inf[j] = lerp(inf[j], rest[j], 0.08);
        }}

        // ── Blinking (irregular, natural) ──
        if (!info._nextBlink) info._nextBlink = t + 2 + Math.random() * 3;
        if (!info._blinkStart) info._blinkStart = 0;
        if (t >= info._nextBlink && info._blinkStart === 0) {{
          info._blinkStart = t;
          info._nextBlink = t + 2.5 + Math.random() * 4.5;
          if (Math.random() < 0.15) info._doubleBlink = true;
        }}
        if (info._blinkStart > 0) {{
          const blinkT = t - info._blinkStart;
          const blinkDur = 0.15;
          if (blinkT < blinkDur) {{
            const blinkAmt = Math.sin(blinkT / blinkDur * Math.PI);
            if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
            if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
          }} else if (info._doubleBlink && blinkT < blinkDur * 2.5) {{
            const b2 = blinkT - blinkDur * 1.5;
            if (b2 > 0 && b2 < blinkDur) {{
              const blinkAmt = Math.sin(b2 / blinkDur * Math.PI) * 0.8;
              if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
              if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
            }}
            if (b2 >= blinkDur) {{ info._blinkStart = 0; info._doubleBlink = false; }}
          }} else {{
            info._blinkStart = 0; info._doubleBlink = false;
          }}
        }}

        // ── Natural eye gaze system ──
        // Init per-face gaze state
        if (!info._gaze) info._gaze = {{
          eyeX: 0, eyeY: 0,
          headX: 0, headY: 0,
          targetX: 0, targetY: 0,
          saccadeNext: t + 1 + Math.random() * 2,
          saccadeJitterX: 0, saccadeJitterY: 0,
          settled: true,
          lastTargetX: 0, lastTargetY: 0,
        }};
        const gz = info._gaze;

        // Raw gaze target — each face converges on the estimated gaze point
        let rawGX = 0, rawGY = 0;
        if (!isActive && speakerPos) {{
          rawGX = (speakerPos.x - baseX) * 0.3;
          rawGY = (speakerPos.y - baseY) * 0.25;
        }} else if (webcamActive) {{
          const dx = webcamGazePointX - baseX;
          const dy = webcamGazePointY - baseY;
          const dist = Math.sqrt(dx * dx + dy * dy) + 0.001;
          const scale = Math.min(1.4, 0.5 + dist * 0.12) / webcamDepth;
          rawGX = dx * scale;
          rawGY = dy * scale * 0.9;
        }} else {{
          rawGX = (mouseWorld.x - baseX) * 0.4;
          rawGY = (mouseWorld.y - baseY) * 0.35;
        }}
        rawGX = Math.max(-1, Math.min(1, rawGX));
        rawGY = Math.max(-1, Math.min(1, rawGY));

        // Fixation micro-saccades (smaller when webcam provides natural noise)
        const jitterScale = webcamActive ? 0.3 : 1.0;
        if (t >= gz.saccadeNext) {{
          gz.saccadeJitterX = (Math.random() - 0.5) * 0.05 * jitterScale;
          gz.saccadeJitterY = (Math.random() - 0.5) * 0.03 * jitterScale;
          gz.saccadeNext = t + 0.15 + Math.random() * 0.8;
        }}

        // Detect large gaze shift (saccade trigger)
        const shiftX = rawGX - gz.lastTargetX;
        const shiftY = rawGY - gz.lastTargetY;
        const shiftDist = Math.sqrt(shiftX * shiftX + shiftY * shiftY);
        const shiftThreshold = webcamActive ? 0.08 : 0.15;
        if (shiftDist > shiftThreshold) {{
          gz.settled = false;
          gz.lastTargetX = rawGX;
          gz.lastTargetY = rawGY;
        }}

        // Saccadic speed: faster tracking when webcam is active
        const eyeSpeed = gz.settled
          ? (webcamActive ? 0.14 : 0.08)
          : (webcamActive ? 0.5 : 0.35);
        const headSpeed = gz.settled
          ? (webcamActive ? 0.07 : 0.04)
          : (webcamActive ? 0.1 : 0.06);

        // Check if eyes have arrived (mark settled)
        const errX = rawGX - gz.eyeX;
        const errY = rawGY - gz.eyeY;
        if (Math.abs(errX) < 0.05 && Math.abs(errY) < 0.05) gz.settled = true;

        // Target with micro-saccades
        gz.targetX = rawGX + gz.saccadeJitterX;
        gz.targetY = rawGY + gz.saccadeJitterY;

        // Eyes move toward target (fast saccade then settle)
        gz.eyeX = lerp(gz.eyeX, gz.targetX, eyeSpeed);
        gz.eyeY = lerp(gz.eyeY, gz.targetY, eyeSpeed);

        // Head follows eyes with delay — takes over when gaze is far
        const gazeLen = Math.sqrt(gz.eyeX * gz.eyeX + gz.eyeY * gz.eyeY);
        const headShare = Math.min(1, gazeLen * 0.6);
        gz.headX = lerp(gz.headX, gz.eyeX * headShare, headSpeed);
        gz.headY = lerp(gz.headY, gz.eyeY * headShare, headSpeed);

        // Eye morph = total gaze minus what the head already covers
        const eyeMorphX = gz.eyeX - gz.headX * 0.7;
        const eyeMorphY = gz.eyeY - gz.headY * 0.7;

        // Clamp eye morph (don't strain eyes to extremes)
        const clampedEyeX = Math.max(-0.75, Math.min(0.75, eyeMorphX));
        const clampedEyeY = Math.max(-0.65, Math.min(0.65, eyeMorphY));

        // Apply to morph targets — leading eye is slightly ahead
        const leadL = clampedEyeX > 0 ? 1.0 : 0.92;
        const leadR = clampedEyeX > 0 ? 0.92 : 1.0;

        if (clampedEyeX > 0) {{
          if (d['eyeLookOut_L'] !== undefined) inf[d['eyeLookOut_L']] = clampedEyeX * leadL;
          if (d['eyeLookIn_R'] !== undefined) inf[d['eyeLookIn_R']] = clampedEyeX * leadR;
          if (d['eyeLookIn_L'] !== undefined) inf[d['eyeLookIn_L']] = 0;
          if (d['eyeLookOut_R'] !== undefined) inf[d['eyeLookOut_R']] = 0;
        }} else {{
          if (d['eyeLookIn_L'] !== undefined) inf[d['eyeLookIn_L']] = -clampedEyeX * leadL;
          if (d['eyeLookOut_R'] !== undefined) inf[d['eyeLookOut_R']] = -clampedEyeX * leadR;
          if (d['eyeLookOut_L'] !== undefined) inf[d['eyeLookOut_L']] = 0;
          if (d['eyeLookIn_R'] !== undefined) inf[d['eyeLookIn_R']] = 0;
        }}
        if (clampedEyeY > 0) {{
          if (d['eyeLookUp_L'] !== undefined) inf[d['eyeLookUp_L']] = clampedEyeY * 0.85;
          if (d['eyeLookUp_R'] !== undefined) inf[d['eyeLookUp_R']] = clampedEyeY * 0.85;
          if (d['eyeLookDown_L'] !== undefined) inf[d['eyeLookDown_L']] = 0;
          if (d['eyeLookDown_R'] !== undefined) inf[d['eyeLookDown_R']] = 0;
        }} else {{
          if (d['eyeLookDown_L'] !== undefined) inf[d['eyeLookDown_L']] = -clampedEyeY * 0.85;
          if (d['eyeLookDown_R'] !== undefined) inf[d['eyeLookDown_R']] = -clampedEyeY * 0.85;
          if (d['eyeLookUp_L'] !== undefined) inf[d['eyeLookUp_L']] = 0;
          if (d['eyeLookUp_R'] !== undefined) inf[d['eyeLookUp_R']] = 0;
        }}

        // ── Eye gaze intensity ──
        const gazeIntensity = Math.sqrt(clampedEyeX * clampedEyeX + clampedEyeY * clampedEyeY);

        // ── Sync iris shader with eye gaze ──
        if (info.eyeShaderMeshes) {{
          const irisAmp = 0.2;
          const irisLerp = 0.18;
          for (const eyeMesh of info.eyeShaderMeshes) {{
            if (eyeMesh.material.uniforms && eyeMesh.material.uniforms.gazeOffset) {{
              const u = eyeMesh.material.uniforms.gazeOffset.value;
              u.x = lerp(u.x, -clampedEyeX * irisAmp, irisLerp);
              u.y = lerp(u.y, -clampedEyeY * irisAmp * 0.85, irisLerp);
            }}
          }}
        }}

        if (isActive) {{
          // ── Spectral lip sync ──
          const sp = spectralState;
          let a = sp.energy;

          // Jaw and mouth opening (driven by F1 / low frequencies)
          if (d['jawOpen'] !== undefined) {{
            let jaw = sp.jawOpen;
            // Organic micro-tremor
            if (jaw > 0.1) jaw += Math.sin(t * 19) * 0.02 + Math.sin(t * 7.3) * 0.012;
            inf[d['jawOpen']] = lerp(inf[d['jawOpen']], jaw, 0.4);
          }}
          if (d['mouthOpen'] !== undefined) {{
            inf[d['mouthOpen']] = lerp(inf[d['mouthOpen']], sp.mouthOpen, 0.38);
          }}

          // Lip rounding vs stretching (driven by F2 / mid frequencies)
          if (d['mouthFunnel'] !== undefined) {{
            inf[d['mouthFunnel']] = lerp(inf[d['mouthFunnel']], sp.funnel, 0.3);
          }}
          if (d['mouthPucker'] !== undefined) {{
            inf[d['mouthPucker']] = lerp(inf[d['mouthPucker']], sp.pucker, 0.28);
          }}
          if (d['mouthStretch_L'] !== undefined) {{
            inf[d['mouthStretch_L']] = lerp(inf[d['mouthStretch_L']], sp.stretch * (1 + Math.sin(t * 4.1) * 0.08), 0.3);
          }}
          if (d['mouthStretch_R'] !== undefined) {{
            inf[d['mouthStretch_R']] = lerp(inf[d['mouthStretch_R']], sp.stretch, 0.3);
          }}

          // Consonant shapes (driven by high frequencies / sibilants)
          if (d['mouthPress_L'] !== undefined) {{
            inf[d['mouthPress_L']] = lerp(inf[d['mouthPress_L']], sp.press, 0.25);
          }}
          if (d['mouthPress_R'] !== undefined) {{
            inf[d['mouthPress_R']] = lerp(inf[d['mouthPress_R']], sp.press, 0.25);
          }}
          if (d['mouthShrugUpper'] !== undefined) {{
            inf[d['mouthShrugUpper']] = lerp(inf[d['mouthShrugUpper']], sp.shrugUp, 0.25);
          }}
          if (d['mouthRollLower'] !== undefined) {{
            inf[d['mouthRollLower']] = lerp(inf[d['mouthRollLower']], sp.rollLow, 0.22);
          }}

          // Mouth close: plosives (B/P/M) and consonant-heavy moments
          if (d['mouthClose'] !== undefined) {{
            inf[d['mouthClose']] = lerp(inf[d['mouthClose']], sp.mouthClose, 0.25);
          }}

          // Speaking micro-expressions
          if (d['browInnerUp'] !== undefined) inf[d['browInnerUp']] = rest[d['browInnerUp']] + a * 0.2 + Math.sin(t * 2.3) * 0.03;
          if (d['browOuterUp_L'] !== undefined) inf[d['browOuterUp_L']] = (rest[d['browOuterUp_L']] || 0) + a * 0.12 + Math.sin(t * 3.5) * 0.04;
          if (d['browOuterUp_R'] !== undefined) inf[d['browOuterUp_R']] = (rest[d['browOuterUp_R']] || 0) + a * 0.12 + Math.sin(t * 3.5) * 0.04;
          if (d['cheekSquint_L'] !== undefined) inf[d['cheekSquint_L']] = a * 0.18;
          if (d['cheekSquint_R'] !== undefined) inf[d['cheekSquint_R']] = a * 0.18;
          if (d['noseSneer_L'] !== undefined) inf[d['noseSneer_L']] = a * 0.06 + Math.sin(t * 5.7) * 0.02;
          if (d['noseSneer_R'] !== undefined) inf[d['noseSneer_R']] = a * 0.06;
        }} else {{
          // Idle micro-expressions
          const micro = Math.sin(t * 0.4 + i * 2.1) * 0.03;
          if (d['mouthSmile_L'] !== undefined) inf[d['mouthSmile_L']] += micro;
          if (d['mouthSmile_R'] !== undefined) inf[d['mouthSmile_R']] += micro;
        }}
      }}

      // ── Coordinated head rotation (driven by gaze state) ──
      const gz2 = info._gaze || {{ headX: 0, headY: 0 }};
      if (webcamActive) {{
        // Tous les avatars regardent toujours l'utilisateur via webcam
        const lookX = webcamGazePointX - baseX;
        const lookY = webcamGazePointY - baseY;
        const viewDist = 4.0 / webcamDepth;
        const speakJitter = isActive ? Math.sin(t * 0.7) * 0.02 : 0;
        const headRotY = Math.atan2(lookX, viewDist) * 1.0 + speakJitter + Math.sin(t * 0.3 + i * 0.8) * 0.008;
        const headRotX = Math.atan2(-lookY, viewDist) * 0.6 + Math.sin(t * 0.4 + i * 1.2) * 0.006;
        group.rotation.y = lerp(group.rotation.y, headRotY, 0.1);
        group.rotation.x = lerp(group.rotation.x, headRotX, 0.1);
        faceLights[i].intensity = lerp(faceLights[i].intensity, isActive ? 1.5 : 0.7, 0.03);
      }} else if (isActive) {{
        const speakDrift = Math.sin(t * 0.7) * 0.04;
        const speakSway = Math.sin(t * 0.5) * 0.03;
        group.rotation.x = lerp(group.rotation.x, speakDrift, 0.04);
        group.rotation.y = lerp(group.rotation.y, speakSway, 0.04);
        faceLights[i].intensity = 1.3 + Math.sin(t * 2) * 0.4;
      }} else if (speakerPos) {{
        const dx = speakerPos.x - baseX;
        const dy = speakerPos.y - baseY;
        group.rotation.y = lerp(group.rotation.y, Math.atan2(dx, 10) * 0.5, 0.03);
        group.rotation.x = lerp(group.rotation.x, Math.atan2(-dy, 10) * 0.25, 0.03);
        faceLights[i].intensity = lerp(faceLights[i].intensity, 0.2, 0.03);
      }} else {{
        const headRotY = gz2.headX * 0.4 + Math.sin(t * 0.3 + i * 0.8) * 0.02;
        const headRotX = -gz2.headY * 0.25 + Math.sin(t * 0.4 + i * 1.2) * 0.015;
        group.rotation.y = lerp(group.rotation.y, headRotY, 0.06);
        group.rotation.x = lerp(group.rotation.x, headRotX, 0.06);
        faceLights[i].intensity = lerp(faceLights[i].intensity, 0.5, 0.03);
      }}
    }});

    // ── Hover detection (souris) ──
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(hoverTargets);
    document.body.style.cursor = hits.length > 0 ? 'pointer' : 'default';
    const mouseHoveredIdx = hits.length > 0 ? hits[0].object.userData.index : -1;

    // ── Dwell-to-speak (webcam gaze) ──
    let gazeClosestIdx = -1;
    if (webcamActive) {{
      let minDist = DWELL_RADIUS;
      faceGroups.forEach((group, i) => {{
        const dx = webcamGazePointX - group.position.x;
        const dy = webcamGazePointY - group.position.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < minDist) {{
          minDist = dist;
          gazeClosestIdx = i;
        }}
      }});

      if (gazeClosestIdx >= 0 && gazeClosestIdx !== activeIndex) {{
        if (gazeClosestIdx !== dwellIdx) {{
          dwellIdx = gazeClosestIdx;
          dwellStart = performance.now();
        }} else if (performance.now() - dwellStart >= DWELL_MS) {{
          playFace(FACES[dwellIdx], dwellIdx);
          dwellIdx = -1;
        }}
      }} else {{
        dwellIdx = -1;
      }}
    }}

    // ── Dwell ring UI ──
    const dwellRing = document.getElementById('dwellRing');
    const dwellArc = document.getElementById('dwellArc');
    const dwellLabel = document.getElementById('dwellLabel');
    const CIRC = 327; // 2 * PI * 52

    if (dwellIdx >= 0) {{
      const progress = Math.min(1, (performance.now() - dwellStart) / DWELL_MS);
      const pos3d = new THREE.Vector3();
      faceGroups[dwellIdx].getWorldPosition(pos3d);
      pos3d.project(camera);
      const sx = (pos3d.x * 0.5 + 0.5) * window.innerWidth;
      const sy = (-pos3d.y * 0.5 + 0.5) * window.innerHeight;
      dwellRing.style.left = sx + 'px';
      dwellRing.style.top = sy + 'px';
      dwellRing.style.display = 'block';
      dwellArc.setAttribute('stroke-dashoffset', CIRC * (1 - progress));
      const secsLeft = Math.ceil((DWELL_MS - (performance.now() - dwellStart)) / 1000);
      dwellLabel.textContent = FACES[dwellIdx].label + ' · ' + secsLeft + 's';
    }} else {{
      dwellRing.style.display = 'none';
    }}

    hoverTargets.forEach(target => {{
      const idx = target.userData.index;
      const isHovered = idx === mouseHoveredIdx || idx === gazeClosestIdx;
      const isAct = idx === activeIndex;
      const isDwelling = idx === dwellIdx && dwellIdx >= 0;
      const info = faceMeshes[idx];
      if (info.head) {{
        const dwellProgress = isDwelling ? Math.min(1, (performance.now() - dwellStart) / DWELL_MS) : 0;
        const goal = isAct ? 0.08 : (isDwelling ? 0.03 + dwellProgress * 0.06 : (isHovered ? 0.06 : 0.03));
        info.head.material.emissiveIntensity = lerp(info.head.material.emissiveIntensity, goal, 0.08);
      }}
    }});

    renderer.render(scene, camera);
  }}

  animate();
}},
(error) => {{
  loadingDiv.textContent = 'Erreur de chargement du modèle 3D';
  console.error(error);
}});
</script>
</body>
</html>'''

with open(OUT_PATH, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f'3D Wall generated: {OUT_PATH}')
print(f'  {len(faces_data)} faces')
print(f'  File size: {os.path.getsize(OUT_PATH)/1024:.0f} KB')
