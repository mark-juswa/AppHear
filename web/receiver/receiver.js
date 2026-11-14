// AppHear two-device receiver: the Deaf user's phone. Opened from the QR code on the hearing user's phone
// (#c=CODE&s=SECRET). Shows both sides of the conversation and sends typed replies, which the other phone
// says aloud. Talks only to Supabase (anonymous guest sign-in; row-level security in supabase/migrations).
(function () {
  "use strict";

  const SAVED_KEY = "apphear-receiver-conversation";
  const KEEP_ALIVE_MS = 4 * 60 * 1000;
  const RETRY_MS = 3000;
  const MAX_CHARS = 500;

  const el = (id) => document.getElementById(id);
  const ui = {
    status: el("status"), end: el("end"), history: el("history"), notice: el("notice"),
    noticeTitle: el("notice-title"), noticeBody: el("notice-body"),
    composer: el("composer"), reply: el("reply"), send: el("send"), join: el("join"), code: el("code"),
  };

  const state = {
    sb: null, me: null, id: null, hostName: "", channel: null,
    messages: new Map(), // id -> {id, seq, body, kind, mine, status}
    lastSeq: 0, linkUp: false, hostHere: false, ended: false, seenSent: 0,
    flushing: false, retryTimer: null,
  };

  // ---- small helpers ----

  function storage(action, value) {
    try {
      if (action === "get") return JSON.parse(localStorage.getItem(SAVED_KEY) || "null");
      if (action === "set") localStorage.setItem(SAVED_KEY, JSON.stringify(value));
      if (action === "clear") localStorage.removeItem(SAVED_KEY);
    } catch (_) { /* private mode: the conversation just isn't restored after a reload */ }
    return null;
  }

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

  function setStatus(text, warn) {
    ui.status.textContent = text;
    ui.status.classList.toggle("warn", !!warn);
  }

  function renderStatus() {
    if (state.ended) return setStatus("Conversation ended", true);
    if (!state.id) return;
    const name = state.hostName || "the other phone";
    if (!state.linkUp) return setStatus("Reconnecting…", true);
    if (!state.hostHere) return setStatus(`${name} is away`, true);
    setStatus(`Connected to ${name}`);
  }

  // ---- history ----

  function label(m) {
    if (m.kind === "typed") return "YOU TYPED";
    if (m.kind === "signed") return "YOU SIGNED";
    return (state.hostName ? state.hostName.toUpperCase() : "THEY") + " SAID";
  }

  function render() {
    const list = Array.from(state.messages.values()).sort((a, b) => {
      if (a.seq == null && b.seq == null) return a.order - b.order;
      if (a.seq == null) return 1;
      if (b.seq == null) return -1;
      return a.seq - b.seq;
    });
    const atBottom = ui.history.scrollHeight - ui.history.scrollTop - ui.history.clientHeight < 80;
    ui.history.replaceChildren();
    if (list.length === 0 && state.id && !state.ended) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "Connected. What is said on the other phone appears here. Type below to reply.";
      ui.history.append(empty);
    }
    for (const m of list) {
      const mine = m.kind === "typed" || m.kind === "signed";
      const row = document.createElement("div");
      row.className = "msg " + (mine ? "mine" : "theirs");
      const who = document.createElement("span");
      who.className = "who";
      who.textContent = label(m);
      const text = document.createElement("p");
      text.className = "text";
      text.textContent = m.body;
      row.append(who, text);
      if (m.status === "sending") {
        const s = document.createElement("span");
        s.className = "state";
        s.textContent = "Sending…";
        row.append(s);
      } else if (m.status === "failed") {
        const s = document.createElement("button");
        s.type = "button";
        s.className = "state failed";
        s.textContent = "Not sent. Tap to try again";
        s.addEventListener("click", () => { m.status = "sending"; render(); flush(); });
        row.append(s);
      }
      ui.history.append(row);
    }
    if (atBottom || list.length <= 1) ui.history.scrollTop = ui.history.scrollHeight;
  }

  let order = 0;
  function apply(row) {
    if (!row || row.conversation_id !== state.id) return;
    const existing = state.messages.get(row.id);
    state.messages.set(row.id, {
      id: row.id, seq: row.seq, body: row.body, kind: row.kind || "hearing",
      mine: row.sender_id === state.me, status: "sent", order: existing ? existing.order : order++,
    });
    state.lastSeq = Math.max(state.lastSeq, row.seq || 0);
    render();
    markSeen();
  }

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

  // ---- sending ----

  function queue(text) {
    const body = text.trim().slice(0, MAX_CHARS);
    if (!body || !state.id || state.ended) return;
    const id = uuid();
    state.messages.set(id, { id, seq: null, body, kind: "typed", mine: true, status: "sending", order: order++ });
    render();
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

  // ---- lifecycle ----

  function ended() {
    if (state.ended) return;
    state.ended = true;
    storage("clear");
    ui.composer.hidden = true;
    ui.end.hidden = true;
    if (state.channel) state.sb.removeChannel(state.channel);
    renderStatus();
    render();
    notice("Conversation ended", "To talk again, scan or type a new code from the other phone.");
    ui.code.value = "";
    ui.join.hidden = false;
  }

  function failed(title, body) {
    setStatus("Not connected", true);
    ui.composer.hidden = true;
    notice(title, body);
  }

  function connected() {
    ui.join.hidden = true;
    ui.composer.hidden = false;
    ui.end.hidden = false;
    notice(null);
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

  async function start() {
    const config = window.APPHEAR_RECEIVER_CONFIG;
    const invite = readInvite();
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
      if (joined || !(storage("get") || {}).id) return;
    }

    const saved = storage("get");
    if (!saved || !saved.id) {
      return askForCode("Scan the code to start",
        "Scan the code on the other phone with this phone's camera, or type the code it shows.");
    }
    state.id = saved.id;
    state.hostName = saved.hostName || "";
    try {
      const row = await conversationRow();
      if (!row || row.ended_at) {
        storage("clear");
        return askForCode("Conversation ended", "To talk again, scan or type a new code from the other phone.");
      }
      state.hostName = row.host_name || state.hostName;
    } catch (_) { /* offline: show what we have and keep retrying through the channel */ }
    connected();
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
      Object.assign(state, { channel: null, ended: false, lastSeq: 0, seenSent: 0, linkUp: false, hostHere: false });
      state.messages.clear();
      state.id = result.id;
      state.hostName = result.host_name || "";
      storage("set", { id: state.id, hostName: state.hostName });
      ui.join.hidden = true;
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
    setStatus("Not connected", true);
    ui.composer.hidden = true;
    notice(title, body);
    ui.join.hidden = false;
  }

  ui.join.addEventListener("submit", async (event) => {
    event.preventDefault();
    const code = ui.code.value.toUpperCase().replace(/[^A-Z0-9]/g, "");
    if (code.length !== 6) return notice("Type the 6-character code", "It looks like ABC-123.");
    ui.code.blur();
    setStatus("Connecting…");
    await joinWith({ code, secret: null });
  });

  // ---- input ----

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
