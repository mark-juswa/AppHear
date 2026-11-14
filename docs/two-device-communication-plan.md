# Two-device communication: plan (for approval, no code yet)

Date: 2026-11-14. Branch: `claude/two-device-qr-6a30a9`. Status: plan only, waiting for approval.
Replaces the direction of `docs/remote-conversation-qr-plan.md` (2026-11-02, commit `8a88f800`), whose server
and pairing parts are reused.

## 0. Summary

- **Device 2 should be a web page, not an app.** The phone camera scans the QR code, the browser opens the
  receiver page, and the conversation shows in about 2 seconds. It also works on iPhones. If AppHear is
  installed, the same page runs inside the app. There is one receiver to build, not two.
- **Device 1 decides what the avatar signs.** It sends each message with its sign plan (the clip names and
  durations its existing text-to-sign catalog already picks). The web page only plays that list. No sign
  dictionary is copied to JavaScript, so the two phones cannot disagree.
- **The avatar library is not really large.** About 98 % of every per-word GLB is the same character copied
  again. The 231 clips that AppHear actually plays fit in one pack of about **5 to 7 MB** (measured: the clips
  shrink from 15.7 MB to 3.7 MB). Today's runtime pack is 84 MB. This removes the need for on-demand
  per-clip loading.
- **Online uses the Supabase relay that already exists. Offline uses Device 1 as a local server**
  (stretch goal). Do not use Nearby Connections for Device 2: it needs the app and Bluetooth permissions.
- **Capstone demo (phases 1 and 2):** Device 2 is any phone with a browser. Device 2 sees both sides of the
  conversation live. The Deaf user types a reply, and Device 1 shows it and speaks it aloud. The hearing
  person's reply appears on Device 2 as text, and the avatar signs it.

## 1. What exists, and why the 2026-11-02 version is not what you want

Built on 2026-11-02 (`8a88f800`, `6b3ad6c5`; flag `-PremoteConversation=true`, debug only), 1,982 lines in
`android/app/src/main/java/com/example/apphear/remote/`:

| Part | Reuse? |
|---|---|
| `supabase/migrations/20261102_remote_conversation.sql`: tables, row-level security, single-use 10-minute invites with a hashed secret, rate-limited joins, cleanup | **Yes**, with a small v2 change (section 6) |
| `RemoteInvite` (code and link parsing), `RemoteState` (ordering, de-duplication, retries), 10 JVM tests | **Yes** |
| `RemoteBackend`, `RemoteRealtime`, `RemoteSession` (guest sign-in, Realtime WebSocket, reconnect, catch-up, send queue) | **Yes** (Device 1 side) |
| `RemoteQr` (QR drawing and in-app scanning), `RemoteConnectCard` (QR card, status pill) | **Yes** |
| Hook in `ConversationFlowController` (`RecordHearing` calls `RemoteConversations.sendFromHost`) | **Yes**, extended |
| `RemoteConversationBinder` (Text-to-ASL as viewer), `NearbySession` (Bluetooth/Wi-Fi Direct), the 3 Settings rows | **No.** Leave them behind the old flag and do not extend them. Remove them later. |

Why it fell short. This comes from the "AppHear V3 unified conversation UX" transcript and the code:

1. **It solved the earlier brief, not this one.** On 2026-11-02 the brief was "User B sees only Text-to-ASL:
   what User A types". So Device 2 only watches. It cannot reply, and it does not see the Deaf user's own
   signed messages or the conversation history. Today's goal is a two-way conversation with the Unified
   Conversation UX on Device 1.
2. **Device 2 had to install the full AppHear.** That is the 957 MB private Lab APK, and it contains your
   API keys. You asked "I thought on scanning the app, it will also install in the second phone?". The answer
   (a web page or Quick Share) was never built, because the session moved on to the guided demo.
3. **It never ran.** The SQL was never run. Anonymous sign-ins were off in the Supabase dashboard (checked on
   2026-11-02; current state not checked). No two-phone test ran, online or offline.
4. **Too much was built before anything was proven.** Two transports with automatic fallback, presence,
   restore after closing, Settings rows, and a Recognition-screen button. None of it had been seen working
   end to end.

## 2. Flow from connection to conversation

1. **Device 1 (hearing user)** is on the Recognition screen (Unified Conversation). The user taps the
   two-phones button in the tool tray and then **Connect a phone**. The existing QR card shows a QR code and a
   6-character code. Text: "Scan with the other phone's camera".
2. **Device 2** scans the code with its normal camera app. The browser opens
   `https://<pages-host>/apphear/r/#c=K7P4QM&s=<secret>` (the secret stays in the `#` fragment, so the
   server never receives it). The page shows the conversation at once. The avatar pack loads in the
   background.
3. **Both phones show "Connected".** The QR card closes on Device 1.
4. **Conversation:**
   - The Deaf user signs to Device 1's camera. SAY IT: Device 1 speaks the message as today. Device 2 adds it
     to the history as "You signed".
   - The hearing person speaks or types a reply (as today). Device 2 shows the text at once, then the avatar
     signs it if the sign plan has clips. Words without a clip are fingerspelled or shown as text only, the
     same as SIGN IT on Device 1 today.
   - The Deaf user types on Device 2 and taps SEND. Device 1 adds it to its history as "THEY TYPED" and speaks
     it aloud. This uses the same speech path as SAY IT.
5. **End:** END on either phone ends the session on both phones. The server deletes the messages 24 hours
   later (existing cleanup job).

Interruptions are handled by the existing logic. Messages carry client ids, so a resend creates no
duplicates. After a reconnect, the receiver fetches every message with `seq > lastSeen`. The page shows
"Reconnecting…", and typed replies stay in a "Sending…" queue until they go through.

## 3. QR join, with and without the app

| Case | What happens |
|---|---|
| **Device 2 has no AppHear (main case)** | The camera opens the web receiver. Nothing to install. Works on Android and iPhone. |
| **Device 2 has AppHear** | Recommended for the capstone: the camera opens the same web page in the browser, which is enough. Later: AppHear's in-app scanner (`RemoteQr`, exists) reads the same URL and opens the receiver page in a WebView with the avatar pack from the APK, with no download. |
| **Wants the full app afterwards** | The receiver page has a small "Get AppHear" link to a keyless APK. Never the private Lab APK. |

Challenges to the brief:
- **"Install from the QR code" is the wrong goal for short conversations with first-time students.** A
  957 MB APK from outside the Play Store also triggers "unknown sources" warnings. A web page needs nothing.
- **Do not build Android App Links.** They need `/.well-known/assetlinks.json` at the root of a domain you
  control. A GitHub Pages project page cannot serve it. They also add nothing, because the web page already
  works.

## 4. Connectivity

**Online (recommended, main path): the Supabase Realtime relay that already exists.** It works across any
network with internet: mobile data, campus Wi-Fi with client isolation, or different networks on each phone.
Device 1 uses the existing `RemoteSession`. The web page uses the official `supabase-js` client (anonymous
sign-in, the `join_remote_conversation` RPC, a Realtime subscription, and an insert to reply). No new
server is needed.

**Offline (stretch goal): Device 1 is the server.** Device 1 starts a local-only hotspot (Android
`LocalOnlyHotspot`; one permission prompt on Device 1: "Nearby Wi-Fi devices" on Android 13+, location on
Android 12 and older). It runs a small HTTP
server on the phone. The server serves the same receiver page and avatar pack from the APK assets, sends
messages with Server-Sent Events, and takes replies by POST. That is the simplest reliable push over plain
HTTP, with no WebSocket library. Joining takes two scans: a Wi-Fi QR code (`WIFI:T:WPA;S:…;P:…;;`, which the
Android 10+ and iOS cameras join natively), then the page QR code. The receiver page has one interface with
two implementations (Supabase or local), so the UI is shared.

Rejected options:

| Option | Why not |
|---|---|
| Nearby Connections, Wi-Fi Direct, Bluetooth | Device 2 needs the app and runtime permissions. Already built and never tested. Freeze it. |
| WebRTC peer-to-peer | Still needs a signaling server. Campus NAT and client isolation need a TURN server. More moving parts than the relay. |
| Own WebSocket server in the cloud | Supabase already does this. |
| Firebase Realtime Database or Firestore | A second backend next to Supabase. |

## 5. Keeping Device 2 small while it still plays the avatar

- The receiver is one static page: HTML, about 300 lines of JavaScript, plus `model-viewer` 4.3.1, which is
  already vendored in the app (1.02 MB, **0.28 MB gzipped**, measured). The playback logic is
  `aslPilot/assets/pilot_player.js` (model-viewer, named animations, completion events). Copy it and remove
  the `window.Android` calls.
- The avatar is **one GLB pack**: the character once, plus the 231 clips in use. One model and named
  animations is the format model-viewer already plays (the same idea as `resident-avatar.glb` and
  `fingerspelling-avatar.glb`).
- **Per-clip on-demand loading is not needed.** Loading animation-only GLBs onto one shared rig would mean
  replacing model-viewer with raw three.js and retargeting by bone name. That adds a lot of risk to save about
  4 MB.
- **Text never waits for the avatar.** First load is about 0.3 MB of script plus the page. After that the
  pack (about 5 to 7 MB) downloads in the background and is cached.

## 6. Asset strategy

### Measured today (this branch, 2026-11-14)

| Asset set | Files | Size |
|---|---|---|
| `src/main/assets/asl_animations` (legacy per-word GLBs) | 102 GLB | 186 MB |
| `src/aslOriginalWords/.../original_words_v1` (Lab build) | 205 GLB | 841 MB |
| `src/aslPilot` and `src/aslShared` (new character) | 7 and 1 GLB | 84 MB and 18 MB |
| Lab APK that includes them (`apphear-conversation-lab-private.apk`) | 1 | 957 MB |

Inside the GLBs:

| GLB | File | Animation | Textures | Mesh, skin, other | JSON chunk |
|---|---|---|---|---|---|
| `hello.glb` (legacy, 1 clip) | 2.17 MB | **0.06 MB** | 0.95 MB | 1.12 MB | 0.04 MB |
| `world.glb` (original words, 1 clip) | 3.65 MB | **0.06 MB** | 1.42 MB | 2.08 MB | 0.10 MB |
| `resident-avatar.glb` (203 clips) | 19.07 MB | 7.08 MB | 1.42 MB | 2.10 MB | 8.47 MB |
| `fingerspelling-avatar.glb` (863 clips, **231 used**) | 83.84 MB | 74.51 MB | 1.42 MB | 6.82 MB | 22.05 MB |

The 231 clips that are used (the `durationOverridesMs` keys in `fingerspelling-avatar.json`) were measured
with a Python script. The script drops channels that never move from the rest pose, stores rotations as
int16 and the rest as float16, then zlib-compresses:

| Step | Size |
|---|---|
| Raw float32 | 15.71 MB |
| Raw float32 + zlib | 8.07 MB |
| Constant channels dropped (7,520 of 47,817 kept) + quantized | 5.76 MB |
| Quantized + zlib | **3.70 MB** (about 16 KB per clip, 51 KB for the longest) |

Pack estimate: about 3.7 MB of clips plus 3.5 MB of character (1.42 MB textures) is about 7 MB. With WebP or
KTX2 textures and meshopt, it is about 5 MB. These are estimates. The real number comes from the build script
in phase 2. I could not run `gltf-transform` because installing it from npm was blocked in this session.

### Recommendation

- **Build the pack:** a Node script with `@gltf-transform/core` and `functions` (needs your approval to
  `npm install`). It keeps the character and the 231 used clips, prunes, resamples, quantizes and applies
  meshopt, then writes `receiver-pack-<sha8>.glb`. Check it in the browser and on Device 1 before relying on
  it.
- **Hosting:**

| Host | Suitable? |
|---|---|
| **GitHub Pages** | **Yes, recommended.** Free, HTTPS, CDN, gzip, `Access-Control-Allow-Origin: *`. Hosts the page and the pack together. |
| Supabase Storage (public bucket) | Works (CORS, CDN). Free-plan egress is limited. Good as a backup. |
| Firebase Hosting | Works, but adds a third vendor. No reason to add it. |
| GitHub Releases | Only for the keyless APK download. Browser `fetch` of release assets has no CORS headers, so it is unsuitable for the avatar. |
| Google Drive | **No.** No stable direct links, virus-scan interstitials, quota limits, no CORS. |

- **Caching:** the file name carries the content hash, so it is served immutable and the browser HTTP cache
  keeps it. A service worker is optional (GitHub Pages is HTTPS). Offline mode serves the pack from Device 1's
  APK.
- **Slow or no connection:** text shows first, always. Then an "Avatar loading…" chip with a percentage. If
  the pack is not ready within 15 s, show "Avatar unavailable, text only" with a retry option. When the pack
  arrives, the newest hearing message plays and older ones play on tap. If Device 2 loses the connection, it
  shows "Reconnecting…", keeps typed replies in a queue and fetches what it missed.
- **Follow-up, not in this plan:** the same pack could replace the 84 MB GLB on Device 1, so the APK would
  shrink by hundreds of MB.

## 7. Changes in the AppHear architecture

New flag: `-PtwoDeviceConversation=true` (debug only, hard off in release). It reuses `remote/`. The old
`remoteConversation` behavior stays unchanged under its own flag.

| Layer | Change |
|---|---|
| Server (SQL v2 migration) | Each message gets a `kind` (`signed`, `hearing`, `typed`) and an optional `plan` JSON. The viewer may insert `typed` messages (an RLS policy). The cleanup job is unchanged. |
| `ConversationFlowController` (Device 1) | Send the signed message when it is spoken (the `Speak` effect from SAY IT). Send the hearing reply (`RecordHearing`, already hooked) with its sign plan. Received `typed` messages go to a new pure transition, `ConversationFlow.remoteTyped(text)`: add to history, then speak through the existing `Speak` effect. Recognition is never touched. |
| Sign plan | Reuse the text-to-clip resolution that `ReplyAvatarStage` / `TextToAslPlaybackController` already do: `[{animationName, durationMs}]`, with fingerspelled letters as their clips. A JVM test checks that the plan matches what Device 1 plays. |
| `RemoteConnectCard` | QR code holds the receiver URL instead of `apphear://join`. Status pill as today. |
| New: `web/receiver/` (static, deployed to GitHub Pages) | `index.html`, `receiver.js` (Supabase transport, history, reply box, avatar queue), copied `pilot_player.js`, `model-viewer`, the pack. Contains only the Supabase URL and the **anon key**. That key is public by design and protected by RLS, but it does become public. Your decision (section 9). |
| New, phase 3: `remote/LocalReceiverServer.kt` | Local-only hotspot, small HTTP server with SSE, serves `web/receiver` from APK assets. |
| Not touched | The recognition engine (being replaced on `claude/recognition-live-integration-966811`), the LLM assistant, the guided demo, Text-to-ASL. |

## 8. Phased plan

Each phase ends with a check on two real phones before the next phase starts.

| Phase | Work | Demonstrable result |
|---|---|---|
| **0. Server** (you plus about 1 h) | Run the v1 SQL and the v2 SQL in the Supabase SQL Editor. Turn on anonymous sign-ins. I test the RPCs and RLS with a script. | Join and send work from a script. |
| **1. Two-way text** (about 2 days) | Device 1 hooks, `remoteTyped`, QR with the URL, web receiver with text only, on GitHub Pages. | **Core demo.** Scan with any phone (also iPhone), see history live, type a reply, Device 1 speaks it. |
| **2. Avatar on Device 2** (about 1 to 2 days) | Pack build script, sign plan in messages, model-viewer player on the page, loading and fallback states. | The hearing reply appears on Device 2 and the avatar signs it. Measured pack size and load time. |
| 3. Offline (optional, about 2 days) | Local-only hotspot, local server, Wi-Fi QR code. | Airplane mode with Wi-Fi on: the conversation still works. |
| 4. In-app join (optional) | AppHear scanner, then the receiver in a WebView with the bundled pack. | Installed app joins with no download. |

Realistic for the deadline: phases 0 to 2. Phase 3 only if there is time. Without it, say in the
presentation that offline needs both phones on the same network.

## 9. Decisions needed before building

1. **Approve the direction:** a web receiver for Device 2, the Supabase relay online, and offline as a
   stretch goal.
2. **Public anon key:** the receiver page on GitHub Pages must contain the Supabase URL and anon key. That is
   normal for Supabase (RLS protects the data), but the key becomes public. Alternatively, use a separate,
   empty Supabase project only for conversations.
3. **Where to host:** a GitHub Pages site in a new small public repo (recommended; the main repo stays
   untouched) or in `mark-juswa/AppHear`.
4. **Avatar provenance:** `fingerspelling-avatar.json` says "motion rights/provenance unresolved". Putting the
   pack on a public website is distribution. It is already in the public repo, but confirm that this is fine
   for a class project.
5. **npm:** approve `npm install @gltf-transform/core @gltf-transform/functions` (dev tool, used once to
   build the pack).
6. **Supabase dashboard:** you run the SQL and turn on anonymous sign-ins (phase 0). Only you can do it.

## 10. Build status (phase 0 and 1, 2026-11-14)

Approved: "Approve, start 0–1". Decisions 2–5 are still open. The page is not published anywhere yet, and
the anon key stays in a git-ignored `web/receiver/config.js`.

| Part | Where |
|---|---|
| Server v2: message `kind` (`signed`/`hearing`/`typed`), `plan` column, the viewer may send `typed` | `supabase/migrations/20261114_two_device_conversation.sql` (run after the 20261102 file) |
| Flag `-PtwoDeviceConversation=true` (needs `remoteConversation` and `conversationFlowV2`) and `-PtwoDeviceReceiverUrl=<page>` | `android/app/build.gradle.kts`, debug only, release hard-off |
| Message kinds, typed replies picked up once (also after the app is reopened) | `remote/RemoteState.kt`, `RemoteBackend.kt`, `RemoteSession.kt` |
| Host bridge: what is said aloud goes out as `signed`, and replies typed on the receiver are said aloud like SAY IT (`ConversationFlow.sayTyped`; listening that has heard nothing gives way, and the signed words on screen are never cleared by it) | `remote/TwoDeviceBridge.kt`, hooks in `ConversationFlowController.kt` |
| QR holds `<receiver page>#c=CODE&s=SECRET`; server only, so no Bluetooth permissions | `remote/RemoteConnectCard.kt`, `RemoteConversations.host(serverOnly)` |
| Web receiver (text only): guest sign-in, join, history of both sides, live updates, presence, reply queue with retry, END | `web/receiver/` (`config.example.js` shows the config; `config.js` is git-ignored) |

Testing on the local network before anything is published:
1. Run both SQL files and turn on anonymous sign-ins (Supabase dashboard).
2. Copy `web/receiver/config.example.js` to `config.js` and fill it in, then serve the folder:
   `python -m http.server 8000 --bind 0.0.0.0 --directory web/receiver`.
3. Build Device 1 with the Lab flags plus `-PremoteConversation=true -PtwoDeviceConversation=true
   -PtwoDeviceReceiverUrl=http://<PC address>:8000/`.
4. Device 2 must be on the same Wi-Fi as the PC. On the Recognition screen, open the tool tray, tap Connect a
   device, then SHOW MY CODE, and scan the code with Device 2's camera.

## 11. Avatar on Device 2, optional typing, new receiver design (2026-11-14)

Feedback after the first phone test: Device 2 had no avatar. A message typed on Device 2 pushed Device 1
into the SIGNED / SAY IT turn and was spoken aloud. Typing should be optional, because the Deaf user
normally signs to Device 1's camera. The receiver also needed a design closer to a glass chat reference.

| Change | Where |
|---|---|
| Avatar pack: the character once, plus resident-avatar.glb's 203 clips and the 257 clips fingerspelling-avatar.glb's manifest names (+ `SIGN_RELAXED_NEUTRAL`). Identical rig and rest pose are checked, constant rest channels are dropped, rotations are stored as int16 and durations are kept. **12.9 MB, 7.5 MB gzipped** (the two source GLBs are 103 MB). Built locally and git-ignored until publishing is decided. | `tools/two_device/build_receiver_pack.py` -> `web/receiver/pack/` |
| Sign plan: Device 1 plans each hearing reply with the same catalog, grammar and planners as its own avatar and sends `{"s": [{"a", "n", "t", "w"}], "u": [...]}` in `plan`. A serial outbox keeps the order. | `remote/TwoDeviceSignPlan.kt`, `TwoDeviceBridge.kt` |
| Web avatar: model-viewer (vendored 4.3.1) plays the plan's clips from the pack. It shows the current word chip (`WHERE 2 / 7`), returns to the relaxed pose, has replay, and plays again when a bubble is tapped. Only messages that arrive live are signed, not old history after a reload. Words with no clip appear as "Not signed: …". | `web/receiver/avatar.js`, `receiver.js` |
| Device 2's typed messages only join Device 1's history (overline "TYPED ON THEIR PHONE"). They are never said aloud, never become the signed message, and never start a turn. The next hearing reply answers them. | `ConversationFlow.remoteTyped`, `ConversationSheetBinder` |
| Typing on Device 2 is optional: a collapsed "Type a message (optional)" pill that opens the input. The choice is remembered. | `web/receiver/` |
| Design: AppHear palette, logo and Inter on frosted glass cards with soft colour behind. Avatar card fixed at the top, so it never scrolls away (an off-screen model-viewer stops animating). Chat bubbles below and a pill input with a round send button. Light and dark. | `web/receiver/index.html`, `receiver.css` |

Checked in the browser against a scripted Device 1 on the real server: the signs play in order
(HELLO, WHERE, BOOK, then fingerspelled M-A-R-K), the avatar returns to rest, replay works, the typed
message is stored as `typed`, and "Not signed: anytime" shows. JVM tests pass.

## 12. Typed messages are said aloud on Device 1 (2026-11-14)

A message typed on Device 2 now joins Device 1's history and is said aloud at once, with the same voice as
SAY IT (ElevenLabs or the Android voice). Then Device 1 listens for the hearing person's reply. It never
enters the SAYING turn, so it never shows in the signed or sentence card. It waits while Device 1 is saying
a message or the hearing person is mid-sentence. Listening that has heard nothing yet stops first, so the
microphone does not hear the phone's own voice. Code: `TwoDeviceBridge` (queue) and
`ConversationFlowController.sayRemote`.
