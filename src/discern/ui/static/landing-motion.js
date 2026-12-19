/* Discern Landing Page Motion Choreography
   Offline-vendored GSAP 3.15.1 (CustomEase, ScrollTrigger, SplitText, DrawSVGPlugin) + Lenis 1.3.32.
   All animations stay on transform, opacity, clip-path, and SVG stroke-dashoffset.
   Honors prefers-reduced-motion and preserves Indic script ligature shaping. */

(() => {
  const root = document.querySelector("[data-dl-root]");
  if (!root) return;

  const lang = document.documentElement.lang || "en";
  const isLatin = lang === "en";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // Sticky topbar tonal settle on scroll
  const topbar = document.querySelector(".shell-landing .topbar");
  if (topbar) {
    const syncHeader = () => topbar.classList.toggle("is-scrolled", window.scrollY > 24);
    syncHeader();
    window.addEventListener("scroll", syncHeader, { passive: true });
  }

  // Interactive Optical Calibration Specimen Plate (always works, even with reduced motion)
  const plate = root.querySelector("[data-dl-plate]");
  const pill = root.querySelector("[data-dl-plate-pill]");
  const buttons = [...root.querySelectorAll("[data-dl-call-btn]")];
  const readouts = [...root.querySelectorAll("[data-dl-readout]")];
  const vernier = root.querySelector("[data-dl-vernier]");
  const pulseDot = root.querySelector("[data-dl-pulse]");
  const svgNodes = [...root.querySelectorAll("[data-node]")];
  const CALL_OFFSETS = { R: -111, U: 0, S: 111 };
  const CALL_Y = { R: 84, U: 195, S: 306 };
  const CALL_FILLS = { R: "#7C1D22", U: "#6B4509", S: "#0E533B" };
  let activeCall = "U";

  const hasGsap = typeof window.gsap !== "undefined";
  if (hasGsap && typeof window.CustomEase !== "undefined") {
    window.gsap.registerPlugin(window.CustomEase);
    window.CustomEase.create("discernOptical", "M0,0 C0.16,1 0.3,1 1,1");
    window.CustomEase.create("discernShutter", "M0,0 C0.76,0 0.24,1 1,1");
  }
  const opticalEase = hasGsap ? "discernOptical" : null;

  function setOutcome(code, animate = true) {
    if (!CALL_OFFSETS.hasOwnProperty(code) || !plate) return;
    activeCall = code;
    plate.dataset.activeCall = code;

    for (const btn of buttons) {
      const selected = btn.dataset.dlCallBtn === code;
      btn.setAttribute("aria-selected", selected ? "true" : "false");
      if (selected && pill) {
        const label = btn.querySelector("span")?.textContent?.trim();
        if (label) pill.textContent = label;
      }
    }

    for (const panel of readouts) {
      const show = panel.dataset.dlReadout === code;
      panel.hidden = !show;
      if (show && animate && hasGsap && !reduceMotion) {
        window.gsap.fromTo(
          panel,
          { opacity: 0, y: 8 },
          { opacity: 1, y: 0, duration: 0.38, ease: opticalEase || "power3.out", overwrite: true }
        );
      }
    }

    const dy = CALL_OFFSETS[code];
    if (vernier) {
      if (animate && hasGsap && !reduceMotion) {
        window.gsap.to(vernier, {
          y: dy,
          duration: 0.56,
          ease: opticalEase || "power4.out",
          overwrite: true,
        });
      } else if (hasGsap) {
        window.gsap.set(vernier, { y: dy });
      } else {
        vernier.style.transform = `translateY(${dy}px)`;
      }
    }

    if (pulseDot) {
      pulseDot.setAttribute("cy", String(CALL_Y[code]));
      pulseDot.setAttribute("fill", CALL_FILLS[code]);
      if (animate && hasGsap && !reduceMotion) {
        window.gsap.fromTo(
          pulseDot,
          { scale: 1.9, opacity: 1, transformOrigin: "50% 50%" },
          { scale: 1, opacity: 0.85, duration: 0.52, ease: opticalEase || "power3.out", overwrite: true }
        );
      }
    }
  }

  buttons.forEach((btn, idx) => {
    btn.addEventListener("click", () => setOutcome(btn.dataset.dlCallBtn, true));
    btn.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft" && event.key !== "ArrowDown" && event.key !== "ArrowUp") {
        return;
      }
      event.preventDefault();
      const step = event.key === "ArrowRight" || event.key === "ArrowDown" ? 1 : -1;
      const next = buttons[(idx + step + buttons.length) % buttons.length];
      next.focus();
      setOutcome(next.dataset.dlCallBtn, true);
    });
  });

  svgNodes.forEach((node) => {
    node.addEventListener("click", () => setOutcome(node.dataset.node, true));
    if (finePointer) {
      node.addEventListener("pointerenter", () => setOutcome(node.dataset.node, true));
    }
  });

  // Initialize active outcome without flash
  setOutcome("U", false);

  // Role ledger interactive keyboard/pointer active state
  const roleRows = [...root.querySelectorAll("[data-dl-role-row]")];
  roleRows.forEach((row) => {
    row.addEventListener("pointerenter", () => {
      roleRows.forEach((r) => r.classList.toggle("is-active", r === row));
    });
    row.addEventListener("focus", () => {
      roleRows.forEach((r) => r.classList.toggle("is-active", r === row));
    });
  });
  const rolesList = root.querySelector("[data-dl-roles]");
  if (rolesList) {
    rolesList.addEventListener("pointerleave", () => {
      roleRows.forEach((r) => r.classList.remove("is-active"));
    });
  }

  // Stop before heavy motion when reduced motion is requested or GSAP is unavailable
  if (reduceMotion || !hasGsap) return;

  const gsap = window.gsap;
  const plugins = [];
  if (typeof window.ScrollTrigger !== "undefined") plugins.push(window.ScrollTrigger);
  if (typeof window.SplitText !== "undefined") plugins.push(window.SplitText);
  if (typeof window.DrawSVGPlugin !== "undefined") plugins.push(window.DrawSVGPlugin);
  if (plugins.length) gsap.registerPlugin(...plugins);

  // Weighted Lenis smooth scrolling on desktop fine pointers only
  let lenis = null;
  if (finePointer && typeof window.Lenis !== "undefined") {
    lenis = new window.Lenis({
      lerp: 0.1,
      smoothWheel: true,
      wheelMultiplier: 0.95,
    });
    if (typeof window.ScrollTrigger !== "undefined") {
      lenis.on("scroll", window.ScrollTrigger.update);
    }
    const raf = (time) => lenis.raf(time * 1000);
    gsap.ticker.add(raf);
    gsap.ticker.lagSmoothing(0);
  }

  // Word-by-word Ink Fill setup (safe across Latin, Telugu, and Hindi)
  const inkEl = root.querySelector("[data-dl-inkfill]");
  let inkWords = [];
  if (inkEl) {
    const raw = inkEl.textContent.trim().replace(/\s+/g, " ");
    const tokens = raw.split(" ");
    inkEl.textContent = "";
    inkWords = tokens.map((word, index) => {
      const span = document.createElement("span");
      span.className = "dl-ink-word";
      span.textContent = word;
      inkEl.append(span);
      if (index < tokens.length - 1) inkEl.append(" ");
      return span;
    });
    gsap.set(inkWords, { opacity: 0.42 });
  }

  // First-paint readable hero load sequence (finishes ~1.15s)
  const heroTl = gsap.timeline({ defaults: { ease: opticalEase || "power4.out" } });

  const displayEl = root.querySelector("[data-dl-split]");
  if (displayEl && isLatin && typeof window.SplitText !== "undefined") {
    const split = new window.SplitText(displayEl, { type: "chars", mask: "chars" });
    heroTl.from(split.chars, {
      yPercent: 108,
      duration: 0.88,
      stagger: 0.032,
      clearProps: "transform",
    }, 0.04);
  } else if (displayEl) {
    heroTl.from(displayEl, {
      y: 26,
      opacity: 0,
      duration: 0.72,
      clearProps: "transform,opacity",
    }, 0.04);
  }

  const heroItems = root.querySelectorAll("[data-dl-hero-item]");
  if (heroItems.length) {
    heroTl.from(heroItems, {
      y: 18,
      opacity: 0,
      duration: 0.68,
      stagger: 0.08,
      clearProps: "transform,opacity",
    }, 0.22);
  }

  if (plate) {
    heroTl.from(plate, {
      y: 22,
      opacity: 0,
      duration: 0.82,
      clearProps: "transform,opacity",
    }, 0.14);
  }

  // DrawSVG topological optical reticle arrival
  if (typeof window.DrawSVGPlugin !== "undefined") {
    const rails = root.querySelectorAll(".dl-rail-base, .dl-rail-branch");
    const gateRing = root.querySelectorAll(".dl-gate circle, .dl-gate-cross");
    if (rails.length) {
      heroTl.from(rails, {
        drawSVG: "0%",
        duration: 0.9,
        stagger: 0.08,
        ease: "discernShutter",
        clearProps: "strokeDashoffset,strokeDasharray",
      }, 0.28);
    }
    if (gateRing.length) {
      heroTl.from(gateRing, {
        drawSVG: "0%",
        duration: 0.72,
        stagger: 0.05,
        ease: opticalEase || "power3.out",
        clearProps: "strokeDashoffset,strokeDasharray",
      }, 0.18);
    }
  }

  // Scroll-driven optical choreography
  if (typeof window.ScrollTrigger === "undefined") return;
  const ST = window.ScrollTrigger;

  // 1. Top hairline progress rail
  const progressFill = root.querySelector("[data-dl-progress]");
  if (progressFill) {
    gsap.to(progressFill, {
      scaleX: 1,
      ease: "none",
      scrollTrigger: {
        trigger: root,
        start: "top top",
        end: "bottom bottom",
        scrub: 0.15,
      },
    });
  }

  // 2. Statement Ink Fill scrub
  if (inkWords.length && inkEl) {
    gsap.to(inkWords, {
      opacity: 1,
      stagger: 0.06,
      ease: "none",
      scrollTrigger: {
        trigger: inkEl,
        start: "top 82%",
        end: "bottom 48%",
        scrub: 0.35,
      },
    });
  }

  // 3. Two-tier architectural plane separation parallax
  const planeFront = root.querySelector("[data-dl-plane-front]");
  const planeBack = root.querySelector("[data-dl-plane-back]");
  const planeWrap = root.querySelector("[data-dl-planes]");
  if (planeWrap && planeFront && planeBack) {
    gsap.to(planeFront, {
      y: -18,
      ease: "none",
      scrollTrigger: { trigger: planeWrap, start: "top 85%", end: "bottom 20%", scrub: true },
    });
    gsap.to(planeBack, {
      y: 22,
      ease: "none",
      scrollTrigger: { trigger: planeWrap, start: "top 85%", end: "bottom 20%", scrub: true },
    });
  }

  // 4. Principles rows entrance
  const principles = root.querySelectorAll(".dl-principle");
  if (principles.length) {
    gsap.from(principles, {
      y: 22,
      opacity: 0,
      duration: 0.72,
      stagger: 0.09,
      ease: opticalEase || "power3.out",
      clearProps: "transform,opacity",
      scrollTrigger: { trigger: principles[0].parentElement, start: "top 82%", once: true },
    });
  }

  // 5. Section headings masked reveal (Latin only SplitText to protect Indic shaping)
  root.querySelectorAll("[data-dl-split-lines]").forEach((heading) => {
    if (isLatin && typeof window.SplitText !== "undefined") {
      const s = new window.SplitText(heading, { type: "lines", mask: "lines" });
      gsap.from(s.lines, {
        yPercent: 108,
        duration: 0.85,
        stagger: 0.09,
        ease: opticalEase || "power4.out",
        clearProps: "transform",
        scrollTrigger: { trigger: heading, start: "top 85%", once: true },
      });
    } else {
      gsap.from(heading, {
        y: 20,
        opacity: 0,
        duration: 0.7,
        ease: opticalEase || "power3.out",
        clearProps: "transform,opacity",
        scrollTrigger: { trigger: heading, start: "top 86%", once: true },
      });
    }
  });

  // 6. Three calls top pigment bar wipe + DrawSVG signal glyphs
  const callsSection = root.querySelector("[data-dl-calls]");
  if (callsSection) {
    const bars = callsSection.querySelectorAll(".dl-call-bar");
    const icons = callsSection.querySelectorAll(".dl-draw-icon");
    const cards = callsSection.querySelectorAll("[data-dl-call-card]");
    const callsTl = gsap.timeline({
      scrollTrigger: { trigger: callsSection, start: "top 80%", once: true },
    });
    if (bars.length) {
      callsTl.from(bars, {
        scaleX: 0,
        duration: 0.78,
        stagger: 0.1,
        ease: "discernShutter",
        clearProps: "transform",
      }, 0);
    }
    if (icons.length && typeof window.DrawSVGPlugin !== "undefined") {
      callsTl.from(icons, {
        drawSVG: "0%",
        duration: 0.9,
        stagger: 0.08,
        ease: opticalEase || "power3.out",
        clearProps: "strokeDashoffset,strokeDasharray",
      }, 0.18);
    }
    if (cards.length) {
      callsTl.from(cards, {
        y: 24,
        opacity: 0,
        duration: 0.72,
        stagger: 0.1,
        ease: opticalEase || "power3.out",
        clearProps: "transform,opacity",
      }, 0.1);
    }
  }

  // 7. Workflow vertical beam scrubbed to reading progress
  const flowWrap = root.querySelector("[data-dl-flow-steps]");
  const flowBeam = root.querySelector("[data-dl-flow-beam]");
  const flowSteps = [...root.querySelectorAll("[data-dl-step]")];
  if (flowWrap && flowBeam && typeof window.DrawSVGPlugin !== "undefined") {
    gsap.fromTo(
      flowBeam,
      { drawSVG: "0%" },
      {
        drawSVG: "100%",
        ease: "none",
        scrollTrigger: {
          trigger: flowWrap,
          start: "top 72%",
          end: "bottom 58%",
          scrub: 0.3,
        },
      }
    );
  }
  if (flowSteps.length) {
    flowSteps.forEach((step, idx) => {
      ST.create({
        trigger: step,
        start: "top 68%",
        end: "bottom 38%",
        onEnter: () => flowSteps.forEach((s, i) => s.classList.toggle("is-dim", i !== idx)),
        onEnterBack: () => flowSteps.forEach((s, i) => s.classList.toggle("is-dim", i !== idx)),
      });
    });
  }

  // 8. Role ledger rows
  if (roleRows.length) {
    gsap.from(roleRows, {
      y: 20,
      opacity: 0,
      duration: 0.65,
      stagger: 0.08,
      ease: opticalEase || "power3.out",
      clearProps: "transform,opacity",
      scrollTrigger: { trigger: rolesList || roleRows[0], start: "top 84%", once: true },
    });
  }

  // 9. Monumental closing wordmark baseline rise
  const monument = root.querySelector("[data-dl-monument]");
  if (monument) {
    gsap.fromTo(
      monument,
      { yPercent: 46, opacity: 0.55 },
      {
        yPercent: 0,
        opacity: 0.96,
        ease: "none",
        scrollTrigger: {
          trigger: monument.parentElement,
          start: "top 96%",
          end: "bottom 96%",
          scrub: 0.3,
        },
      }
    );
  }
})();
