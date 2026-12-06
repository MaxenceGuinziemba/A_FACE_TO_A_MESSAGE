// ─── Webcam face tracking & gaze estimation ───
// Dependencies (globals): COLS, SPACING_X, ROWS, SPACING_Y
// Provides (globals): webcamActive, webcamFaceX/Y, webcamGazeX/Y,
//   webcamHeadYaw, webcamHeadPitch, webcamDepth, webcamGazePointX/Y

let webcamActive = false;
let webcamFaceX = 0, webcamFaceY = 0;
let webcamGazeX = 0, webcamGazeY = 0;
let webcamHeadYaw = 0, webcamHeadPitch = 0;
let webcamDepth = 1.0;
let webcamGazePointX = 0, webcamGazePointY = 0;

(function initWebcam() {
  const btn = document.getElementById('webcamBtn');
  const video = document.getElementById('webcamVideo');
  const preview = document.getElementById('webcamPreview');
  const previewCanvas = document.getElementById('previewCanvas');
  const previewCtx = previewCanvas.getContext('2d');
  const statusEl = document.getElementById('webcamStatus');
  let faceMesh = null;
  let mpCamera = null;

  const sm = {
    faceX: 0, faceY: 0,
    gazeX: 0, gazeY: 0,
    headYaw: 0, headPitch: 0,
    depth: 1.0,
    gazePointX: 0, gazePointY: 0
  };

  function estimateHeadPose(lm) {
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
    if (faceW > 0.01) {
      const noseOffX = (noseTip.x - faceCenterX) / faceW;
      yaw = -Math.asin(Math.max(-1, Math.min(1, noseOffX * 2.5)));
    }
    if (faceH > 0.01) {
      const verticalCenter = (foreheadL.y + foreheadR.y) / 2 + faceH * 0.38;
      const noseOffY = (noseTip.y - verticalCenter) / faceH;
      pitch = -Math.asin(Math.max(-1, Math.min(1, noseOffY * 2.0)));
    }

    const ipd = Math.sqrt(
      Math.pow(rightEyeOuter.x - leftEyeOuter.x, 2) +
      Math.pow(rightEyeOuter.y - leftEyeOuter.y, 2)
    );
    const refIPD = 0.12;
    const depth = Math.max(0.3, Math.min(3.0, refIPD / Math.max(ipd, 0.01)));

    return { yaw: yaw, pitch: pitch, depth: depth, cx: faceCenterX, cy: faceCenterY };
  }

  function estimateIrisGaze(lm) {
    const L_IRIS = [468, 469, 470, 471, 472];
    const R_IRIS = [473, 474, 475, 476, 477];
    const L_EYE_H = [33, 133];
    const L_EYE_V = [159, 145];
    const R_EYE_H = [362, 263];
    const R_EYE_V = [386, 374];

    function eyeGaze(irisIds, hIds, vIds) {
      let icx = 0, icy = 0;
      for (let j = 0; j < irisIds.length; j++) {
        icx += lm[irisIds[j]].x;
        icy += lm[irisIds[j]].y;
      }
      icx /= irisIds.length;
      icy /= irisIds.length;

      const ecx = (lm[hIds[0]].x + lm[hIds[1]].x) / 2;
      const ecy = (lm[vIds[0]].y + lm[vIds[1]].y) / 2;
      const ew = Math.abs(lm[hIds[1]].x - lm[hIds[0]].x);
      const eh = Math.abs(lm[vIds[1]].y - lm[vIds[0]].y);

      if (ew < 0.005 || eh < 0.005) return { x: 0, y: 0, open: 0 };

      const gx = (icx - ecx) / (ew * 0.45);
      const gy = (icy - ecy) / (eh * 0.55);
      const openness = eh / ew;
      return { x: gx, y: gy, open: openness };
    }

    const left = eyeGaze(L_IRIS, L_EYE_H, L_EYE_V);
    const right = eyeGaze(R_IRIS, R_EYE_H, R_EYE_V);

    const avgOpen = (left.open + right.open) / 2;
    const wL = left.open > 0.15 ? 1 : 0;
    const wR = right.open > 0.15 ? 1 : 0;
    const wTotal = wL + wR;
    if (wTotal === 0) return { x: 0, y: 0 };

    return {
      x: -((left.x * wL + right.x * wR) / wTotal),
      y: -((left.y * wL + right.y * wR) / wTotal)
    };
  }

  btn.addEventListener('click', async () => {
    if (webcamActive) {
      webcamActive = false;
      if (mpCamera) mpCamera.stop();
      video.srcObject && video.srcObject.getTracks().forEach(t => t.stop());
      video.srcObject = null;
      preview.style.display = 'none';
      btn.textContent = 'Activer webcam';
      btn.style.borderColor = 'rgba(255,255,255,0.2)';
      return;
    }
    try {
      statusEl.textContent = 'Chargement...';
      statusEl.style.color = '#fbbf24';
      preview.style.display = 'block';
      btn.textContent = 'Chargement...';
      btn.style.borderColor = '#fbbf24';

      faceMesh = new FaceMesh({
        locateFile: (file) => {
          return 'https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/' + file;
        }
      });
      faceMesh.setOptions({
        maxNumFaces: 1,
        refineLandmarks: true,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5
      });

      faceMesh.onResults((results) => {
        previewCtx.clearRect(0, 0, 160, 120);
        previewCtx.drawImage(results.image, 0, 0, 160, 120);

        if (results.multiFaceLandmarks && results.multiFaceLandmarks.length > 0) {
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

        } else {
          statusEl.textContent = 'Pas de visage';
          statusEl.style.color = '#ef4444';
          webcamFaceX *= 0.95;
          webcamFaceY *= 0.95;
          webcamGazeX *= 0.9;
          webcamGazeY *= 0.9;
          webcamGazePointX *= 0.95;
          webcamGazePointY *= 0.95;
        }
      });

      await faceMesh.initialize();

      mpCamera = new Camera(video, {
        onFrame: async () => {
          if (webcamActive) await faceMesh.send({ image: video });
        },
        width: 320,
        height: 240
      });
      await mpCamera.start();
      webcamActive = true;
      btn.textContent = 'Couper webcam';
      btn.style.borderColor = '#4ade80';
    } catch(e) {
      btn.textContent = 'Erreur webcam';
      btn.style.borderColor = '#ef4444';
      console.error('Webcam/FaceMesh error:', e);
    }
  });
})();
