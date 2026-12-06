// ─── Interaction + animation loop ───
// Dependencies (globals): THREE, FACES, LIPSYNC, MOUTH_TARGETS, visemeState, spectralState,
//   scene, camera, renderer, faceGroups, faceLights, faceMeshes, hoverTargets,
//   raycaster, mouse, mouseWorld, webcamActive, webcamGazePointX/Y, webcamDepth,
//   lerp, connectAudio, analyzeSpectrum, updateViseme,
//   COLS, ROWS, SPACING_X, SPACING_Y, OFFSET_X, OFFSET_Y

let currentDim = null;
let activeIndex = -1;

function onMouseMove(e) {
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
}

window.stopAll = function() {
  if (currentDim) {
    const audio = document.getElementById('audio-' + currentDim);
    if (audio) { audio.pause(); audio.currentTime = 0; }
  }
  document.getElementById('textPanel').classList.remove('visible');
  document.getElementById('hint').style.opacity = '1';
  faceLights.forEach(l => { l.intensity = 0.5; });
  currentDim = null;
  activeIndex = -1;
};

function playFace(data, idx) {
  window.stopAll();
  currentDim = data.dim;
  activeIndex = idx;

  document.getElementById('panelBadge').style.background = data.color;
  document.getElementById('panelBadge').textContent = data.label;
  document.getElementById('panelText').innerHTML = '❝ ' + data.text + ' ❞';
  document.getElementById('panelMeta').textContent = 'Voix : ' + data.voice;
  document.getElementById('textPanel').classList.add('visible');
  document.getElementById('hint').style.opacity = '0';

  faceLights[idx].intensity = 1.5;

  const audio = document.getElementById('audio-' + data.dim);
  connectAudio(audio);
  audio.currentTime = 0;
  audio.play();
  audio.onended = () => window.stopAll();
}

function onClick(e) {
  raycaster.setFromCamera(mouse, camera);
  const hits = raycaster.intersectObjects(hoverTargets);
  if (hits.length > 0) {
    const dim = hits[0].object.userData.dim;
    const idx = hits[0].object.userData.index;
    if (currentDim === dim) window.stopAll();
    else playFace(FACES[idx], idx);
  }
}

// Dwell-to-speak
let dwellIdx = -1;
let dwellStart = 0;
const DWELL_MS = 1500;
const DWELL_RADIUS = 2.5;

function startInteraction() {
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('click', onClick);
  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  const clock = new THREE.Clock();

  function animate() {
    requestAnimationFrame(animate);
    const t = clock.getElapsedTime();

    let speakerPos = null;
    if (activeIndex >= 0) {
      speakerPos = new THREE.Vector3();
      faceGroups[activeIndex].getWorldPosition(speakerPos);
    }

    // Update viseme + spectral analysis once per frame
    if (activeIndex >= 0) {
      analyzeSpectrum();
      const data = FACES[activeIndex];
      const audioEl = document.getElementById('audio-' + data.dim);
      updateViseme(data.audioStem, audioEl);
    }
    const amplitude = spectralState.energy;

    faceGroups.forEach((group, i) => {
      const isActive = i === activeIndex;
      const info = faceMeshes[i];
      const baseX = group.userData.baseX;
      const baseY = group.userData.baseY;

      // Breathing
      const breathe = Math.sin(t * 0.8 + i * 0.7) * 0.01;
      group.scale.setScalar(1 + breathe);

      // Float
      group.position.y = baseY + Math.sin(t * 0.5 + i * 1.1) * 0.025;

      // Morph target animation
      if (info.head && info.head.morphTargetDictionary) {
        const d = info.head.morphTargetDictionary;
        const inf = info.head.morphTargetInfluences;
        const rest = info.restingInfluences;

        // Reset to resting pose (skip mouth targets when speaking)
        const mouthTargets = isActive ? new Set(MOUTH_TARGETS.map(n => d[n]).filter(v => v !== undefined)) : null;
        for (let j = 0; j < inf.length; j++) {
          if (mouthTargets && mouthTargets.has(j)) continue;
          inf[j] = lerp(inf[j], rest[j], 0.08);
        }

        // Blinking (irregular, natural)
        if (!info._nextBlink) info._nextBlink = t + 2 + Math.random() * 3;
        if (!info._blinkStart) info._blinkStart = 0;
        if (t >= info._nextBlink && info._blinkStart === 0) {
          info._blinkStart = t;
          info._nextBlink = t + 2.5 + Math.random() * 4.5;
          if (Math.random() < 0.15) info._doubleBlink = true;
        }
        if (info._blinkStart > 0) {
          const blinkT = t - info._blinkStart;
          const blinkDur = 0.15;
          if (blinkT < blinkDur) {
            const blinkAmt = Math.sin(blinkT / blinkDur * Math.PI);
            if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
            if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
          } else if (info._doubleBlink && blinkT < blinkDur * 2.5) {
            const b2 = blinkT - blinkDur * 1.5;
            if (b2 > 0 && b2 < blinkDur) {
              const blinkAmt = Math.sin(b2 / blinkDur * Math.PI) * 0.8;
              if (d['eyeBlink_L'] !== undefined) inf[d['eyeBlink_L']] = blinkAmt;
              if (d['eyeBlink_R'] !== undefined) inf[d['eyeBlink_R']] = blinkAmt;
            }
            if (b2 >= blinkDur) { info._blinkStart = 0; info._doubleBlink = false; }
          } else {
            info._blinkStart = 0; info._doubleBlink = false;
          }
        }

        // Move lashes + brows with eyelid morphs
        if (info.upperLashes) {
          const blinkL = d['eyeBlink_L'] !== undefined ? inf[d['eyeBlink_L']] : 0;
          const blinkR = d['eyeBlink_R'] !== undefined ? inf[d['eyeBlink_R']] : 0;
          const squintL = d['eyeSquint_L'] !== undefined ? inf[d['eyeSquint_L']] : 0;
          const squintR = d['eyeSquint_R'] !== undefined ? inf[d['eyeSquint_R']] : 0;
          for (let ei = 0; ei < info.upperLashes.length; ei++) {
            const blink = ei === 0 ? blinkL : blinkR;
            const squint = ei === 0 ? squintL : squintR;
            const close = blink * 0.08 + squint * 0.03;
            info.upperLashes[ei].position.y = -close;
            info.lowerLashes[ei].position.y = close * 0.4;
            if (info.browMeshes[ei]) {
              info.browMeshes[ei].position.y = -squint * 0.015;
            }
          }
        }

        // Natural eye gaze system
        if (!info._gaze) info._gaze = {
          eyeX: 0, eyeY: 0,
          headX: 0, headY: 0,
          targetX: 0, targetY: 0,
          saccadeNext: t + 1 + Math.random() * 2,
          saccadeJitterX: 0, saccadeJitterY: 0,
          settled: true,
          lastTargetX: 0, lastTargetY: 0,
        };
        const gz = info._gaze;

        // Raw gaze target
        let rawGX = 0, rawGY = 0;
        if (!isActive && speakerPos) {
          rawGX = (speakerPos.x - baseX) * 0.3;
          rawGY = (speakerPos.y - baseY) * 0.25;
        } else if (webcamActive) {
          const dx = webcamGazePointX - baseX;
          const dy = webcamGazePointY - baseY;
          const dist = Math.sqrt(dx * dx + dy * dy) + 0.001;
          const scale = Math.min(1.4, 0.5 + dist * 0.12) / webcamDepth;
          rawGX = dx * scale;
          rawGY = dy * scale * 0.9;
        } else {
          rawGX = (mouseWorld.x - baseX) * 0.4;
          rawGY = (mouseWorld.y - baseY) * 0.35;
        }
        rawGX = Math.max(-1, Math.min(1, rawGX));
        rawGY = Math.max(-1, Math.min(1, rawGY));

        // Fixation micro-saccades
        const jitterScale = webcamActive ? 0.3 : 1.0;
        if (t >= gz.saccadeNext) {
          gz.saccadeJitterX = (Math.random() - 0.5) * 0.05 * jitterScale;
          gz.saccadeJitterY = (Math.random() - 0.5) * 0.03 * jitterScale;
          gz.saccadeNext = t + 0.15 + Math.random() * 0.8;
        }

        // Detect large gaze shift
        const shiftX = rawGX - gz.lastTargetX;
        const shiftY = rawGY - gz.lastTargetY;
        const shiftDist = Math.sqrt(shiftX * shiftX + shiftY * shiftY);
        const shiftThreshold = webcamActive ? 0.08 : 0.15;
        if (shiftDist > shiftThreshold) {
          gz.settled = false;
          gz.lastTargetX = rawGX;
          gz.lastTargetY = rawGY;
        }

        // Saccadic speed
        const eyeSpeed = gz.settled
          ? (webcamActive ? 0.14 : 0.08)
          : (webcamActive ? 0.5 : 0.35);
        const headSpeed = gz.settled
          ? (webcamActive ? 0.07 : 0.04)
          : (webcamActive ? 0.1 : 0.06);

        const errX = rawGX - gz.eyeX;
        const errY = rawGY - gz.eyeY;
        if (Math.abs(errX) < 0.05 && Math.abs(errY) < 0.05) gz.settled = true;

        gz.targetX = rawGX + gz.saccadeJitterX;
        gz.targetY = rawGY + gz.saccadeJitterY;

        gz.eyeX = lerp(gz.eyeX, gz.targetX, eyeSpeed);
        gz.eyeY = lerp(gz.eyeY, gz.targetY, eyeSpeed);

        const gazeLen = Math.sqrt(gz.eyeX * gz.eyeX + gz.eyeY * gz.eyeY);
        const headShare = Math.min(1, gazeLen * 0.6);
        gz.headX = lerp(gz.headX, gz.eyeX * headShare, headSpeed);
        gz.headY = lerp(gz.headY, gz.eyeY * headShare, headSpeed);

        const eyeMorphX = gz.eyeX - gz.headX * 0.7;
        const eyeMorphY = gz.eyeY - gz.headY * 0.7;

        const clampedEyeX = Math.max(-0.75, Math.min(0.75, eyeMorphX));
        const clampedEyeY = Math.max(-0.65, Math.min(0.65, eyeMorphY));

        const leadL = clampedEyeX > 0 ? 1.0 : 0.92;
        const leadR = clampedEyeX > 0 ? 0.92 : 1.0;

        if (clampedEyeX > 0) {
          if (d['eyeLookOut_L'] !== undefined) inf[d['eyeLookOut_L']] = clampedEyeX * leadL;
          if (d['eyeLookIn_R'] !== undefined) inf[d['eyeLookIn_R']] = clampedEyeX * leadR;
          if (d['eyeLookIn_L'] !== undefined) inf[d['eyeLookIn_L']] = 0;
          if (d['eyeLookOut_R'] !== undefined) inf[d['eyeLookOut_R']] = 0;
        } else {
          if (d['eyeLookIn_L'] !== undefined) inf[d['eyeLookIn_L']] = -clampedEyeX * leadL;
          if (d['eyeLookOut_R'] !== undefined) inf[d['eyeLookOut_R']] = -clampedEyeX * leadR;
          if (d['eyeLookOut_L'] !== undefined) inf[d['eyeLookOut_L']] = 0;
          if (d['eyeLookIn_R'] !== undefined) inf[d['eyeLookIn_R']] = 0;
        }
        if (clampedEyeY > 0) {
          if (d['eyeLookUp_L'] !== undefined) inf[d['eyeLookUp_L']] = clampedEyeY * 0.85;
          if (d['eyeLookUp_R'] !== undefined) inf[d['eyeLookUp_R']] = clampedEyeY * 0.85;
          if (d['eyeLookDown_L'] !== undefined) inf[d['eyeLookDown_L']] = 0;
          if (d['eyeLookDown_R'] !== undefined) inf[d['eyeLookDown_R']] = 0;
        } else {
          if (d['eyeLookDown_L'] !== undefined) inf[d['eyeLookDown_L']] = -clampedEyeY * 0.85;
          if (d['eyeLookDown_R'] !== undefined) inf[d['eyeLookDown_R']] = -clampedEyeY * 0.85;
          if (d['eyeLookUp_L'] !== undefined) inf[d['eyeLookUp_L']] = 0;
          if (d['eyeLookUp_R'] !== undefined) inf[d['eyeLookUp_R']] = 0;
        }

        // Eye gaze intensity
        const gazeIntensity = Math.sqrt(clampedEyeX * clampedEyeX + clampedEyeY * clampedEyeY);

        // Sync iris shader with eye gaze
        if (info.eyeShaderMeshes) {
          const irisAmp = 0.2;
          const irisLerp = 0.18;
          for (const eyeMesh of info.eyeShaderMeshes) {
            if (eyeMesh.material.uniforms && eyeMesh.material.uniforms.gazeOffset) {
              const u = eyeMesh.material.uniforms.gazeOffset.value;
              u.x = lerp(u.x, -clampedEyeX * irisAmp, irisLerp);
              u.y = lerp(u.y, -clampedEyeY * irisAmp * 0.85, irisLerp);
            }
          }
        }

        if (isActive) {
          // Hybrid lip sync: Rhubarb viseme shapes × spectral intensity
          const sp = spectralState;
          let a = sp.energy;

          MOUTH_TARGETS.forEach(target => {
            if (d[target] !== undefined) {
              let val = visemeState[target] || 0;
              if (target === 'jawOpen' && val > 0.1) {
                val += Math.sin(t * 19) * 0.015 + Math.sin(t * 7.3) * 0.01;
              }
              inf[d[target]] = lerp(inf[d[target]], val, 0.35);
            }
          });

          // Spectral supplements: sibilants and fricatives
          if (sp.sibilant > 0.15) {
            if (d['mouthShrugUpper'] !== undefined)
              inf[d['mouthShrugUpper']] = Math.max(inf[d['mouthShrugUpper']], sp.sibilant * 0.4);
            if (d['mouthRollLower'] !== undefined)
              inf[d['mouthRollLower']] = Math.max(inf[d['mouthRollLower']], sp.sibilant * 0.25);
          }
          // Plosive detection
          if (sp.energyDelta < -0.08) {
            if (d['mouthClose'] !== undefined)
              inf[d['mouthClose']] = Math.max(inf[d['mouthClose']], 0.4);
          }

          // Speaking micro-expressions
          if (d['browInnerUp'] !== undefined) inf[d['browInnerUp']] = rest[d['browInnerUp']] + a * 0.2 + Math.sin(t * 2.3) * 0.03;
          if (d['browOuterUp_L'] !== undefined) inf[d['browOuterUp_L']] = (rest[d['browOuterUp_L']] || 0) + a * 0.12 + Math.sin(t * 3.5) * 0.04;
          if (d['browOuterUp_R'] !== undefined) inf[d['browOuterUp_R']] = (rest[d['browOuterUp_R']] || 0) + a * 0.12 + Math.sin(t * 3.5) * 0.04;
          if (d['cheekSquint_L'] !== undefined) inf[d['cheekSquint_L']] = a * 0.18;
          if (d['cheekSquint_R'] !== undefined) inf[d['cheekSquint_R']] = a * 0.18;
          if (d['noseSneer_L'] !== undefined) inf[d['noseSneer_L']] = a * 0.06 + Math.sin(t * 5.7) * 0.02;
          if (d['noseSneer_R'] !== undefined) inf[d['noseSneer_R']] = a * 0.06;
        } else {
          // Idle micro-expressions
          const micro = Math.sin(t * 0.4 + i * 2.1) * 0.03;
          if (d['mouthSmile_L'] !== undefined) inf[d['mouthSmile_L']] += micro;
          if (d['mouthSmile_R'] !== undefined) inf[d['mouthSmile_R']] += micro;
        }
      }

      // Coordinated head rotation (driven by gaze state)
      const gz2 = info._gaze || { headX: 0, headY: 0 };
      if (webcamActive) {
        const lookX = webcamGazePointX - baseX;
        const lookY = webcamGazePointY - baseY;
        const viewDist = 4.0 / webcamDepth;
        const speakJitter = isActive ? Math.sin(t * 0.7) * 0.02 : 0;
        const headRotY = Math.atan2(lookX, viewDist) * 1.0 + speakJitter + Math.sin(t * 0.3 + i * 0.8) * 0.008;
        const headRotX = Math.atan2(-lookY, viewDist) * 0.6 + Math.sin(t * 0.4 + i * 1.2) * 0.006;
        group.rotation.y = lerp(group.rotation.y, headRotY, 0.1);
        group.rotation.x = lerp(group.rotation.x, headRotX, 0.1);
        faceLights[i].intensity = lerp(faceLights[i].intensity, isActive ? 1.5 : 0.7, 0.03);
      } else if (isActive) {
        const speakDrift = Math.sin(t * 0.7) * 0.04;
        const speakSway = Math.sin(t * 0.5) * 0.03;
        group.rotation.x = lerp(group.rotation.x, speakDrift, 0.04);
        group.rotation.y = lerp(group.rotation.y, speakSway, 0.04);
        faceLights[i].intensity = 1.3 + Math.sin(t * 2) * 0.4;
      } else if (speakerPos) {
        const dx = speakerPos.x - baseX;
        const dy = speakerPos.y - baseY;
        group.rotation.y = lerp(group.rotation.y, Math.atan2(dx, 10) * 0.5, 0.03);
        group.rotation.x = lerp(group.rotation.x, Math.atan2(-dy, 10) * 0.25, 0.03);
        faceLights[i].intensity = lerp(faceLights[i].intensity, 0.2, 0.03);
      } else {
        const headRotY = gz2.headX * 0.4 + Math.sin(t * 0.3 + i * 0.8) * 0.02;
        const headRotX = -gz2.headY * 0.25 + Math.sin(t * 0.4 + i * 1.2) * 0.015;
        group.rotation.y = lerp(group.rotation.y, headRotY, 0.06);
        group.rotation.x = lerp(group.rotation.x, headRotX, 0.06);
        faceLights[i].intensity = lerp(faceLights[i].intensity, 0.5, 0.03);
      }
    });

    // Hover detection (mouse)
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(hoverTargets);
    document.body.style.cursor = hits.length > 0 ? 'pointer' : 'default';
    const mouseHoveredIdx = hits.length > 0 ? hits[0].object.userData.index : -1;

    // Dwell-to-speak (webcam gaze)
    let gazeClosestIdx = -1;
    if (webcamActive) {
      let minDist = DWELL_RADIUS;
      faceGroups.forEach((group, i) => {
        const dx = webcamGazePointX - group.position.x;
        const dy = webcamGazePointY - group.position.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < minDist) {
          minDist = dist;
          gazeClosestIdx = i;
        }
      });

      if (gazeClosestIdx >= 0 && gazeClosestIdx !== activeIndex) {
        if (gazeClosestIdx !== dwellIdx) {
          dwellIdx = gazeClosestIdx;
          dwellStart = performance.now();
        } else if (performance.now() - dwellStart >= DWELL_MS) {
          playFace(FACES[dwellIdx], dwellIdx);
          dwellIdx = -1;
        }
      } else {
        dwellIdx = -1;
      }
    }

    // Dwell ring UI
    const dwellRing = document.getElementById('dwellRing');
    const dwellArc = document.getElementById('dwellArc');
    const dwellLabel = document.getElementById('dwellLabel');
    const CIRC = 327;

    if (dwellIdx >= 0) {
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
    } else {
      dwellRing.style.display = 'none';
    }

    hoverTargets.forEach(target => {
      const idx = target.userData.index;
      const isHovered = idx === mouseHoveredIdx || idx === gazeClosestIdx;
      const isAct = idx === activeIndex;
      const isDwelling = idx === dwellIdx && dwellIdx >= 0;
      const info = faceMeshes[idx];
      if (info.head) {
        const dwellProgress = isDwelling ? Math.min(1, (performance.now() - dwellStart) / DWELL_MS) : 0;
        const goal = isAct ? 0.08 : (isDwelling ? 0.03 + dwellProgress * 0.06 : (isHovered ? 0.06 : 0.03));
        info.head.material.emissiveIntensity = lerp(info.head.material.emissiveIntensity, goal, 0.08);
      }
    });

    renderer.render(scene, camera);
  }

  animate();
}
