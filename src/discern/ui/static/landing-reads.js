/* Hero instrument: aligned sequencing reads with a read head.

   What you see is an illustration, in the manner of a read viewer: grey bars are reads that match the reference,
   coloured cells are bases that differ. The head rests on one of three positions. Each position stands for one
   outcome: nearly every read differs (a documented variant), some differ (unclear), none differ (nothing found).
   No data is read or sent. A fixed seed makes every visit draw the same reads.

   Reduced motion: the field is drawn finished, the head sits on its position and the tabs switch it directly. */
(() => {
  const canvas = document.querySelector("[data-dl-reads]");
  if (!canvas || !canvas.getContext) return;
  const hero = canvas.closest("[data-dl-hero]");
  const head = hero.querySelector("[data-dl-head]");
  const chip = hero.querySelector("[data-dl-chip]");
  const chipLabel = hero.querySelector("[data-dl-chip-label]");
  const readout = hero.querySelector("[data-dl-readout]");
  const controls = readout.querySelector(".dl-ro-top");
  const tabList = controls.querySelector(".dl-ro-tabs");
  const tabs = [...readout.querySelectorAll("[data-dl-call-btn]")];
  const panels = [...readout.querySelectorAll("[data-dl-readout-panel]")];
  const pauseBtn = readout.querySelector("[data-dl-pause]");
  const timer = readout.querySelector("[data-dl-timer]");
  const ctx = canvas.getContext("2d");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const ease = getComputedStyle(hero).getPropertyValue("--dl-ease").trim();
  let reduce = motion.matches;

  const CALLS = ["R", "U", "S"];
  const AUTO_MS = 5400;
  const COLOR = { R: [229, 133, 139], U: [230, 196, 119], S: [116, 203, 168] };
  const BASES = ["A", "C", "G", "T"];
  const BASE_COLOR = { A: [111, 191, 142], C: [106, 160, 216], G: [226, 180, 92], T: [222, 110, 110] };
  const SITE_FRAC = { R: 0.27, U: 0.5, S: 0.73 };
  const HIT_RATE = { R: 0.97, U: 0.42, S: 0 };
  const SITE_ALT = { R: "T", U: "A", S: "A" };
  const SITE_REF = { R: "C", U: "G", S: "A" };

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const mulberry = (seed) => () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const layer = document.createElement("canvas");
  const lctx = layer.getContext("2d");
  if (!ctx || !lctx) return;

  let W = 0, H = 0, dpr = 1, cell = 10, rowH = 8, gapY = 2.4, covH = 40, topPad = 16, cols = 0, rows = 0;
  let ref = [], reads = [], cellRead = [], cover = [], maxCover = 1, siteCol = {}, siteStat = {};
  let active = "R", hx = 0, target = 0, reveal = reduce ? 1 : 0, live = reduce;
  let lockAt = 0, locked = false, lastT = 0, raf = 0;
  let inView = true, hovering = false, inspecting = false, focusIn = false, userPaused = false;
  let panelEntrance;
  const revealStart = performance.now();
  const clock = typeof timer.animate === "function"
    ? timer.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: AUTO_MS, fill: "both" })
    : null;
  clock?.pause();

  /* ---------- model ---------- */
  function build() {
    const box = canvas.getBoundingClientRect();
    W = Math.max(1, Math.round(box.width));
    H = Math.max(1, Math.round(box.height));
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    for (const c of [canvas, layer]) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    cell = clamp(W / 118, 8, 13);
    rowH = Math.round(cell * 0.82);
    covH = clamp(H * 0.15, 28, 52);
    topPad = 40;
    cols = Math.ceil(W / cell) + 2;
    rows = Math.max(6, Math.floor((H - covH - topPad - 12) / (rowH + gapY)));

    const rnd = mulberry(20260719);
    ref = Array.from({ length: cols }, () => BASES[(rnd() * 4) | 0]);
    for (const call of CALLS) {
      siteCol[call] = Math.round(cols * SITE_FRAC[call]);
      ref[siteCol[call]] = SITE_REF[call];
    }

    reads = [];
    cellRead = Array.from({ length: rows }, () => new Int16Array(cols).fill(-1));
    cover = new Array(cols).fill(0);
    for (let r = 0; r < rows; r++) {
      let c = -Math.floor(rnd() * 30);
      while (c < cols) {
        const len = 16 + Math.floor(rnd() * 26);
        const read = { r, c0: Math.max(c, 0), c1: Math.min(c + len, cols), rev: rnd() < 0.5, mm: new Map() };
        const idx = reads.push(read) - 1;
        for (let k = read.c0; k < read.c1; k++) { cellRead[r][k] = idx; cover[k]++; }
        c += len + 1 + Math.floor(rnd() * 7);
      }
    }
    maxCover = Math.max(...cover, 1);

    siteStat = {};
    for (const call of CALLS) {
      const col = siteCol[call];
      let n = 0, hit = 0;
      for (const read of reads) {
        if (col < read.c0 || col >= read.c1) continue;
        n++;
        if (rnd() < HIT_RATE[call]) { read.mm.set(col, { base: SITE_ALT[call], kind: call }); hit++; }
      }
      siteStat[call] = { n, hit };
    }
    // a little sequencing noise elsewhere, drawn faint, like low-quality mismatches in a viewer
    for (const read of reads) {
      for (let k = read.c0; k < read.c1; k++) {
        if (rnd() < 0.0042 && !CALLS.some((c) => Math.abs(siteCol[c] - k) < 3)) {
          const alt = BASES.filter((b) => b !== ref[k])[(rnd() * 3) | 0];
          read.mm.set(k, { base: alt, kind: "noise" });
        }
      }
    }
    paintLayer();
    hx = target = siteX(active);
  }

  const siteX = (call) => (siteCol[call] + 0.5) * cell;
  const rowY = (r) => topPad + r * (rowH + gapY);

  function paintLayer() {
    lctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    lctx.clearRect(0, 0, W, H);
    for (const read of reads) {
      const x = read.c0 * cell, w = (read.c1 - read.c0) * cell - 1.5, y = rowY(read.r);
      lctx.fillStyle = read.rev ? "rgba(150,172,200,0.27)" : "rgba(143,190,164,0.27)";
      lctx.beginPath();
      lctx.roundRect ? lctx.roundRect(x, y, w, rowH, 2) : lctx.rect(x, y, w, rowH);
      lctx.fill();
      for (const [col, m] of read.mm) {
        lctx.fillStyle = m.kind === "noise" ? rgba(BASE_COLOR[m.base], 0.5) : rgba(COLOR[m.kind], 0.95);
        lctx.fillRect(col * cell, y, cell - 1.5, rowH);
      }
    }
    for (let c = 0; c < cols; c++) {
      const h = (cover[c] / maxCover) * (covH - 8);
      lctx.fillStyle = "rgba(157,176,168,0.22)";
      lctx.fillRect(c * cell + 0.5, H - 6 - h, cell - 1.5, h);
    }
  }

  /* ---------- drawing ---------- */
  function drawLayer(alpha, x0, x1) {
    ctx.globalAlpha = alpha;
    ctx.drawImage(layer, x0 * dpr, 0, (x1 - x0) * dpr, H * dpr, x0, 0, x1 - x0, H);
  }

  function frame(now) {
    raf = 0;
    if (!inView || document.hidden) return;
    const dt = lastT ? Math.min((now - lastT) / 1000, 0.05) : 0.016;
    lastT = now;

    if (!reduce) {
      if (reveal < 1) reveal = clamp((now - revealStart) / 870, 0, 1);
      if (reveal >= 1 && !live) {
        live = true;
        head.classList.add("is-live");
        syncPlayback();
      }
    }

    const prev = hx;
    hx += (target - hx) * (reduce ? 1 : 1 - Math.exp(-dt * 12));
    const speed = Math.abs(hx - prev) / Math.max(dt, 0.001);
    if (Math.abs(target - hx) < 0.2) hx = target;
    if (!locked && Math.abs(target - hx) < 6 && live) { locked = true; lockAt = now; }

    head.style.transform = `translate3d(${hx.toFixed(2)}px,0,0)`;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);

    ctx.save();
    if (reveal < 1) {
      drawLayer(.42, 0, W);
      const skew = H * 0.7;
      const front = easeOut(reveal) * (W + skew * 1.4) - skew * 0.7;
      ctx.beginPath();
      ctx.moveTo(0, 0); ctx.lineTo(front + skew / 2, 0); ctx.lineTo(front - skew / 2, H); ctx.lineTo(0, H);
      ctx.closePath(); ctx.clip();
    }
    drawLayer(0.7, 0, W);
    // Crop the highlight passes to the active column instead of redrawing the whole field.
    drawLayer(.24, Math.max(0, hx - 94), Math.min(W, hx + 94));
    drawLayer(.18, Math.max(0, hx - 48), Math.min(W, hx + 48));
    ctx.globalAlpha = 1;
    if (live) drawColumn(now, speed);
    ctx.restore();

    if (reveal < 1) {   // the leading edge of the scan
      const skew = H * 0.7;
      const front = easeOut(reveal) * (W + skew * 1.4) - skew * 0.7;
      const g = ctx.createLinearGradient(front - 120, 0, front + skew / 2, 0);
      g.addColorStop(0, "rgba(134,205,169,0)"); g.addColorStop(1, "rgba(134,205,169,0.2)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.moveTo(front - 120 + skew / 2, 0); ctx.lineTo(front + skew / 2, 0); ctx.lineTo(front - skew / 2, H); ctx.lineTo(front - 120 - skew / 2, H);
      ctx.fill();
      ctx.strokeStyle = "rgba(190,235,211,0.85)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(front + skew / 2, 0); ctx.lineTo(front - skew / 2, H); ctx.stroke();
    }

    if (reveal < 1 || hx !== target || now - lockAt < 700) raf = requestAnimationFrame(frame);
  }

  const easeOut = (t) => 1 - Math.pow(1 - t, 3);

  function drawColumn(now, speed) {
    const hc = hx / cell - 0.5;
    const lockT = locked ? (now - lockAt) / 1000 : 0;
    const settle = clamp(1 - speed / 500, 0, 1);
    ctx.font = `${Math.round(cell * 0.78)}px "JetBrains Mono Variable", ui-monospace, Consolas, monospace`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    const col = siteCol[active];
    const atSite = Math.abs(hc - col) < 0.9;

    // column highlight
    if (atSite) {
      ctx.fillStyle = rgba(COLOR[active], 0.06 * settle);
      ctx.fillRect(col * cell - 1, topPad - 8, cell + 1, H - topPad - 2);
      ctx.strokeStyle = rgba(COLOR[active], 0.5 * settle);
      ctx.lineWidth = 1;
      ctx.strokeRect(col * cell - 0.5, topPad - 8.5, cell, H - topPad - 2);
    }

    for (let c = Math.floor(hc) - 8; c <= Math.ceil(hc) + 8; c++) {
      if (c < 0 || c >= cols) continue;
      const fall = clamp(1 - Math.abs(c - hc) / 8.5, 0, 1);
      if (fall <= 0.02) continue;
      for (let r = 0; r < rows; r++) {
        const ri = cellRead[r][c];
        if (ri < 0) continue;
        const readIn = clamp((lockT * 60 - r) / 7, 0, 1);       // the head reads the column from the top down
        const a = fall * settle * (locked ? readIn : 0.0);
        if (a < 0.03) continue;
        const read = reads[ri], m = read.mm.get(c), x = c * cell, y = rowY(r);
        if (m) {
          const col2 = m.kind === "noise" ? BASE_COLOR[m.base] : COLOR[m.kind];
          ctx.fillStyle = rgba(col2, clamp(0.95 * a + 0.1, 0, 1));
          ctx.fillRect(x, y, cell - 1.5, rowH);
          ctx.fillStyle = `rgba(6,9,8,${0.9 * a})`;
        } else {
          ctx.fillStyle = `rgba(225,238,232,${0.5 * a})`;
        }
        ctx.fillText(m ? m.base : ref[c], x + (cell - 1.5) / 2, y + rowH / 2 + 0.5);
      }
    }

    // coverage at the site: the share of reads that differ
    if (atSite) {
      const st = siteStat[active], barH = (cover[col] / maxCover) * (covH - 8);
      const frac = st.n ? st.hit / st.n : 0;
      ctx.fillStyle = rgba(COLOR[active], 0.95 * settle);
      const hh = barH * frac * clamp(lockT * 1.6, 0, 1);
      ctx.fillRect(col * cell + 0.5, H - 6 - hh, cell - 1.5, hh);
    }
  }

  /* ---------- state ---------- */
  function setActive(call) {
    if (call === active) return;
    active = call;
    readout.dataset.activeCall = call;
    head.dataset.call = call;
    for (const t of tabs) {
      const on = t.dataset.dlCallBtn === call;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      if (on) {
        chipLabel.textContent = t.querySelector("span").textContent.trim();
        chip.querySelector("svg").replaceWith(t.querySelector("svg").cloneNode(true));
      }
    }
    panelEntrance?.cancel();
    for (const panel of panels) {
      panel.hidden = panel.dataset.dlReadoutPanel !== call;
      if (!panel.hidden && !reduce && panel.animate) {
        panelEntrance = panel.animate(
          [{ opacity: .6, transform: "translateY(5px)" }, { opacity: 1, transform: "translateY(0)" }],
          { duration: 220, easing: ease || "ease-out" },
        );
      }
    }
    target = siteX(call);
    locked = reduce;
    if (clock) clock.currentTime = 0;
    syncPlayback();
    kick();
  }

  const held = () => !live || userPaused || hovering || inspecting || focusIn || !inView || document.hidden || reduce;

  function syncPlayback() {
    timer.parentElement.hidden = pauseBtn.hidden = !clock || reduce;
    if (!clock) return;
    if (held()) clock.pause();
    else clock.play();
  }

  function kick() {
    if (raf || !inView || document.hidden) return;
    lastT = 0;
    raf = requestAnimationFrame(frame);
  }

  function syncVisibility() {
    if ((!inView || document.hidden) && raf) {
      cancelAnimationFrame(raf);
      raf = 0;
    }
    syncPlayback();
    kick();
  }

  if (clock) clock.onfinish = () => {
    if (!held()) setActive(CALLS[(CALLS.indexOf(active) + 1) % CALLS.length]);
  };

  /* ---------- events ---------- */
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => { setActive(tab.dataset.dlCallBtn); });
    tab.addEventListener("keydown", (e) => {
      const keys = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
      if (e.key === "Home" || e.key === "End") {
        e.preventDefault();
        const t = tabs[e.key === "Home" ? 0 : tabs.length - 1]; t.focus(); setActive(t.dataset.dlCallBtn); return;
      }
      if (!(e.key in keys)) return;
      e.preventDefault();
      const next = tabs[(i + keys[e.key] + tabs.length) % tabs.length];
      next.focus(); setActive(next.dataset.dlCallBtn);
    });
  });

  pauseBtn.addEventListener("click", () => {
    userPaused = !userPaused;
    pauseBtn.toggleAttribute("data-paused", userPaused);
    pauseBtn.setAttribute("aria-label", pauseBtn.dataset[userPaused ? "labelPlay" : "labelPause"]);
    syncPlayback();
  });

  tabList.addEventListener("focusin", () => { focusIn = true; syncPlayback(); });
  tabList.addEventListener("focusout", (event) => { focusIn = tabList.contains(event.relatedTarget); syncPlayback(); });
  tabList.addEventListener("pointerenter", (event) => { hovering = event.pointerType !== "touch"; syncPlayback(); });
  tabList.addEventListener("pointerleave", () => { hovering = false; syncPlayback(); });

  canvas.addEventListener("pointerenter", (event) => { inspecting = event.pointerType !== "touch"; syncPlayback(); });
  canvas.addEventListener("pointerleave", () => { inspecting = false; syncPlayback(); });
  canvas.addEventListener("pointermove", (event) => {
    if (event.pointerType === "touch" || reduce || !live) return;
    const x = event.offsetX;
    const nearest = CALLS.reduce((best, call) =>
      Math.abs(siteX(call) - x) < Math.abs(siteX(best) - x) ? call : best);
    setActive(nearest);
  });

  new IntersectionObserver((entries) => {
    inView = entries[0].intersectionRatio >= 0.12;
    syncVisibility();
  }, { threshold: 0.12 }).observe(canvas.closest("figure"));

  document.addEventListener("visibilitychange", syncVisibility);

  let resizeTimer = 0;
  new ResizeObserver(() => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { build(); kick(); }, 120);
  }).observe(canvas);

  function settle() {
    reveal = 1;
    live = locked = true;
    lockAt = -5000;
    head.classList.add("is-live");
    panelEntrance?.cancel();
  }

  motion.addEventListener("change", (event) => {
    reduce = event.matches;
    if (reduce) settle();
    if (clock) clock.currentTime = 0;
    syncVisibility();
  });

  /* ---------- start ---------- */
  build();
  controls.hidden = false;
  if (reduce) settle();
  if (document.fonts && document.fonts.load) document.fonts.load('10px "JetBrains Mono Variable"').then(() => kick()).catch(() => {});
  syncVisibility();
})();
