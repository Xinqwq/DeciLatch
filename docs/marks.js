'use strict';

// Positions and velocities use stage coordinates in CSS pixels and seconds.
function collide(a, b) {
  if (a.delay > 0 || b.delay > 0) return;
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

function ground(p, bounds) {
  return bounds.free ? bounds.floor - p.r : p.homeY;
}

function confine(p, bounds) {
  const left = bounds.left + p.r, right = bounds.right - p.r;
  const bottom = ground(p, bounds);
  if (p.x < left || p.x > right) {
    p.vx = (p.x < left ? 1 : -1) * Math.abs(p.vx) * .72;
    p.x = Math.max(left, Math.min(right, p.x));
  }
  if (p.y < p.r) {
    p.y = p.r;
    p.vy = Math.abs(p.vy) * .72;
  } else if (p.y >= bottom) {
    p.y = bottom;
    p.vy = bottom < bounds.height && p.vy > 64 ? -p.vy * .55 : Math.min(0, p.vy);
  }
}

function advance(items, bounds, dt) {
  // Short steps keep a fast throw from crossing a smaller icon between frames.
  const count = Math.ceil(dt * 160), step = dt / count;
  for (let i = 0; i < count; i++) {
    const damping = Math.exp(-1.6 * step);
    for (const p of items) {
      if (p.held) continue;
      if (p.delay > 0) { p.delay -= step; continue; }
      p.vx *= damping;
      p.vy += bounds.gravity * step;
      p.x += p.vx * step;
      p.y += p.vy * step;
    }
    if (bounds.free) {
      for (let a = 0; a < items.length; a++)
        for (let b = a + 1; b < items.length; b++) collide(items[a], items[b]);
    }
    for (const p of items) confine(p, bounds);
  }
}

function launchIcons(stage) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const items = [...stage.querySelectorAll('.mark')].map((el, i) => ({
    el, vx:0, vy:0, delay:reduced.matches ? 0 : i * .165
  }));
  let bounds, raf, previous, drag, returning = false;
  let lastScroll = Math.max(0, window.scrollY), lastInput = 0, reverseAt;

  function paint() {
    for (const p of items) {
      p.el.style.visibility = p.delay > 0 ? 'hidden' : '';
      p.el.classList.toggle('passing', p.y + p.r > bounds.height);
      const dx = p.x - p.homeX;
      p.el.style.translate = dx + 'px ' + (p.y - p.homeY) + 'px';
      p.el.style.transform = 'rotate(' + 28 * Math.sin(dx / (2 * p.r)) + 'deg)';
    }
  }

  function floorAt(y) {
    // Below the preview keep falling just past the fold, out of the reading area.
    if (y > Math.min(innerHeight * .28, bounds.height * .35))
      return y + innerHeight - bounds.top + bounds.clearance;
    return Math.min(bounds.height - bounds.width * .02, bounds.start + y);
  }

  function measure() {
    const box = stage.getBoundingClientRect();
    const old = bounds;
    const preview = stage.querySelector('.wide');
    const compact = preview.offsetWidth > box.width;
    const edge = compact ? 0 : Math.min(64, Math.max(0, box.left - box.width * .025));
    const start = compact ? box.height : Math.max(box.width * .51, innerHeight - 100);
    const left = start < box.height ? preview.offsetLeft - box.width * .02 : -edge;
    bounds = {left, right:box.width + edge, width:box.width, height:box.height, start,
      top:box.top + window.scrollY, clearance:box.width * (compact ? .2 : .14),
      free:old?.free, gravity:Math.max(950, box.width * 2.05)};
    bounds.floor = floorAt(lastScroll);
    for (const p of items) {
      p.r = p.el.offsetWidth * .56;
      p.homeX = p.el.offsetLeft + p.el.offsetWidth / 2;
      p.homeY = p.el.offsetTop + p.el.offsetHeight / 2;
      p.x = bounds.free ? p.x * box.width / old.width : p.homeX;
      if (bounds.free) p.y *= bounds.floor / old.floor;
      else if (!old) p.y = p.homeY - (reduced.matches ? 0 : box.width * (compact ? .11 : .18));
      else if (!raf || returning) p.y = p.homeY;
      confine(p, bounds);
    }
    stage.classList.add('playing');
    paint();
  }

  function tick(now) {
    const dt = Math.min(.05, Math.max(.001, (now - previous) / 1000));
    previous = now;
    if (returning) {
      const ease = 1 - Math.exp(-13 * dt);
      returning = false;
      for (const p of items) {
        p.x += (p.homeX - p.x) * ease;
        p.y += (p.homeY - p.y) * ease;
        if (!reduced.matches && Math.hypot(p.x - p.homeX, p.y - p.homeY) > .5) returning = true;
        else { p.x = p.homeX; p.y = p.homeY; }
      }
      paint();
      raf = returning ? requestAnimationFrame(tick) : 0;
      return;
    }
    if (!reduced.matches) advance(items, bounds, dt);
    let moving = false;
    for (const p of items) {
      if (p.held) continue;
      if (reduced.matches) p.delay = p.vx = p.vy = 0;
      else if (p.delay > 0 || Math.hypot(p.vx, p.vy) >= 7 || p.y < ground(p, bounds) - .5) moving = true;
      else p.vx = p.vy = 0;
    }
    paint();
    raf = moving ? requestAnimationFrame(tick) : 0;
  }

  function wake() {
    if (raf) return;
    previous = performance.now();
    raf = requestAnimationFrame(tick);
  }

  function scroll() {
    const y = Math.max(0, window.scrollY);
    const delta = y - lastScroll;
    lastScroll = y;
    if (drag || reduced.matches || !delta) return;
    if (delta > 0 || y <= 2) reverseAt = undefined;
    if (y <= 2 && bounds.free) {
      bounds.free = false;
      bounds.floor = floorAt(0);
      returning = true;
      for (const p of items) p.vx = p.vy = p.delay = 0;
      wake();
      return;
    }
    const up = delta < 0;
    if (y < 8 || (!up && !bounds.free && y >= bounds.height)) return;
    // Give a new upward gesture one impulse, even after a pause mid-page.
    const now = performance.now();
    const lift = up && (reverseAt === undefined || now - lastInput > 160 || !raf || reverseAt - y > innerHeight * .45);
    lastInput = now;
    if (lift) reverseAt = y;
    returning = false;
    const top = y - bounds.top;
    const floor = floorAt(y);
    const ontoPreview = up && bounds.floor > bounds.height && floor <= bounds.height;
    bounds.floor = floor;
    for (const [i, p] of items.entries()) {
      if (!bounds.free || lift) {
        const angle = (i + .5) * 2 * Math.PI / items.length;
        p.delay = 0;
        p.vx = -Math.sin(angle) * bounds.width * .38;
        p.vy = -Math.cos(angle) * bounds.width * .32;
        if (up) {
          // Re-enter from above if offscreen. Visible tiles arc up and fall back.
          if (!bounds.free || p.y - p.r >= top + innerHeight || p.y > bounds.floor) {
            p.x = p.homeX;
            p.y = Math.max(p.homeY, top - p.r);
            p.vy = i * 55;
          } else {
            const rise = Math.min(p.y - p.r, innerHeight * (.16 + .025 * i));
            p.vy = -Math.sqrt(2 * bounds.gravity * Math.max(0, rise));
          }
        }
      }
      if (up) {
        if (!lift) p.y = Math.max(p.homeY, p.y + delta * .8);
        // Bounce on the preview edge instead of pinning tiles below the new floor.
        if (ontoPreview && p.y >= floor - 2 * p.r)
          p.vy = -Math.sqrt(2 * bounds.gravity * p.r * 2.5);
      } else {
        // Keep the first drop visible even on a fast swipe. Later drops trail the scroll.
        if (p.y < bounds.height - p.r)
          p.y = Math.min(bounds.height - p.r, p.y + delta * .72);
        p.y = Math.max(p.y, top + p.r);
      }
    }
    bounds.free = true;
    wake();
  }

  measure();
  if (!reduced.matches) wake();
  window.addEventListener('scroll', scroll, {passive:true});
  function resize() { measure(); wake(); }
  new ResizeObserver(resize).observe(stage);
  window.addEventListener('resize', resize);
  reduced.addEventListener('change', resize);

  for (const p of items) {
    const el = p.el;
    el.onpointerdown = e => {
      if (drag || !e.isPrimary || e.button !== 0) return;
      el.setPointerCapture(e.pointerId);
      returning = false;
      bounds.free = true;
      wake();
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
