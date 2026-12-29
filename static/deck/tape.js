// Draw the moving parts independently so the transport follows audio playback.
function cassette(label, side = 'A') {
  const repeat = (n, draw) => Array.from({ length: n }, (_, i) => draw(i)).join('');
  const wheel = (x) => `<g transform="translate(${x} 162)">
    <circle r="43" fill="#121318" stroke="#454749" stroke-width="2"/>
    <circle r="36" fill="#25262a" stroke="#050708" stroke-width="3"/>
    <g class="spool">
    ${repeat(12, (i) => `<path transform="rotate(${i * 30})" d="M-2 -29h4l1 -6h-6Z" fill="#565555"/>`)}
    <circle r="27" fill="#f9f0da" stroke="#98917d" stroke-width="2"/>
    <circle r="19" fill="#15151a"/>
    ${repeat(6, (i) => `<path transform="rotate(${i * 60})" d="M-4 -21h8v7h-8Z" fill="#f9f0da"/>`)}
    <circle r="10" fill="#343335" stroke="#0f0f10" stroke-width="3"/></g></g>`;
  const screw = (x, y, deg) => `<g transform="translate(${x} ${y}) rotate(${deg})">
    <circle r="9" fill="#0c0c0e" stroke="#515055"/><circle r="6" fill="url(#metal)"/>
    <path stroke="#353332" stroke-width="2.2" d="M-4 0H4M0 -4V4"/></g>`;
  return `<svg class="cassette" viewBox="0 0 600 390" aria-hidden="true">
  <defs>
   <linearGradient id="shell" x2=".85" y2="1"><stop stop-color="#4a4b4c"/><stop offset=".4" stop-color="#232529"/><stop offset=".98" stop-color="#111216"/></linearGradient>
   <linearGradient id="metal" x2="1" y2=".75"><stop stop-color="#f5edd8"/><stop offset=".5" stop-color="#767776"/><stop offset=".85" stop-color="#f7f6de"/><stop offset="1" stop-color="#696558"/></linearGradient>
   <pattern id="grooves" patternUnits="userSpaceOnUse" width="5" height="4"><path stroke="#000" opacity=".42" d="M0 0H5"/><path d="M0 2H5" stroke="#fff" opacity=".08"/></pattern>
   <pattern id="vents" width="5" height="4" patternUnits="userSpaceOnUse"><path d="M1 0V4" stroke="#000" stroke-width="2"/><path d="M3 0V4" stroke="#48484a"/></pattern>
   <clipPath id="lens"><rect x="245" y="138" width="110" height="48" rx="7"/></clipPath>
  </defs>
  <rect x="4" y="12" width="592" height="372" rx="23" fill="#0a0a0a"/>
  <rect x="4" y="4" width="592" height="368" rx="22" fill="url(#shell)" stroke="#0e0f11" stroke-width="5"/>
  <rect x="8" y="8" width="584" height="360" rx="18" fill="url(#grooves)" stroke="#757574"/>
  <rect x="22" y="50" width="556" height="225" fill="#111" rx="18"/>
  <rect x="38" y="30" width="524" height="239" rx="14" fill="#f4e8c6" stroke="#141415" stroke-width="4"/>
  <path d="M40 111H560V137H40Z" fill="#ee4330"/><path d="M40 137H560V162H40Z" fill="#fc782b"/>
  <path d="M40 162H560V187H40Z" fill="#fbbc2b"/><path d="M40 187H560V213H40Z" fill="#31867e"/>
  <rect x="54" y="46" width="46" height="49" rx="4" fill="#202124"/>
  <g font-family="Barlow,sans-serif" font-weight="bold"><text x="77" y="85" fill="#f6eacd" text-anchor="middle" font-size="41">${side}</text>
  <text x="540" y="86" text-anchor="end" fill="#29292a" font-size="39">C60</text></g>
  <path d="M114 76H468M114 94H468" stroke="#b3a888"/>
  <text transform="translate(290 83) rotate(-2)" fill="#1b2943" font-family="Pen,cursive" text-anchor="middle" font-size="47">${esc(label)}</text>
  <rect x="119" y="102" width="362" height="120" rx="60" stroke="#fbefd5" stroke-width="4" fill="#15161a"/>
  <rect x="125" y="108" width="350" height="108" rx="54" stroke="#5c5b5a" stroke-width="2" fill="url(#shell)"/>
  <g clip-path="url(#lens)"><rect x="245" y="138" width="110" height="48" fill="#c0b199"/>
  <circle class="leftRoll" cx="181" cy="162" r="109" fill="#362529"/><circle class="rightRoll" cx="419" cy="162" r="80" fill="#362529"/>
  <path d="M241 181L260 138H301L279 187H241M290 187L312 138H325L303 187Z" fill="#fff" opacity=".18"/></g>
  <rect x="245" y="138" width="110" height="48" rx="7" stroke="#0f0e11" stroke-width="4" fill="none"/>
  ${repeat(21, (i) => `<path d="M${250 + i * 5} 193v${i % 5 ? 4 : 9}" stroke="#c9c2ad"/>`)}
  ${wheel(181)}${wheel(419)}
  <g font-size="13" font-family="Mono,monospace" fill="#201e1b">
  <text x="57" y="249">TYPE I • NORMAL</text><text x="300" y="249" text-anchor="middle">NR  ▸  OFF</text><text x="540" y="249" text-anchor="end">STEREO / 60</text></g>
  <path d="M90 369L111 296Q113 288 121 288H479Q487 288 489 296L510 369Z" fill="#222326" stroke="#090b0e" stroke-width="5"/>
  <path d="M92 369L114 296Q115 291 121 291H480Q484 291 486 296L508 369" fill="url(#grooves)" stroke="#656566" stroke-width="1.5"/>
  <path d="M35 292h49v40H35zM516 292h49v40h-49z" fill="url(#vents)"/>
  ${[151, 211, 389, 449].map((x, i) => `<circle cx="${x}" cy="${i === 0 || i === 3 ? 344 : 332}" r="${i === 0 || i === 3 ? 13 : 10}" fill="#08090c" stroke="#515256" stroke-width="2"/>`).join('')}
  <rect x="228" y="364" width="144" height="9" fill="#100e10"/>
  ${screw(24, 24, 20)}${screw(576, 24, 53)}${screw(24, 350, 60)}${screw(576, 350, 33)}${screw(300, 309, 24)}
  </svg>`;
}
