// One shared recording per attempt. Audio and API credentials never enter feedback.
async function stationClip(signal) {
  if(edition)return publicTrack(stationLanguage,signal);
  if (!useLive) {
    const s = scenarios[0];
    const response = await fetch((hasClips ? '/clip/' : '/practice/') + s.id, {
      headers: { 'X-Session': token },
      signal,
    });
    if (!response.ok) throw Error('Recording unavailable. Check the practice files.');
    const blob = await response.blob();
    if (signal.aborted) return;
    clipURL = URL.createObjectURL(blob);
    return { url: clipURL, fields: s.answers, script: hasClips ? s.text : s.en, source: savedSource };
  }
  const res = await fetch('/qa/station', { method: 'POST', headers: { 'X-Session': token }, signal });
  const data = await res.json().catch(() => null);
  if (!res.ok || !data?.audio)
    throw Error(data?.detail || 'Station unavailable. Restart the local server.');
  const { audio, ...row } = data;
  return { ...row, source: 'Sarvam live', url: 'data:audio/wav;base64,' + audio };
}

function stationRound(blind = false) {
  const remote = !!edition || useLive;
  const labels = ['Train number', 'Platform', 'Departure time'];
  const controller = new AbortController();
  const { signal } = controller;
  const test = edition ? '007042' : pick(['007042', '001209', '009315', '004078', '006051']);
  const scripts = shuffled([test, digitWords(test)]).map((id) =>
    hindi
      ? `Parcel ka reference ${id} hai. Kripya confirm karein.`
      : `Your parcel reference is ${id}. Please confirm.`,
  );
  const tracks = blind ? ['A', 'B'] : [''];
  const caption = blind
    ? 'Blind voice battle'
    : remote
      ? 'Human vs AI'
      : 'Human vs AI · Station practice';
  const heading = blind ? 'Which code sounds clearer?' : 'Catch the train';
  const subtitle = blind
    ? 'Same parcel ID, two readings. Listen to both before you vote.'
    : remote
      ? 'You and Sarvam hear the same announcement. Who catches more details?'
      : 'Write down what you hear. This saved recording has no AI opponent.';
  screen(`<section class="station">
    <div class="stationNav"><button class="textBtn" id="stExit">${icon('back')} Home</button>
    ${remote ? `<button class="textBtn" id="stSwap">${blind ? 'Human vs AI' : 'Blind voice battle'} ${icon('arrow')}</button>` : ''}</div>
    <div class="journey">
    <div class="concourse"><div class="eyebrow"><i></i>${caption}</div>
    <h1>${heading}</h1><p>${subtitle}</p>${edition&&!blind?languages():""}
    ${
      !remote
        ? `<div class="liveHint"><b>AI opponent offline</b><br>${esc(setupMessage())}
    ${ready ? '<button class="textBtn" id="enableAI">Use Sarvam live →</button>' : ''}</div>`
        : ''
    }
    <div class="radioBox">
      <div class="stLabel"><b>${blind ? 'PARCEL DESK' : 'STATION PA'}</b><span id="stSource">${edition?'Bulbul v3':remote ? 'Awaiting audio' : esc(savedSource)}</span></div>
      ${tracks
        .map(
          (t, i) => `<div class="stTrack">
      <button class="textBtn" id="listen${i}" aria-label="Play ${t || 'announcement'}">${icon('play')}${t}</button>
      <div class="bars" id="bars${i}"></div><small id="clock${i}">–:––</small>
      <audio id="track${i}" preload="auto"></audio></div>`,
        )
        .join('')}
      <div class="stStatus" role="status" id="stStatus">${remote ? (blind ? 'Play both tracks. Replays use the same audio.' : 'Press play to hear the announcement.') : 'Press play to start.'}</div>
    </div>
    <small class="stCost">${edition?(edition.hosted?'Prepared on demand and cached for replay.':'Pre-generated Bulbul audio and saved model results. No API calls during play.'):remote ? (blind ? 'Typically two TTS calls. Extra chunks use credits.' : 'Up to three live calls per round for speech, transcription and field extraction.') + ' Replays are free.' : 'No API calls. Choose Sarvam live from the home screen to compete.'}</small>
    <button class="textBtn" id="stPractice" hidden>Switch to saved audio ${icon('arrow')}</button>
    </div>
    <section class="ticket"><div class="stLabel"><b>${blind ? 'Listening slip' : 'Departure ticket'}</b><span class="barcode" aria-hidden="true"></span></div>
    <div id="tear">
    ${
      blind
        ? `<h2>Pick a reading</h2><p>Which version makes each digit easier to catch?</p><div class="vote">${['A', 'B', 'Tie'].map((x) => `<button data-vote="${x}" disabled>${x}</button>`).join('')}</div>`
        : `<form id="stForm" autocomplete="off"><h2>What did you hear?</h2>
      <div class="stFields">${labels.map((name, i) => `<label>${name}<input type="text" id="field${i}" placeholder="${['00000', '–', 'H:MM'][i]}" maxlength="${[12, 3, 5][i]}" inputmode="${i === 2 ? 'text' : 'numeric'}" /></label>`).join('')}</div>
      <button id="stSubmit" class="primary" disabled>Lock in answers ${icon('arrow')}</button></form>`
    }
    <small id="stHelp">${blind ? 'Listen to both tracks to unlock voting.' : 'Finish the audio to unlock scoring. Blank fields count as misses.'}</small>
    </div></section></div></section>`);
  const status = $('stStatus'),
    audio = tracks.map((_, i) => $('track' + i));
  const results = [],
    plays = tracks.map(() => 0);
  let ticker;
  let pending = false,
    finished = false;
  cleanup = () => {
    clearInterval(ticker);
    controller.abort();
    for (const a of audio) {
      a.onpause = a.onended = a.ontimeupdate = a.onloadedmetadata = a.onplay = a.onerror = null;
      a.pause();
      a.removeAttribute('src');
      a.load();
    }
  };
  $('stExit').onclick = lobby;
  if($('stationLanguage'))$('stationLanguage').onchange=e=>{
    stationLanguage=e.target.value;
    stationRound();
  };
  if ($('enableAI'))
    $('enableAI').onclick = () => {
      useLive = true;
      stationRound();
    };
  if (remote) $('stSwap').onclick = () => stationRound(!blind);
  $('stPractice').onclick = () => {
    useLive = false;
    stationRound();
  };
  const setMessage = (msg) => {
    status.textContent = msg;
  };
  audio.forEach((a, i) => {
    const btn = $('listen' + i),
      bars = $('bars' + i);
    function transport() {
      btn.innerHTML = icon(a.paused ? 'play' : 'pause') + tracks[i];
      btn.setAttribute('aria-label', (a.paused ? 'Play ' : 'Pause ') + (tracks[i] || 'announcement'));
    }
    a.onpause = a.onplay = transport;
    a.ontimeupdate = a.onloadedmetadata = () => {
      if (!Number.isFinite(a.duration)) return;
      $('clock' + i).textContent = timecode(a.duration - a.currentTime);
      bars
        .querySelectorAll('i')
        .forEach((el, n) => el.classList.toggle('lit', n < (84 * a.currentTime) / a.duration));
    };
    a.onended = () => {
      plays[i]++;
      if (finished) return;
      if (results[i].unavailable) {
        $('stHelp').textContent = results[i].unavailable + ' · Solo scoring only.';
        $('stSubmit').disabled = false;
        setMessage('Ready for solo scoring.');
        return;
      }
      if (plays.every(Boolean)) {
        $('stHelp').textContent = blind
          ? 'Vote to reveal the wording.'
          : 'One point per detail. Blank fields count as misses.';
        document.querySelectorAll('[data-vote],#stSubmit').forEach((el) => (el.disabled = false));
        setMessage(
          blind
            ? 'Both tracks heard. Cast your vote.'
            : 'Ready to score. Replay if you need another listen.',
        );
      } else setMessage('Now play the other track.');
    };
    btn.onclick = async () => {
      if (pending) return;
      if (!a.paused) {
        a.pause();
        setMessage('Paused');
        return;
      }
      audio.forEach((x) => x.pause());
      pending = true;
      try {
        if (!a.src) {
          audio.forEach((_, n) => ($('listen' + n).disabled = true));
          setMessage(
            edition?'Loading Sarvam audio…':!remote
              ? 'Loading saved audio…'
              : blind
                ? 'Generating track ' + tracks[i] + '…'
                : 'Generating speech and checking what Sarvam heard…',
          );
          const start = Date.now();
          const progress = status.textContent;
          const showElapsed = () =>
            setMessage(progress + ' ' + Math.floor((Date.now() - start) / 1000) + 's');
          ticker = setInterval(showElapsed, 1000);
          const r = blind ? (edition?await publicTrack(scripts[i].includes(test)?'code':'digits',signal):await render(scripts[i],true,signal)) : await stationClip(signal);
          clearInterval(ticker);
          if (signal.aborted) return;
          results[i] = r;
          a.src = r.url;
          $('stPractice').hidden = true;
          paintWave(a.src, bars);
        }
        if (remote) {
          const r = results[i];
          const ms = blind ? r.times.reduce((n, x) => n + x, 0) : r.tts_ms;
          $('stSource').textContent = edition?'Bulbul · '+r.language:'Sarvam TTS ✓ ' + ms + ' ms';
        }
        await a.play();
        if (signal.aborted) return;
        setMessage(
          results[i].unavailable
            ? results[i].unavailable + ' · Solo scoring only.'
            : plays[i]
              ? 'Replaying the same audio.'
              : 'Listening…',
        );
      } catch (e) {
        if (signal.aborted) return;
        setMessage(
          e.name === 'NotAllowedError'
            ? 'Press play again to start playback.'
            : e.message + ' Press play to retry.',
        );
        $('stPractice').hidden = !!edition || !remote;
        if (a.error) a.removeAttribute('src');
      } finally {
        clearInterval(ticker);
        pending = false;
        if (!signal.aborted) audio.forEach((_, n) => ($('listen' + n).disabled = false));
      }
    };
  });
  function reveal(html, row) {
    finished = true;
    audio.forEach((a) => a.pause());
    add(row);
    $('tear').innerHTML =
      html +
      `<div class="stAgain"><button class="primary" id="stNext">${remote ? 'Next round' : 'Try again'} ${icon('arrow')}</button><button class="textBtn" id="stLog">Feedback</button></div>`;
    if(edition)$('stNext').innerHTML=(blind||Object.keys(edition.languages).length===1?'Play again':'Next language')+icon('arrow');
    $('stNext').onclick=()=>{if(edition&&!blind)nextLanguage();stationRound(blind)};
    $('stLog').onclick = report;
    if (edition && !blind) {
      const link = new URL('/', location.origin);
      link.searchParams.set('station', stationLanguage);
      const copy = document.createElement('button');
      copy.className = 'textBtn';
      copy.id = 'copyRound';
      copy.textContent = 'Copy challenge link';
      $('tear').append(copy);
      copy.onclick = async () => {
        try {
          await navigator.clipboard.writeText(link.href);
          copy.textContent = 'Challenge link copied';
        } catch {
          const input = document.createElement('input');
          input.value = link.href;
          input.readOnly = true;
          input.setAttribute('aria-label', 'Copy this challenge link');
          copy.replaceWith(input);
          input.select();
        }
      };
    }
    $('tear').tabIndex = -1;
    $('tear').focus({ preventScroll: true });
    $('tear').scrollIntoView({ block: 'nearest' });
    setMessage('Saved to Feedback. Replay to check what you heard.');
  }
  if (blind) {
    for (const button of app.querySelectorAll('[data-vote]'))
      button.onclick = () => {
        if (finished || !plays.every(Boolean)) return;
        const vote = button.dataset.vote;
        const reading = (s) => (s.includes(test) ? 'Written code' : 'Spelled digits');
        const winner = vote === 'Tie' ? 'Equally clear' : reading(scripts[vote === 'A' ? 0 : 1]);
        reveal(
          `<h2>${winner}</h2><p>Your vote · ${vote}</p>${scripts.map((s, i) => `<p><b>${tracks[i]} · ${reading(s)}</b><br>${esc(s)}</p>`).join('')}<small>One preference for this pair. Both clips use the same voice.</small>`,
          {
            type: 'Blind voice battle',
            source: edition?'Bulbul v3':'Sarvam live',
            vote,
            winner,
            A: scripts[0],
            B: scripts[1],
            plays: plays.join(' / '),
            ttsMs: results.map((r) => r.times.join('+')).join(' / '),
          },
        );
      };
    return;
  }
  $('stForm').onsubmit = (e) => {
    e.preventDefault();
    if (finished || !plays[0]) return;
    const r = results[0];
    const mine = labels.map((name, i) => normValue($('field' + i).value, name));
    if (mine[2].match(/^\d{3,4}$/))
      mine[2] = normValue(mine[2].slice(0, -2) + ':' + mine[2].slice(-2), labels[2]);
    if (mine.some((x, i) => x && !(i === 2 ? /^\d{1,2}:\d{2}$/ : /^\d+$/).test(x))) {
      $('stHelp').textContent = 'Use digits for train and platform, and H:MM for time.';
      return;
    }
    const score = (values) => values.filter((v, i) => v === r.fields[i]).length;
    const human = score(mine),
      ai = r.ai ? score(r.ai) : null;
    const winner =
      ai === null ? 'Solo score' : human === ai ? 'A draw' : human > ai ? 'You win' : 'AI wins';
    const cell = (v, i) =>
      `<td class="${v === r.fields[i] ? 'hit' : 'miss'}">${v === r.fields[i] ? '✓' : '×'} ${esc(v || '—')}</td>`;
    const trail = r.ai
      ? `Speech ${r.tts_ms} ms · STT ${r.stt_ms} ms · Extraction ${r.extract_ms} ms`
      : '';
    reveal(
      `<h2>${winner}</h2><div class="duelScore">You ${human}/3 ${r.ai ? ' &nbsp; · &nbsp; ' + esc(r.opponent || 'AI') + ' ' + ai + '/3' : ''}</div>
      <table><thead><tr><th>Detail</th><th>Key</th><th>You</th>${r.ai ? '<th>AI</th>' : ''}</tr></thead>
      <tbody>${['Train', 'Platform', 'Time'].map((name, i) => `<tr><th>${name}</th><td>${esc(r.fields[i])}</td>${cell(mine[i], i)}${r.ai ? cell(r.ai[i], i) : ''}</tr>`).join('')}</tbody></table>
      ${r.unavailable ? `<p>${esc(r.unavailable)}. No AI score.</p>` : ''}
      ${edition?modelsReport(r,score):`<details><summary>Review the announcement</summary><p>${esc(r.script)}</p>
      ${r.transcript ? `<p><b>Speech transcript</b><br>${esc(r.transcript)}</p>` : ''}
      <small>${trail} ${r.ai ? 'A miss can come from speech, transcription or field extraction.' : ''}</small></details>`}`,
      {
        type: r.ai ? 'Human vs AI' : 'Station solo',
        source: r.source,
        ...(edition?{opponent:r.opponent || 'Unavailable',language:r.languageName,translation:r.translation||'Unavailable',gemma:r.gemma?.join(' / ')||'Unavailable',repeatProbability:r.repeat??'Unavailable'}:{}),
        script: r.script,
        answerKey: r.fields.join(' / '),
        listener: mine.join(' / '),
        listenerScore: human + '/3',
        plays: plays[0],
        transcript: r.transcript || '—',
        ...(r.ai
          ? { aiFields: r.ai.map((x) => x ?? '—').join(' / '), aiScore: ai + '/3', latency: trail }
          : { reason: r.unavailable || 'Saved recording' }),
      },
    );
  };
}
