// Reuse an announcement across room effects and replays. Never substitute a
// practice clip for a failed request, or give new speech the archive's WER.
const recallAudio = new Map();
function recallScript(sc) {
  if (!hindi) return sc.en;
  if (sc.id === 'numbers-06') return 'Delivery 30 December 2026 ko subah 10:15 se 11:45 ke beech hogi.';
  return sc.text;
}

function recallSource(sc) {
  const original = by(sc.id);
  if (!original) return sc.url ? 'custom' : 'device';
  if (edition || useLive) return 'sarvam';
  return hasClips ? 'original' : 'practice';
}

function setupMessage() {
  if (!local)
    return 'Live speech needs the local app. Run python run.py and open the 127.0.0.1 link it prints.';
  if (!live) {
    const missing = [];
    const flags = document.querySelector('[data-key-ready]').dataset;
    if (flags.keyReady !== 'yes') missing.push('SARVAM_API_KEY');
    if (flags.modelReady !== 'yes') missing.push('TTS_MODEL_NAME or TTS_MODEL_ID');
    return (
      'Set ' +
      missing.join(' and ') +
      ' in the .env next to the running run.py. Restart the server and refresh.'
    );
  }
  if (!ready) return 'Set TTS_LANG=hi-IN or en-IN in .env, restart the server and refresh.';
  return 'Saved audio is selected. Choose Sarvam live for new speech.';
}

function recallControls(sc, mode) {
  if (edition || !by(sc.id)) return;
  const target = $('origin').parentElement;
  const available = hasClips;
  target.insertAdjacentHTML(
    'afterend',
    '<div class="recallControls"><label>Voice <select id="recallSource" aria-label="Recall voice">' +
      '<option value="sarvam" ' +
      (ready ? '' : 'disabled ') +
      (mode === 'sarvam' ? 'selected' : '') +
      '>Sarvam live · ' +
      (ready ? (hindi ? 'Hinglish' : 'English') : 'setup needed') +
      '</option>' +
      '<option value="saved" ' +
      (mode !== 'sarvam' ? 'selected' : '') +
      '>' +
      (available ? 'Original recording' : 'Practice · eSpeak NG') +
      '</option></select></label>' +
      '<small>' +
      (mode === 'sarvam'
        ? 'First play uses API credits. Replays and room effects reuse the clip.'
        : esc(setupMessage())) +
      '</small></div>',
  );
  $('recallSource').onchange = (e) => {
    useLive = e.target.value === 'sarvam';
    station(sc);
  };
}

async function recallRender(text) {
  const existing = recallAudio.get(text);
  if (existing) {
    const result = await existing;
    return { ...result, info: 'Replay · no new call' };
  }
  const pending = render(text, true);
  recallAudio.set(text, pending);
  try {
    return await pending;
  } catch (err) {
    recallAudio.delete(text);
    throw err;
  }
}
