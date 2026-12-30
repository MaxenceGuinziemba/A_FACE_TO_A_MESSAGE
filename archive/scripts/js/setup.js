// ─── Scene setup, GLB loading, face creation ───
// Dependencies (globals): THREE, FACES, MODEL_B64, COLS, ROWS, SPACING_X, SPACING_Y,
//   OFFSET_X, OFFSET_Y, applyEmotion, makeEyeDiscMaterial
// Provides (globals): scene, camera, renderer, faceGroups, faceLights, faceMeshes,
//   hoverTargets, raycaster, mouse, mouseWorld

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(0, 0, 14);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setClearColor(0x1a1210, 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.5;
document.body.appendChild(renderer.domElement);

// Warm, welcoming lighting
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

const faceGroups = [];
const faceLights = [];
const faceMeshes = [];
const hoverTargets = [];
const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2(0, 0);
const mouseWorld = new THREE.Vector3(0, 0, 0);

function b64ToArrayBuffer(b64) {
  const bin = atob(b64);
  const buf = new ArrayBuffer(bin.length);
  const view = new Uint8Array(buf);
  for (let i = 0; i < bin.length; i++) view[i] = bin.charCodeAt(i);
  return buf;
}

const loader = new THREE.GLTFLoader();

const loadingDiv = document.createElement('div');
loadingDiv.style.cssText = 'position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);color:rgba(255,255,255,0.3);font:16px sans-serif;z-index:100';
loadingDiv.textContent = 'Chargement des visages...';
document.body.appendChild(loadingDiv);

function buildFaces(onReady) {
  const modelBuffer = b64ToArrayBuffer(MODEL_B64);
  loader.parse(modelBuffer, '', (gltf) => {
    loadingDiv.remove();

    const templateScene = gltf.scene;
    templateScene.updateMatrixWorld(true);

    FACES.forEach((data, index) => {
      const col = index % COLS;
      const row = Math.floor(index / COLS);
      const x = OFFSET_X + col * SPACING_X;
      const y = OFFSET_Y - row * SPACING_Y;

      const group = new THREE.Group();
      group.position.set(x, y, 0);
      group.userData = { dim: data.dim, index, data, baseX: x, baseY: y };

      const color = new THREE.Color(data.color);

      const clone = templateScene.clone(true);
      const baseScale = 1.4 * (data.scaleVar || 1.0);
      clone.scale.setScalar(baseScale);
      clone.rotation.x = 0.05;

      const skinColor = new THREE.Color(data.skin || '#d4a76a');
      const eyeColorVal = new THREE.Color(data.eyeColor || '#3b2f1e');
      const isFemale = data.gender === 'F';
      const roughness = (data.roughness || 0.55) + (isFemale ? -0.08 : 0.05);

      const meshInfo = { head: null, teeth: null, eyes: [], eyeShaderMeshes: [], restingInfluences: null };

      clone.traverse((child) => {
        if (child.isMesh) {
          child.material = child.material.clone();

          const name = (child.name || '').toLowerCase();
          const parentName = (child.parent && child.parent.name || '').toLowerCase();
          const isEyeball = parentName === 'eyeleft' || parentName === 'eyeright'
            || parentName === 'grp_eyeleft' || parentName === 'grp_eyeright'
            || name === 'eyeleft' || name === 'eyeright';
          const isTeeth = name.includes('teeth') || name.includes('tooth');

          if (isEyeball) {
            child.visible = false;
            meshInfo.eyeShaderMeshes.push(child);
          } else if (isTeeth) {
            child.material.emissive = color.clone();
            child.material.emissiveIntensity = 0.01;
            meshInfo.teeth = child;
          } else {
            child.material.color = skinColor.clone();
            child.material.roughness = roughness;
            child.material.metalness = 0.02;
            child.material.emissive = color.clone();
            child.material.emissiveIntensity = 0.03;
          }

          if (child.morphTargetDictionary) {
            meshInfo.head = child;
            meshInfo.restingInfluences = new Float32Array(child.morphTargetInfluences.length);
            applyEmotion(child, data.face, meshInfo.restingInfluences);
            const dict = child.morphTargetDictionary;
            if (data.morphPreset) {
              for (const [name, val] of Object.entries(data.morphPreset)) {
                if (dict[name] !== undefined) {
                  meshInfo.restingInfluences[dict[name]] = Math.min(1, (meshInfo.restingInfluences[dict[name]] || 0) + val);
                }
              }
            }
            // Gendered morphs
            const genderMorphs = data.gender === 'F' ? {
              'jawForward': -0.15,
              'mouthSmile_L': 0.1, 'mouthSmile_R': 0.1,
              'mouthShrugUpper': 0.15,
              'mouthLowerDown_L': 0.08, 'mouthLowerDown_R': 0.08,
              'browOuterUp_L': 0.15, 'browOuterUp_R': 0.15,
              'cheekSquint_L': 0.1, 'cheekSquint_R': 0.1,
            } : {
              'jawForward': 0.3,
              'browDown_L': 0.15, 'browDown_R': 0.15,
              'noseSneer_L': 0.12, 'noseSneer_R': 0.12,
              'mouthPress_L': 0.1, 'mouthPress_R': 0.1,
              'mouthStretch_L': 0.08, 'mouthStretch_R': 0.08,
            };
            for (const [gname, gval] of Object.entries(genderMorphs)) {
              if (dict[gname] !== undefined) {
                meshInfo.restingInfluences[dict[gname]] = Math.min(1, Math.max(0, (meshInfo.restingInfluences[dict[gname]] || 0) + gval));
              }
            }

            for (let i = 0; i < meshInfo.restingInfluences.length; i++) {
              child.morphTargetInfluences[i] = meshInfo.restingInfluences[i];
            }
          }
        }

        if (child.name === 'eyeLeft' || child.name === 'eyeRight') {
          meshInfo.eyes.push(child);
        }
      });

      group.add(clone);

      // Flat eye discs
      const eyeDiscGeo = new THREE.CircleGeometry(0.14, 32);
      meshInfo.eyeDiscs = [];
      for (const eyeMesh of meshInfo.eyes) {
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
      }

      // Eyebrows and lashes from GLB — detect and color them
      const browColor = new THREE.Color(data.hairColor || '#1a1209');
      const lashColor = browColor.clone().multiplyScalar(0.6);
      meshInfo.upperLashes = [];
      meshInfo.lowerLashes = [];
      meshInfo.browMeshes = [];
      meshInfo.lashBaseY = [];

      clone.traverse((child) => {
        if (!child.isMesh) return;
        const n = (child.name || '').toLowerCase();
        if (n.includes('eyebrow')) {
          child.material = new THREE.MeshStandardMaterial({ color: browColor, roughness: 0.9, depthWrite: false });
          child.renderOrder = 2;
          meshInfo.browMeshes.push(child);
        } else if (n.includes('upperlash')) {
          child.material = new THREE.MeshStandardMaterial({ color: lashColor, roughness: 0.85, depthWrite: false });
          child.renderOrder = 2;
          meshInfo.upperLashes.push(child);
        } else if (n.includes('lowerlash')) {
          child.material = new THREE.MeshStandardMaterial({ color: lashColor, roughness: 0.85, depthWrite: false });
          child.renderOrder = 2;
          meshInfo.lowerLashes.push(child);
        }
      });

      // Hair from GLB — show only the style matching this face
      const wantedStyle = 'hair_' + (data.hairStyle || 0);
      clone.traverse((child) => {
        if (!child.isMesh) return;
        const n = (child.name || '').toLowerCase();
        if (n.startsWith('hair_')) {
          if (n === wantedStyle) {
            child.material = new THREE.MeshStandardMaterial({ color: browColor, roughness: 0.78, metalness: 0.03, depthWrite: true });
            child.renderOrder = 1;
            meshInfo.hairMesh = child;
          } else {
            child.visible = false;
          }
        }
      });

      // Hit target for raycasting
      const hitGeo = new THREE.SphereGeometry(1.2, 16, 16);
      const hitMat = new THREE.MeshBasicMaterial({ visible: false });
      const hitMesh = new THREE.Mesh(hitGeo, hitMat);
      hitMesh.userData = { dim: data.dim, index };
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
    });

    if (onReady) onReady();
  },
  (error) => {
    loadingDiv.textContent = 'Erreur de chargement du modèle 3D';
    console.error(error);
  });
}
