import { animate } from "./motion-mini-12.38.0.js";

const dropzone = document.querySelector(".sample-intake [data-dropzone]");
const quality = document.querySelector(".sample-intake [data-upload-quality]");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

if (dropzone && quality && typeof dropzone.animate === "function") {
  const sheet = dropzone.querySelector(".upload-sheet");
  const mark = dropzone.querySelector(".upload-mark");
  const options = { duration: 0.24, ease: [0.2, 0.65, 0.3, 1] };
  let playing = [];
  let ready = dropzone.dataset.state === "ready";
  let qualityVisible = !quality.hidden;

  const cancelMotion = () => {
    for (const animation of playing) animation.cancel();
    playing = [];
  };

  const changes = new MutationObserver(() => {
    const nextReady = dropzone.dataset.state === "ready";
    const nextVisible = !quality.hidden;
    cancelMotion();
    if (!reducedMotion.matches) {
      if (nextReady && !ready) {
        playing.push(animate(sheet, { transform: ["translateY(3px)", "translateY(0)"] }, options));
        playing.push(animate(mark, { opacity: [0, 1] }, { ...options, delay: 0.05 }));
      }
      if (nextVisible && !qualityVisible) {
        playing.push(animate(quality, { opacity: [0.65, 1], transform: ["translateY(4px)", "translateY(0)"] }, options));
      }
    }
    ready = nextReady;
    qualityVisible = nextVisible;
  });

  changes.observe(dropzone, { attributes: true, attributeFilter: ["data-state"] });
  changes.observe(quality, { attributes: true, attributeFilter: ["hidden"] });
  reducedMotion.addEventListener("change", () => {
    if (reducedMotion.matches) cancelMotion();
  });
}
