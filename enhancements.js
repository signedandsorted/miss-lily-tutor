// Miss Lily Enhanced Interactivity
// Continuous free conversation + camera attention detection

let continuousMode = true;
let attentionInterval = null;
let lastFaceSeen = Date.now();
let faceModelsLoaded = false;
let attentionVideo = null;

async function loadFaceModels() {
  if (faceModelsLoaded || typeof faceapi === 'undefined') return;
  try {
    const MODEL_URL = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api/model/';
    await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL);
    await faceapi.nets.faceLandmark68Net.loadFromUri(MODEL_URL);
    faceModelsLoaded = true;
  } catch (e) { console.warn('Face models load failed', e); }
}

function startAttentionCamera() {
  navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: 320, height: 240 } })
    .then(stream => {
      if (!attentionVideo) {
        attentionVideo = document.createElement('video');
        attentionVideo.autoplay = true;
        attentionVideo.muted = true;
        attentionVideo.playsInline = true;
        attentionVideo.style.cssText = 'position:fixed;bottom:12px;right:12px;width:110px;height:82px;border-radius:12px;border:3px solid #4CAF50;z-index:9999;opacity:0.9;box-shadow:0 4px 12px rgba(0,0,0,0.3);';
        document.body.appendChild(attentionVideo);
      }
      attentionVideo.srcObject = stream;
      if (typeof speak === 'function') speak("I'm watching to help you stay focused on the work!");
      startAttentionLoop();
    })
    .catch(() => {
      if (typeof speak === 'function') speak("Camera helps me see when you look away. Talking still works!");
    });
}

function startAttentionLoop() {
  if (attentionInterval) clearInterval(attentionInterval);
  attentionInterval = setInterval(async () => {
    if (!faceModelsLoaded || !attentionVideo || attentionVideo.readyState < 2) return;
    try {
      const det = await faceapi.detectSingleFace(attentionVideo, new faceapi.TinyFaceDetectorOptions()).withFaceLandmarks();
      if (det) {
        lastFaceSeen = Date.now();
        const lm = det.landmarks;
        const nose = lm.getNose()[3];
        const le = lm.getLeftEye()[0];
        const re = lm.getRightEye()[3];
        const w = Math.abs(re.x - le.x) || 1;
        const center = (le.x + re.x) / 2;
        if (Math.abs(nose.x - center) / w > 0.42) {
          focusAlert("Eyes on the work please!");
        }
      } else if (Date.now() - lastFaceSeen > 7000) {
        focusAlert("I can't see you looking at the screen. Focus time!");
        lastFaceSeen = Date.now();
      }
    } catch (e) {}
  }, 1200);
}

function focusAlert(msg) {
  let el = document.getElementById('focusReminder');
  if (!el) {
    el = document.createElement('div');
    el.id = 'focusReminder';
    el.style.cssText = 'position:fixed;top:18px;left:50%;transform:translateX(-50%);background:#FF9800;color:#fff;padding:14px 22px;border-radius:14px;font-weight:700;z-index:10000;display:none;box-shadow:0 6px 20px rgba(0,0,0,0.25);';
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.style.display = 'block';
  if (typeof speak === 'function') speak(msg);
  setTimeout(() => el.style.display = 'none', 3800);
}

function enableContinuousTalk() {
  if (!window.SpeechRecognition && !window.webkitSpeechRecognition) return;
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!window.recognition) {
    window.recognition = new SR();
    window.recognition.lang = 'en-US';
    window.recognition.continuous = true;
    window.recognition.interimResults = false;
    window.recognition.onresult = (e) => {
      const t = e.results[e.results.length - 1][0].transcript.trim();
      if (t && typeof handleConversation === 'function') {
        const st = document.getElementById('speechText');
        if (st) st.textContent = 'You: ' + t;
        handleConversation(t);
      }
    };
    window.recognition.onend = () => {
      if (continuousMode) try { window.recognition.start(); } catch (e) {}
    };
    window.recognition.onerror = () => setTimeout(() => { if (continuousMode) try { window.recognition.start(); } catch(e){} }, 700);
  }
  try {
    window.recognition.start();
    const btn = document.getElementById('micBtn');
    if (btn) btn.classList.add('btn-listening');
    const st = document.getElementById('micStatus');
    if (st) st.textContent = 'Mic: always on';
  } catch (e) {}
}

// Boost free conversation
const _origHandle = window.handleConversation;
window.handleConversation = function(raw) {
  if (typeof lastActivity !== 'undefined') lastActivity = Date.now();
  const text = (raw || '').toLowerCase();
  const open = /how are you|what's up|hello|hi |i like|i love|favorite|play|game|story|joke|not math|bored|can we talk|my name/;
  if (open.test(text)) {
    const replies = [
      "I'm doing great! Let's practice some math so you can earn stars.",
      "Fun! After this problem we can chat more. Ready for numbers?",
      "I love talking with you. Now let's focus on the work \u2014 you've got this!",
      "That sounds nice. Pick a topic or tell me a math question!"
    ];
    if (typeof speak === 'function') return speak(replies[Math.floor(Math.random()*replies.length)]);
  }
  if (typeof _origHandle === 'function') return _origHandle(raw);
  if (typeof speak === 'function') speak("Tell me what math you want to practice!");
};

document.addEventListener('DOMContentLoaded', async () => {
  await loadFaceModels();
  setTimeout(enableContinuousTalk, 1200);
  setTimeout(startAttentionCamera, 3500);
});
