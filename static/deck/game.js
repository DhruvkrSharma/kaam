const pick = (a) => a[Math.floor(Math.random() * a.length)];
function shuffled(a) {
  a = a.slice();
  for (let i = a.length - 1; i > 0; i--) {
    let j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
let game = null,
  prize = '';
const savedSource = edition ? 'Sarvam · Bulbul v3' : local && hasClips ? 'Saved Sarvam recording' : 'English practice · eSpeak NG';
function fileset() {
  return [
    pick([
      [0, 'The station', 'Which platform did the train leave from?', '4', '6', '5'],
      [0, 'The station', 'What time does the train depart?', '6:20', '6:02', '6:30'],
      [0, 'The station', 'Which train number did you hear?', '12951', '12915', '12591'],
    ]),
    pick([
      [3, 'The caller', 'Which four digits end the phone number?', '3210', '3201', '2310'],
      [3, 'The caller', 'Which four digits start the phone number?', '9876', '9786', '9768'],
      [2, 'The bill', 'How much should you pay?', '100%', '78.5%', '80%'],
    ]),
    pick([
      [1, 'The drop', 'When does the delivery window close?', '11:45', '10:15', '11:15'],
      [1, 'The drop', 'When does the delivery window open?', '10:15', '10:45', '11:45'],
    ]),
  ].map(([i, label, q, a, b, c]) => {
    const s = scenarios[i];
    return {
      label,
      q,
      a,
      opts: shuffled([a, b, c]),
      id: s.id,
      text: hasClips ? s.text : s.en,
      alt: s.alt,
      source: savedSource,
      wer: hasClips ? by(s.id).wer : null,
    };
  });
}

const language = document.currentScript.dataset.language;
const hindi = language === 'hi-IN';
const ready = live && language !== 'other';
let useLive = ready;
let cleanup = null;
function releaseTape(destination) {
  if (destination !== 'vault') {
    if (prize.startsWith('blob:')) URL.revokeObjectURL(prize);
    prize = '';
    game = null;
  }
  cleanup?.();
  cleanup = null;
}
const icons = {
  play: 'M6 4L20 12 6 20Z',
  pause: 'M6 5v14h3V5zM15 5v14h3V5z',
  duo: 'M15 21v-2a6 6 0 0 0-12 0v2M13 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM16 4a4 4 0 0 1 0 7m1 3q5 1 5 7',
  mic: 'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0ZM5 10v2a7 7 0 0 0 14 0v-2M12 19v3M9 22h6',
  arrow: 'M3 12h17m-6-6 6 6-6 6',
  back: 'M21 12H4m6-6-6 6 6 6',
  phones: 'M3 17v-5a9 9 0 1 1 18 0v5M3 14h4v7H5a2 2 0 0 1-2-2Zm18 0h-4v7h2a2 2 0 0 0 2-2Z',
  restart: 'M4 5v6h6M4 11a8 8 0 1 1 2 7',
  check: 'M4 12l5 5L20 6',
  close: 'M5 5l14 14M5 19L19 5',
  lock: 'M6 10H18V21H6ZM8 10V7a4 4 0 0 1 8 0v3M12 15v2',
  star: 'M12 1V23M1 12H23M4 4L20 20M4 20L20 4',
};
function icon(name) {
  return `<svg class="ic" viewBox="0 0 24 24" fill="${['play', 'pause'].includes(name) ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
}
function modal(title, body) {
  const node = document.createElement('dialog');
  node.setAttribute('aria-label', title);
  node.innerHTML = `<button class="iconBtn" aria-label="Close">${icon('close')}</button><h2>${title}</h2>${body}`;
  document.body.append(node);
  node.querySelector('button').onclick = () => node.close();
  node.onclose = () => node.remove();
  node.showModal();
  return node;
}
$('guide').onclick = () =>
  modal(
    'How to play',
    `
 <ol><li>Play a tape and listen to the whole clue. You can pause or replay at a slower speed.</li>
 <li>Choose the detail you heard. Each correct first guess earns a point. In a solo game, retry missed clues to open all three locks.</li>
 <li>In a duel, both players listen together and take turns choosing in private. One pick each. The highest score after three clues wins.</li></ol>
 <p><b>Human vs AI</b> · Write down the train number, platform and time. Compare with speech recognition in live mode, or practice solo with a recording.</p>
 <p><b>Keyboard</b> · Space to play or pause, 1–3 to answer, Enter to continue.</p>
 <p>Feedback records attempts, replays and clue scripts. A missed answer alone cannot establish a speech error. Review and export from Voice lab.</p>`,
  );
document.addEventListener('click', (e) => {
  if (!$('tools').contains(e.target)) $('tools').open = false;
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('tools').open = false;
  if (
    busy ||
    e.repeat ||
    e.ctrlKey ||
    e.altKey ||
    e.metaKey ||
    document.querySelector('dialog[open]') ||
    $('tools').open ||
    !document.body.classList.contains('vault') ||
    e.target.closest('input,textarea,select,summary,audio')
  )
    return;
  let b;
  if (e.code === 'Space' && (!e.target.closest('button:focus-visible') || e.target.closest('#vplay')))
    b = $('vplay');
  if (/^[123]$/.test(e.key)) b = app.querySelectorAll('[data-guess]')[+e.key - 1];
  if (e.key === 'Enter' && !e.target.closest('button')) b = $('vnext');
  if (b && !b.disabled && !b.hidden) {
    e.preventDefault();
    b.click();
  }
});

function newset() {
  const digit = () => Math.floor(Math.random() * 10);
  const n = '0' + digit() + digit() + digit() + pick([1, 2, 3, 4, 5, 6, 7, 8, 9]);
  const p = pick([3, 4, 7, 9]),
    old = pick([2, 5, 6]),
    t = pick(['15', '30', '45']),
    hour = pick([7, 8, 9]);
  const words = digitWords(n),
    min = { 15: 'pandrah', 30: 'tees', 45: 'paintalis' }[t];
  const hourWord = { 7: 'saat', 8: 'aath', 9: 'nau' }[hour];
  return [
    [
      'The locker',
      'Which locker holds the tape?',
      n,
      n.slice(1),
      n.slice(0, 4) + ((Number(n[4]) + 1) % 10),
      hindi
        ? `Tape locker ${n} mein hai. Shuru ke zero yaad rakhna.`
        : `Your tape is in locker ${n}. Remember the leading zero.`,
      `Locker code. ${words}.`,
    ],
    [
      'The switch',
      'Which gate should you meet at?',
      p,
      old,
      8,
      hindi
        ? `Gate ${old} par mat aana. Plan badal gaya hai, gate ${p} par milna.`
        : `Don't go to gate ${old}. The plan changed. Meet me at gate ${p} instead.`,
      hindi ? `Final gate number ${p} hai.` : `The final meeting point is gate ${p}.`,
    ],
    [
      'The deadline',
      'What time does the studio close?',
      hour + ':' + t,
      hour + ':' + (t === '15' ? '45' : '15'),
      hour - 1 + ':' + t,
      hindi
        ? `Studio ${hour - 1}:${t} par khulega aur ${hour}:${t} par band hoga.`
        : `The studio opens at ${hour - 1}:${t} and closes at ${hour}:${t}.`,
      hindi
        ? `Studio raat ko ${hourWord} bajkar ${min} minute par band hoga.`
        : `Closing time is ${hour} ${{ 15: 'fifteen', 30: 'thirty', 45: 'forty five' }[t]}.`,
    ],
  ].map(([label, q, a, b, c, text, alt]) => ({
    label,
    q,
    a: String(a),
    opts: shuffled([a, b, c].map(String)),
    text,
    alt,
    source: 'Sarvam TTS',
  }));
}
function screen(html) {
  if (!page('vault')) return;
  document.body.classList.add('vault');
  app.innerHTML = '<div class="vwrap">' + html + '</div>';
}
function sourceName() {
  if(edition) return 'Bulbul v3 · English';
  return useLive
    ? 'Sarvam live · ' + (hindi ? 'Hinglish' : 'English')
    : hasClips
      ? 'Saved Sarvam'
      : 'Practice audio';
}
function sourcePanel() {
  if(edition) return modal('About the audio', '<p>Bulbul reads fictional clues. Human vs AI compares your answers with AI answers extracted from a Saaras transcript. The result names each model used.</p><p>'+(edition.hosted?'The server prepares each fixed example on demand and caches it.':'Speech and model answers were generated before publication. Replays do not call an API.')+' Your answers stay in this tab.</p>');
  const d = modal(
    'Clue audio',
    `
 <button class="choice" id="fromLive" ${ready ? '' : 'disabled'}>Sarvam live ${useLive ? '✓' : ''}</button>
 <p>${
   ready
     ? 'Generate fresh ' +
       (hindi ? 'Hinglish' : 'English') +
       ' speech on first play of each clue. A three-clue game normally uses three TTS calls. Extra chunks and rewrites can cost more. Replays reuse the audio.'
     : !local
       ? 'Live synthesis is private. Run python run.py on your computer and open the localhost link.'
       : !live
         ? 'To enable live clues, set SARVAM_API_KEY and your authorized TTS_MODEL_NAME or TTS_MODEL_ID in .env, then restart python run.py.'
         : 'Set TTS_LANG to hi-IN or en-IN and restart for live game prompts.'
 }</p>
 <button class="choice" id="fromFiles">${hasClips ? 'Saved Sarvam clips' : 'Practice audio'} ${!useLive ? '✓' : ''}</button>
 <p>${savedSource}. No API calls. Questions rotate over a fixed set of recordings.</p>`,
  );
  function choose(value) {
    useLive = value;
    d.close();
    lobby();
  }
  $('fromLive').onclick = () => choose(true);
  $('fromFiles').onclick = () => choose(false);
}
function lobby() {
  if (busy) return;
  if (prize.startsWith('blob:')) URL.revokeObjectURL(prize);
  prize = '';
  game = null;
  screen(`<section class="cover">
 <div class="coverCopy">
 <div class="eyebrow"><i></i> Audio mystery &nbsp;/&nbsp; Vol. 01</div>
 <h1>Voice<br><em>Vault</em><span class="burst">${icon('star')}</span></h1>
 <p>Three voice notes. One hidden message.<br>Catch the clues to unlock Side B.</p>
 ${useLive ? '<small class="credit">Sarvam configured · Live play uses credits</small>' : ''}
 <div class="actions"><button id="begin"  class="primary">${icon('play')} Play solo</button>
 <button id="duel">${icon('duo')} 2 players</button></div>
 <button id="stationMode">${icon('phones')} Human vs AI ${icon('arrow')}</button>
 <button class="textBtn" id="makeTape">${icon('mic')} Make a tape for a friend ${icon('arrow')}</button>
 </div>
 <div class="art">
 <svg class="ribbon" aria-hidden="true" viewBox="0 0 650 490"><path d="M75 157C-76 48 49 6 95 64S131 199 246 102M494 348C516 461 614 478 618 400C623 318 458 441 393 453C314 468 296 408 341 382C432 330 565 515 660 424" stroke="#2d2320" stroke-width="8" fill="none"/></svg>
 <button class="flip" id="flip" aria-label="Flip the cassette">${cassette('The Missing Tape')}</button>
 <span class="doodle">flip the tape <svg viewBox="0 0 60 40"><path d="M2 9Q29 37 55 6M40 9L56 4 53 20" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg></span>
 </div></section>
 <div class="rail"><span>${icon('phones')} Headphones recommended</span><span class="railLines"></span>
 <button class="textBtn" id="source"><i class="lamp ${useLive ? 'on' : ''}"></i>${sourceName()} <span>Change</span></button></div>
 <div id="cost">${useLive ? 'Live speech uses credits on first play of each clue. Replays are free.' : ''}</div>`);
  $('source').onclick = sourcePanel;
  $('begin').onclick = () => start(false);
  $('duel').onclick = () => start(true);
  $('stationMode').onclick = openChallenge;
  if(edition)$('stationMode').innerHTML=icon('phones')+' Human vs AI '+icon('arrow');
  if(edition){
    $('makeTape').innerHTML=icon('phones')+' Blind voice battle '+icon('arrow');
    $('makeTape').onclick=()=>stationRound(true);
    $('source').querySelector('span').textContent='About';
    $('cost').textContent=Object.keys(edition.languages).length+' Indian '+(Object.keys(edition.languages).length===1?'language':'languages')+' in Human vs AI · '+(edition.hosted?'On-demand and cached':'Pre-generated audio and AI answers');
  }else $('makeTape').onclick = creator;
  let back = false;
  $('flip').onclick = () => {
    back = !back;
    $('flip').innerHTML = back ? cassette('Message locked', 'B') : cassette('The Missing Tape');
    $('flip').classList.toggle('reverse', back);
    document.querySelector('.doodle').firstChild.textContent = back
      ? 'crack 3 clues '
      : 'flip the tape ';
  };
}
function start(duel, url = '') {
  prize = url;
  game = {
    duel,
    cases: useLive ? newset() : fileset(),
    i: 0,
    score: [0, 0],
    rows: [],
    calls: 0,
    id: Date.now().toString(36),
  };
  roomTape();
}

function timecode(t) {
  const s = Math.floor(t || 0);
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
}
async function paintWave(url, node) {
  // Decode the same WAV the user actually hears, including live Sarvam output.
  try {
    const ctx = new OfflineAudioContext(1, 1, 16000);
    const data = await ctx.decodeAudioData(await (await fetch(url)).arrayBuffer());
    const pcm = data.getChannelData(0),
      step = Math.max(1, Math.floor(pcm.length / 84));
    const peaks = Array.from({ length: 84 }, (_, i) => {
      let high = 0;
      for (let j = i * step; j < (i + 1) * step && j < pcm.length; j++)
        high = Math.max(high, Math.abs(pcm[j]));
      return high;
    });
    const max = Math.max(0.001, ...peaks);
    node.innerHTML = peaks
      .map((v) => `<i style="height:${6 + 94 * Math.sqrt(v / max)}%"></i>`)
      .join('');
  } catch {
    node.classList.add('simple');
  }
}
function roomTape() {
  const g = game,
    c = g.cases[g.i],
    num = g.i + 1;
  const controller = new AbortController();
  let heard = false,
    done = false,
    plays = 0,
    rewritten = false,
    player = 0,
    waiting = false,
    srcInfo = '',
    rate = 1;
  const picks = [];
  let lastRate = 1;
  screen(`<div class="topbar"><button class="textBtn" id="exit">${icon('back')} Leave game</button>
 <span class="eyebrow">Track 0${num} / 03 <span class="locks">${g.cases.map((_, i) => `<i class="${i < g.i ? 'lit' : i === g.i ? 'here' : ''}"></i>`).join('')}</span></span>
 <span class="score" id="score"></span></div>
 <section class="round"><div class="player">
 <div class="artwork">${cassette(c.label)}</div>
 <div class="transport">
 <button id="vplay" aria-label="Play clue" title="Play or pause">${icon('play')}</button>
 <div class="scrub"><div id="waveform" aria-hidden="true"></div><progress aria-label="Clue playback" id="vprogress" max="1" value="0"></progress></div>
 <span id="clock">0:00</span><button id="vslow" title="Playback speed">1×</button></div>
 <audio id="vplayer" hidden></audio>
 <div class="readout"><span id="tapeMode">${sourceName()}</span><span id="meter">${useLive ? 'Ready' : 'Local clip'}</span></div>
 </div>
 <div class="question"><div class="eyebrow" id="turn"></div><h2>${c.q}</h2>
 <p id="vstatus" role="status">Listen to the whole clue to unlock the answers.</p>
 <div class="ans" id="answers">${c.opts.map((x, i) => `<button disabled data-guess="${x}"><kbd>${i + 1}</kbd> ${x}<span></span></button>`).join('')}</div>
 <div id="reaction" aria-live="polite"></div>
 <button class="textBtn" id="valt" hidden>Reword with Sarvam · uses credits</button>
 <button id="vnext" class="primary" hidden></button>
 <button id="offline" hidden>Restart with saved audio</button>
 </div></section>`);
  const a = $('vplayer'),
    v = $('vplay'),
    status = $('vstatus'),
    next = $('vnext'),
    alt = $('valt');
  const buttons = Array.from(app.querySelectorAll('[data-guess]'));
  function score() {
    $('score').textContent = g.duel
      ? `P1  ${g.score[0]}  :  ${g.score[1]}  P2`
      : `${g.score[0]} / 3 first try`;
    $('turn').textContent = g.duel
      ? 'Player ' + (player + 1) + ' · One pick'
      : 'Lock 0' + num + ' / ' + c.label;
  }
  score();
  function enable() {
    buttons.forEach(
      (b) => (b.disabled = busy || waiting || done || !heard || b.dataset.tried === 'yes'),
    );
    v.disabled = busy || waiting || done;
    $('vslow').disabled = alt.disabled = busy || waiting || done;
    $('exit').title = busy
      ? 'Stop waiting. A request already sent may still use credits.'
      : 'Leave this game';
  }
  function transport() {
    const active = !a.paused && !a.ended;
    app.classList.toggle('spin', active);
    v.innerHTML = icon(active ? 'pause' : a.ended ? 'restart' : 'play');
    v.setAttribute('aria-label', active ? 'Pause clue' : a.ended ? 'Replay clue' : 'Play clue');
  }
  function tick() {
    if (!a.isConnected || !a.duration) return;
    const t = a.currentTime / a.duration;
    $('vprogress').value = t;
    $('clock').textContent = timecode(a.duration - a.currentTime);
    $('waveform').style.setProperty('--pos', t * 100 + '%');
    $('waveform')
      .querySelectorAll('i')
      .forEach((el, i) => el.classList.toggle('played', i < 84 * t));
    app.querySelector('.leftRoll')?.setAttribute('r', 109 - t * 28);
    app.querySelector('.rightRoll')?.setAttribute('r', 80 + t * 28);
  }
  a.ontimeupdate = a.onloadedmetadata = tick;
  a.onplay = transport;
  a.onpause = () => {
    if (a.isConnected) transport();
  };
  a.onended = () => {
    plays++;
    lastRate = rate;
    heard = true;
    transport();
    enable();
    status.textContent = g.duel
      ? 'Choose privately, then pass the device.'
      : 'Choose the detail you heard.';
  };
  async function play(rewrite = false) {
    if (busy || waiting || done) return;
    if (!rewrite && !a.paused) {
      a.pause();
      status.textContent = 'Paused. Press play to continue.';
      return;
    }
    busy = true;
    enable();
    $('offline').hidden = true;
    try {
      if (rewrite || !a.src) {
        a.pause();
        if (rewrite || !c.id) {
          status.textContent = 'Generating speech with Sarvam…';
          const r = await render(rewrite ? c.alt : c.text, true, controller.signal);
          g.calls += r.calls;
          srcInfo = 'Sarvam live · ' + r.info;
          $('tapeMode').textContent = 'Sarvam TTS ✓';
          $('meter').textContent =
            g.calls +
            ' call' +
            (g.calls === 1 ? '' : 's') +
            ' · last ' +
            r.times.reduce((x, y) => x + y, 0) +
            ' ms';
          a.src = r.url;
          if (rewrite) {
            rewritten = true;
            alt.hidden = true;
            plays = 0;
            heard = false;
            $('tapeMode').textContent = 'Sarvam · reworded';
          }
        } else {
          if(edition){
            status.textContent='Loading Bulbul audio…';
            const track=await publicTrack(c.id,controller.signal);
            if(controller.signal.aborted)return;
            a.src=track.url;
            srcInfo=c.source;
            $('meter').textContent=edition.hosted?'On demand / cached':'Pre-generated';
          }else{
          status.textContent = 'Loading recording…';
          const res = await fetch((hasClips ? '/clip/' : '/practice/') + c.id, {
            signal: controller.signal,
            headers: { 'X-Session': token },
          });
          if (!res.ok) throw Error('Recording unavailable. Check the audio files.');
          const blob = await res.blob();
          if (controller.signal.aborted) return;
          clipURL = URL.createObjectURL(blob);
          a.src = clipURL;
          srcInfo = c.source;
          }
        }
        paintWave(a.src, $('waveform'));
      }
      a.playbackRate = rate;
      await a.play();
      status.textContent = plays ? 'Replaying the same recording.' : 'Listening…';
    } catch (e) {
      if (controller.signal.aborted) return;
      status.textContent =
        e.name === 'NotAllowedError'
          ? 'Press play to hear the generated audio.'
          : e.message + ' Press play to retry.';
      $('offline').hidden = !useLive;
      if (a.error) a.removeAttribute('src');
    } finally {
      if (!controller.signal.aborted) {
        busy = false;
        enable();
        transport();
      }
    }
  }
  v.onclick = () => play();
  $('vslow').onclick = () => {
    rate = rate === 1 ? 0.8 : 1;
    a.playbackRate = rate;
    $('vslow').textContent = rate + '×';
  };
  alt.onclick = () => play(true);
  $('offline').onclick = () => {
    useLive = false;
    start(g.duel, prize);
  };
  cleanup = () => {
    controller.abort();
    a.onpause = a.ontimeupdate = a.onended = a.onloadedmetadata = a.onplay = null;
  };
  $('exit').onclick = () => {
    busy = false;
    lobby();
  };
  function advance() {
    if (++g.i === g.cases.length) finishTape();
    else roomTape();
  }
  function complete() {
    done = true;
    waiting = false;
    enable();
    score();
    app.querySelector('.locks .here').className = 'lit';
    alt.hidden = true;
    next.hidden = false;
    next.innerHTML = (num === 3 ? 'Reveal Side B' : 'Next clue') + icon('arrow');
    next.onclick = advance;
    status.textContent = g.duel ? 'Correct answer: ' + c.a : 'Lock ' + num + ' open.';
    $('reaction').innerHTML = g.duel
      ? `<span class="pass">Player 1 chose ${picks[0]} · Player 2 chose ${picks[1]}</span>`
      : `<span class="pass">${picks.length === 1 ? 'First try! +1 point' : 'You got it on try ' + picks.length + '.'}</span>`;
    buttons.forEach((b) => {
      if (b.dataset.guess === c.a) {
        b.classList.add('kaam-correct');
        b.lastElementChild.innerHTML = icon('check');
      }
    });
  }
  function submit(b) {
    if (!heard || b.disabled || done || busy || waiting) return;
    a.pause();
    const guess = b.dataset.guess,
      ok = guess === c.a;
    picks.push(guess);
    const row = {
      type: 'Voice Vault',
      round: g.id,
      clue: c.label,
      player: player + 1,
      source: srcInfo,
      script: rewritten ? c.alt : c.text,
      question: c.q,
      expected: c.a,
      selected: guess,
      attempt: g.duel ? 1 : picks.length,
      playback: (rewritten ? 'Reworded' : 'Original') + (lastRate === 1 ? '' : ' · slowed'),
      fullPlays: plays,
      result: ok ? 'Matched' : 'Missed · cause unverified',
      observation: '',
      suggestion: '',
    };
    if (c.wer != null && !rewritten) row.originalWER = (c.wer * 100).toFixed(1) + '%';
    if (g.duel && player === 0) {
      // Don't reveal or save the first player's choice until both have voted.
      waiting = true;
      g.pending = row;
      enable();
      $('answers').hidden = true;
      $('turn').textContent = 'Choice sealed';
      status.textContent = 'Pass the device to Player 2. They can replay for free.';
      next.hidden = false;
      next.textContent = 'Player 2 ready';
      next.onclick = () => {
        waiting = false;
        player = 1;
        plays = 0;
        a.currentTime = 0;
        score();
        transport();
        $('answers').hidden = false;
        next.hidden = true;
        enable();
        status.textContent = 'Pick your answer or replay the tape.';
      };
      return;
    }
    if (g.duel) {
      if (g.pending.selected === c.a) g.score[0]++;
      add(g.pending);
      g.rows.push(g.pending);
      g.pending = null;
    }
    add(row);
    g.rows.push(row);
    if (ok && (g.duel || picks.length === 1)) g.score[player]++;
    if (g.duel || ok) return complete();
    b.dataset.tried = 'yes';
    b.classList.add('kaam-wrong');
    b.lastElementChild.innerHTML = icon('close');
    $('reaction').innerHTML =
      rate === 1
        ? '<span class="miss">Try again. Switch to 0.8× to slow it down.</span>'
        : '<span class="miss">Try again or replay at 0.8×.</span>';
    alt.hidden = !useLive || rewritten;
    status.textContent = 'That combination didn’t work.';
    enable();
  }
  buttons.forEach((b) => (b.onclick = () => submit(b)));
  play();
}
function handoff(url) {
  prize = url;
  screen(`<section class="result"><div>
   <div class="eyebrow">Side B locked</div><h1>Tape ready</h1>
   <p>Pass the device to your friend. When they’re ready, they can start the first clue.</p>
   <small>${sourceName()}${useLive ? ' · Live clues use credits.' : ''}</small>
   <div class="actions"><button id="acceptTape" class="primary">${icon('play')} Start listening</button>
   <button id="discardTape">Discard</button></div>
  </div><div class="artwork">${cassette('For your ears only')}</div></section>`);
  $('acceptTape').onclick = () => start(false, prize);
  $('discardTape').onclick = lobby;
}
function creator() {
  if (busy) return;
  screen(`<div class="topbar"><button class="textBtn" id="cancelTape">${icon('back')} Back</button><span class="eyebrow">Pass & play</span></div>
 <div class="create">
 <div><h2>Leave a message on Side B.</h2><p>Record a surprise, then hand the device to a friend. They’ll have to solve three clues to hear it.</p>
 <div class="miniTape">${cassette('For your ears only', 'B')}</div></div>
 <div><button id="recordTape">${icon('mic')} Record up to 20s</button>
 <audio id="previewTape" controls hidden></audio>
 <small id="micState" role="status">Your recording stays in this tab. Use fictional details.</small>
 <button class="primary" id="seal" hidden>Lock recording ${icon('arrow')}</button>
 <hr><label>Or have Sarvam read your message
 <textarea id="letter" rows="3" maxlength="180" placeholder="Meet me on the roof at sunset…" ${live ? '' : 'disabled'}></textarea></label>
 <button id="speakTape" ${live ? '' : 'disabled'}>Generate & lock</button>
 <small>${live ? 'Typed messages go to Sarvam and may be cached on this computer. Uses credits.' : 'Live speech requires a local API key and model.'}</small>
 <label><input id="freshClues" type="checkbox" ${useLive ? 'checked' : ''} ${ready ? '' : 'disabled'}> Live clues · uses credits</label>
 </div></div>`);
  if (prize.startsWith('blob:')) URL.revokeObjectURL(prize);
  prize = '';
  let url = '',
    recorder,
    timer;
  const lock = (on) => {
    $('letter').disabled = on || !live;
    busy = on;
    for (const id of ['recordTape', 'cancelTape', 'speakTape', 'seal', 'freshClues'])
      $(id).disabled = on;
    $('speakTape').disabled = on || !live;
    $('freshClues').disabled = on || !ready;
  };
  cleanup = () => {
    if (url) URL.revokeObjectURL(url);
    clearInterval(timer);
  };
  $('cancelTape').onclick = lobby;
  const record = $('recordTape'),
    micState = $('micState');
  record.onclick = async () => {
    if (recorder) {
      if (recorder.state === 'recording') recorder.stop();
      return;
    }
    lock(true);
    warn('');
    $('previewTape').pause();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const pieces = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => {
        if (e.data.size) pieces.push(e.data);
      };
      recorder.onstop = () => {
        clearInterval(timer);
        stream.getTracks().forEach((t) => t.stop());
        if (pieces.length) {
          if (url) URL.revokeObjectURL(url);
          url = URL.createObjectURL(new Blob(pieces, { type: recorder.mimeType }));
          $('previewTape').src = url;
          $('previewTape').hidden = $('seal').hidden = false;
        }
        micState.textContent = pieces.length
          ? 'Listen back before locking.'
          : 'No audio captured. Try again.';
        record.textContent = 'Record again';
        recorder = null;
        lock(false);
      };
      recorder.start();
      record.disabled = false;
      record.textContent = 'Stop recording';
      const end = Date.now() + 20000;
      micState.textContent = 'Recording…';
      timer = setInterval(() => {
        micState.textContent =
          'Recording · ' + Math.max(0, Math.ceil((end - Date.now()) / 1000)) + 's left';
        if (Date.now() >= end && recorder.state === 'recording') recorder.stop();
      }, 200);
    } catch {
      stream?.getTracks().forEach((t) => t.stop());
      recorder = null;
      lock(false);
      micState.textContent = 'Allow microphone access on localhost or HTTPS and try again.';
    }
  };
  $('seal').onclick = () => {
    if (!url) return;
    const recording = url;
    url = '';
    useLive = $('freshClues').checked;
    handoff(recording);
  };
  $('speakTape').onclick = async () => {
    const text = $('letter').value.trim();
    if (!text) return warn('Type a message first.');
    lock(true);
    $('speakTape').textContent = 'Recording your message…';
    try {
      const r = await render(text, false);
      lock(false);
      useLive = $('freshClues').checked;
      handoff(r.url);
    } catch (e) {
      lock(false);
      $('speakTape').textContent = 'Generate & lock';
      warn(e.message);
    }
  };
}
function finishTape() {
  const g = game,
    [a, b] = g.score;
  const title = !g.duel ? 'Side B' : a === b ? 'It’s a tie!' : `Player ${a > b ? 1 : 2} wins!`;
  const ending =
    useLive && hindi
      ? 'Yaad hai woh idea jo hum kal se start karne wale the? Tumne aaj start kar diya.'
      : 'Remember the idea we kept putting off until tomorrow? Today, you made a start. This is how we got here.';
  screen(`<div class="topbar"><button class="textBtn" id="backStart">${icon('back')} Home</button>
 <span class="eyebrow">Session complete · ${edition?'Bulbul v3':g.calls+' successful TTS calls for clues'}</span></div>
 <section class="result"><div><div class="eyebrow">${g.duel ? `Player 1 · ${a} &nbsp; / &nbsp; Player 2 · ${b}` : `${a} of 3 on the first try`}</div>
 <h1 class="reveal">${title}</h1>
 ${
   prize
     ? '<p>A message for you.</p><audio id="reward" controls></audio>'
     : `<p>“${ending}”</p>
 ${edition?'<button id="ending">Hear Side B</button><audio id="reward" controls hidden></audio>':useLive ? '<button id="ending">Hear Side B · uses credits</button><audio id="reward" controls hidden></audio>' : '<button id="ending">Hear Side B · device voice</button>'}`
 }
 <div class="actions"><button id="again" class="primary">Play again ${icon('restart')}</button><button id="passOn">Make a tape</button></div></div>
 <div class="artwork">${cassette('You found me!', 'B')}</div></section>
 <details id="vlogs"><summary id="reviewVault">Review clues & export feedback</summary>
 ${g.cases
   .map((c, i) => {
     const rows = g.rows.filter((r) => r.clue === c.label);
     return `<section class="review"><h3>${c.label} · ${c.a}</h3><p>${esc(c.text)}</p><small>${esc(rows[0].source)} · ${rows.map((r) => esc((g.duel ? 'P' + r.player + ': ' : '') + r.selected)).join(' → ')}</small>
  <label>What was hard to hear?<input data-vnote="${i}" maxlength="500"></label>
  <label>How would you say it?<input data-vfix="${i}" maxlength="500"></label></section>`;
   })
   .join('')}
 <button id="downloadVault">Export all feedback</button> <button id="allVault">All feedback</button>
 </details>`);
  if (prize) $('reward').src = prize;
  else if (edition || useLive)
    $('ending').onclick = async () => {
      const btn = $('ending');
      busy = true;
      btn.disabled = true;
      try {
        const r = edition ? await publicTrack('ending') : await render(ending, false);
        $('reward').src = r.url;
        $('reward').hidden = false;
        btn.hidden = true;
        await $('reward')
          .play()
          .catch(() => {});
      } catch (e) {
        warn(e.message);
        btn.disabled = false;
      } finally {
        busy = false;
      }
    };
  else if ('speechSynthesis' in window)
    $('ending').onclick = () => {
      speechSynthesis.cancel();
      speechSynthesis.speak(new SpeechSynthesisUtterance(ending));
    };
  else $('ending').hidden = true;
  $('backStart').onclick = lobby;
  if(edition){
    $('passOn').textContent='Human vs AI';
    $('passOn').onclick=openChallenge;
  }else $('passOn').onclick = creator;
  $('again').onclick = () => {
    if (!busy) {
      start(g.duel, prize);
    }
  };
  $('downloadVault').onclick = () => $('export').click();
  $('allVault').onclick = report;
  for (const k of ['vnote', 'vfix'])
    app.querySelectorAll('[data-' + k + ']').forEach(
      (el) =>
        (el.oninput = () => {
          const row = g.rows.find((r) => r.clue === g.cases[+el.dataset[k]].label);
          row[k === 'vnote' ? 'observation' : 'suggestion'] = el.value;
          persist();
          dirty = true;
        }),
    );
}
function openChallenge() {
  if (busy) return;
  stationRound();
}
$('aiMenu').onclick = openChallenge;
$('vault').onclick = lobby;
const requestedStation = new URLSearchParams(location.search).get('station');
if(edition && Object.prototype.hasOwnProperty.call(edition.languages,requestedStation)){
  stationLanguage=requestedStation;
  stationRound();
}else lobby();
