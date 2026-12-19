/* Landing page motion and small interactions.
   GSAP 3 (ScrollTrigger, SplitText, DrawSVG, CustomEase) and Lenis are vendored and served locally.
   Rules: animate transform, opacity, clip and stroke only. One easing family. Meaningful scrubs only:
   the layers separate because authority and ordering are separate; the chain grows one step at a time.
   Without GSAP, or with reduced motion, every element is already in its final state. */
(() => {
  const root = document.querySelector("[data-dl-root]");
  if (!root) return;

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const latin = (document.documentElement.lang || "en") === "en";
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const $ = (sel, el = root) => el.querySelector(sel);
  const $$ = (sel, el = root) => [...el.querySelectorAll(sel)];

  /* ---------- reading progress on the top bar ---------- */
  let ticking = false;
  const setProgress = () => {
    ticking = false;
    const max = document.documentElement.scrollHeight - window.innerHeight;
    document.documentElement.style.setProperty("--dl-p", max > 0 ? clamp(window.scrollY / max, 0, 1).toFixed(4) : "0");
  };
  window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(setProgress); } }, { passive: true });
  setProgress();

  /* ---------- side ruler: which section is under the middle of the screen ---------- */
  const rail = $("[data-dl-rail]");
  const links = $$("[data-dl-rail-link]", rail || root);
  const sections = $$("[data-dl-section]");
  if (rail && sections.length) {
    const io = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const id = entry.target.dataset.dlSection;
        links.forEach((a) => a.classList.toggle("is-active", a.dataset.dlRailLink === id));
        rail.classList.toggle("is-on-paper", id === "roles");
      }
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach((s) => io.observe(s));
  }

  /* ---------- roles: choose a column, read what that role does ---------- */
  const matrix = $("[data-dl-matrix]");
  if (matrix) {
    const btns = $$("[data-dl-role-btn]", matrix);
    const descs = $$("[data-dl-role-desc] [data-role]");
    const setRole = (role) => {
      btns.forEach((b) => b.setAttribute("aria-pressed", b.dataset.dlRoleBtn === role ? "true" : "false"));
      $$("[data-col]", matrix).forEach((c) => c.classList.toggle("is-col", c.dataset.col === role));
      descs.forEach((p) => { p.hidden = p.dataset.role !== role; });
    };
    btns.forEach((b) => {
      b.addEventListener("click", () => setRole(b.dataset.dlRoleBtn));
      if (fine) b.addEventListener("pointerenter", () => setRole(b.dataset.dlRoleBtn));
    });
    setRole("technician");
  }

  /* ---------- blueprint paper: lit under the pointer, a reticle on the nearest crossing ---------- */
  const grid = $("[data-dl-grid]");
  if (grid && fine) {
    const layer = $(".dl-gridlayer", grid), lit = $("[data-dl-lit]", grid), ring = $("[data-dl-ring]", grid);
    const probeCell = document.createElement("i"), probeOx = document.createElement("i");
    for (const p of [probeCell, probeOx]) { p.className = "dl-probe"; layer.append(p); }
    probeCell.style.width = "var(--cell)"; probeOx.style.width = "var(--ox)";
    let raf = 0, ev = null;
    const move = () => {
      raf = 0;
      const box = layer.getBoundingClientRect();
      const x = ev.clientX - box.left, y = ev.clientY - box.top;
      const cell = probeCell.getBoundingClientRect().width || 56, ox = probeOx.getBoundingClientRect().width || 0;
      lit.style.setProperty("--px", `${x}px`); lit.style.setProperty("--py", `${y}px`);
      const nx = ox + Math.round((x - ox) / cell) * cell, ny = Math.round(y / cell) * cell;
      ring.style.transform = `translate(${nx}px, ${ny}px)`;
    };
    grid.addEventListener("pointermove", (e) => { ev = e; grid.classList.add("is-pointer"); if (!raf) raf = requestAnimationFrame(move); });
    grid.addEventListener("pointerleave", () => grid.classList.remove("is-pointer"));
  }

  /* ---------- footer: the ground line is a sequence, slowly passing ---------- */
  const ticker = $("[data-dl-ticker]");
  if (ticker && ticker.getContext) {
    const tctx = ticker.getContext("2d");
    const BASES = "ACGT";
    const COLORS = { A: "111,191,142", C: "106,160,216", G: "226,180,92", T: "222,110,110" };
    let seq = "", w = 0, h = 0, dpr = 1, off = 0, last = 0, on = false, raf = 0;
    let s = 20260719;
    const rnd = () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    for (let i = 0; i < 600; i++) seq += BASES[(rnd() * 4) | 0];
    const step = 15;
    const size = () => {
      const box = ticker.getBoundingClientRect();
      w = Math.round(box.width); h = Math.round(box.height); dpr = Math.min(window.devicePixelRatio || 1, 2);
      ticker.width = w * dpr; ticker.height = h * dpr;
    };
    const draw = () => {
      tctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      tctx.clearRect(0, 0, w, h);
      tctx.font = '11px "JetBrains Mono Variable", ui-monospace, Consolas, monospace';
      tctx.textBaseline = "middle";
      const n = Math.ceil(w / step) + 2, first = Math.floor(off / step);
      for (let i = 0; i < n; i++) {
        const idx = (first + i) % seq.length, x = (first + i) * step - off + 6, ch = seq[idx];
        const edge = clamp(Math.min(x, w - x) / 160, 0, 1);
        const mark = idx % 29 === 0;
        tctx.fillStyle = mark ? `rgba(${COLORS[ch]},${0.85 * edge})` : `rgba(157,176,168,${0.3 * edge})`;
        tctx.fillText(ch, x, h / 2 + 1);
      }
    };
    const loop = (t) => {
      if (!on) return;
      off += ((t - (last || t)) / 1000) * 16; last = t;
      draw(); raf = requestAnimationFrame(loop);
    };
    size(); draw();
    window.addEventListener("resize", () => { size(); draw(); });
    if (!reduce) {
      new IntersectionObserver(([e]) => {
        on = e.isIntersecting; last = 0;
        if (on) raf = requestAnimationFrame(loop); else cancelAnimationFrame(raf);
      }, { threshold: 0.05 }).observe(ticker);
    }
  }

  /* ---------- from here on: scroll choreography (needs GSAP, skipped for reduced motion) ---------- */
  const gsap = window.gsap;
  if (reduce || !gsap) return;

  const plugins = ["CustomEase", "ScrollTrigger", "SplitText", "DrawSVGPlugin"].map((n) => window[n]).filter(Boolean);
  gsap.registerPlugin(...plugins);
  if (window.CustomEase) {
    window.CustomEase.create("discernOptical", "M0,0 C0.16,1 0.3,1 1,1");
    window.CustomEase.create("discernShutter", "M0,0 C0.76,0 0.24,1 1,1");
  }
  const ST = window.ScrollTrigger;
  if (!ST) return;
  const OPT = window.CustomEase ? "discernOptical" : "power4.out";
  const SHUT = window.CustomEase ? "discernShutter" : "power3.inOut";

  // weighted smooth scrolling, one clock shared with GSAP
  let lenis = null;
  if (fine && window.Lenis) {
    lenis = new window.Lenis({ lerp: 0.1, smoothWheel: true, wheelMultiplier: 0.95 });
    lenis.on("scroll", ST.update);
    gsap.ticker.add((time) => lenis.raf(time * 1000));
    gsap.ticker.lagSmoothing(0);
    root.addEventListener("click", (e) => {
      const a = e.target.closest('a[href^="#"]');
      if (!a) return;
      const id = a.getAttribute("href").slice(1);
      const el = id === "top" ? document.documentElement : document.getElementById(id);
      if (!el) return;
      e.preventDefault();
      lenis.scrollTo(id === "top" ? 0 : el, { offset: id === "top" ? 0 : -64, duration: 1.7 });
    });
  }

  /* headings: a line mask for Latin text, a focus pull for other scripts (so Indic ligatures stay intact) */
  $$("[data-dl-split-lines]").forEach((h) => {
    const trigger = { trigger: h, start: "top 87%", once: true };
    if (latin && window.SplitText) {
      const split = new window.SplitText(h, { type: "lines", mask: "lines" });
      gsap.from(split.lines, { yPercent: 112, duration: 1.05, stagger: 0.1, ease: OPT, clearProps: "transform", scrollTrigger: trigger });
    } else {
      gsap.from(h, { opacity: 0, y: 20, filter: "blur(10px)", duration: 1, ease: OPT, clearProps: "transform,opacity,filter", scrollTrigger: trigger });
    }
  });

  /* the statement fills in as it is read */
  const ink = $("[data-dl-inkfill]");
  if (ink) {
    const words = ink.textContent.trim().replace(/\s+/g, " ").split(" ");
    ink.textContent = "";
    const spans = words.map((w, i) => {
      const sp = document.createElement("span");
      sp.className = "dl-ink-word"; sp.textContent = w;
      ink.append(sp); if (i < words.length - 1) ink.append(" ");
      return sp;
    });
    gsap.set(spans, { opacity: 0.26 });
    gsap.to(spans, { opacity: 1, stagger: 0.07, ease: "none", scrollTrigger: { trigger: ink, start: "top 84%", end: "bottom 52%", scrub: 0.4 } });
  }

  /* blueprint paper opens outward from the heading */
  $$(".dl-gridlayer").forEach((layer) => {
    gsap.fromTo(layer, { "--gr": 0 }, { "--gr": 150, duration: 2.4, ease: "power2.out", scrollTrigger: { trigger: layer.parentElement, start: "top 82%", once: true } });
  });

  /* two layers pulled apart: rules on top decide, the queue below only orders */
  const layers = $("[data-dl-layers]");
  if (layers) {
    const plateA = $('[data-dl-plate="a"]', layers), plateB = $('[data-dl-plate="b"]', layers);
    const guides = $$(".dl-guide", layers), leaders = $$(".dl-leader", layers), dots = $$(".dl-leader-dot", layers);
    const labels = $$(".dl-lay-label", layers), block = $(".dl-block", layers), qbars = $$(".dl-qbar", layers);
    gsap.set(plateB, { y: -248 });
    gsap.set(labels, { opacity: 0 });
    const tl = gsap.timeline({ scrollTrigger: { trigger: layers, start: "top 80%", end: "center 46%", scrub: 0.7 } });
    tl.fromTo(plateA, { y: 16 }, { y: 0, duration: 1, ease: "power2.out" }, 0)
      .to(plateB, { y: 0, duration: 1, ease: "power2.inOut" }, 0)
      .from(guides, { drawSVG: "0%", duration: 0.5, stagger: 0.08, ease: "none" }, 0.5)
      .from(qbars, { scaleX: 0, transformOrigin: "0% 50%", duration: 0.4, stagger: 0.07, ease: "none" }, 0.55)
      .from(leaders, { drawSVG: "0%", duration: 0.4, stagger: 0.1, ease: "none" }, 0.8)
      .from(dots, { scale: 0, transformOrigin: "50% 50%", duration: 0.2, stagger: 0.05 }, 1.05)
      .from(block, { scale: 0, svgOrigin: "436 269", duration: 0.25, ease: "back.out(2)" }, 1.15)
      .to(labels, { opacity: 1, duration: 0.3, stagger: 0.1, ease: "none" }, 1.0);
  }

  /* tiles: edges are drawn clockwise, registration marks snap on, content resolves */
  $$(".dl-tile").forEach((tile, i) => {
    const edges = $$(".dl-edge", tile), regs = $$(".dl-reg", tile), body = $$(".dl-tile-ico, h3, p", tile);
    const tl = gsap.timeline({ delay: i * 0.12, scrollTrigger: { trigger: tile, start: "top 88%", once: true } });
    tl.from(edges[0], { scaleX: 0, duration: 0.7, ease: SHUT }, 0)
      .from(edges[1], { scaleY: 0, duration: 0.7, ease: SHUT }, 0.14)
      .from(edges[2], { scaleX: 0, duration: 0.7, ease: SHUT }, 0.28)
      .from(edges[3], { scaleY: 0, duration: 0.7, ease: SHUT }, 0.42)
      .from(regs, { scale: 2.6, opacity: 0, duration: 0.6, stagger: 0.1, ease: "back.out(2.4)" }, 0.1)
      .from(body, { y: 16, opacity: 0, filter: "blur(7px)", duration: 0.8, stagger: 0.08, ease: OPT, clearProps: "transform,filter,opacity" }, 0.3);
  });

  /* three calls: the reads arrive, then the head scans the column top to bottom */
  $$(".dl-panel").forEach((panel, i) => {
    const bar = $(".dl-panel-bar", panel), rds = $$(".dl-rd", panel), cells = $$(".dl-cell", panel);
    const cov = $(".dl-cov-fill", panel), flag = $(".dl-pile-flag", panel), line = $(".dl-pile-head", panel), col = $(".dl-pile-col", panel);
    const tl = gsap.timeline({ delay: i * 0.1, scrollTrigger: { trigger: panel, start: "top 84%", once: true } });
    tl.from(panel, { y: 40, opacity: 0, duration: 1, ease: OPT, clearProps: "transform,opacity" }, 0)
      .from(bar, { scaleX: 0, duration: 1, ease: SHUT }, 0.15)
      .from(rds, { x: (j) => (j % 2 ? 56 : -56), opacity: 0, duration: 0.8, stagger: 0.04, ease: OPT }, 0.2)
      .from([line, col], { opacity: 0, duration: 0.6 }, 0.7)
      .from(flag, { y: -10, opacity: 0, duration: 0.4, ease: OPT }, 0.8);
    if (cells.length) tl.from(cells, { scale: 0, transformOrigin: "50% 50%", duration: 0.4, stagger: 0.06, ease: "back.out(2.4)" }, 0.95);
    if (cov) tl.from(cov, { scaleY: 0, transformOrigin: "50% 100%", duration: 0.7, ease: OPT }, 1.25);
    if (fine && cells.length) {
      panel.addEventListener("pointerenter", () => {
        gsap.fromTo(cells, { opacity: 0.2 }, { opacity: 1, duration: 0.35, stagger: 0.045, ease: "none", overwrite: "auto" });
      });
    }
  });

  /* evidence chain: the beam follows the reader, each step makes its block live */
  const steps = $$("[data-dl-step]"), blocks = $$("[data-dl-block]"), beam = $("[data-dl-beam]"), stepWrap = $("[data-dl-flow-steps]");
  if (steps.length && blocks.length) {
    let current = -1;
    const setStep = (i) => {
      if (i === current) return;
      current = i;
      blocks.forEach((b, j) => { b.classList.toggle("is-live", j === i); b.classList.toggle("is-dim", j !== i); });
      steps.forEach((s, j) => s.classList.toggle("is-dim", j !== i));
      const parts = $$(".dl-seal, .dl-dotr, .dl-lock, .dl-link-new", blocks[i]);
      if (parts.length) gsap.fromTo(parts, { scale: 0.3, opacity: 0, transformOrigin: "50% 50%" }, { scale: 1, opacity: 1, duration: 0.7, stagger: 0.09, ease: "back.out(2.2)", overwrite: "auto" });
      const joins = $$(".dl-link-join", blocks[i]);
      if (joins.length) gsap.fromTo(joins, { drawSVG: "0%" }, { drawSVG: "100%", duration: 0.9, ease: OPT });
    };
    setStep(0);
    if (beam && stepWrap) {
      gsap.fromTo(beam, { drawSVG: "0%" }, { drawSVG: "100%", ease: "none", scrollTrigger: { trigger: stepWrap, start: "top 62%", end: "bottom 74%", scrub: 0.4 } });
    }
    steps.forEach((step, i) => ST.create({ trigger: step, start: "top 62%", end: "bottom 42%", onToggle: (self) => { if (self.isActive) setStep(i); } }));
  }

  /* roles: the permissions are stamped in, row by row */
  if (matrix) {
    const dots = $$(".dl-dot", matrix);
    gsap.from(dots, {
      scale: 0, opacity: 0, transformOrigin: "50% 50%", duration: 0.6, ease: "back.out(2.6)",
      stagger: { amount: 1.1, grid: [7, 3], from: "start", axis: "y" },
      scrollTrigger: { trigger: matrix, start: "top 78%", once: true },
    });
    gsap.from($$("tbody th", matrix), { x: -14, opacity: 0, duration: 0.7, stagger: 0.07, ease: OPT, scrollTrigger: { trigger: matrix, start: "top 80%", once: true } });
  }

  /* footer: the mark is traced once more, then fills; its two back strands drift apart as the page ends */
  const monument = $("[data-dl-monument]");
  if (monument) {
    const parts = $$(".mk", monument);
    gsap.set(parts, { fillOpacity: 0, strokeOpacity: 1 });
    gsap.timeline({ scrollTrigger: { trigger: monument, start: "top 82%", once: true } })
      .fromTo(parts, { drawSVG: "0%" }, { drawSVG: "100%", duration: 2.1, ease: SHUT, stagger: 0.09 }, 0)
      .to(parts, { fillOpacity: 1, duration: 0.9, ease: "power2.out", stagger: 0.05 }, 1.3)
      .to(parts, { strokeOpacity: 0, duration: 0.7 }, 1.7);
    gsap.fromTo($$(".mk-grey, .mk-grey-rung", monument), { x: 0 }, { x: -16, ease: "none", scrollTrigger: { trigger: monument, start: "top bottom", end: "bottom bottom", scrub: true } });
    gsap.fromTo($$(".mk-dark, .mk-dark-cap", monument), { x: 0 }, { x: 16, ease: "none", scrollTrigger: { trigger: monument, start: "top bottom", end: "bottom bottom", scrub: true } });
  }

  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => ST.refresh());
})();
