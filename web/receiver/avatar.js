// Signing avatar for the two-device receiver. Plays the sign plan the hearing user's phone sends with each
// message ({"s": [{"a": source file, "n": animation, "t": type, "w": word}], "u": [...]}) on one avatar pack
// (pack/pack-index.json + receiver-pack-*.glb, built by tools/two_device/build_receiver_pack.py). No sign
// dictionary lives here: the phone already decided which clips to play. Text never waits for the avatar.
(function () {
  "use strict";

  const PACK_INDEX = "pack/pack-index.json";
  const LOAD_TIMEOUT_MS = 45000;
  const STEP_TIMEOUT_MS = 8000;
  const LETTER_FADE_S = 0.12;

  const listeners = { status: () => {}, step: () => {}, done: () => {} };
  let viewer = null;
  let index = null;
  let ready = false;
  let failed = false;
  let current = null; // {id, steps}
  let lastLetter = false; // the previous clip was a letter (for the pack's optional entryFadeS)
  let token = 0;

  function on(name, fn) { listeners[name] = fn; }
  function emit(name, ...args) { try { listeners[name](...args); } catch (e) { console.warn(e); } }

  async function init(element) {
    viewer = element;
    emit("status", { phase: "loading", progress: 0 });
    try {
      const response = await fetch(PACK_INDEX, { cache: "no-cache" });
      if (!response.ok) throw new Error("pack index " + response.status);
      index = await response.json();
      await customElements.whenDefined("model-viewer");
      await load("pack/" + index.glb);
      ready = true;
      emit("status", { phase: "ready" });
      rest();
      if (current) play(current.id, current.plan);
    } catch (error) {
      failed = true;
      console.warn("[avatar] unavailable:", error.message);
      emit("status", { phase: "failed" });
    }
  }

  function load(url) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("load timed out")), LOAD_TIMEOUT_MS);
      viewer.addEventListener("progress", (event) => {
        const p = event.detail && event.detail.totalProgress;
        if (typeof p === "number") emit("status", { phase: "loading", progress: p });
      });
      viewer.addEventListener("load", () => { clearTimeout(timer); resolve(); }, { once: true });
      viewer.addEventListener("error", () => { clearTimeout(timer); reject(new Error("load failed")); }, { once: true });
      viewer.src = url;
    });
  }

  /** The relaxed pose between messages. */
  async function rest() {
    lastLetter = false;
    if (!ready || !index.neutral) return;
    viewer.animationCrossfadeDuration = 220;
    viewer.animationName = index.neutral;
    await viewer.updateComplete;
    viewer.play({ repetitions: Infinity });
  }

  function steps(plan) {
    const list = (plan && Array.isArray(plan.s)) ? plan.s : [];
    return list.map((s) => ({ clip: index && index.clips[`${s.a}#${s.n}`], word: s.w || "", letter: s.t === "LETTER" }))
      .filter((s) => s.clip);
  }

  /** Signs one message; a newer call replaces it. Resolves when it finished or was replaced. */
  async function play(id, plan) {
    current = { id, plan };
    if (failed) return emit("done", id, false);
    if (!ready) return; // played once the pack has loaded
    const mine = ++token;
    const list = steps(plan);
    if (list.length === 0) { emit("done", id, false); return; }
    for (let i = 0; i < list.length; i++) {
      if (mine !== token) return;
      emit("step", id, i, list.length, list[i].word);
      await playClip(list[i], mine);
    }
    if (mine !== token) return;
    current = null;
    emit("done", id, true);
    rest();
  }

  async function playClip(step, mine) {
    viewer.pause();
    // Packs with avatar signs v2 blend the arm when a message moves between words and letters.
    const entry = index.entryFadeS && step.letter !== lastLetter ? index.entryFadeS : null;
    viewer.animationCrossfadeDuration = (entry != null ? entry : step.letter ? LETTER_FADE_S : 0) * 1000;
    lastLetter = step.letter;
    if (viewer.animationName === step.clip) { // the same clip twice: reset it
      viewer.animationName = undefined;
      await viewer.updateComplete;
    }
    viewer.animationName = step.clip;
    await viewer.updateComplete;
    if (mine !== token) return;
    viewer.currentTime = 0;
    viewer.play({ repetitions: 1 });
    await new Promise((resolve) => {
      const started = performance.now();
      const check = () => {
        if (mine !== token) return resolve();
        const end = viewer.duration > 0 && viewer.currentTime >= viewer.duration - 0.001;
        if (end || performance.now() - started > Math.max(STEP_TIMEOUT_MS, viewer.duration * 1000 + 2000)) return resolve();
        requestAnimationFrame(check);
      };
      requestAnimationFrame(check);
    });
  }

  function stop() {
    token++;
    current = null;
    rest();
  }

  window.AppHearAvatar = {
    init, play, stop, on,
    get ready() { return ready; },
    get failed() { return failed; },
    canSign(plan) { return steps(plan).length > 0; },
  };
})();
