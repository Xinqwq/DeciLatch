'use strict';

// Positions and velocities use stage coordinates in CSS pixels and seconds.
function collide(a, b) {
  const x = b.x - a.x, y = b.y - a.y;
  const distance = Math.hypot(x, y);
  const overlap = a.r + b.r - distance;
  if (overlap <= 0) return;
  const nx = distance ? x / distance : 1, ny = distance ? y / distance : 0;
  const ma = a.held ? 0 : 1 / (a.r * a.r);
  const mb = b.held ? 0 : 1 / (b.r * b.r);
  if (!ma && !mb) return;
  const weight = ma / (ma + mb);
  const speed = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
  const impulse = 1.78 * Math.max(0, speed);
  for (const [p, share] of [[a, -weight], [b, 1 - weight]]) {
    p.x += nx * overlap * share;
    p.y += ny * overlap * share;
    p.vx += nx * impulse * share;
    p.vy += ny * impulse * share;
  }
}

function confine(p, bounds) {
  const left = bounds.left + p.r, right = bounds.right - p.r;
  const bottom = bounds.height - p.r;
  if (p.x < left || p.x > right) {
    p.vx = (p.x < left ? 1 : -1) * Math.abs(p.vx) * .72;
    p.x = Math.max(left, Math.min(right, p.x));
  }
  if (p.y < p.r || p.y > bottom) {
    p.vy = (p.y < p.r ? 1 : -1) * Math.abs(p.vy) * .72;
    p.y = Math.max(p.r, Math.min(bottom, p.y));
  }
}

function advance(items, bounds, dt) {
  // Short steps keep a fast throw from crossing a smaller icon between frames.
  const count = Math.ceil(dt * 160), step = dt / count;
  for (let i = 0; i < count; i++) {
    for (const p of items) {
      if (p.held) continue;
      const damping = Math.exp(-2.05 * step);
      p.vx *= damping;
      p.vy *= damping;
      p.x += p.vx * step;
      p.y += p.vy * step;
    }
    for (let a = 0; a < items.length; a++)
      for (let b = a + 1; b < items.length; b++) collide(items[a], items[b]);
    for (const p of items) confine(p, bounds);
  }
}

function launchIcons(stage) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const items = [...stage.querySelectorAll('.mark')].map(el => ({el, vx:0, vy:0}));
  let bounds, raf, previous, drag;

  function paint() {
    for (const p of items) {
      p.el.style.translate = (p.x - p.homeX) + 'px ' + (p.y - p.homeY) + 'px';
    }
  }

  function measure() {
    const box = stage.getBoundingClientRect();
    const edge = Math.min(64, Math.max(0, box.left - 5));
    const old = bounds;
    bounds = {left:-edge, right:box.width + edge, width:box.width, height:box.height};
    for (const p of items) {
      const rect = p.el.getBoundingClientRect();
      p.r = p.el.offsetWidth * .56;
      p.homeX = p.el.offsetLeft + p.el.offsetWidth / 2;
      p.homeY = p.el.offsetTop + p.el.offsetHeight / 2;
      p.x = old ? p.x * box.width / old.width : rect.left + rect.width / 2 - box.left;
      p.y = old ? p.y * box.height / old.height : rect.top + rect.height / 2 - box.top;
      confine(p, bounds);
    }
    stage.classList.add('playing');
    paint();
  }

  function tick(now) {
    const dt = Math.min(.05, Math.max(.001, (now - previous) / 1000));
    previous = now;
    advance(items, bounds, dt);
    let moving = false;
    for (const p of items) {
      if (p.held) continue;
      if (reduced.matches || Math.hypot(p.vx, p.vy) < 7) p.vx = p.vy = 0;
      else moving = true;
    }
    paint();
    raf = moving ? requestAnimationFrame(tick) : 0;
  }

  function wake() {
    if (raf) return;
    previous = performance.now();
    raf = requestAnimationFrame(tick);
  }

  new ResizeObserver(() => {
    if (bounds) { measure(); wake(); }
  }).observe(stage);

  for (const p of items) {
    const el = p.el;
    el.onpointerdown = e => {
      if (drag || !e.isPrimary || e.button !== 0) return;
      if (!bounds) measure();
      el.setPointerCapture(e.pointerId);
      p.held = true;
      p.vx = p.vy = 0;
      drag = {p, id:e.pointerId, x:e.clientX, y:e.clientY, time:e.timeStamp};
    };
    el.onpointermove = e => {
      if (drag?.p !== p || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!dx && !dy) return;
      const dt = Math.max(.008, (e.timeStamp - drag.time) / 1000);
      const speed = Math.min(1 / dt, 2400 / Math.max(1, Math.hypot(dx, dy)));
      const mix = Math.min(1, dt * 50);
      p.vx += (dx * speed - p.vx) * mix;
      p.vy += (dy * speed - p.vy) * mix;
      const steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / p.r));
      for (let i = 0; i < steps; i++) {
        p.x += dx / steps;
        p.y += dy / steps;
        confine(p, bounds);
        for (const other of items) if (other !== p) collide(p, other);
      }
      drag.x = e.clientX;
      drag.y = e.clientY;
      drag.time = e.timeStamp;
      paint();
      wake();
    };
    el.onpointerup = el.onpointercancel = el.onlostpointercapture = e => {
      if (drag?.p !== p || e.pointerId !== drag.id) return;
      if (e.type === 'pointerup') el.onpointermove(e);
      if (e.type !== 'pointerup' || e.timeStamp - drag.time > 85 || reduced.matches) p.vx = p.vy = 0;
      p.held = false;
      drag = null;
      wake();
    };
  }
}

launchIcons(document.querySelector('.stage'));
