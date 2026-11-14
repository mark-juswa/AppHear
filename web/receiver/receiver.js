// AppHear two-device receiver: the Deaf user's phone. Opened from the QR code on the hearing user's phone
// (#c=CODE&s=SECRET) or by typing the code. Shows both sides of the conversation, signs the hearing person's
// words with the avatar (avatar.js), and optionally sends typed messages, which join the other phone's history.
// Talks only to Supabase (anonymous guest sign-in; row-level security in supabase/migrations).
(function () {
  "use strict";

  const SAVED_KEY = "apphear-receiver-conversation";
  const TYPING_KEY = "apphear-receiver-typing";
  const KEEP_ALIVE_MS = 4 * 60 * 1000;
  const RETRY_MS = 3000;
  const MAX_CHARS = 500;

  const el = (id) => document.getElementById(id);
  const ui = {
    status: el("status"), statusText: el("status-text"), end: el("end"), scroll: el("scroll"), history: el("history"),
    notice: el("notice"), noticeTitle: el("notice-title"), noticeBody: el("notice-body"),
    greeting: el("greeting"), greetingName: el("greeting-name"),
    stage: el("stage"), avatar: el("avatar"), stageLoading: el("stage-loading"), stagePercent: el("stage-percent"),
    signChip: el("sign-chip"), replay: el("replay"),
    typeToggle: el("type-toggle"), typeClose: el("type-close"),
    composer: el("composer"), reply: el("reply"), join: el("join"), code: el("code"),
  };

  const state = {
    sb: null, me: null, id: null, hostName: "", channel: null,
    messages: new Map(), // id -> {id, seq, body, kind, plan, mine, status, order}
    lastSeq: 0, linkUp: false, hostHere: false, ended: false, seenSent: 0,
    flushing: false, retryTimer: null, keepAlive: null,
    playedSeq: 0, playing: null, lastSigned: null, typing: false,
  };

  // ---- small helpers ----

  function storage(key, action, value) {
    try {
      if (action === "get") return JSON.parse(localStorage.getItem(key) || "null");
      if (action === "set") localStorage.setItem(key, JSON.stringify(value));
      if (action === "clear") localStorage.removeItem(key);
    } catch (_) { /* private mode: nothing is restored after a reload */ }
    return null;
  }
  const saved = {
    get: () => storage(SAVED_KEY, "get"),
    set: (value) => storage(SAVED_KEY, "set", value),
    clear: () => storage(SAVED_KEY, "clear"),
  };

  function uuid() {
    const b = new Uint8Array(16);
    crypto.getRandomValues(b); // works on plain http too, unlike crypto.randomUUID
    b[6] = (b[6] & 0x0f) | 0x40;
    b[8] = (b[8] & 0x3f) | 0x80;
    const h = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
    return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
  }

  function readInvite() {
    const params = new URLSearchParams(location.hash.replace(/^#/, ""));
    const code = (params.get("c") || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
    const secret = (params.get("s") || "").toLowerCase();
    // Drop the secret from the address bar so it is not shared or bookmarked by accident.
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    return code.length === 6 && /^[0-9a-f]{32}$/.test(secret) ? { code, secret } : null;
  }

  function notice(title, body) {
    ui.notice.hidden = !title;
    ui.noticeTitle.textContent = title || "";
    ui.noticeBody.textContent = body || "";
  }

  function setStatus(text, tone) {
    ui.statusText.textContent = text;
    ui.status.classList.toggle("ok", tone === "ok");
    ui.status.classList.toggle("off", tone === "off");
  }

  function renderStatus() {
    if (state.ended) return setStatus("Conversation ended", "off");
    if (!state.id) return;
    const name = state.hostName || "the other phone";
    if (!state.linkUp) return setStatus("Reconnecting…");
    if (!state.hostHere) return setStatus(`${name} is away`);
    setStatus(`Connected to ${name}`, "ok");
  }

  // ---- history ----

  function label(m) {
    if (m.kind === "typed") return "YOU TYPED";
    if (m.kind === "signed") return "YOU SIGNED";
    return state.hostName ? state.hostName.toUpperCase() : "THEY SAID";
  }

  function ordered() {
    return Array.from(state.messages.values()).sort((a, b) => {
      if (a.seq == null && b.seq == null) return a.order - b.order;
      if (a.seq == null) return 1;
      if (b.seq == null) return -1;
      return a.seq - b.seq;
    });
  }

  function render() {
    const list = ordered();
    const atBottom = ui.scroll.scrollHeight - ui.scroll.scrollTop - ui.scroll.clientHeight < 80;
    ui.greeting.hidden = !(state.id && !state.ended && list.length === 0);
    ui.greetingName.textContent = state.hostName ? ` to ${state.hostName}` : "";
    ui.history.replaceChildren();
    for (const m of list) {
      const mine = m.kind === "typed" || m.kind === "signed";
      const signable = !mine && window.AppHearAvatar.ready && window.AppHearAvatar.canSign(m.plan);
      const row = document.createElement("div");
      row.className = "msg " + (mine ? "mine" : "theirs") + (signable ? " signable" : "") +
        (state.playing === m.id ? " playing" : "");
      const who = document.createElement("span");
      who.className = "who";
      who.textContent = label(m);
      const text = document.createElement("p");
      text.className = "bubble";
      text.textContent = m.body;
      row.append(who, text);
      if (signable) {
        text.setAttribute("role", "button");
        text.setAttribute("aria-label", `Sign again: ${m.body}`);
        text.tabIndex = 0;
        const again = () => signMessage(m);
        text.addEventListener("click", again);
        text.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); again(); } });
      }
      if (m.status === "sending") {
        const s = document.createElement("span");
        s.className = "meta";
        s.textContent = "Sending…";
        row.append(s);
      } else if (m.status === "failed") {
        const s = document.createElement("button");
        s.type = "button";
        s.className = "state failed";
        s.textContent = "Not sent. Tap to try again";
        s.addEventListener("click", () => { m.status = "sending"; render(); flush(); });
        row.append(s);
      } else if (!mine && m.plan && !signable && window.AppHearAvatar.failed) {
        const s = document.createElement("span");
        s.className = "meta";
        s.textContent = "Avatar unavailable, text only";
        row.append(s);
      } else if (!mine && m.plan && Array.isArray(m.plan.u) && m.plan.u.length) {
        const s = document.createElement("span");
        s.className = "meta";
        s.textContent = "Not signed: " + m.plan.u.join(", ");
        row.append(s);
      }
      ui.history.append(row);
    }
    if (atBottom || list.length <= 1) ui.scroll.scrollTop = ui.scroll.scrollHeight;
  }

  let order = 0;
  function apply(row) {
    if (!row || row.conversation_id !== state.id) return;
    const existing = state.messages.get(row.id);
    const message = {
      id: row.id, seq: row.seq, body: row.body, kind: row.kind || "hearing", plan: row.plan || null,
      mine: row.sender_id === state.me, status: "sent", order: existing ? existing.order : order++,
    };
    state.messages.set(row.id, message);
    state.lastSeq = Math.max(state.lastSeq, row.seq || 0);
    render();
    markSeen();
    // Newly arrived words of the hearing person are signed once, in order; older history is not replayed.
    if (message.kind === "hearing" && message.seq > state.playedSeq) {
      state.playedSeq = message.seq;
      persist();
      queueSign(message);
    }
  }

  function persist() {
    if (state.id) saved.set({ id: state.id, hostName: state.hostName, playedSeq: state.playedSeq });
  }

  // ---- avatar ----

  const signQueue = [];
  function queueSign(message) {
    signQueue.push(message);
    if (signQueue.length > 3) signQueue.splice(0, signQueue.length - 3); // a long backlog plays only the newest
    if (!state.playing) nextSign();
  }

  function nextSign() {
    const next = signQueue.shift();
    if (next) signMessage(next);
  }

  function signMessage(message) {
    ui.stage.hidden = false;
    state.lastSigned = message;
    state.playing = message.id;
    ui.signChip.hidden = true;
    render();
    window.AppHearAvatar.play(message.id, message.plan);
  }

  window.AppHearAvatar.on("status", (s) => {
    if (s.phase === "loading") {
      const percent = Math.round((s.progress || 0) * 100);
      ui.stagePercent.textContent = percent + "%";
      ui.stagePercent.parentElement.style.setProperty("--p", percent + "%");
    }
    ui.stageLoading.hidden = s.phase !== "loading";
    if (s.phase === "failed") {
      ui.stage.hidden = true;
      state.playing = null;
      signQueue.length = 0;
    }
    if (s.phase === "ready" || s.phase === "failed") render();
  });
  window.AppHearAvatar.on("step", (id, i, total, word) => {
    if (id !== state.playing) return;
    ui.signChip.hidden = false;
    ui.signChip.replaceChildren(document.createTextNode((word || "").toUpperCase()));
    const small = document.createElement("small");
    small.textContent = `${i + 1} / ${total}`;
    ui.signChip.append(small);
  });
  window.AppHearAvatar.on("done", (id) => {
    if (id !== state.playing) return;
    state.playing = null;
    ui.signChip.hidden = true;
    ui.replay.hidden = !(state.lastSigned && window.AppHearAvatar.canSign(state.lastSigned.plan));
    render();
    nextSign();
  });
  ui.replay.addEventListener("click", () => { if (state.lastSigned) signMessage(state.lastSigned); });

  // ---- server ----

  async function signIn() {
    const { data } = await state.sb.auth.getSession();
    if (data && data.session) return data.session.user.id;
    const res = await state.sb.auth.signInAnonymously();
    if (res.error) throw Object.assign(new Error("sign_in"), { cause: res.error });
    return res.data.user.id;
  }

  async function join(invite) {
    // A typed code alone (no secret) also works; the server limits wrong guesses.
    const { data, error } = await state.sb.rpc("join_remote_conversation",
      { p_code: invite.code, p_secret: invite.secret || null, p_viewer_name: "" });
    if (error) throw Object.assign(new Error("server"), { cause: error });
    const result = Array.isArray(data) ? data[0] : data;
    return result || { status: "invalid" };
  }

  async function conversationRow() {
    const { data, error } = await state.sb.from("remote_conversations")
      .select("id, host_name, ended_at").eq("id", state.id).maybeSingle();
    if (error) throw error;
    return data;
  }

  async function catchUp() {
    if (!state.id) return;
    const { data, error } = await state.sb.from("remote_conversation_messages").select("*")
      .eq("conversation_id", state.id).gt("seq", state.lastSeq).order("seq", { ascending: true }).limit(200);
    if (!error && data) data.forEach(apply);
    try {
      const row = await conversationRow();
      if (!row || row.ended_at) ended();
    } catch (_) { /* offline: the channel retry covers it */ }
  }

  let seenTimer = null;
  function markSeen() {
    clearTimeout(seenTimer);
    seenTimer = setTimeout(() => {
      if (!state.id || state.ended || state.lastSeq <= state.seenSent || document.hidden) return;
      const seq = state.lastSeq;
      state.sb.rpc("mark_remote_seen", { p_id: state.id, p_seq: seq })
        .then(({ error }) => { if (!error) state.seenSent = seq; });
    }, 400);
  }

  function subscribe() {
    const channel = state.sb.channel(`apphear-remote-${state.id}`, { config: { presence: { key: state.me } } });
    channel
      .on("postgres_changes", { event: "INSERT", schema: "public", table: "remote_conversation_messages",
        filter: `conversation_id=eq.${state.id}` }, (payload) => apply(payload.new))
      .on("postgres_changes", { event: "UPDATE", schema: "public", table: "remote_conversations",
        filter: `id=eq.${state.id}` }, (payload) => {
        const row = payload.new || {};
        if (row.host_name) { state.hostName = row.host_name; renderStatus(); }
        if (row.ended_at) ended();
      })
      .on("presence", { event: "sync" }, () => {
        state.hostHere = Object.keys(channel.presenceState()).some((key) => key !== state.me);
        renderStatus();
      })
      .subscribe((status) => {
        state.linkUp = status === "SUBSCRIBED";
        renderStatus();
        if (state.linkUp) {
          channel.track({ role: "VIEWER" });
          catchUp().then(flush);
        }
      });
    state.channel = channel;
  }

  // ---- sending (optional: the Deaf user mostly signs to the other phone's camera) ----

  function queue(text) {
    const body = text.trim().slice(0, MAX_CHARS);
    if (!body || !state.id || state.ended) return;
    const id = uuid();
    state.messages.set(id, { id, seq: null, body, kind: "typed", plan: null, mine: true, status: "sending", order: order++ });
    render();
    ui.scroll.scrollTop = ui.scroll.scrollHeight;
    flush();
  }

  async function flush() {
    if (state.flushing || state.ended) return;
    state.flushing = true;
    try {
      for (const m of Array.from(state.messages.values())) {
        if (m.status !== "sending") continue;
        const { data, error } = await state.sb.from("remote_conversation_messages")
          .insert({ id: m.id, conversation_id: state.id, body: m.body, kind: "typed" }).select().single();
        if (!error) { apply(data); continue; }
        if (error.code === "23505") { // already stored by an earlier attempt
          const again = await state.sb.from("remote_conversation_messages").select("*").eq("id", m.id).maybeSingle();
          if (again.data) { apply(again.data); continue; }
        }
        if (!error.code || /fetch|network/i.test(error.message || "")) { // offline: keep it, try again soon
          clearTimeout(state.retryTimer);
          state.retryTimer = setTimeout(flush, RETRY_MS);
          break;
        }
        m.status = "failed";
        render();
      }
    } finally {
      state.flushing = false;
    }
  }

  function showTyping(open) {
    state.typing = open;
    storage(TYPING_KEY, "set", open);
    ui.composer.hidden = !open || !state.id || state.ended;
    ui.typeToggle.hidden = open || !state.id || state.ended;
    if (open) ui.reply.focus();
  }

  // ---- lifecycle ----

  function ended() {
    if (state.ended) return;
    state.ended = true;
    saved.clear();
    ui.composer.hidden = true;
    ui.typeToggle.hidden = true;
    ui.end.hidden = true;
    window.AppHearAvatar.stop();
    if (state.channel) state.sb.removeChannel(state.channel);
    renderStatus();
    render();
    notice("Conversation ended", "To talk again, scan or type a new code from the other phone.");
    ui.code.value = "";
    ui.join.hidden = false;
  }

  function failed(title, body) {
    setStatus("Not connected", "off");
    ui.composer.hidden = true;
    ui.typeToggle.hidden = true;
    notice(title, body);
  }

  function connected() {
    ui.join.hidden = true;
    ui.end.hidden = false;
    ui.stage.hidden = false;
    notice(null);
    showTyping(storage(TYPING_KEY, "get") === true);
    render();
    renderStatus();
    subscribe();
    clearInterval(state.keepAlive);
    state.keepAlive = setInterval(async () => {
      if (state.ended) return;
      const { data } = await state.sb.rpc("touch_remote_conversation", { p_id: state.id });
      if (data === true) ended();
    }, KEEP_ALIVE_MS);
  }

  /** True when joined; otherwise explains why and offers the code box again. */
  async function joinWith(invite) {
    let result;
    try {
      result = await join(invite);
    } catch (_) {
      askForCode("Could not connect", "Check the internet connection and try again.");
      return false;
    }
    if (result.status === "joined") {
      // A new conversation after an ended one starts clean.
      if (state.channel) state.sb.removeChannel(state.channel);
      Object.assign(state, { channel: null, ended: false, lastSeq: 0, seenSent: 0, linkUp: false, hostHere: false,
        playedSeq: 0, playing: null, lastSigned: null });
      state.messages.clear();
      state.id = result.id;
      state.hostName = result.host_name || "";
      persist();
      connected();
      return true;
    }
    const messages = {
      invalid: ["This code did not work", "It may have expired or been used. Ask them to show a new code."],
      rate_limited: ["Too many tries", "Wait a minute, then try again."],
      own_invite: ["This is your own code", "Scan the code with the other phone."],
    };
    const [title, body] = messages[result.status] || messages.invalid;
    askForCode(title, body);
    return false;
  }

  function askForCode(title, body) {
    setStatus("Not connected", "off");
    ui.composer.hidden = true;
    ui.typeToggle.hidden = true;
    notice(title, body);
    ui.join.hidden = false;
  }

  async function start() {
    const config = window.APPHEAR_RECEIVER_CONFIG;
    const invite = readInvite();
    window.AppHearAvatar.init(ui.avatar); // the pack downloads while the conversation connects
    if (!config || !config.supabaseUrl || !config.supabaseAnonKey || !window.supabase) {
      return failed("This page is not set up", "The server address is missing. The AppHear team needs to add config.js.");
    }
    state.sb = window.supabase.createClient(config.supabaseUrl, config.supabaseAnonKey);
    try {
      state.me = await signIn();
    } catch (error) {
      return failed("Could not connect", navigator.onLine
        ? "Guest access is turned off on the AppHear server."
        : "This phone has no internet connection. Connect and scan the code again.");
    }

    if (invite) {
      const joined = await joinWith(invite);
      // A used invite may be this phone's own conversation, reopened from the camera app.
      if (joined || !(saved.get() || {}).id) return;
    }

    const previous = saved.get();
    if (!previous || !previous.id) {
      return askForCode("Scan the code to start",
        "Scan the code on the other phone with this phone's camera, or type the code it shows.");
    }
    state.id = previous.id;
    state.hostName = previous.hostName || "";
    state.playedSeq = previous.playedSeq || 0;
    try {
      const row = await conversationRow();
      if (!row || row.ended_at) {
        saved.clear();
        return askForCode("Conversation ended", "To talk again, scan or type a new code from the other phone.");
      }
      state.hostName = row.host_name || state.hostName;
    } catch (_) { /* offline: show what we have and keep retrying through the channel */ }
    connected();
  }

  // ---- input ----

  ui.join.addEventListener("submit", async (event) => {
    event.preventDefault();
    const code = ui.code.value.toUpperCase().replace(/[^A-Z0-9]/g, "");
    if (code.length !== 6) return notice("Type the 6-character code", "It looks like ABC-123.");
    ui.code.blur();
    setStatus("Connecting…");
    await joinWith({ code, secret: null });
  });
  ui.typeToggle.addEventListener("click", () => showTyping(true));
  ui.typeClose.addEventListener("click", () => showTyping(false));
  ui.composer.addEventListener("submit", (event) => {
    event.preventDefault();
    queue(ui.reply.value);
    ui.reply.value = "";
    ui.reply.style.height = "";
    ui.reply.focus();
  });
  ui.reply.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      ui.composer.requestSubmit();
    }
  });
  ui.reply.addEventListener("input", () => {
    ui.reply.style.height = "";
    ui.reply.style.height = Math.min(ui.reply.scrollHeight, window.innerHeight * 0.3) + "px";
  });
  ui.end.addEventListener("click", async () => {
    if (!confirm("End this conversation on both phones?")) return;
    await state.sb.rpc("end_remote_conversation", { p_id: state.id });
    ended();
  });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && state.id && !state.ended) catchUp().then(flush);
  });
  window.addEventListener("online", () => { if (state.id && !state.ended) catchUp().then(flush); });

  start();
})();
