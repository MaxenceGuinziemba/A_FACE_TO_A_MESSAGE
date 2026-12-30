"""Generate a webcam face-tracking POC: a 3D face whose eyes follow the visitor.

Uses MediaPipe Face Landmark Detection (browser WASM) to detect the visitor's
face position via webcam, then maps it to eye gaze morph targets on a FaceCap
GLB model rendered with Three.js r128.

Output: data/audio/demo/tracking_poc.html
Requires: python3 -m http.server (getUserMedia needs http/https)
"""

import base64
import os
from pathlib import Path

MODEL_PATH = Path('data/models/facecap.glb')
OUT_PATH = Path('data/audio/demo/tracking_poc.html')

with open(MODEL_PATH, 'rb') as mf:
    model_b64 = base64.b64encode(mf.read()).decode('utf-8')

html_content = f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Face Tracking POC</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 100%; height: 100%; overflow: hidden; background: #000; font-family: 'Segoe UI', Helvetica, Arial, sans-serif; }}
canvas {{ display: block; }}

#title {{
  position: fixed; top: 24px; width: 100%; text-align: center;
  font-size: 20px; font-weight: 300; letter-spacing: 6px; text-transform: uppercase;
  color: rgba(255,255,255,0.4); z-index: 11; pointer-events: none;
}}
#subtitle {{
  position: fixed; top: 54px; width: 100%; text-align: center;
  font-size: 11px; color: rgba(255,255,255,0.2); z-index: 11; pointer-events: none;
}}

#webcamBox {{
  position: fixed; bottom: 20px; right: 20px; z-index: 20;
  border: 1px solid rgba(255,255,255,0.15); border-radius: 8px; overflow: hidden;
  background: #111;
}}
#webcamVideo {{
  width: 200px; height: 150px; object-fit: cover; display: block;
  transform: scaleX(-1);
}}

#status {{
  position: fixed; bottom: 180px; right: 20px; z-index: 20;
  font-size: 12px; color: rgba(255,255,255,0.4); text-align: right;
}}
#statusDot {{
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  background: #555; margin-right: 6px; vertical-align: middle;
}}

#startBtn {{
  position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 30;
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.2);
  color: rgba(255,255,255,0.7); padding: 16px 32px; border-radius: 8px;
  font-size: 16px; cursor: pointer; font-family: inherit; letter-spacing: 1px;
  transition: all 0.3s;
}}
#startBtn:hover {{ background: rgba(255,255,255,0.15); color: white; }}
#startBtn.hidden {{ display: none; }}

#footer {{
  position: fixed; bottom: 6px; width: 100%; text-align: center;
  font-size: 9px; color: rgba(255,255,255,0.08); z-index: 11; pointer-events: none;
}}
#note {{
  position: fixed; top: 80px; width: 100%; text-align: center;
  font-size: 10px; color: rgba(255,255,255,0.12); z-index: 11; pointer-events: none;
}}
</style>
</head>
<body>

<div id="title">Face Tracking POC</div>
<div id="subtitle">Les yeux suivent votre visage</div>
<div id="note">N&eacute;cessite python3 -m http.server (getUserMedia requiert http/https)</div>

<button id="startBtn" onclick="startCamera()">Activer la cam&eacute;ra</button>

<div id="webcamBox" style="display:none;">
  <video id="webcamVideo" autoplay playsinline muted></video>
</div>
<div id="status" style="display:none;">
  <span id="statusDot"></span><span id="statusText">Initialisation...</span>
</div>

<div id="footer">T&eacute;l&eacute;com Paris &middot; Mus&eacute;e de l&#39;immigration</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/js/loaders/GLTFLoader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision/vision_bundle.js"></script>
<script>
"use strict";

const MODEL_B64 = "{model_b64}";

function lerp(a, b, t) {{ return a + (b - a) * t; }}

function makeEyeMaterial(irisColorHex) {{
  const irisCol = new THREE.Color(irisColorHex);
  return new THREE.ShaderMaterial({{
    uniforms: {{
      irisColor: {{ value: irisCol }},
      scleraColor: {{ value: new THREE.Color(0xf5f0eb) }},
      pupilColor: {{ value: new THREE.Color(0x050505) }},
    }},
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vPosition;
      void main() {{
        vNormal = normalize(normalMatrix * normal);
        vPosition = (modelViewMatrix * vec4(position, 1.0)).xyz;
        gl_Position = projectionMatrix * vec4(vPosition, 1.0);
      }}
    `,
    fragmentShader: `
      uniform vec3 irisColor;
      uniform vec3 scleraColor;
      uniform vec3 pupilColor;
      varying vec3 vNormal;
      varying vec3 vPosition;
      void main() {{
        float facing = max(0.0, vNormal.z);
        float angle = acos(clamp(facing, 0.0, 1.0));
        vec3 col = scleraColor;
        float irisOuter = 0.42;
        float irisInner = 0.15;
        if (angle < irisOuter) {{
          float t = smoothstep(irisOuter, irisOuter - 0.05, angle);
          float rimDark = smoothstep(irisOuter - 0.05, irisOuter, angle) * 0.4;
          vec3 iris = irisColor * (1.0 - rimDark);
          col = mix(col, iris, t);
          if (angle < irisInner) {{
            float pt = smoothstep(irisInner, irisInner - 0.03, angle);
            col = mix(col, pupilColor, pt);
          }}
        }}
        vec3 hlDir = normalize(vec3(-0.15, 0.2, 1.0));
        float hlAngle = acos(clamp(dot(vNormal, hlDir), 0.0, 1.0));
        if (hlAngle < 0.1) {{
          float hl = smoothstep(0.1, 0.0, hlAngle) * 0.6;
          col = mix(col, vec3(1.0), hl);
        }}
        float light = 0.6 + 0.4 * facing;
        col *= light;
        gl_FragColor = vec4(col, 1.0);
      }}
    `,
  }});
}}

function b64ToArrayBuffer(b64) {{
  const bin = atob(b64);
  const buf = new ArrayBuffer(bin.length);
  const view = new Uint8Array(buf);
  for (let i = 0; i < bin.length; i++) view[i] = bin.charCodeAt(i);
  return buf;
}}

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(0, 0, 5);

const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false }});
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setClearColor(0x0a0a0f, 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.4;
document.body.appendChild(renderer.domElement);

scene.add(new THREE.AmbientLight(0x334455, 0.9));
const keyLight = new THREE.DirectionalLight(0xddeeff, 0.8);
keyLight.position.set(2, 3, 5);
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x556677, 0.4);
fillLight.position.set(-3, 1, 4);
scene.add(fillLight);
const rimLight = new THREE.DirectionalLight(0x667788, 0.3);
rimLight.position.set(0, -1, -3);
scene.add(rimLight);

let meshInfo = {{ head: null, teeth: null, eyes: [] }};
let restingInfluences = null;
let faceGroup = null;
let faceLandmarker = null;
let webcamRunning = false;
let frameCount = 0;
let gazeTarget = {{ x: 0, y: 0 }};
let smoothGaze = {{ x: 0, y: 0 }};

const loader = new THREE.GLTFLoader();
const modelBuffer = b64ToArrayBuffer(MODEL_B64);

loader.parse(modelBuffer, '', (gltf) => {{
  const templateScene = gltf.scene;
  templateScene.updateMatrixWorld(true);

  faceGroup = new THREE.Group();
  const clone = templateScene.clone(true);
  clone.scale.setScalar(2.2);
  clone.rotation.x = 0.05;

  const skinColor = new THREE.Color('#e0ac69');

  clone.traverse((child) => {{
    if (child.isMesh) {{
      child.material = child.material.clone();
      const name = (child.name || '').toLowerCase();
      const parentName = (child.parent && child.parent.name || '').toLowerCase();

      if (name.includes('eye') || parentName === 'eyeleft' || parentName === 'eyeright') {{
        child.material = makeEyeMaterial('#3b2f1e');
      }} else if (name.includes('teeth') || name.includes('tooth')) {{
        meshInfo.teeth = child;
        child.material.emissive = new THREE.Color('#111118');
        child.material.emissiveIntensity = 0.01;
      }} else {{
        child.material.color = skinColor.clone();
        child.material.roughness = 0.52;
        child.material.metalness = 0.02;
        child.material.emissive = new THREE.Color('#1a1a2e');
        child.material.emissiveIntensity = 0.03;
      }}

      if (child.morphTargetDictionary) {{
        meshInfo.head = child;
        restingInfluences = new Float32Array(child.morphTargetInfluences.length);
      }}
    }}
    if (child.name === 'eyeLeft' || child.name === 'eyeRight') {{
      meshInfo.eyes.push(child);
    }}
  }});

  faceGroup.add(clone);
  scene.add(faceGroup);

  animate();
}},
(error) => {{
  console.error('Model load error:', error);
}});

async function startCamera() {{
  document.getElementById('startBtn').classList.add('hidden');
  document.getElementById('webcamBox').style.display = 'block';
  document.getElementById('status').style.display = 'block';
  setStatus('Initialisation caméra...', '#f39c12');

  try {{
    const stream = await navigator.mediaDevices.getUserMedia({{
      video: {{ width: 320, height: 240, facingMode: 'user' }}
    }});
    const video = document.getElementById('webcamVideo');
    video.srcObject = stream;
    await video.play();
    setStatus('Chargement MediaPipe...', '#f39c12');
    await initMediaPipe();
    webcamRunning = true;
    setStatus('Caméra active', '#2ecc71');
  }} catch (err) {{
    console.error('Camera error:', err);
    setStatus('Erreur caméra: ' + err.message, '#e74c3c');
  }}
}}

async function initMediaPipe() {{
  const vision = await FilesetResolver.forVisionTasks(
    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm"
  );
  faceLandmarker = await FaceLandmarker.createFromOptions(vision, {{
    baseOptions: {{
      modelAssetPath: "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
      delegate: "GPU"
    }},
    runningMode: "VIDEO",
    numFaces: 1,
    outputFacialTransformationMatrixes: true,
  }});
}}

function setStatus(text, color) {{
  document.getElementById('statusText').textContent = text;
  document.getElementById('statusDot').style.background = color || '#555';
}}

function processWebcam() {{
  if (!webcamRunning || !faceLandmarker) return;

  frameCount++;
  if (frameCount % 3 !== 0) return;

  const video = document.getElementById('webcamVideo');
  if (video.readyState < 2) return;

  const result = faceLandmarker.detectForVideo(video, performance.now());

  if (result.faceLandmarks && result.faceLandmarks.length > 0) {{
    const landmarks = result.faceLandmarks[0];
    const nose = landmarks[1];
    gazeTarget.x = -(nose.x - 0.5) * 3.0;
    gazeTarget.y = -(nose.y - 0.5) * 2.5;
    setStatus('Visage détecté', '#2ecc71');
  }} else {{
    gazeTarget.x = 0;
    gazeTarget.y = 0;
    setStatus('Aucun visage', '#e74c3c');
  }}
}}

const clock = new THREE.Clock();

function animate() {{
  requestAnimationFrame(animate);
  const t = clock.getElapsedTime();

  processWebcam();

  smoothGaze.x = lerp(smoothGaze.x, gazeTarget.x, 0.08);
  smoothGaze.y = lerp(smoothGaze.y, gazeTarget.y, 0.08);

  if (!meshInfo.head || !meshInfo.head.morphTargetDictionary) {{
    renderer.render(scene, camera);
    return;
  }}

  const d = meshInfo.head.morphTargetDictionary;
  const inf = meshInfo.head.morphTargetInfluences;

  for (let j = 0; j < inf.length; j++) {{
    inf[j] = lerp(inf[j], restingInfluences[j], 0.06);
  }}

  // ── Blinking (irregular, natural) ──
  if (!window._nextBlink) window._nextBlink = t + 2 + Math.random() * 3;
  if (!window._blinkStart) window._blinkStart = 0;
  if (!window._doubleBlink) window._doubleBlink = false;
  if (t >= window._nextBlink && window._blinkStart === 0) {{
    window._blinkStart = t;
    window._nextBlink = t + 2.5 + Math.random() * 4.5;
    if (Math.random() < 0.15) window._doubleBlink = true;
  }}
  if (window._blinkStart > 0) {{
    const blinkT = t - window._blinkStart;
    const blinkDur = 0.15;
    if (blinkT < blinkDur) {{
      const blinkAmt = Math.sin(blinkT / blinkDur * Math.PI);
      if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
      if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
    }} else if (window._doubleBlink && blinkT < blinkDur * 2.5) {{
      const b2 = blinkT - blinkDur * 1.5;
      if (b2 > 0 && b2 < blinkDur) {{
        const blinkAmt = Math.sin(b2 / blinkDur * Math.PI) * 0.8;
        if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
        if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
      }}
      if (b2 >= blinkDur) {{ window._blinkStart = 0; window._doubleBlink = false; }}
    }} else {{
      window._blinkStart = 0; window._doubleBlink = false;
    }}
  }}

  // ── Saccades (micro eye jitters) ──
  if (!window._saccadeNext) window._saccadeNext = t + 0.3 + Math.random() * 0.8;
  if (!window._saccadeOff) window._saccadeOff = {{ x: 0, y: 0 }};
  if (t >= window._saccadeNext) {{
    window._saccadeOff = {{ x: (Math.random() - 0.5) * 0.06, y: (Math.random() - 0.5) * 0.03 }};
    window._saccadeNext = t + 0.2 + Math.random() * 1.2;
  }}

  let gx = Math.max(-1, Math.min(1, smoothGaze.x + window._saccadeOff.x));
  let gy = Math.max(-1, Math.min(1, smoothGaze.y + window._saccadeOff.y));

  if (gx > 0) {{
    if (d['eyeLookOut_L'] !== undefined) inf[d['eyeLookOut_L']] = gx * 0.9;
    if (d['eyeLookIn_R'] !== undefined) inf[d['eyeLookIn_R']] = gx * 0.9;
  }} else {{
    if (d['eyeLookIn_L'] !== undefined) inf[d['eyeLookIn_L']] = -gx * 0.9;
    if (d['eyeLookOut_R'] !== undefined) inf[d['eyeLookOut_R']] = -gx * 0.9;
  }}
  if (gy > 0) {{
    if (d['eyeLookUp_L'] !== undefined) inf[d['eyeLookUp_L']] = gy * 0.75;
    if (d['eyeLookUp_R'] !== undefined) inf[d['eyeLookUp_R']] = gy * 0.75;
  }} else {{
    if (d['eyeLookDown_L'] !== undefined) inf[d['eyeLookDown_L']] = -gy * 0.75;
    if (d['eyeLookDown_R'] !== undefined) inf[d['eyeLookDown_R']] = -gy * 0.75;
  }}

  // ── Eye widening when tracking (attention cue) ──
  const gazeIntensity = Math.sqrt(gx * gx + gy * gy);
  if (d['eyeWide_L'] !== undefined) inf[d['eyeWide_L']] = Math.max(inf[d['eyeWide_L']], gazeIntensity * 0.2);
  if (d['eyeWide_R'] !== undefined) inf[d['eyeWide_R']] = Math.max(inf[d['eyeWide_R']], gazeIntensity * 0.2);

  const micro = Math.sin(t * 0.4) * 0.03;
  if (d['mouthSmile_L'] !== undefined) inf[d['mouthSmile_L']] += micro;
  if (d['mouthSmile_R'] !== undefined) inf[d['mouthSmile_R']] += micro;

  if (meshInfo.eyes.length > 0) {{
    const lookTarget = new THREE.Vector3(gx * 3, gy * 3, 5);
    meshInfo.eyes.forEach(eye => {{
      const local = eye.parent.worldToLocal(lookTarget.clone());
      const maxAngle = 0.45;
      const targetRotY = Math.max(-maxAngle, Math.min(maxAngle, Math.atan2(local.x, local.z)));
      const targetRotX = Math.max(-maxAngle, Math.min(maxAngle, -Math.atan2(local.y, local.z)));
      eye.rotation.y = lerp(eye.rotation.y, targetRotY, 0.16);
      eye.rotation.x = lerp(eye.rotation.x, targetRotX, 0.16);
    }});
  }}

  if (faceGroup) {{
    const breathe = Math.sin(t * 0.8) * 0.008;
    faceGroup.scale.setScalar(1 + breathe);
    faceGroup.position.y = Math.sin(t * 0.5) * 0.02;

    faceGroup.rotation.y = lerp(faceGroup.rotation.y, gx * 0.25, 0.05);
    faceGroup.rotation.x = lerp(faceGroup.rotation.x, -gy * 0.12 + 0.05, 0.05);
  }}

  renderer.render(scene, camera);
}}

window.addEventListener('resize', () => {{
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
}});
</script>
</body>
</html>'''

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(OUT_PATH, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f'Tracking POC generated: {OUT_PATH}')
print(f'  File size: {os.path.getsize(OUT_PATH)/1024:.0f} KB')
print(f'  Run with: python3 -m http.server')
