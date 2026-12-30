// Scène, lumière et mise en place : un chœur, pas une grille.
import * as THREE from 'three';

const FOV = 16;

function studioLight(renderer) {
  const room = new THREE.Scene();
  const panel = (color, power, w, h, x, y, z) => {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    mesh.position.set(x, y, z);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  };
  room.background = new THREE.Color(0x07090b);
  panel(0xfff0e2, 9, 3, 4, -5, 4, 4);
  panel(0x9fc0d8, 2.2, 2, 6, 7, 1, 1);
  panel(0xbfd3e0, 1.3, 8, 2, 0, 7, -2);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(room, .04).texture;
  pmrem.dispose();
  return texture;
}

export function createStage(canvas, quality) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.shadowMap.enabled = quality.shadows;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0e10);
  scene.environment = studioLight(renderer);
  scene.environmentIntensity = .52;

  const key = new THREE.DirectionalLight(0xfff1e2, 3.1);
  key.castShadow = quality.shadows;
  key.shadow.mapSize.setScalar(quality.shadowSize);
  key.shadow.bias = -.0004;
  key.shadow.normalBias = .0022;
  key.shadow.radius = 5;
  const rim = new THREE.DirectionalLight(0xa8c6da, 1.3);
  scene.add(key, key.target, rim, rim.target);

  const camera = new THREE.PerspectiveCamera(FOV, 1, .5, 30);
  return { renderer, scene, camera, key, rim, bounds: { width: 1, height: 1 } };
}

// Trois rangs, comme une chorale : 17 bustes sur un portable, 35 sur le mur 4 m x 1,15 m.
export function planLayout(aspect, wanted = 0) {
  const rows = wanted || (aspect < .8 ? 4 : 3);
  const rise = .262, spacing = .285;
  const height = rows * rise + .27;
  const columns = Math.max(2, Math.floor((height * aspect - .02) / spacing));
  const slots = [];
  for (let row = 0; row < rows; row++) {
    const back = rows - 1 - row;              // le fond est plus haut
    const count = row % 2 && columns > 2 ? columns - 1 : columns;   // rangs en quinconce
    for (let c = 0; c < count; c++) {
      slots.push({ x: (c - (count - 1) / 2) * spacing, y: (back - (rows - 1) / 2) * rise + .022, z: -back * .15, row });
    }
  }
  return { slots, height, columns };
}

export function fitStage(stage, width, height, pixelRatio, rows = 0) {
  const aspect = width / height;
  const layout = planLayout(aspect, rows);
  stage.renderer.setPixelRatio(pixelRatio);
  stage.renderer.setSize(width, height, false);
  stage.camera.aspect = aspect;
  const distance = layout.height / 2 / Math.tan(THREE.MathUtils.degToRad(FOV / 2));
  stage.camera.position.set(0, 0, distance);
  stage.camera.lookAt(0, 0, 0);
  stage.camera.updateProjectionMatrix();
  stage.bounds = { width: layout.height * aspect, height: layout.height, distance };

  const half = stage.bounds.width / 2 + .2;
  stage.key.position.set(-1.35, 1.45, 2.9);
  stage.rim.position.set(2.6, 1.1, -1.6);
  Object.assign(stage.key.shadow.camera, { left: -half, right: half, top: layout.height, bottom: -layout.height, near: .5, far: 7 });
  stage.key.shadow.camera.updateProjectionMatrix();
  return layout;
}
