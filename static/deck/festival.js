// The public player can only request fixed, fictional challenges.
let stationLanguage = edition ? Object.keys(edition.languages)[0] : null;
const playedTracks = new Map();
async function publicTrack(id,signal) {
  if (playedTracks.has(id)) return playedTracks.get(id);
  const response=await fetch('/media/'+encodeURIComponent(id)+'.json',{signal});
  if (!response.ok) throw Error(response.status===429?'Audio is busy. Try again shortly.':'Audio unavailable. Try again or choose another language.');
  const obj=await response.json();
  if(!obj.audio)throw Error('Audio unavailable.');
  const {audio,...info}=obj;
  const value={...info,url:'data:audio/wav;base64,'+audio,times:[obj.tts_ms],info:'Bulbul v3'};
  playedTracks.set(id,value);
  return value;
}

function languages() {
  return `<label class="dial">Announcement
  <select id="stationLanguage" aria-label="Announcement language">${Object.entries(edition.languages).map(([code,label])=>
    `<option value="${code}" ${stationLanguage===code?'selected':''}>${esc(label)}</option>`).join('')}</select>
  </label>`;
}

function modelsReport(r,score) {
  const cross=r.gemma ? `<div class="secondRead"><b>Gemma 4 · ${score(r.gemma)}/3</b><br>${esc(r.gemma.map(x=>x??'—').join('  /  '))}</div>` : '';
  const prism=Number.isFinite(r.repeat)?`<p><b>Prism · ${r.repeat>=0.5?'Repeat suggested':'No repeat suggested'}</b><br>${Math.round(r.repeat*100)}% estimated chance the transcript needs clarification. This is a model judgment.</p>`:'';
  return `${cross}<details class="audit"><summary>How the models read it</summary>
  <p><b>Bulbul · ${esc(r.languageName)}</b><br>${esc(r.script)}</p>
  ${r.translation?`<p><b>Sarvam Translate · English</b><br>${esc(r.translation)}</p>`:''}
  ${r.transcript?`<p><b>Saaras transcript</b><br>${esc(r.transcript)}</p>`:''}
  <p>${r.ai?esc(r.opponent)+' reads the Saaras transcript. ':''}${r.gemma?'Gemma 4 checks the same three details independently. ':''}The original script supplies the answer key.</p>
  ${prism}
  <small>${edition.hosted?'Server generation with shared cache':'Generated before publishing'} · Speech ${r.tts_ms} ms${r.stt_ms!=null?' · STT '+r.stt_ms+' ms':''}. A miss may come from synthesis, recognition or extraction.</small></details>`;
}

function nextLanguage() {
  const codes=Object.keys(edition.languages);
  stationLanguage=codes[(codes.indexOf(stationLanguage)+1)%codes.length];
}

if(edition) {
  for(const id of ['desk','write','lab'])$(id).hidden=true;
  $('mode').textContent='● Public demo';
  $('aiMenu').insertAdjacentHTML('afterend','<button id="blindMenu">Blind voice battle</button>');
  $('blindMenu').onclick=()=>{if(!busy)stationRound(true)};
  $('guide').title='Rules and audio sources';
}
