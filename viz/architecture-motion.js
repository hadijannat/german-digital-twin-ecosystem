/* Animated readings of directed relationships in the published atlas. */
(() => {
  'use strict';
  const panel = document.getElementById('architecture-motion');
  const data = window.ECOSYSTEM_DATA;
  if (!panel || !data?.edges || !data?.entities) return;

  const $ = id => document.getElementById(id);
  const entities = new Map(data.entities.map(entity => [entity.id, entity]));
  const definitions = [
    { name: 'AAS semantics', ids: ['eclass', 'idta', 'eclipse-digital-twin', 'eclipse-tractus-x'] },
    { name: 'Factory connectivity', ids: ['siemens', 'factory-x', 'eclipse-edc', 'eclipse-dsp'] },
    { name: 'Manufacturing-X', ids: ['bmwe', 'manufacturing-x', 'catena-x', 'cofinity-x'] }
  ];
  const routes = definitions.map(def => ({
    name: def.name,
    nodes: def.ids.map(id => entities.get(id)),
    links: def.ids.slice(1).map((target, i) =>
      data.edges.find(edge => edge.source === def.ids[i] && edge.target === target && edge.target_kind === 'entity'))
  })).filter(route => route.nodes.every(Boolean) && route.links.every(Boolean));
  if (!routes.length) return;

  const svg = $('motion-map');
  const view = $('view-atlas');
  const media = matchMedia('(prefers-reduced-motion: reduce)');
  const prefKey = 'dt-atlas-motion';
  const duration = 4800;
  let route = routes[0];
  let step = 0;
  let elapsed = 0;
  let frame = 0;
  let previousTime = null;
  let inViewport = true;
  let playing = !media.matches && readPreference() !== 'paused';
  let lastWidth = 0;
  let paths = [];
  let stations = [];
  let packet;
  let stage = -1;
  const svgNamespace = 'http://www.w3.org/2000/svg';

  function readPreference() {
    try { return localStorage.getItem(prefKey); } catch { return null; }
  }

  function element(name, attrs, parent, label) {
    const el = document.createElementNS(svgNamespace, name);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    if (label !== undefined) el.textContent = label;
    parent.append(el);
    return el;
  }

  // Each station uses the same axonometric projection, with a symbol for its role.
  function project(x, y, z) {
    return [x - y, (x + y) * .43 - z];
  }
  function vertices(points) { return points.map(p => project(...p).join(',')).join(' '); }

  function block(group, x, y, z, w, d, h) {
    const a = [x, y, z+h], b = [x+w, y, z+h], c = [x+w, y+d, z+h], e = [x, y+d, z+h];
    const face = (side, points) => element('polygon', {class: 'motion-solid motion-'+side, points: vertices(points)}, group);
    face('left', [e, c, [x+w,y+d,z], [x,y+d,z]]);
    face('right', [c, b, [x+w,y,z], [x+w,y+d,z]]);
    face('top', [a,b,c,e]);
  }

  function model(group, id) {
    const stroke = points => element('polyline',{class:'motion-detail',points:vertices(points)},group);
    switch (id) {
      case 'eclass':
        for (const z of [0, 8, 16]) block(group,-14,-10,z,28,20,4);
        stroke([[-7,-5,20],[8,-5,20]]);
        stroke([[-7,0,20],[4,0,20]]);
        break;
      case 'idta': {
        const ring = [[-15,0,17],[0,-15,17],[15,0,17],[0,15,17]];
        for (let i=0;i<4;i++) {
          element('polygon',{class:'motion-solid motion-'+(i%2?'right':'top'),points:vertices([[0,0,37],ring[i],ring[(i+1)%4]])},group);
          element('polygon',{class:'motion-solid motion-'+(i%2?'right':'left'),points:vertices([[0,0,1],ring[i],ring[(i+1)%4]])},group);
        }
        break;
      }
      case 'eclipse-digital-twin':
      case 'eclipse-edc':
        for (const z of [0,10,20]) {
          block(group,-12,-12,z,24,24,6);
          stroke([[4,12,z+3],[9,12,z+3]]);
        }
        break;
      case 'bmwe':
        block(group,-16,-10,0,32,20,3);
        for (const x of [-14,-4,6]) block(group,x,4,3,4,5,18);
        block(group,-16,-10,21,32,20,4);
        break;
      case 'siemens':
      case 'factory-x':
        block(group,3,-8,0,8,8,34);
        for (const x of [-15,-5,5]) {
          block(group,x,-7,0,10,18,12);
          block(group,x,-6,12,4,17,4);
        }
        break;
      case 'cofinity-x':
        block(group,-14,-9,0,11,19,20);
        block(group,3,-7,0,10,14,30);
        break;
      default:
        // Three connected modules denote a network or exchange protocol.
        stroke([[-11,-7,3],[10,-7,3],[4,12,3],[-11,-7,3]]);
        for (const [x,y,h] of [[-11,-7,16],[10,-7,13],[4,12,9]]) block(group,x-4,y-4,0,8,8,h);
    }
  }

  const layers = {
    '1-bedrock':['L1 · FOUNDATIONS','bedrock'],
    '2-core-governance':['L2 · GOVERNANCE','core'],
    '3-dataspace-infra':['L3 · DATASPACES','dataspace'],
    '4-ecosystem-apps':['L4 · APPLICATIONS','ot'],
    'cross-cutting':['OPEN SOURCE','oss']
  };

  function drawStation(node, x, y, compact) {
    const [label, color] = layers[node.layer];
    const group = element('g', {
      class:'motion-station', transform:`translate(${x} ${y})`, role:'button', tabindex:'0',
      'aria-label':`Inspect ${node.short_name} and its sources`,
      'data-open-kind':'entity','data-open-id':node.id, style:`color:var(--c-${color})`
    },svg);
    element('title',{},group,`Inspect ${node.name}`);
    const hitWidth = compact ? 136 : 158;
    element('rect',{class:'station-focus',x:-hitWidth/2,y:-51,width:hitWidth,height:105,rx:6},group);
    const plate = element('g',{},group);
    element('polygon',{class:'station-floor',points:vertices([[-25,-25,0],[25,-25,0],[25,25,0],[-25,25,0]])},plate);
    for (const n of [-15,-5,5,15]) {
      for (const line of [[[-25,n,0],[25,n,0]],[[n,-25,0],[n,25,0]]])
        element('polyline',{class:'station-grid',points:vertices(line)},plate);
    }
    element('polyline',{class:'station-rim',points:'-50,3 0,25 50,3'},plate);
    model(element('g',{class:'motion-model'},group),node.id);
    element('text',{class:'station-name','text-anchor':'middle',y:40},group,node.short_name);
    element('text',{class:'station-level','text-anchor':'middle',y:53},group,label);
    return group;
  }

  function drawMap(force = false) {
    const width = Math.round(panel.clientWidth);
    if (!width || (!force && width === lastWidth)) return;
    lastWidth = width;
    const compact = width < 690;
    panel.classList.toggle('is-compact',compact);
    const w = compact ? 340 : Math.max(690,width);
    const h = compact ? 238 : 172;
    const points = compact ? [[80,55],[260,55],[260,170],[80,170]] :
      Array.from({length:4},(_,i)=>[w*(i+.5)/4,91]);
    svg.setAttribute('viewBox',`0 0 ${w} ${h}`);
    svg.replaceChildren();
    paths = route.links.map((edge,i) => {
      const [x,y] = points[i], [nx,ny] = points[i+1];
      const group = element('g',{class:'motion-link'},svg);
      let d, tip, angle, verb;
      if (ny !== y) {
        d = `M ${x+47} ${y} C ${w-7} ${y}, ${w-10} ${y+8}, ${w-10} ${y+30} V ${ny-30} Q ${w-10} ${ny}, ${nx+48} ${ny}`;
        tip = [nx+48,ny]; angle=180;
      } else {
        const dir = Math.sign(nx-x);
        tip = [nx-dir*50,ny]; angle = dir>0 ? 0 : 180;
        d = `M ${x+dir*50} ${y} L ${tip[0]} ${ny}`;
        if (!compact && Math.abs(nx-x)>215) verb = [(x+nx)/2,y-12];
      }
      const path=element('path',{class:'motion-track',d},group);
      const trail=element('path',{class:'motion-trail',d,pathLength:100,'aria-hidden':'true'},group);
      element('path',{class:'motion-arrow',d:'M 0 0 L -7 -3.5 L -7 3.5 Z',transform:`translate(${tip.join(' ')}) rotate(${angle})`},group);
      if (verb) element('text',{class:'motion-verb',x:verb[0],y:verb[1]},group,edge.type.replaceAll('_',' '));
      return {group,path,trail,length:path.getTotalLength()};
    });
    stations = route.nodes.map((node,i)=>drawStation(node,...points[i],compact));
    packet = element('g',{class:'motion-packet','aria-hidden':'true'},svg);
    element('circle',{r:8,opacity:.15},packet);
    element('circle',{r:4.2,opacity:.48},packet);
    element('circle',{r:2.6},packet);
    renderStep();
  }

  function paint() {
    const line = paths[step];
    if (!line) return;
    const fraction = elapsed/duration;
    const distance = Math.min(1, Math.max(0,(fraction-.12)/.66));
    const point = line.path.getPointAtLength(distance*line.length);
    packet.setAttribute('transform',`translate(${point.x} ${point.y})`);
    // The illuminated segment grows from the source and follows the moving signal.
    const tail = Math.min(13, distance*100);
    line.trail.setAttribute('stroke-dasharray',`${tail} 110`);
    line.trail.setAttribute('stroke-dashoffset',String(tail-distance*100));
    const phase = fraction < .22 ? 0 : fraction < .72 ? 1 : 2;
    if (phase !== stage) {
      stage = phase;
      stations.forEach((s,i)=>s.classList.toggle('is-energized',(phase===0 && i===step) || (phase===2 && i===step+1)));
    }
  }

  function renderStep() {
    const edge = route.links[step];
    $('motion-counter').textContent = (step+1)+' / '+route.links.length;
    $('motion-pair').textContent = route.nodes[step].short_name+' → '+route.nodes[step+1].short_name;
    $('motion-caption').textContent = edge.label;
    paths.forEach((link,i)=>link.group.classList.toggle('is-current',i===step));
    stations.forEach((station,i)=>{
      station.classList.toggle('is-current',i===step);
      station.classList.toggle('is-next',i===step+1);
    });
    stage = -1;
    paint();
  }

  function tick(now) {
    frame = 0;
    if (previousTime !== null) elapsed += Math.min(now-previousTime,100);
    previousTime = now;
    if (elapsed >= duration) {
      elapsed %= duration;
      step = (step+1)%route.links.length;
      renderStep();
    } else paint();
    frame = requestAnimationFrame(tick);
  }

  function sync() {
    const setting = playing ? 'playing' : 'paused';
    document.documentElement.dataset.atlasMotion = setting;
    $('motion-play-text').textContent = playing ? 'Pause' : 'Play';
    $('motion-play-icon').textContent = playing ? 'Ⅱ' : '▶';
    $('motion-play').setAttribute('aria-label',playing ? 'Pause animation' : 'Play animation');
    const visible = playing && !document.hidden && !view.hidden && inViewport;
    if (visible && !frame) frame = requestAnimationFrame(tick);
    if (!visible && frame) { cancelAnimationFrame(frame); frame = 0; }
    if (!visible) previousTime = null;
  }

  function setPlaying(value) {
    playing = value;
    try { localStorage.setItem(prefKey,value?'playing':'paused'); } catch { /* works offline without storage */ }
    sync();
  }
  function announceSelection() {
    const edge = route.links[step];
    $('motion-announcement').textContent = route.name + ', ' + (step+1) + ' of ' + route.links.length +
      '. ' + route.nodes[step].short_name + ' to ' + route.nodes[step+1].short_name + '. ' + edge.label + '.';
  }
  function manualStep(offset) {
    setPlaying(false);
    step = (step+offset+route.links.length)%route.links.length;
    elapsed = duration*.43;
    renderStep();
    announceSelection();
  }

  const routeButtons = routes.map(item => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = item.name;
    button.setAttribute('aria-pressed',String(item===route));
    button.addEventListener('click',()=>{
      route = item;
      step = 0; elapsed = 0; previousTime = null;
      routeButtons.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(routes[i]===route)));
      drawMap(true);
      announceSelection();
    });
    $('motion-routes').append(button);
    return button;
  });
  $('motion-play').addEventListener('click',()=>setPlaying(!playing));
  $('motion-prev').addEventListener('click',()=>manualStep(-1));
  $('motion-next').addEventListener('click',()=>manualStep(1));
  svg.addEventListener('keydown',event=>{
    const station = event.target.closest('.motion-station');
    if (!station || !['Enter',' '].includes(event.key)) return;
    event.preventDefault();
    station.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  });
  media.addEventListener('change',()=>{ playing=!media.matches && readPreference()!=='paused'; sync(); });
  document.addEventListener('visibilitychange',sync);
  new MutationObserver(sync).observe(view,{attributes:true,attributeFilter:['hidden']});
  new IntersectionObserver(entries=>{ inViewport=entries[0].isIntersecting; sync(); }).observe(panel);
  new ResizeObserver(()=>drawMap()).observe(panel);
  panel.hidden = false;
  drawMap(true);
  sync();
})();
