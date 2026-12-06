// ─── Web Audio — audio context, analyser, source management ───
// Dependencies (globals): spectralState

function lerp(a, b, t) { return a + (b - a) * t; }

let audioCtx = null;
let analyser = null;
let freqData = null;
let activeSource = null;

function initAudio() {
  if (audioCtx) return;
  audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = 1024;
  analyser.smoothingTimeConstant = 0.3;
  freqData = new Uint8Array(analyser.frequencyBinCount);
  analyser.connect(audioCtx.destination);
}

function connectAudio(audioEl) {
  initAudio();
  if (activeSource) {
    try { activeSource.disconnect(); } catch(e) {}
  }
  if (!audioEl._sourceNode) {
    audioEl._sourceNode = audioCtx.createMediaElementSource(audioEl);
  }
  audioEl._sourceNode.connect(analyser);
  activeSource = audioEl._sourceNode;
}

function getAmplitude() {
  return spectralState.energy;
}
