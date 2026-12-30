// ─── Eyes module ───
// Dependencies: THREE (global)
// Exports: applyEmotion(), makeEyeDiscMaterial()

// Apply emotion parameters to morph targets as resting pose
function applyEmotion(mesh, fp, restingInfluences) {
  const d = mesh.morphTargetDictionary;
  if (!d) return;

  const r = new Float32Array(mesh.morphTargetInfluences.length);

  if (fp.eyebrows > 0) {
    if (d['browOuterUp_L'] !== undefined) r[d['browOuterUp_L']] = fp.eyebrows * 0.6;
    if (d['browOuterUp_R'] !== undefined) r[d['browOuterUp_R']] = fp.eyebrows * 0.6;
  } else {
    if (d['browDown_L'] !== undefined) r[d['browDown_L']] = -fp.eyebrows * 0.5;
    if (d['browDown_R'] !== undefined) r[d['browDown_R']] = -fp.eyebrows * 0.5;
    if (d['browInnerUp'] !== undefined) r[d['browInnerUp']] = -fp.eyebrows * 0.3;
  }

  if (fp.mouth > 0) {
    if (d['mouthSmile_L'] !== undefined) r[d['mouthSmile_L']] = fp.mouth * 0.5;
    if (d['mouthSmile_R'] !== undefined) r[d['mouthSmile_R']] = fp.mouth * 0.5;
  } else {
    if (d['mouthFrown_L'] !== undefined) r[d['mouthFrown_L']] = -fp.mouth * 0.5;
    if (d['mouthFrown_R'] !== undefined) r[d['mouthFrown_R']] = -fp.mouth * 0.5;
  }

  if (fp.eyes < 0.3) {
    if (d['eyeSquint_L'] !== undefined) r[d['eyeSquint_L']] = (0.3 - fp.eyes) * 0.8;
    if (d['eyeSquint_R'] !== undefined) r[d['eyeSquint_R']] = (0.3 - fp.eyes) * 0.8;
  } else if (fp.eyes > 0.5) {
    if (d['eyeWide_L'] !== undefined) r[d['eyeWide_L']] = (fp.eyes - 0.5) * 1.5;
    if (d['eyeWide_R'] !== undefined) r[d['eyeWide_R']] = (fp.eyes - 0.5) * 1.5;
  }

  for (let i = 0; i < r.length; i++) restingInfluences[i] = r[i];
}

// Eye disc material (flat circle with sclera + iris + pupil)
function makeEyeDiscMaterial(irisColorHex, skinColorHex) {
  const irisCol = new THREE.Color(irisColorHex);
  const skinCol = new THREE.Color(skinColorHex || '#c68642');
  return new THREE.ShaderMaterial({
    uniforms: {
      irisColor: { value: irisCol },
      gazeOffset: { value: new THREE.Vector2(0, 0) },
      skinColor: { value: skinCol },
    },
    transparent: true,
    side: THREE.DoubleSide,
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 irisColor;
      uniform vec2 gazeOffset;
      uniform vec3 skinColor;
      varying vec2 vUv;

      void main() {
        vec2 center = vec2(0.5) + gazeOffset * 0.15;
        vec2 uv = vUv - center;
        float dist = length(uv);

        // Outer edge: soft fade
        float outerAlpha = smoothstep(0.50, 0.42, dist);
        if (outerAlpha < 0.01) discard;

        // Sclera — blanc pur partout
        vec3 col = vec3(1.0);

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
      }
    `,
  });
}
