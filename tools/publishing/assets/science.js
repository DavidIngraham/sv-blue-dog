// Display only computed cases. Hull changes do not modify the route assumptions.
function select(root, name, labels, selected, change) {
  const label = document.createElement('label');
  label.textContent = name;
  const picker = document.createElement('select');
  labels.forEach((text, index) => picker.add(new Option(text, index)));
  picker.selectedIndex = selected;
  picker.addEventListener('change', () => change(picker.selectedIndex));
  label.append(picker);
  root.append(label);
  return picker;
}

function readout(root, heading, values, caution) {
  root.replaceChildren();
  const title = document.createElement('strong');
  title.textContent = heading;
  root.dataset.caution = String(caution);
  const list = document.createElement('dl');
  for (const [name, value] of values) {
    const term = document.createElement('dt');
    const detail = document.createElement('dd');
    term.textContent = name;
    detail.textContent = value;
    list.append(term, detail);
  }
  root.append(title, list);
}

function hull(controls, plot, report, data) {
  const axes = ['beam', 'span', 'sweepDeg'];
  const choices = axes.map((key, i) => {
    const values = [...new Set(data.hulls.map(h => h[key]))].sort((a,b) => a-b);
    const labels = values.map(v => i === 2 ? v + '°' : Math.round(v * 1000) + ' mm');
    return select(controls, ['Hull width', 'Keel span', 'Sweep'][i], labels, 1, draw);
  });
  const reset = document.createElement('button');
  reset.textContent = 'Reset to H1';
  reset.onclick = () => {
    choices.forEach(c => c.selectedIndex = 1);
    draw();
  };
  controls.append(reset);
  function draw() {
    const h = data.hulls.find(r => r.index.every((v,i) => v === choices[i].selectedIndex-1));
    const x = v => 370 - v * 510;
    const y = v => 94 - v * 510;
    const side = (row, col) => x(row[col]) + ',' + y(row[0]);
    const profile = h.profile.map(r => side(r,1)).concat(h.profile.slice().reverse().map(r => side(r,2)));
    const lab = data.lab;
    const water = y(h.water);
    const deck = y(h.profile.at(-1)[0]);
    plot.innerHTML = `<svg viewBox="0 0 740 394" role="img" aria-label="H1 port side. The bow points left. Dashed lines mark dry access. The gold fairing withdraws toward the viewer.">
      <rect y="${water}" width="740" height="${394-water}" fill="#d9eef4"/>
      <polygon points="${profile.join(' ')}" fill="#fdfbf3" stroke="#153f61" stroke-width="3"/>
      <path d="M0 ${water}H740" stroke="#257999" stroke-dasharray="9 6" stroke-width="2"/>
      <rect x="${x(lab.labX+lab.labLength/2)}" y="${deck}" width="${510*lab.labLength}" height="${y(lab.dryFloor)-deck}" fill="#13796f" fill-opacity=".08" stroke="#13796f" stroke-dasharray="6 4" stroke-width="2"/>
      <g font-family="system-ui" font-size="22" fill="#153f61">
        <path d="M${x(lab.labX)} 83V12m-10 11 10-11 10 11" fill="none" stroke="#13796f" stroke-width="3"/>
        <text x="${x(lab.labX-lab.labLength/2)+14}" y="72" fill="#115c54">Dry tray</text>
        <rect x="${x(lab.centreX+lab.length/2)}" y="${y(lab.centreZ+lab.height/2)}" width="${510*lab.length}" height="${510*lab.height}" fill="#dd9437" stroke="#754415" stroke-width="2"/>
        <rect x="${x(lab.centreX+lab.opticSide/2)}" y="${y(lab.centreZ+lab.opticSide/2)}" width="${510*lab.opticSide}" height="${510*lab.opticSide}" fill="#115c54"/>
        <path d="M${x(lab.centreX)-10} ${y(lab.centreZ)}h-171" stroke="#754415" stroke-width="2" fill="none"/>
        <text x="90" y="184" fill="#754415">F1 wet head</text>
        <text x="16" y="${water+30}">Waterline</text>
        <text x="700" y="18" text-anchor="end" font-size="17">Bow →</text>
        <path d="M517 ${water}h14m-7 0V${y(h.profile[0][0])}m-7 0h14" stroke="#153f61" stroke-width="2"/>
        <text x="540" y="250">${Math.round(h.draftM*1000)} mm</text>
        <text x="540" y="277">draft</text>
      </g></svg>`;
    const misses = [['ballastKg','ballast space'],['labSideM','lab clearance'],['trimTravelM','equipment travel'],['initialGMm','initial stability']].filter(([k]) => h[k] < 0);
    const heading = h.screened ? 'Passes the four preliminary checks' : 'Insufficient ' + misses.map(m => m[1]).join(' and ');
    readout(report,heading,[
      ['Loaded mass', h.massKg.toFixed(2)+' kg'],
      ['Spare ballast capacity',h.ballastKg.toFixed(2)+' kg'],
      ['Gross bay margin per side',(h.labSideM*1000).toFixed(1)+' mm'],
      ['Trim travel left',Math.round(h.trimTravelM*1000)+' mm'],
      ['Initial stability (GM)',Math.round(h.initialGMm*1000)+' mm']
    ], !h.screened);
  }
  draw();
}

function passage(controls, plot, report, data) {
  const cases = Object.values(data.passages);
  const picker = select(controls, 'Transit case',
    cases.map(r => r.label), 0, draw);
  const hours = n => n === null ? 'Blocked' : n.toFixed(2)+' h';
  const wh = n => n === null ? 'Unavailable' : n.toFixed(1)+' Wh';
  function draw() {
    const c = cases[picker.selectedIndex];
    const heading = !c.fits ? (c.returnHours === null ? 'No headway on the way home' : 'Trip would use the protected reserve')
      : c.firstSlotReachable ? 'Can reach the first appointment and return' : 'Can return but misses the first appointment';
    plot.textContent = 'Current '+c.current+' m/s downstream · First appointment '+data.intervalHours+' h after launch';
    readout(report,heading,[
      ['Outward',hours(c.outHours)],['Homeward',hours(c.returnHours)],
      ['Transit energy',wh(c.travelWh)],['Margin after a day on site',wh(c.slackWh)]
    ],!c.firstSlotReachable);
  }
  draw();
}

export function renderScience(root, data, view) {
  if (data.configuration !== 'SC-01' || !['hull','passage'].includes(view)) throw new Error('Unknown study');
  root.setAttribute('aria-label', view === 'hull' ? 'SC-01 hull comparison' : 'SC-01 self-deployment comparison');
  root.innerHTML = '<div class="choices"></div><div class="plot"></div><div class="metrics" aria-live="polite"></div>';
  (view === 'hull' ? hull : passage)(...root.children, data);
}
