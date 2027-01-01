"use strict";
const $ = id => document.getElementById(id);
const stage = $("stage"), ctx = stage.getContext("2d");
const motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
const rad = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const vector = (lon, lat) => [
  Math.sin(lon * rad) * Math.cos(lat * rad), Math.sin(lat * rad),
  Math.cos(lon * rad) * Math.cos(lat * rad)
];
const land = shores.map(ring => ring.map(p => vector(...p)));
const grid = [];
for (let x = -180; x < 180; x += 15)
  grid.push(Array.from({length: 91}, (_, i) => vector(x, 2*i - 90)));
for (let y = -75; y <= 75; y += 15)
  grid.push(Array.from({length: 181}, (_, i) => vector(i*2 - 180, y)));
let width, height, radius, yaw, pitch, zoom, dragging, accent, spin, start;
let route = [], labels = [], relief, apart, spread, last = 0, dirty = true, rings = [];
let lastGlobe = {}, imageTicket = 0;
const stars = Array.from({length: 250}, () => [Math.random(), Math.random(), Math.random()]);

function resize() {
  const scale = Math.min(2, devicePixelRatio);
  width = stage.clientWidth; height = stage.clientHeight;
  stage.width = width * scale; stage.height = height * scale;
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  radius = Math.min(width * (width <= 700 ? .36 : .296), height * (width <= 700 ? .275 : .337));
  dirty = true;
}
function palette(red) {
  document.documentElement.classList.toggle("red", red);
  $("mode").textContent = red ? "ULTRON" : "JARVIS";
  accent = red ? "#ff674d" : "#4edfff";
  dirty = true;
}
function center() {
  const mid = route[Math.floor(route.length / 2)] || vector(45, 21);
  yaw = relief ? -.16 : -Math.atan2(mid[0], mid[2]);
  pitch = relief ? .12 : Math.asin(clamp(mid[1], -1, 1));
  zoom = 1; spin = !route.length && !relief && motion; dirty = true;
}
function turn(dx, dy) {
  yaw += dx; pitch = clamp(pitch + dy, -Math.PI/2, Math.PI/2);
  spin = false; dirty = true;
}
function scaleBy(d) { zoom = clamp(zoom * Math.exp(d), .48, 4); dirty = true; }

// Great circle in an orthonormal plane. Pick a stable plane for antipodes.
function arc(a, b) {
  const dot = a.reduce((v, x, i) => v + x*b[i], 0);
  const angle = Math.acos(clamp(dot, -1, 1));
  let v = b.map((x, i) => x - dot*a[i]);
  if (Math.hypot(...v) < 1e-8) v = Math.abs(a[1]) < .9 ? [a[2], 0, -a[0]] : [0, a[2], -a[1]];
  const length = Math.hypot(...v);
  return Array.from({length: 121}, (_, j) => {
    const t = j/120;
    return a.map((x, i) => (x*Math.cos(angle*t) + v[i]/length*Math.sin(angle*t)) *
      (1 + .11*Math.sin(angle/2)*Math.sin(Math.PI*t)));
  });
}
function split(value) {
  if (!relief) return;
  apart = value;
  $("split").textContent = apart ? "Reassemble" : "Explode";
  dirty = true;
}
function present(data) {
  if (!data || typeof data !== "object") return;
  if (typeof data.red === "boolean") palette(data.red);
  if (["blue","red"].includes(data.view)) return;
  if (["split","join"].includes(data.view)) { split(data.view === "split"); return; }
  const c = Array.isArray(data.coords) ? data.coords : [];
  if (![0,2,4].includes(c.length) || !c.every((v,i) => Number.isFinite(v) && Math.abs(v) <= (i%2 ? 90 : 180))) return;
  if (c.length && (!Array.isArray(data.names) || data.names.length*2 !== c.length ||
      !data.names.every(n => typeof n === "string" && n.length < 96))) return;
  imageTicket++;
  relief = null; spread = 0; apart = false; $("split").hidden = true;
  if (data.view === "globe") lastGlobe = data;
  labels = c.length ? data.names : [];
  route = c.length === 4 ? arc(vector(c[0],c[1]),vector(c[2],c[3])) : c.length ? [vector(...c)] : [];
  const travel = route.length > 1;
  $("type").textContent = travel ? "GREAT CIRCLE" : "ORBITAL VIEW";
  $("title").textContent = labels.join(" → ") || "Planet Earth";
  $("detail").textContent = travel && Number.isInteger(data.km) ?
    data.km.toLocaleString("en-US") + " km · Approximate" : "Natural Earth · Coastlines";
  if (data.view === "inspect") {
    $("type").textContent = "IMAGE RELIEF";
    $("title").textContent = "Inspect an image";
    $("detail").textContent = "Choose Inspect image to load a PNG or JPEG locally.";
  }
  center(); start = performance.now();
}

function draw(time) {
  requestAnimationFrame(draw);
  const dt = Math.min(100, time - last);
  if (document.hidden || dt < 16 || (!dirty && !spin && spread === +apart &&
      (!motion || route.length < 2 || time-start > 1800))) return;
  last = time; dirty = false;
  if (spin) yaw += dt * .0001;
  spread += (+apart - spread) * (motion ? 1 - Math.exp(-dt / 110) : 1);
  if (Math.abs(spread - +apart) < .002) spread = +apart;
  const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
  const R = radius * zoom;
  function project([x,y,z]) {
    const side = x*cy + z*sy, depth = z*cy - x*sy;
    return [side*R, (depth*sp-y*cp)*R, y*sp+depth*cp];
  }
  function lines(paths, color, alpha, thickness) {
    ctx.beginPath();
    for (const path of paths) {
      let visible = false;
      for (const p of path) {
        const [x,y,z] = project(p);
        if (z >= 0) visible ? ctx.lineTo(x,y) : ctx.moveTo(x,y);
        visible = z >= 0;
      }
    }
    ctx.strokeStyle = color; ctx.globalAlpha = alpha; ctx.lineWidth = thickness; ctx.stroke();
    ctx.globalAlpha = 1;
  }
  function disc(x,y,r,fill) {
    ctx.beginPath(); ctx.arc(x,y,r,0,2*Math.PI);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); } else { ctx.strokeStyle = accent; ctx.stroke(); }
  }
  ctx.clearRect(0,0,width,height);
  ctx.fillStyle = "#badfff";
  for (const [x,y,v] of stars) { ctx.globalAlpha = .15 + .5*v; ctx.fillRect(x*width,y*height,1+v,1+v); }
  ctx.save();
  ctx.translate(width * (width <= 700 ? .5 : .607), height * (width <= 700 ? .58 : .51));
  ctx.globalAlpha = .45; ctx.lineWidth = 1;
  for (let i=0; i<120; i++) {
    ctx.rotate(Math.PI/60);
    ctx.fillStyle = accent;
    ctx.fillRect(0, radius*1.14, 1, i%10 ? 3 : 10);
  }
  ctx.globalAlpha = 1;
  if (relief) {
    const pixels = relief.map(([x,y,z,rgb,band]) => {
      const [u,v,d] = project([x+band*spread*.175,y,z]);
      return [u,v,d,rgb];
    }).sort((a,b) => a[2]-b[2]);
    const dot = Math.max(1.2,R*.012);
    for (const [x,y,,rgb] of pixels) {
      ctx.fillStyle = rgb; ctx.fillRect(x,y,dot,dot);
    }
  } else {
    const glow = ctx.createRadialGradient(0,0,0,0,0,R);
    glow.addColorStop(0,"#061528"); glow.addColorStop(.8,"#081321"); glow.addColorStop(1,accent+"55");
    ctx.shadowColor = accent; ctx.shadowBlur = 24;
    disc(0,0,R,glow); ctx.shadowBlur = 0; disc(0,0,R);
    lines(grid,accent,.18,.8); lines(land,accent,.93,1.2);
    if (route.length) {
      const end = motion ? clamp(Math.ceil((time-start)/1600*route.length),1,route.length) : route.length;
      ctx.shadowBlur = 10; ctx.shadowColor = accent;
      lines([route.slice(0,end)],"#fff6b5",1,2.4);
      const [u,v,d] = project(route[end-1]);
      if (d >= 0) disc(u,v,4,"white");
      ctx.shadowBlur = 0;
      labels.forEach((label,i) => {
        const [x,y,z] = project(i ? route.at(-1) : route[0]);
        if (z < 0) return;
        disc(x,y,4,accent); disc(x,y,8);
        ctx.font = "600 12px system-ui"; ctx.fillStyle = "white"; ctx.textAlign = "center";
        ctx.fillText(label,x,y+(i ? 24 : -15));
      });
    }
  }
  ctx.restore();
  for (const [x,y,r] of rings) disc(x*width,y*height,r);
}

// The selected bitmap stays in memory. Alpha and brightness provide illustrative depth.
$("photo").onclick = () => $("file").click();
$("file").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  const ticket = ++imageTicket;
  try {
    if (file.size > 16*1024*1024 || !["image/png","image/jpeg"].includes(file.type)) throw Error();
    const image = await createImageBitmap(file);
    if (ticket !== imageTicket) { image.close(); return; }
    const ratio = 144 / Math.max(image.width,image.height);
    const sample = document.createElement("canvas");
    const w = sample.width = Math.max(1,Math.round(image.width*ratio));
    const h = sample.height = Math.max(1,Math.round(image.height*ratio));
    const pixels = sample.getContext("2d");
    pixels.drawImage(image,0,0,w,h); image.close();
    const bytes = pixels.getImageData(0,0,w,h).data, points = [];
    for (let y=0; y<h; y++) for (let x=0; x<w; x++) {
      const i = 4*(y*w+x);
      if (bytes[i+3] < 32) continue;
      const light = (bytes[i]*.21+bytes[i+1]*.72+bytes[i+2]*.07)/255;
      points.push([(x-w/2)/80,(h/2-y)/80,(light-.5)*.55,
        'rgb('+bytes[i]+','+bytes[i+1]+','+bytes[i+2]+')',Math.floor(5*x/w)-2]);
    }
    if (!points.length) throw Error();
    relief = points; route = []; spread = 0; split(false); center();
    $("split").hidden = false; $("type").textContent = "LOCAL IMAGE";
    $("title").textContent = "Relief study"; $("detail").textContent = "Illustrative depth · 5 slices";
  } catch {
    if (ticket === imageTicket) $("detail").textContent = "Choose a visible PNG or JPEG up to 16 MB.";
  }
};
$("split").onclick = () => split(!apart);
$("globe").onclick = () => present({...lastGlobe,red:undefined});
$("home").onclick = center;
$("palette").onclick = () => palette(!document.documentElement.classList.contains("red"));
$("plus").onclick = () => scaleBy(.18);
$("minus").onclick = () => scaleBy(-.18);
stage.onpointerdown = e => { stage.setPointerCapture(e.pointerId); dragging = [e.clientX,e.clientY]; spin = false; };
stage.onpointermove = e => {
  if (!dragging) return;
  turn((e.clientX-dragging[0])*.006/zoom,(e.clientY-dragging[1])*.006/zoom);
  dragging = [e.clientX,e.clientY];
};
stage.onlostpointercapture = stage.onpointerup = () => dragging = null;
stage.onwheel = e => { e.preventDefault(); scaleBy(-e.deltaY*.002); };

const hand = new HandState(), pair = new DepthGrip();
function resetHands() {
  hand.reset(); pair.reset(); rings = []; dirty = true;
  $("hint").textContent = "Drag to rotate · Scroll to zoom";
}
function track(frame) {
  const t = frame.stamp*1000;
  if (!Number.isFinite(t)) { resetHands(); return; }
  const both = pair.feed(frame.hands,frame.aspect,t);
  rings = []; dirty = true;
  if (both.block) {
    hand.reset(); scaleBy(both.delta);
    rings = both.points.map(p => [p.x,p.y,11]);
    $("hint").textContent = both.locked ? "Grabbed · Pull to zoom in" : "Pinch with both hands";
    return;
  }
  const h = hand.feed(frame.hands[0],frame.aspect,t);
  $("hint").textContent = h ? h.mode.toUpperCase() : "Hands on · Point to aim";
  if (!h) return;
  rings.push([h.x,h.y,12]);
  if (h.tx !== null) rings.push([h.tx,h.ty,7]);
  if (h.events.includes("rotate")) turn(h.dx*4/zoom,h.dy*4/zoom);
  if (h.events.includes("click")) relief ? split(!apart) : center();
}
function launch() {
  let data = {};
  try { data = JSON.parse(decodeURIComponent(location.hash.slice(1))); } catch {}
  present({view:"globe"});
  present(data);
}
addEventListener("resize",resize);
addEventListener("hashchange",launch);
palette(false); resize(); launch(); requestAnimationFrame(draw);
