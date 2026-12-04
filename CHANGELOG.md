# Changelog

All notable changes to LenoxVI are documented here.

Server-level versioning only — firmware carries its own `project(VERSION)` in
its CMakeLists, bumped together with the server manifest on every OTA deploy.
The two version streams are independent.

## [Unreleased]

### Changed
- Tests: the manual Sonos probe `tests/manual/sonos_output_test.py` is removed. It could not run: it started a clip
  server the output no longer owns, spoke with no room mapping so nothing played, and wanted the clip port the
  running bot holds. The dashboard's "Play test clip" button plays a tone on a real speaker from inside the
  bot. (#83)
- LocalAI: the `localai.speed` config key, its `LVI_LOCALAI_SPEED` fallback and the `speed` field of
  `PUT /api/dashboard/localai` are removed — no LocalAI backend takes a speed and the dashboard had no control for
  it. When LocalAI is the TTS provider and the embedded Kokoro voice takes over, it speaks at `tts.kokoro_speed`
  (the TTS card's fallback speed), as the README says. A `speed` left in an existing `localai:` section is
  ignored. (#82)
- The dashboard no longer writes `default_zone`: adding a zone sets none, and deleting a zone no longer hands the
  key to a remaining zone or clears it. A `default_zone` already in someone's config.yaml is left alone and
  ignored — the key routes nothing. (#81)
- Scripts: `scripts/sync_host.sh`, `scripts/serial_watch.py` and `scripts/fetch_xmos_fw.sh` are removed — nothing in
  the repo calls or documents them: the installer replaced the host-sync deploy flow, the dashboard's XMOS updater
  fetches the image, and pyserial is no longer pinned (esptool still installs it). (#76)

### Fixed
- The installer no longer prints a stray `/tmp/…: parsed OK` line while it starts the service: the sudoers check
  for the dashboard's restart grant now speaks only when it refuses. (#94)
- A reply lights the node's speaking LED with one message, and a session teardown darkens it with one: both
  speaker outputs sent each of them, so the node got every start and teardown twice. (#75)
- Dashboard config saves made close together can no longer overwrite each other: every route that writes
  config.yaml now runs its read-modify-write as one locked step off the bot's event loop, where only five
  of the thirteen held the store's lock and nine wrote from inside an async handler. No response, error
  code or config key changed. (#77)

## [0.9.2] — 2026-11-18 — First-run setup wizard

A fresh install now opens a setup wizard in the dashboard that walks through listening, voice, intelligence,
wake word, speakers and nodes, then restarts the bot and confirms it heard you. Also: VAD timing sliders,
LocalAI chatterbox voice profiles, a configurable request timeout, and fixes for questions with a pause in the
middle, fresh-session mode and the installer's Restart button.

### Added
- First-run setup wizard in the dashboard. A fresh install opens it on the first dashboard visit; it walks through
  eight steps — Welcome (this machine's processor, memory, free disk and version, and the dashboard token when the
  bot has one), Listening, Voice, Intelligence, Wake word, Speakers, Nodes, and Restart and test — each showing the
  dashboard's own cards for that job. Every step after Welcome can be skipped, Skip setup leaves at any point, and
  the last step lists each step as done or skipped with a way back to it. Speakers finds Sonos players and adds a
  WiiM by its IP address (finding WiiM players by themselves is #71). Nodes sets a node up over USB from desktop
  Chrome or Edge (phones skip it) and maps rooms to zones. Restart and test restarts the bot when a saved setting
  needs it (or says to restart by hand where the dashboard can't), then says when and where it heard the wake word
  (a live transcript is #70). A lost dashboard token: `sudo lenoxvi reconfigure` makes a new one (a command that
  prints it is #72). Upgraded and hand-made installs never open it by themselves; System · Run setup again opens it
  any time. Behind it: the installer writes a `setup.pending` marker into the state dir only on the run that creates
  config.yaml (a re-run, `reconfigure` or `upgrade` never does; gitignored for a dev clone), and Finish or Skip
  setup removes it; three new routes — `GET /api/dashboard/setup/probe` (open read: whether the marker is there,
  whether a dashboard token is required (never the token), how a restart happens, this machine's CPU/RAM/disk, the
  restart-pending list, the last wake and each step's done state), `POST /setup/check` (a token check with no side
  effects) and `POST /setup/done` (removes the marker). No existing route changes. The installer's finish screen
  now points at the dashboard's setup. (#59)
- Voice Tuning card: VAD start and stop timing join the sliders — `vad.start_secs` (0.05–0.50 s, speech needed
  before a turn starts) and `vad.stop_secs` (0.10–1.50 s, silence before VAD calls the speech over, ahead of the
  turn-end lull). `GET/PUT /api/dashboard/voice-tuning` carry them as `vad_start_secs` / `vad_stop_secs`, written
  read-merge-write into the `vad:` section like the other knobs; applies on the next restart. (#58)
- make-cert.sh issues the serving certificate from the bot's own long-lived CA (`secrets/tls-ca-key.pem`,
  created once alongside the firmware signing key — back it up; nodes can pin the CA in a later
  release) instead of a fresh self-signed key per run: the CA pair is reused, a half-missing pair is
  refused (never regenerated), only the per-host leaf is re-issued each run, and the script prints
  the CA's fingerprint (`CA-OK …`) after `CERT-OK`. (#1)
- TTS card, LocalAI chatterbox voices: voices cloned in LocalAI's WebUI Voice Library (Add-ons → Voice) join the
  chatterbox picker by themselves — `GET /api/dashboard/localai/voices` merges the `localai.voices:` registry with
  the server's voice profiles (name → `localai://voice-profiles/<id>`, fetched with the saved key; the card stores
  the URI and LocalAI resolves it at speech time). No URL/key, an unreachable box or an older build without the
  Voice Library degrade to the declared registry and the free-text input. (#64)
- TTS card, LocalAI chatterbox voices: an optional `localai.voices:` block in config.yaml (label -> reference-WAV
  path on the LocalAI host) turns the chatterbox voice picker into a dropdown of the declared voices plus `default`
  (the card stores the path; an undeclared stored value keeps the free-text input). Chatterbox has no preset
  voices — a per-request voice is honored only as a reference-audio path. (#63)
- Ruff gates the Python tree: `ruff.toml` (the default rule set only, `target-version = "py313"`) and a
  dev-only `requirements-dev.txt` pin (`ruff==0.17.4` — never the runtime venv); the AGENTS.md Commands
  block carries the bare `ruff check .`. The first sweep's fixes ride in the same change — imports placed
  below the path/env setup by design keep targeted `# noqa` marks. (#62)
- Intelligence: the request timeout is a knob — `intelligence.request_timeout_secs` in config.yaml (env
  `LVI_REQUEST_TIMEOUT_SECS`, default 120 s, the wait the request path hardcoded). A slow-but-working agent
  gets more rope before the bot gives up on its reply. (#5)

### Changed
- Installer: the finish screen no longer prints a terminal QR code of the dashboard address, and `qrencode`
  is no longer installed (an existing copy is left in place). The address, certificate note, token and
  manage line are unchanged. (#69)
- The read-only node status `GET /api/dashboard/nodes/<room>/info` no longer asks for the dashboard token:
  read routes are open by law (`/status` and `/mapping` already are), so the Nodes table's mute state and
  details load without one. Every mutating route keeps its token check. (#54)
- Node setup over USB: the page reads node replies in both markers, the old `OH<` and the new `LVI<`, and
  keeps sending its requests as `OH>` until firmware parses the new pair. The first step of the setup
  marker rename: firmware that starts answering `LVI<` sets up through this dashboard unchanged, and
  today's boards keep working. (#53)

### Fixed
- Fresh session mode: a room quiet for 10 minutes starts a new agent conversation (new id, empty history).
  Nodes stay connected for hours, so the per-connection id alone chained every turn of the day and stale
  history leaked into later turns. Sticky rooms and a pinned `LVI_CONVERSATION` are unchanged. (#68)
- LocalAI speech: the /v1/audio/speech request no longer carries `speed` — no LocalAI backend takes it as
  a request knob (pocket-tts ignores it; chatterbox's vendored generate() rejects it with a 500, so every
  chatterbox reply fell back to Kokoro). The service plumbing keeps the parameter. (#66)
- TTS card, LocalAI chatterbox picker: it no longer collapses to a free-text box when the stored voice
  isn't one it offers (a stale preset from another backend, e.g. pocket-tts's `eve`, hid the picker
  entirely) — the dropdown renders whenever the backend offers a voice list, and an unoffered stored
  value rides as a disabled option, the same pattern as the preset backends. (#65)
- Embedded speech-to-text: the Whisper base model is downloaded pinned to one Hugging Face commit
  (`stt_catalog.EMBEDDED_REVISION`): the installer's up-front fetch and the bot's lazy load both pass the
  revision, so an install always gets the same weights instead of whatever Systran/faster-whisper-base
  currently serves — the last unpinned download, and the commit every install already had. (#51)
- Tests: the STT fallback proof in `stt_fallback_test.py` waits briefly for the status snapshot to reflect the
  switch before asserting — the switcher flips its active service one event-loop hop before the fallback note
  lands in status, so an immediate snapshot could miss the fallback and flake the check. (#50)
- Tests: the kokoro PCM golden in `localai_golden_test.py` compares signal statistics (sample count, RMS, peak) with
  a relative tolerance instead of an exact sha256 — neural TTS float output drifts across CPUs and onnxruntime builds,
  so the golden false-failed on every machine but the one that recorded it; the sha256 stays in the golden as an
  informational fingerprint, and the whisper transcript goldens remain exact. (#49)
- Docs: the first-test browser mic the README and the `bot.py` docstring point at is `/client/`, trailing slash
  included — pipecat serves it there, and the slashless `/client` the docs had returns 404. (#48)
- Dashboard: the Bot-control Restart button works on installs done by `scripts/install.sh`. The button built only
  the dev user-unit command (`systemd-run --user … restart lenoxvi-bot`), which fails on the installer shape: there
  the bot runs as the hardened system service `lenoxvi`, with no user session bus for the service user and no
  `lenoxvi-bot` user unit. The route now detects the install shape on the first click — system unit, then user unit,
  else unknown, which keeps today's dev command as the fallback — and on the installer shape schedules the restart
  through a root-owned helper, `/usr/local/lib/lenoxvi/schedule-restart`, that the installer ships with a sudoers
  drop-in granting the service user exactly that helper (nothing else, `visudo`-checked before the drop-in lands).
  The system unit drops `NoNewPrivileges=yes` so that one sudo call can elevate; its other hardening, the route's
  response and the dev shape's command are unchanged. (#47)
- Embedded and LocalAI speech-to-text: a question the turn closes over more than one speech stretch ("What about …
  Wednesday?") is transcribed once more, as one clip, before it is asked — a short tail stretch is no longer misheard
  with no context. Single-stretch turns are untouched, and a joint transcription that fails or is too slow asks with
  the joined stretch texts as before. (#46)
- Embedded and LocalAI speech-to-text: a question with a pause in the middle longer than the lull ("What's the
  weather? … yesterday") is asked once, as one question. Before, the words after the pause were asked as a new
  question and both answers were spoken. (#45)

## [0.9.1] — 2026-11-02 — pipecat 1.15

A patch release: pipecat moves from 1.13 to 1.15 for its speech-to-text, voice and voice-detection fixes,
with our segmented speech-to-text kept on its old behaviour, plus a Sonos fix for rooms that share a zone.

### Changed
- pipecat 1.15.0 (was 1.13.0). Picks up upstream fixes for segmented speech-to-text (pipecat-ai/pipecat#6446,
  pipecat-ai/pipecat#6452), a refused Deepgram Flux voice retrying forever (pipecat-ai/pipecat#6248), a
  volume-tracker error that stopped voice detection for the rest of a session (pipecat-ai/pipecat#6425) and
  stalled websocket sends (pipecat-ai/pipecat#6251). (#44)

### Fixed
- Embedded and LocalAI speech-to-text: on pipecat 1.15, a question asked with a pause in the middle still waits
  for the words after the pause; the first half is no longer sent alone when the rest is slow to transcribe. (#44)
- Sonos: with two rooms mapped to one zone, a room waking while the other's reply is playing no longer cuts that
  reply off with its silence clip (the music duck); the waking room keeps the duck once the reply has played.
  (#9)

## [0.9.0] — 2026-10-31 — Locked-down dashboard writes, a full bug sweep

A minor release: every dashboard write is now checked for the token and capped in size before the bot reads it,
and a full bug sweep fixes speech, speaker, dashboard, node and flashing problems. Breaking for API scripts only:
the room recorder and dashboard API fields nothing read are removed.

### Breaking
- The room recorder is removed: `POST /api/dashboard/nodes/<room>/record`, `POST …/record/stop`,
  `GET /api/dashboard/recordings`, `GET` and `DELETE /api/dashboard/recordings/<file>` are gone, and so is
  `LVI_CAPTURES_DIR`. Old recordings in `captures/` are not deleted for you (git still ignores the folder).
- `GET /api/dashboard/mapping` no longer takes `?names=1` (no `sonos_names` lookup).
- Dashboard API fields nothing read are removed:
  - `GET /status`: `note`; on each room, `first_seen`, `speaker` and `speaker_ok` (`speaker_ok` stays on
    `/mapping`'s `speakers`).
  - `GET /mapping`: `default_zone`, `zone_volumes`, `clip_volume`, and `player_uid` on each zone
    (`effective_volumes` is the volume to read).
  - `GET /tts`: `elevenlabs_key_set`, `deepgram_key_set`, `note` (the `*_key_hint` fields remain; `/stt` keeps
    its `*_key_set`).
  - `GET /intelligence`: `agent` (read `agents`), `key_hints`, `key_kind`, `note`.
  - `GET /voice-tuning`: `note`.
  - `GET /localai`: `model_tts`, `voice`, `speed`, `problem` (it now answers `url`, `model_stt`, `key_set`).
  - `GET /wake`: `model`.
  - `GET /oww/models`: `current` (each model's `selected` marks the active one).
  - `POST /intelligence/agents`: `source`, and `key_hint` on each agent.
  - `POST /zones/discover`: `model`, `supported` on each player.
  - Write responses: `PUT /mapping` answers just `{"ok": true}` (no `room_zones`, `room_agents`, `changed`);
    `PUT /voice-tuning` answers just `{"ok": true}` (no `written`); the key saves drop `replaced` (and
    `PUT /intelligence/key` its `key_hint`); `PUT /localai` drops `restart`; `PUT /node-speaker/volume` drops
    `sent`; `PUT /zones/<name>/volume` and `POST /nodes/<room>/session-mode` drop `before`;
    `DELETE /zones/<name>` drops `default_zone`. (#22)

### Security
- Every dashboard write, including the firmware and wake-word uploads, is checked for the dashboard token and
  capped in size before its body is read. Before, an unauthenticated client on your network could make the bot
  buffer an upload or a JSON body of any size, and the firmware upload had no maximum (it is now the OTA
  partition size). (#23, #42)

### Fixed
- Config saves: a value config.yaml can't hold is refused with a clear message and leaves the file untouched.
  Before, it answered with a server error and broke every later config save until a restart. (#26)
- Local voices (Kokoro, LocalAI) read phone numbers ("555-123-4567", "(555) 123-4567", "+1 555 123 4567",
  "1-800-555-0199") and bare runs of ten or more digits digit by digit, instead of as billions or group by group.
  (#6)
- ElevenLabs STT: a slow teardown of an idle socket no longer eats the next connect's budget, which failed a
  healthy reconnect over to Whisper and dropped the turn's audio. (#7)
- An intelligence that answers too slowly (the 120 s read timeout) now gets "That one took too long. Ask me again
  in a bit." instead of the "can't reach my intelligence" apology, which stays for a connect timeout or a refused
  connection. Agent discovery for OpenClaw and Hermes no longer fails on odd-but-valid JSON from the gateway: the
  agent picker shows a note instead of an error. (#5, #12)
- A second barge-in while the first reply clip is still being cancelled no longer drops or cancels the first
  cancel; a backend that fails to stop its clip on barge-in is logged. (#35, #36)
- A `revive_cooldown_secs: 0` set in config.yaml (TTS or STT) is honoured again instead of silently becoming
  30 seconds; a negative or non-numeric value warns and uses 30. `stt.revive_cooldown_secs` is now documented in
  config.example.yaml. (#34)
- The speech-to-text debug log names the engine that heard each turn (`localai: <model>` or `local-whisper`),
  including dropped phantoms. (#41)
- Sonos: a reply that fails before it plays (encode, clip write, clip server, speaker client) is logged by step
  and no longer leaves the mic deaf for the clip length; a failed clip write leaves no temp file. One failed
  duck-clip create no longer disables ducking for the session (it retries on the next wake, or every 30 s while
  awake). A bad `clip_volume`, per-zone volume or `clip_retention_days` falls back with one warning instead of
  breaking replies or every session build. (#10, #20, #21, #40)
- Sonos: with the backend disabled, the duck holder no longer dips music on a mapped player; enabling the backend
  from the dashboard still ducks on sessions already running. (#8)
- WiiM: a missing clip-server host or a failed bind no longer fails session setup (it warns and retries when
  speaking); a reply that fails before its play command no longer leaves the mic deaf for the clip length; a
  failed music-volume restore, including while the bot stops, is logged with the zone. (#16, #17, #39)
- A failed WiiM zone test puts the unit's volume back. (#11)
- Node renames only apply to a node that already has a room name: a rename acknowledged while the node is still
  connecting, or after its session was replaced, no longer relabels it or moves the placeholder's settings; the
  dashboard refuses to rename the placeholder labels; a rename whose settings can't be written still lands.
- Node setup: a node that saved its settings but didn't restart says so ("unplug it and plug it back in to
  apply") instead of "Save failed". (#30)
- XMOS audio-chip flashing never hangs the panel: a chip stuck busy or manifesting fails after a minute (it
  could also report a false "Done"), a chip that stops answering fails after 5 s, the chip's requested poll
  interval is clamped, a reset or close that never answers is bounded, and a failed connect always releases the
  device. (#31, #32, #43)
- The bot no longer keeps state for expired command timeouts, finished wake-model uploads, or sessions that drop
  before they are tied to a room. (#24)
- The .env temp file during a key save is named `.env.tmp`. (#27)
- The installer and `lenoxvi upgrade` print their "no release found" and "pass --host" guidance again instead of
  exiting silently. (#13)
- `scripts/restart.sh` exits non-zero when the restart fails or the bot does not stay up, instead of always
  printing success; a healthy restart takes about five seconds longer to report. (#15)
- `scripts/deploy_firmware.sh --version` with no value prints a usage message instead of an unbound-variable
  error. (#33)

## [0.8.1] — 2026-10-29 — Late answers, aiohttp security update

A patch release: aiohttp 3.14.4 closes eight advisories (several in the clip server), long agent turns now keep you
informed, and the LocalAI speech group is renamed Local.

### Changed
- The STT and TTS dropdowns' LocalAI group is now **Local**, so more servers on your network can join it
  later; LocalAI is its first option. Dashboard API: the tier is `local` (was `localai`) in `tiers` and in
  each provider's `tier`.

### Fixed
- Long agent turns no longer go quiet or finish unannounced: after 30 s a filler line says the answer will come
  ("This one's taking a while. I'll tell you when it's done."), replacing the 25 s lines, and when a new question
  interrupts a request the agent was already working on, its answer is still spoken after the current reply,
  starting "About your earlier request:" (change or turn off the lead-in with `intelligence.late_reply_prefix`;
  `""` drops the late answer as before). (#2)

### Security
- aiohttp 3.14.4 (was 3.14.3): fixes eight aiohttp advisories, several in the HTTP server that serves reply clips
  to Sonos speakers on your network (no request timeout, multipart file-descriptor exhaustion, request smuggling,
  unbounded memory/CPU use).

## [0.8.0] — 2026-10-29 — Three speech tiers: Embedded, LocalAI, Cloud

Speech comes in three tiers on both cards: **Embedded** (this machine: Whisper base and Kokoro, no keys, no GPU),
**LocalAI** (a server on your network) and **Cloud**. LocalAI and Cloud always fall back to Embedded.

### Breaking
- Embedded Pocket is removed (`core/tts_pocket.py`, `requirements-pocket.txt`, `scripts/fetch_pocket_weights.sh`).
  Pocket lives on as a LocalAI model: serve it with LocalAI's `pocket-tts` backend and pick LocalAI on the TTS card.
- Whisper on this machine is `base` on the CPU (int8), fixed. The model menu (small, medium, large-v3-turbo), the
  model downloads and the GPU path (`requirements-gpu.txt`, the CUDA library paths in the service) are gone: for a
  bigger model or a GPU, run it on LocalAI.
- `tts.fallback` is removed: Kokoro always stands by behind LocalAI and every cloud voice, speaking with
  `tts.kokoro_voice` and `tts.kokoro_speed`. Cloud voices that had `tts.fallback: off` now get the Kokoro standby too.
- An unset or unknown `tts.provider` now means Kokoro (it meant ElevenLabs). An unknown `stt.provider` still means
  Whisper. An unknown value on either card logs one line naming it.
- Installer: `--stt` is removed (it is an unknown option now). It asks two questions (address, dashboard token);
  `lenoxvi reconfigure` asks for the address and offers a new token; `lenoxvi status` has no `stt:` line.
- Removed settings, read nowhere any more: `stt.model`, `stt.device`, `stt.compute_type`, `tts.pocket_voice`,
  `tts.fallback`, and the env overrides `LVI_STT_MODEL`, `LVI_STT_DEVICE`, `LVI_STT_COMPUTE`, `LVI_TTS_POCKET_VOICE`.
  LenoxVI never rewrites your `config.yaml`: delete leftover keys by hand.
- Dashboard API: fields nothing reads are gone. `/status` drops `stt_model`, `wake_model` and `active_room`,
  and its STT status drops `device` (Embedded is fixed); `GET /tts` drops `kokoro_installed`,
  `kokoro_files_missing`, `kokoro_problem` and `localai_problem` (each provider's `available` and `reason` in
  `providers` say the same).

### Changed
- STT and TTS cards: one provider dropdown each, grouped by tier (Embedded, LocalAI, Cloud). A cloud option without
  its key stays visible but disabled, with "add the key on System · Keys". Labels are plain names ("Whisper base",
  "LocalAI", "Deepgram Nova-3", "ElevenLabs Scribe v2", "Kokoro", "Deepgram Flux", "Deepgram Aura-2").
- The TTS card shows Kokoro's voice and speed on every tier: "Voice" on Embedded, "Fallback voice" on LocalAI and
  Cloud.
- The fallback chip reads "embedded fallback" (was "whisper fallback").
- Startup always loads Whisper base and Kokoro, whatever the providers, so the fallback is ready (about 750 MB of
  memory with both on a Raspberry Pi 5).
- `requirements-kokoro.txt` is removed; Kokoro has been part of `requirements.txt` since 0.7.0.
- README: a Speech section with the three tiers replaces the Whisper models table and the per-provider fallback
  lists; the install section says two questions.

## [0.7.1] — 2026-10-28 — One-command installer, signed firmware updates

### Added
- Apache License 2.0 (`LICENSE`, `NOTICE`). Models keep their own terms: the stock wake-word models are
  non-commercial, the Pocket TTS weights need attribution.
- `logging.level` (env `LVI_LOG_LEVEL`), default INFO. Tracebacks no longer print variable values.
- Signed firmware updates: the bot creates its own RSA-3072 key (`secrets/firmware-signing-key.pem`) and signs
  every node image it serves — dashboard uploads, images `deploy_firmware.sh` copies in (it signs on the host
  with `scripts/sign_firmware.py`), and any unsigned image found at startup. Unsigned app images are never
  served. Nodes on firmware 1.3+ accept only images signed with their bot's key. Back the key up.
- Installer: `sudo bash scripts/install.sh` from a clone takes a fresh Ubuntu 22.04/24.04, Debian 12/13 or
  Raspberry Pi OS (64-bit) box (Ubuntu 26.04 too) to a running LenoxVI with no keys needed (local voice, echo intelligence). It checks
  the machine, installs only the missing system packages (asked once), fetches pinned, checksum-checked tools,
  asks three questions (address, speech-to-text on GPU or CPU, a dashboard token) and starts a system service.
  Code lives in `/opt/lenoxvi` (read-only to the bot), settings, keys and models in `/var/lib/lenoxvi`.
  It never asks for keys, never installs drivers, never reboots, and never overwrites an existing config or keys
  file; re-running it is safe. `--yes --host <ip>` answers without questions, `--dry-run` prints every step.
- `lenoxvi` command (installed with it): `status`, `logs`, `restart`, `reconfigure`, `upgrade` (to the newest
  release, back to the previous one if it doesn't come up) and `uninstall` (`--purge` also deletes the data).
- README: an Install section (the installer) with a table of the `lenoxvi` commands; the old steps stay as
  "Run from a clone (manual)".

### Changed
- Dashboard: the LenoxVI logo in the header and the README, a new favicon set (SVG, ICO and an Apple touch icon),
  and success/warning colours that match the LenoxSI design system.
- Installer: `uninstall --purge` also deletes the install log. README: what to expect on a Raspberry Pi 5.
- Dashboard: the voice-ID box shows a generic placeholder.
- Default filler lines for slow replies are plainer: after 12 s "Almost there now.", "Still working on that.",
  "Taking a minute."; after 25 s "This is taking a bit.", "Give me a few more seconds.", "Just hang tight.".
- With `LVI_STATE_DIR` set, the secrets file (`.env`, written by System · Keys and loaded at boot) and the TLS certs
  (`certs/`, written by `scripts/make-cert.sh`) live there too, so the code folder can be read-only. `LVI_ENV_FILE`
  still names the secrets file directly. Without `LVI_STATE_DIR` nothing moves.

### Fixed
- A firmware image still being uploaded is never served to a node (the half-written temp file returns 404).
- WiiM: if the bot stops while a reply's play command is in flight, the music volume is still put back.
- First run: `config.example.yaml` has no `<PLACEHOLDER>` values left to fill (the voice, intelligence URL, speaker
  host IP and room mapping are commented out and set on the dashboard; `room_zones: {}`); the Hub's "set a HF_TOKEN"
  notice no longer shows on the first model download; the LocalAI card's "No LocalAI key" note waits until LocalAI
  has an address.
- No TLS cert: the bot logs a loud warning that it is serving plain HTTP and browsers will block the microphone,
  with the `make-cert.sh` command, instead of switching to HTTP silently.
- A fresh install starts: `requirements.txt` now pulls pipecat's WebRTC extra (`pipecat-ai[webrtc]`); without it the
  bot crashed at import (`No module named 'aiortc'`). New `requirements-gpu.txt` lists the CUDA libraries Whisper
  needs on an NVIDIA GPU (pip never installed them); the Quick start creates a venv and mentions both.

## [0.7.0] — 2026-10-26 — LocalAI on your network, node setup over USB

### Added
- LocalAI as a speech-to-text and text-to-speech provider: speech models on a LocalAI server on your network. A
  System · LocalAI card (address, Test listing the models it serves), the key on System · Keys (`LVI_LOCALAI_KEY`,
  required), and LocalAI on the STT and TTS cards with their model and voice. If LocalAI stops answering, the same
  utterance goes to Whisper base on the appliance and the rest of a reply is spoken by Kokoro; a background check
  switches back when it answers. No LocalAI code loads unless a card picks it.
- Kokoro can be the TTS fallback behind any provider (`tts.fallback: kokoro`), next to Pocket.
- LocalAI request budgets are settings: `localai.stt_timeout` and `localai.tts_timeout` (seconds, 1–30, default 6
  and 5; `LVI_LOCALAI_STT_TIMEOUT` / `LVI_LOCALAI_TTS_TIMEOUT`), for a slower LocalAI box.
- Rooms tab: each zone has a Remove button (it names any rooms the removal leaves without a speaker) and shows
  its IP.

- System tab: a Node setup panel sets up and flashes nodes over USB from Chrome or Edge (Web Serial): new boards, a
  node moving to a new host address, a node whose Wi-Fi changed. It saves Wi-Fi, room name and host address straight
  to the node (the password never reaches the bot), restarts it and follows it until it's online, and flashes the
  full image set without touching the node's settings. Saving needs firmware 1.2.47+; any board can be flashed.
  `deploy_firmware.sh` now publishes that set (bootloader, partition table, OTA data, `flash.json`) next to each
  line's image, and `GET /api/dashboard/firmware/{track}/flash` serves it.
- Node setup flashes the audio chip (XMOS) of array and Flex boards from the browser over WebUSB: guided safe
  mode, the image fetched from GitHub pinned to a commit and checked by SHA-256 before anything is written, writes
  to the upgrade slot only (the chip's recovery copy is never touched), and a downloaded file as the fallback.
  After setup the panel reads the node's audio counters and points at the step when the audio chip sends no sound;
  after a chip flash it also checks the chip reports its board's version.
- Nodes table: a "rollback <version>" chip when a node refused a firmware version that failed its health check and
  rolled back, and a "wifi rolled back" chip when its last Wi-Fi change never reached the bot and it went back to the
  previous network (from the node's connect report; `/status` rooms carry `fw_rejected` and `wifi_rollback`).
- Nodes table: a Details toggle per online node shows its health from one `get_info` read: why it last booted and
  how long the previous run lasted, Wi-Fi signal and the last disconnect reason, the last update check, and mic
  start-up and gaps, with a warning when the mic sent silence while unmuted. Older firmware shows a one-line note.

- The LED ring shows "thinking" while the intelligence works on a turn: the bot sends `bot-thinking` when it hands
  the turn over, and speech replaces it (firmware 1.2.41+ shows it; older firmware ignores the message).

### Changed
- Kokoro is part of the base install (`requirements.txt`); `requirements-kokoro.txt` now points there. The example
  config starts with `tts.fallback: kokoro`. Existing configs are unchanged.
- The bot learns that a node echoes request ids from the firmware version it reports on connect (1.2.37+), so its
  first command already skips the settling window; the first id-bearing reply still teaches it as before.

- Provider dropdowns say where each one runs, in lowercase: "(cloud)", "(local)" or "(host)" (LocalAI). LocalAI's
  Kokoro and Pocket models get their voice lists as dropdowns; other LocalAI voices stay a text box. The TTS card
  shows "pick a model" until one is picked, and a save refuses an empty model or voice.
- Voice tab cards follow the pipeline: Wake word, STT, TTS, Voice tuning. The unsaved bar lists cards by their
  titles ("TTS", "Wake name") in page order.
- Firmware and Node setup call a hardware line "Line" everywhere (no more "Track" or "Board"), in lowercase. After
  a firmware push the restart list shows only nodes on that line (or of unknown line), none pre-checked.
- Dashboard: every dropdown, field and slider has an accessible name; "No key" links open the Keys card; a missing
  key after a save says which key and where to add it; Restart warns when there are unsaved changes; a LocalAI save
  marks a restart pending while a card uses LocalAI; the TTS fallback options carry the (local) tag; the STT models
  table says "Whisper model"; status marks are words, not ✓/✗ glyphs; taller tab and Details tap targets.

### Fixed
- Hermes: the intelligence call names its session (`X-Hermes-Session-Id`), so a repeated opener on a fresh voice
  session ("What time is it?") no longer gets a 409 from the Hermes API server and the "can't reach my
  intelligence" reply.
- LocalAI: Pocket voices from LocalAI play (its 32-bit float WAVs are converted to 16-bit PCM; before, every Pocket
  reply fell back to Kokoro). A 500 that says what failed (a voice the backend can't load) falls back for that
  reply only instead of marking LocalAI down for both cards; the reply budget can't be cut short by pipecat's idle
  stop.
- A slow second stretch of a question (local Whisper or LocalAI) joins the turn that's still thinking instead of
  being dropped, also after a bare wake phrase.
- Sonos: clips load one at a time in order and an older, slower clip (a filler) never replaces a newer reply (WiiM
  too); the music duck covers the speech, not the silent tail; setup no longer fails a session when Sonos is off or
  the host IP is wrong.
- Wake models saved relative to `LVI_STATE_DIR` resolve there. Adding a Sonos zone turns Sonos on. Saving LocalAI
  on the TTS card keeps the Deepgram Flux voice.
- Phones: a long dropdown no longer widens the Voice tab past the screen.
- The pipeline runs without pipecat's RTVI layer (`enable_rtvi=False`): nodes no longer receive pipecat's own
  speaking, TTS and transcript messages, which drove the LED ring outside the bot's own LED logic, and the
  "Ignoring not RTVI message" log on every node reply is gone.

## [0.6.9] — 2026-10-24 — Kokoro, ElevenLabs Scribe, a tabbed dashboard

### Added
- Room recorder: save one room's raw mic audio to a WAV on the appliance
  (up to 10 minutes, one recording per room, owner-only files in
  `captures/`, deleted after 7 days) through the dashboard API. Off unless asked for, and only with
  `LVI_DASHBOARD_TOKEN` set: without a token the recorder routes refuse, so
  no one on the LAN can record a room or download a recording.
- STT: ElevenLabs Scribe v2 (realtime) is a third provider on the STT card (`stt.provider: elevenlabs`), next to
  local Whisper and Deepgram Nova-3. It uses the ElevenLabs key the voice already uses (the Keys card shows it
  used by TTS and STT), connects only while a room is awake (on the first audio after the wake word, holding
  that audio until the session is up; it closes after 10 s without audio, stays closed when ElevenLabs hangs up
  a quiet socket, and never sends keepalive silence, which ElevenLabs would bill), ends each turn on
  LenoxVI's own voice detection (a blip too short for Scribe to accept rides along with the next words
  instead of dropping the connection), and keeps local Whisper on standby: a bad key, a dead network or an
  account refusal (out of credits, terms not accepted) moves the room to Whisper at once, and it switches back
  once ElevenLabs answers with a working session again. The language is fixed when a session starts, so changing it needs a restart.
- TTS: Kokoro (82M, Apache-2.0, CPU) is a local provider on the TTS card (`tts.provider: kokoro`), with 28 English
  voices and a speed setting (`tts.kokoro_voice`, `tts.kokoro_speed`). Optional install:
  `requirements-kokoro.txt`, then `scripts/fetch_kokoro_models.sh` downloads the model files once and checks their
  sha256; the bot never downloads at run time. One model is shared by every room, replies are spoken a
  sentence at a time (the first words come quickly, even for long replies), and Pocket works as its
  fallback. The local voices (Pocket and Kokoro) now read times, money, percentages, degrees, ordinals, years and
  numbers as words ("9:06" -> "nine oh six"); the cloud providers' text is unchanged.

### Changed
- `intelligence_agent`, `intelligence_stub` and `intelligence_target` moved into the `core/intelligence/` package (`agent.py`, `stub.py`, `target.py`).
- Runtime files (reply clips, wake models, uploaded firmware, sticky sessions) resolve from one anchor, `core/paths.py`: the repo, or `LVI_STATE_DIR`. They no longer depend on the working directory, and a dashboard firmware upload and the OTA server always agree on the folder. Wake models are still stored in config as short relative paths.
- Tests run from a fresh clone: the suites read a tracked fixture (`tests/fixtures/config.yaml`, override with `LVI_TEST_CONFIG`) instead of copying the private `config.yaml`. Steps that touch real hardware (a test clip out loud, LAN speaker discovery) are opt-in with `LVI_TEST_LIVE=1`. The wake-model upload checks use openwakeword's stock `hey_mycroft` model. Example names in tests and `config.example.yaml` are neutral.
- Dashboard polish: text boxes and dropdowns sit one shade lighter than the card so they read as fields, and
  dropdowns draw their own chevron, inset to mirror the text and sized like a text box; both file pickers are
  styled buttons that show the chosen file; the active wake model says "in use" instead of offering Delete; a
  muted node shows a "muted" chip and an Unmute button; on a phone the Keys table folds into the key name instead
  of scrolling sideways. Copy: uptime reads 4m / 3h 12m / 2d 4h, "Default agent", a Voice label on the voice id,
  wake model sizes in KB/MB, Keys "For", and both room tables sort by name.
- Voice tab: the wake name and the wake word model share one Wake word card (name on top, then the model picker,
  upload and list). The name still applies live and a model change still needs a restart.
- Intelligence card: the URL needs only `host:port` for any lane. The bot fills in `http://` and `/v1` (a full URL
  with https or another path is kept as typed), the saved config still holds the full URL, and a saved
  `http://host:port/v1` shows as `host:port`.
- Dashboard: the Intelligence card, the Keys card, the rooms' agent pickers and the status chip build their lane
  options, labels, help text and brand colours from `GET /api/dashboard/intelligence/lanes` (each lane's own UI
  facts), so a new lane needs no dashboard edit. A built-in copy of the three lanes renders until the bot answers,
  and stays when an older bot has no lane list.
- Intelligence lanes: each intelligence system (Hermes, OpenClaw, Nanobot) now lives in its own module under
  `core/intelligence/`, behind one `Lane` contract and one registry (`intelligence.KINDS`). The voice agent, the
  dashboard routes, the key catalog and the bot's dispatch read the registry instead of keeping their own lists of
  kinds, so a new lane is one module plus one registry line. No behaviour change: every request, header, error text
  and dashboard answer is the same as before.
- Wake name: a bare "Hey <name>." is matched by sound-alike spelling, so the
  spellings list (`wake.heard_as`, "Also heard as" / "Add a spelling") and the
  "Heard right after a wake" list are gone from the Wake name card and the
  `/wake` API; an old `heard_as` in config.yaml is ignored.
- Dashboard: one unsaved-changes bar at the bottom of the page replaces the Save buttons on the TTS, STT, Voice
  tuning, Wake name, Wake word model ("Set active"), Intelligence and room mapping cards. It lists the cards with
  edits (each name links to its card), saves them all in one go with one summary message, and Discard puts
  them back. A field counts as changed only while it differs from the saved value: moving a slider and back
  is no change, and fields you haven't touched keep following the server. The browser warns before you leave
  with unsaved changes. Keys, volumes, node, zone and model actions still apply at once.
- Dashboard: Rooms, Voice and System are tabs instead of one long page. Each tab is a link (`#rooms`, `#voice`,
  `#system`), and a link to a card (`#keys`, `#stt`) opens its tab. Restart sits in the header and the status
  chips show above every tab; a tab switch keeps unsaved edits.
- Dashboard: a node's Mute button sits next to its status, so it's reachable on a phone without scrolling the table.
- Dashboard: sentence-case table headers, Restart is no longer red, a muted node's Mute button is amber instead
  of lime, "Wake sensitivity" is now "Wake threshold", the Nodes column reads "Since", and the wake name
  button reads "Save".
- Dashboard: saves no longer ask to restart the bot. A setting that needs a restart says "Saved — restart to
  apply." and the Overview button turns into "Restart to apply (N)", listing what is waiting; one restart
  applies them all.
- Dashboard Overview: the TTS and Intelligence chips warn "no key" (or "no url") when the configured service
  can't be reached after a restart, and the nodes chip warns "N unmapped" when an online room has no speaker;
  each warning links to the card that fixes it.
- Dashboard: the empty Rooms table reads "No mic nodes yet. A flashed node appears here when it connects."

### Fixed
- Follow-ups after a Sonos/WiiM reply: the wake gate stays locked until the speaker clip really ends (barge-in
  works to the last syllable) and the follow-up window starts there, not seconds early when the bot's own copy
  of the reply finished.
- A late speech-to-text tail that lands after a turn closed is dropped instead of being glued onto the front of
  the next question.
- The Sonos duck holder no longer loads its silence clip over a reply that is still loading (long tool turns
  could lose the reply).
- After a room rename, its agent override is looked up under the new name before the node reconnects.
- Dashboard test tones block the echo gate of the room that hears them, not the last-connected room.
- Config: a dashboard save racing a reader can no longer leave the bot on the pre-save config; rooms or zones
  named on/off/yes/no (and other YAML 1.1 words) are written quoted so the bot reads them as names.
- Dashboard: a broken import is logged loudly instead of looking like a missing optional dependency; a
  non-ASCII dashboard token works (browser or curl) instead of a 500; GET /tts honours the LVI_TTS_* env vars
  like the bot; the wake-model delete guard reads the file, not the boot cache; same-name wake-model uploads
  stage separately and leave no temp file behind.
- `intelligence.kind` is case-insensitive and an unknown kind is logged; `LVI_WAKE_WORD` accepts yes/on/true.
- WiiM collects reply audio in a bytearray (it built a list of ~1M ints per reply on the event loop).
- Scripts: `sync_host.sh` fails when the host's fetch/reset fails and checks the host landed on the bundled
  commit; `deploy_firmware.sh` writes the manifest only after its version check; `fetch_xmos_fw.sh` downloads
  to a `.part` and never leaves a partial image at the flash path.
- Intelligence card: typing a new `host:port` now lists that server's agents (it showed the saved server's,
  so a typo never said "unreachable" and Save paired the old server's agent with the new URL).
- An intelligence lane or room agent saved with a new key keeps the boot lane/agent until the restart loads
  the key, instead of failing every turn in any room that reconnects first (same rule as TTS).
- Kokoro is offered and accepted only when its model files are there too; the option says "model files
  missing" with the fetch command. Saved without them, every room failed to build its pipeline.
- A wake name saved as "Hey Jarvis" (or "OK …") drops the bare wake phrase again.
- Dashboard: the Rooms, Nodes, Zones and wake model tables and the wake name card say "Loading…" while
  loading and show a failed load as "Couldn't load: …", instead of claiming there is nothing there.
- Speakers: a Sonos or WiiM zone added (or a room mapped to it) after a node
  connected now gets that room's replies right away, as the dashboard says;
  before, replies stayed silent until the node reconnected.
- Speakers: moving a zone's volume slider back to the global volume now plays
  at the global volume instead of the zone's old one.
- Intelligence card: saving Nanobot settings no longer pins nanobot's
  current model; "nanobot's own model" is a choice you can pick, and saving
  it clears a previously saved model (`agent: ""`), so a model change on the
  nanobot server can't make every turn fail.
- Intelligence card and room agent picker: when the agent list is refreshed
  twice in quick succession (for example after correcting a mistyped URL), a
  late reply to the older request no longer replaces the newer list.
- Zones card: a volume slider whose save fails moves back to the saved
  volume instead of showing the unsaved one.

## [0.6.8] — 2026-10-22 — Nanobot intelligence, friendlier key setup

A third agentic intelligence behind the same rooms and speakers: nanobot, set up
entirely from the dashboard, plus a Keys card that no longer asks for
needless restarts or calls an unfinished setup a failure.

- Companion firmware (separate version stream): unchanged —
  `array-v1.2.37` / `flex-v1.2.37` / `waveshare-v1.2.37`.

### Added
- Nanobot as a third intelligence: pick Nanobot on the Intelligence card,
  enter its URL, add its key on the Keys card (`LVI_NANOBOT_KEY`), optionally
  pick its model, Save and restart. Each room keeps its own conversation on
  the nanobot server, and per-room agent overrides work as for the other
  systems. A bare `http://host:port` URL works (`/v1` is added). Nanobot
  takes no system prompt from LenoxVI, so set its spoken style (short
  plain sentences, no markdown) in the nanobot agent's own instructions.

### Changed
- Keys card: saving or removing a key that nothing uses yet (for example a
  Nanobot key while Hermes is the intelligence) no longer offers a restart
  or shows "restart to apply"; switching to that provider offers the restart.
- Keys card: testing a key before its provider is set up (no URL saved, or
  no OpenClaw agent picked) shows what to do next as a note instead of a
  red "unreachable" failure.

## [0.6.7] — 2026-10-22 — Stability, pipecat 1.13, silent unmapped rooms

A stability release: fixes across turn taking, threads and the event loop,
speaker volume, renames, config writes, key routing and the dashboard;
pipecat moves to 1.13, ElevenLabs speaks clock times cleanly, and a room
with no speaker mapping now stays silent instead of borrowing another
room's speaker.

- Companion firmware (separate version stream): `array-v1.2.37` /
  `flex-v1.2.37` / `waveshare-v1.2.37` — nodes echo each command's request id
  so a retried command never gets the previous one's late answer; 1.2.35
  accepts a 64-character hex Wi-Fi key and reports a Wi-Fi rollback.

### Upgrade notes
- Map every room to a speaker zone: an unmapped room is now silent (see
  Changed).
- Reload open dashboard tabs after updating.

### Fixed
- A Pocket voice that can't load (for example a new voice picked while the
  internet is down) no longer stalls every new room session; Pocket uses the
  default voice and tries the chosen one again every few minutes.
- The Keys card's Add box saves only under a service you picked: it no
  longer starts on a default choice that a refresh could swap under a pasted
  key, and a pick that disappears clears the pasted key.
- Restarting the bot again within 30 seconds of its last start no longer
  reports "Bot is back" before the new process is up.
- After a room mapping save, the row no longer flicks back to the old zone,
  and saving a second row right away no longer undoes the first.
- A room mapping draft that still holds a zone deleted elsewhere no longer
  makes every row's Save fail.
- With a dashboard token set, nodes on older firmware now ask for the token
  to read their mute state instead of showing "Mute?" forever.
- Double-clicking Wi-Fi Apply or Save name no longer shows a false failure
  after the change succeeded.
- The wake-word model picker no longer shows a model as picked when none of
  the listed models is active.
- A refused bot restart request is reported at once instead of after a
  90-second wait.
- The dashboard token is now typed into a masked field.
- A WiiM speaker shared by two rooms, or a reply that starts just as the
  previous one finishes, no longer leaves the music at the voice volume.
- A WiiM reply that fails to start, or is cut off by a bot restart, now
  puts the music volume back.
- Two reply clips saved in the same second can no longer play each
  other's audio.
- Starting a session no longer reads config.yaml or prunes old clips on
  the voice pipeline's event loop.
- A question still being answered when a node disconnects is dropped: its
  reply no longer arrives late, and a sticky room's saved conversation is no
  longer overwritten by it.
- After a bot restart, every node that reconnects at the same moment now
  shows as online, not just the first.
- The `intelligence.supersede_ack_gap` setting in config.yaml now takes
  effect.
- Ring updates and node commands can no longer be lost mid-send.
- Saving reply clips and sticky conversations no longer briefly pauses the
  voice pipeline.
- The API key file is now written private from the start, and saving a key
  that sits on an `export` line no longer adds a duplicate line.
- The dashboard now refuses changes sent from a page on another port of the
  same address.
- Zone names containing `/` are refused when added (such zones could never
  be managed afterwards); a refused speech-to-text save no longer
  half-applies; saving a room mapping after a node was renamed no longer
  undoes the rename.
- Retrying a node command (mute, scan, info) right after it timed out no
  longer shows the first command's late answer. Nodes on firmware 1.2.37+
  match every reply to its request by id, so the retry goes out at once;
  older nodes wait a few seconds until the late answer has landed.
- Saving settings from the dashboard no longer strips the comments in
  config.yaml (section notes, inline notes, and the note above the next
  section).
- Deleting the default speaker zone now hands "default" to a remaining zone
  (or clears it) instead of leaving it pointing at a zone that no longer
  exists.
- Restarting the bot or uploading a wake-word model from the dashboard no
  longer freezes voice in every room while it runs.
- Moving a zone volume slider, adding a zone or deleting a zone no longer
  undoes hand edits made to the `sonos` or `wiim` sections of config.yaml
  since the last dashboard save.
- Uploading firmware from the dashboard no longer briefly pauses voice in
  every room while the image is saved and checked.
- Two firmware uploads to the same line at once can no longer mix their
  bytes into the served image, or serve one upload's image under the other's
  version.
- Renaming a node to a name another room already uses is now refused,
  instead of silently taking over that room's speaker, agent and settings.
- A renamed room keeps its conversation mode (sticky/fresh) and, if sticky,
  its saved conversation.
- WiiM rooms: the ring no longer flips back to listening before the reply has
  finished, and a filler followed quickly by the answer no longer leaves the
  music at the voice volume.
- Switching the TTS provider from the dashboard before restarting no longer
  knocks rooms offline: until the restart loads the new key, reconnecting
  rooms keep the voice the bot started with.
- Turning on the Pocket fallback (or picking a new Pocket voice) from the
  dashboard no longer freezes every room while the model loads.
- Interrupting with the wake word while a reply is still loading on a Sonos
  or WiiM speaker now stops it; before, the reply played anyway and the mic
  stayed closed, so the question you interrupted with was lost.
- Wake-word detection can no longer stall when the intelligence hangs: its
  calls and wake scoring each get their own threads.
- A short breath pause no longer ends your request early with local Whisper:
  the turn now waits out the full pause window from when you stopped
  talking (streaming STT keeps its instant close).
- Fillers ("Working on it…") no longer talk over you; they wait until you
  stop, and are skipped if the answer lands first.
- Whisper's made-up captions from background noise ("Thanks for watching!")
  are dropped instead of being answered or cancelling your real question.
- A long request no longer gets cut off: the listening window stays open while
  you are still talking and times out from when you stop (capped at 30 s of
  continuous speech, so a TV can't hold it open).
- Repeating a question right after "I can't reach my intelligence" now gets an
  answer instead of silence.
- Dashboard fits a phone in portrait: no sideways page scroll at 360–430 px;
  wide tables scroll inside their cards instead of hiding columns.
- ElevenLabs speed and stability sliders wrap with their labels on narrow
  screens.
- Wi-Fi change accepts a 64-character hex key (raw PSK); needs node firmware
  1.2.35.
- A node that rolls back to its previous network after a failed Wi-Fi change
  says so in the bot log (firmware 1.2.35).
- ElevenLabs Flash no longer garbles clock times ("9:11 PM" could come out as
  babble with seconds of silence): a new TTS setting turns on ElevenLabs' own
  number normalization, which is off by default on Flash. A bare `on` in
  config.yaml works (YAML reads it as a boolean; it is mapped back).
- Intelligence Save files only the URL on screen, under the provider on
  screen: a URL typed for the other provider and never saved there can no
  longer receive that provider's key.
- Switching provider on the Intelligence card with no URL for the new
  provider now asks for one, instead of saving the old provider's URL.
- A new OpenClaw setup can be saved: Save stores the URL first, then the
  agent list loads with the saved key so an agent can be picked.
- An Intelligence URL with an invalid port (such as `:70000`) is refused
  with a clear error instead of a server error.
- Renaming a sticky room no longer splits its conversation: turns after the
  rename are saved under the new name right away, not under the old name
  until the node reconnects.
- An empty answer from the intelligence is now treated as a failed turn: you
  hear the usual apology, nothing empty is saved to the conversation, and
  asking again works.
- A question that was interrupted or whose session ended is no longer sent
  to the intelligence later if it was still waiting for a free slot.
- A node can no longer be renamed `unknown` or `browser` (names the bot uses
  internally).
- Two nodes renamed to the same name at the same moment: the second rename
  is now refused instead of leaving both nodes in one room.

### Added
- TTS card: a normalization picker beside the ElevenLabs Flash speed and
  stability sliders (Auto / On / Off), saved
  as `tts.elevenlabs_text_normalization`. On spells out numbers, times and
  dates before speaking and adds about 0.15 s before the first word.

### Changed
- **A room with no speaker mapping is silent.** Its replies no longer play on
  the Sonos or WiiM default zone, and nothing is ducked for it; the bot logs
  one line per reply until the room is mapped. `default_zone` is still
  accepted in config.yaml but no longer routes replies. A room mapped to a
  node's built-in speaker plays once that node confirms its speaker (a few
  seconds after it connects); a speaker node with no mapping still uses its
  own speaker.
- Intelligence Save sends only the URL for the provider on screen (the
  per-provider `urls` map is no longer accepted in the request). Reload any
  dashboard tab left open from an older version before saving.
- Spoken replies are no longer stripped of `[bracketed]` text. The strip was a
  workaround for one agent's persona; the voice now speaks exactly what the
  agent writes.
- pipecat 1.11.0 -> 1.13.0 (pipecat-ai-prebuilt 1.1.0 -> 1.3.0): local Whisper
  decodes off the event loop, the ElevenLabs websocket keepalive no longer
  stops after one failure, a mid-turn TTS reconnect keeps its voice settings,
  and Silero VAD v6.2 (speech-stop events can land slightly later).
- The TTS revive (one bounded websocket retry when a dead voice service gets
  its next sentence) moved to pipecat 1.13's single synthesis path; on 1.13
  the old hook was never called, so a dead voice would have stayed silent.
- SmallWebRTC answers keep aiortc's default bundle policy: pipecat 1.13's
  max-bundle answers carried no ICE candidates, so the ESP32 nodes (no trickle
  ICE) could not connect. A new offline handshake test answers a node-shaped
  offer and requires candidates, a real address and short lines.

## [0.6.6] — 2026-10-20 — LenoxVI, a Keys card, cloud speech-to-text, per-room agents

The project's new name, one place for every API key, a cloud speech-to-text
option with local Whisper as its safety net, a different agent per room,
restarts that take seconds instead of a minute, and a dashboard whose status
reads at a glance.

- Companion firmware (separate version stream): `array-v1.2.34` /
  `flex-v1.2.34` / `waveshare-v1.2.34` — nodes reconnect as soon as the bot
  closes their connection on a stop, so a bot restart costs ~9 s of mic time
  instead of ~1 minute.

### Added
- **Keys card (System).** Every API key in one place: ElevenLabs,
  Deepgram, Hermes, OpenClaw and each Hermes agent key. Each row shows
  what uses the key, whether it's set (first 4 characters only),
  missing, or saved and waiting for a restart, with Replace and Test
  (checks the saved key with its provider before you restart). Rows show
  only the keys you have (plus any key in use but missing); one Add row
  picks a service or a Hermes agent without a key, saves, then tests it.
  Remove deletes a key after a confirmation that says what will stop
  working. Replacing or removing a key keeps a private backup of the old
  `.env` (newest 3). Keys are never shown. The TTS, STT and Intelligence
  cards no longer take keys; they link to the Keys card when one is
  missing.
- **Per-room agent.** Room -> zone mapping gets an Agent column: each room
  can talk to a different agent than the Intelligence card's default,
  per intelligence system. A room without a pick follows the default.
- **Cloud speech-to-text (Deepgram Nova-3).** The STT card gets a
  Provider choice: *Local — Whisper* (private, the default) or *Deepgram
  Nova-3 (cloud)* for top transcription quality on modest hardware. On
  Deepgram, your Whisper model becomes the **fallback**: if Deepgram
  rejects the key or can't be reached, the session switches to local
  Whisper on its own (under a second for a bad key, about 8 s for a dead
  network) and switches back when Deepgram answers again. The card shows
  which one is listening, with an amber "On Whisper fallback" chip and
  the reason. The Deepgram key is shared with Deepgram TTS (enter it on
  either card). Language *Auto-detect* uses Nova-3's multilingual mode.
  The wake word always stays local.
- Dashboard: **STT card** (Voice, under TTS). Pick one of four benchmarked
  faster-whisper models — Turbo (default), Medium, Small, Base — and a
  language (Auto-detect + 16 common ones). Device and compute type are
  written with the model (GPU → `cuda`/`float16`, no GPU → `cpu`/`int8`);
  Turbo and Medium need a GPU. A model that isn't downloaded yet is fetched
  first and config switches only once it's on disk, so a restart never
  downloads. Language changes apply to the next utterance, no restart.
  Hand-set values outside the lists show as "(set in config)" and are kept.
- Status chips across the top of the card: load state, model, GPU/CPU,
  compute type, and per-command speech-to-text time (median of the last 10
  since restart) — a live A/B meter when trying models.
- Download progress: a bar under the chips plus "43%" and "650 MB / 1.5 GB",
  from the bytes Hugging Face has written to disk (faster-whisper's own
  downloader hides progress, so the card downloads the same files itself).
  The card checks every 0.5 s while downloading, and a finished download
  fills the bar to 100% "Downloaded ✓" for a moment before the restart
  prompt, so even a few-second download visibly completes.
- Model table on the STT card (under the Model / Language row): the four
  models with their size on disk and a Delete button for downloaded models
  that aren't configured, loaded or downloading (removed via the Hugging
  Face cache API; a deleted model downloads again if picked). The "in use"
  flags refresh when a restart loads a different model.
- `GET`/`PUT /api/dashboard/stt`, `DELETE /api/dashboard/stt/model/{name}`;
  `/api/dashboard/status` gains an `stt` block.

### Changed
- **Renamed to LenoxVI.** Name, docs, dashboard logo and page title follow
  the LenoxVI brand kit (colours unchanged). Environment variables use the
  `LVI_` prefix (e.g. `LVI_HERMES_KEY`), the systemd user unit is
  `lenoxvi-bot` (`deploy/lenoxvi-bot.service.example`), and the dev
  server reads `LENOXVI_DEV_BOT_URL`. The firmware repo is
  `lenoxvi-firmware`.
- Dashboard: the Nodes table no longer shows a `speaker` chip (the built-in
  speaker lives in Zones and the mapping dropdown); the waveshare line chip's
  tooltip reads "Waveshare esp32-s3-audio board (built-in speaker option)".
- Dashboard: a node's built-in speaker row in Zones shows an `ESP32` backend
  chip (was `node`) and no "Mic pauses while it speaks." note; the
  "Not in use — replies go to …" note stays.
- **Status bar as chips.** The Overview status bar reads uptime ·
  intelligence · nodes online · last wake · version · stt · tts, each a chip.
  Nodes online is green when every node is up, amber when some are down, red
  when none are. The STT and TTS chips name the engine the rooms are actually
  using, amber on a fallback and red when it's down. The Nodes table shows
  online/offline as chips too. Every chip follows the brand's Chip rule
  (lowercase words, soft status tones).
- **Wake name card.** "Heard right after a wake" is plain text (spellings are
  added in the box), and the add-a-spelling box sits beside the wake name.
- Room → zone mapping and Wake name drop their explanatory notes; the Push
  firmware button sits at the far right of its row.
- **`deploy_firmware.sh` no longer restarts the bot.** The firmware server
  reads the track directory on every request, so a restart only dropped every
  room. The script stages the image and tells you to restart that line's
  node(s) from the dashboard, which is when a node picks it up.

### Fixed
- **Restarts no longer hang.** Stopping the bot waited for every node's
  session to end on its own, which never happens, until the service
  manager killed it 10 s later, so nodes never heard the bot leave and
  only noticed when their keepalive timed out. A stop now takes ~2 s and
  closes every node connection on the way out (nodes on firmware that
  listens for it reconnect right away).
- **Turns no longer split on a streaming STT.** With Deepgram, words
  finalized mid-sentence could close the turn while you were still
  talking, and the rest of the sentence was glued onto your next one. A
  turn now closes only after you stop speaking, and Deepgram's final
  transcript closes it immediately (faster than the old fixed pause).
  Local Whisper behaves exactly as before.
- Config writes are serialised behind one lock, so a write from a worker
  thread can't garble `config.yaml` or lose a section.
- The Keys card shows a **Missing** row for an agent in use (the configured
  default or a room's override) whose key isn't in `.env`; before, that case only
  showed up as a "No key" link elsewhere.
- The dashboard no longer allowlists two root files the build stopped
  shipping.

## [0.6.5] — 2026-10-18 — Built-in speaker zone, Pocket TTS, wake name from config

A third firmware line with a node that can answer from its own speaker, a
local text-to-speech engine that also stands in when the cloud voice is
down, and a wake name that comes from config instead of the code.

- Companion firmware (separate version stream): `array-v1.2.29` /
  `flex-v1.2.29` — audio-loop health counters and a reboot black box in
  `get_info`. `waveshare-v1.2.33` — first releases of the Waveshare
  ESP32-S3-AUDIO line (mic, LED ring, built-in speaker).

### Added
- **Built-in speaker as a reply zone.** A node whose board has a speaker
  (the `waveshare` line) can answer from it. Its room's dropdown offers
  "Built-in speaker" (stored as the reserved zone value `builtin`); only that
  node can use it, and the server refuses it for any other room. An unmapped
  speaker node replies on its own speaker by default, resolved at run time
  without writing config. Exactly one output sounds each reply: the bot tells
  the node whether to play (`set_speaker {enabled, volume}`) after it
  connects and whenever its mapping or volume changes, and Sonos/WiiM skip a
  `builtin` reply. A node counts as a speaker only after it confirms its
  speaker works in that session, so older firmware or a failed speaker keeps
  replies on the shared zones. Volume lives in `node_speaker.volumes`
  (default 40); the Zones table shows a `<room> · built-in` row with a
  volume slider, a test clip and offline / speaker-fault chips, and the
  Nodes table a `speaker` badge.
- **Third firmware line `waveshare`.** Upload, OTA track
  (`firmware/waveshare/`, `/firmware/waveshare/*`), line chip and
  `deploy_firmware.sh --track waveshare`, with the same cross-line refusal
  as `array` and `flex`.
- **Pocket TTS.** An optional local text-to-speech provider (`provider:
  pocket`, CPU) and a local hot standby behind a cloud provider
  (`tts.fallback: pocket`): when the cloud voice can't connect, replies
  switch to Pocket and switch back once it recovers. The dashboard offers the
  provider, its voice list, the fallback and its voice, and shows a fallback
  chip while it is in use. Install with `requirements-pocket.txt`.
- **Wake name card.** The name the bot answers to (`wake.name`) and the
  other spellings speech-to-text writes for it (`wake.heard_as`) are set
  from the dashboard and apply live. The last two transcripts heard after a
  wake are listed with one-click "add as spelling"; filler words (stop, yes,
  no, cancel, hey, ok) are never accepted as spellings. `GET/PUT
  /api/dashboard/wake`.
- **Stock openWakeWord models** (`hey_jarvis`, `hey_mycroft`, `alexa`) are
  selectable in the wake-model panel and can't be deleted; their licence is
  shown. The public default is Hey Jarvis (CC BY-NC-SA 4.0, non-commercial).
- **Intelligence agent picker.** Agents are discovered per provider, with
  masked hints for which key each one uses and a per-profile key save.

### Fixed
- The TTS fallback fires when the primary can't connect at all, and only
  when the primary has no socket, so a brief blip on a live connection never
  switches voices.
- Adding a WiiM zone no longer shows the Sonos player-UID field.

### Changed
- The wake name comes only from `wake.name` — never from the model file
  name — and nothing in the code hardcodes a name. Unset means no name: the
  wake-phrase-only drop filter then works from `wake.heard_as` alone.
- `deploy_firmware.sh` refuses to publish an image built with a bench-only
  debug option (mic-level log, data-channel logging).
- Dashboard: TTS and tuning commit buttons read "Save"; "Test saved config"
  sits bottom-left; API key Save buttons sit beside their key boxes; the
  spelling box and chips sit under the wake name.
- `scripts/` holds operations tools only; the automated suite lives in
  `tests/` and live hardware probes in `tests/manual/`.

### Removed
- The Claude and custom OpenAI-compatible intelligence placeholders.

### Upgrading
- Set `wake.name` (and any `wake.heard_as` spellings) to match your wake
  word — earlier versions had a name built in. See `config.example.yaml`.
- Pocket TTS is optional: `pip install -r requirements-pocket.txt`, then
  pick it in the TTS panel.
- `.env.example` now lists `LVI_OPENCLAW_KEY` next to `LVI_HERMES_KEY`.

## [0.6.4] — 2026-10-17 — Node-reported mute, board line, safer firmware pipeline

The server side of the firmware 1.2.9 → 1.2.26 cleanup series. Nodes now
report their own mute state and hardware line, the dashboard follows them,
a TTS service that dies mid-session revives itself, and the firmware
pipeline names each line once and builds every image from the committed
configuration.

- Companion firmware (separate version stream): `array-v1.2.26` /
  `flex-v1.2.26` — mute that survives reboots, array mute button and
  dashboard as one control, line reporting, escaped command replies,
  verified Wi-Fi changes with automatic fallback, hardware watchdogs.

### Added
- **Node-reported mute state.** Nodes on firmware 1.2.11+ include `muted` in
  their connect message and push a `mute_push` event when the physical mute
  button on an array node is pressed. `/status` carries `rooms[].muted`, and
  the dashboard's Mute button follows the node's reported state instead of
  asking for it. The mute route accepts array nodes (firmware 1.2.11+) and
  updates the room from the node's acknowledgement.
- **Board line chip.** Nodes on firmware 1.2.19+ report their line (`array`
  or `flex`); `/status` carries `rooms[].line` and the Nodes table shows it
  as a chip next to the firmware version. Only the two known lines are
  accepted; older firmware simply shows no chip.
- **Per-room TTS health.** `/status` rooms carry `tts_usable` and
  `tts_provider`, and the Nodes table shows a "tts down" chip when a node
  can hear but its TTS service can no longer speak.

### Fixed
- **A dead websocket TTS service revives on the next reply.** pipecat marks
  a websocket TTS service permanently unusable after three failed
  reconnects, which left a room silent until a restart. The next speak now
  makes one bounded reconnect attempt (cooldown `tts.revive_cooldown_secs`,
  default 30); a failed attempt never breaks the speak path.
- **Repeated questions are no longer mistaken for echo.** Echo containment
  now requires nearly all transcript words to come from something the
  assistant said (was 60%), and replies sent to a dead TTS service no longer
  arm echo detection at all.
- Dashboard: a duplicate in-flight node command is a 409 Conflict instead of
  a bare 504; timeouts and half-open sessions say what happened and that the
  node self-heals within about 10 minutes.
- Dashboard: Restart bot can no longer start two restarts at once; a mapping
  row's Save keeps other rows' unsaved picks; the wake-model picker activates
  exactly the row clicked when two files share a name; the volume slider no
  longer saves on Tab; untouched voice sliders no longer overwrite configured
  values; a stale mute reply can no longer overwrite a newer toggle; the
  Intelligence chip no longer shows brand colors while loading, and its test
  button is labeled "Test saved config".
- Wi-Fi changes: the dashboard message matches firmware 1.2.23+, which
  reboots onto the new network and returns to the previous one by itself
  if it can't reach the bot there.

### Changed
- **One name per firmware line, everywhere: `array` and `flex`.** The array
  line's OTA track was called `node`; it is now `array` in the server
  directories (`firmware/array/`), the upload API (`track: "array"`), the
  dashboard track picker and `deploy_firmware.sh`. Served images are named
  for their line (`array_esp32.bin`, `flex_esp32.bin`); an upload or deploy
  removes any other `.bin` left in the track directory.
- `deploy_firmware.sh --track array|flex` is now **required** — there is no
  default line.
- `deploy_firmware.sh` builds both lines from the firmware repo's `main`
  branch (the firmware's per-line branches were folded into one source tree),
  passing `-DBOARD=<track>` and using one build directory per line
  (`build/array`, `build/flex`). Any other checked-out branch is refused.
- Board identity reads the image's project name as well as its OTA URL:
  firmware 1.2.9+ images are `array_esp32` / `flex_esp32` and must agree with
  their own URL; older `node_esp32` images are still accepted, judged by URL.

- `deploy_firmware.sh` builds each line from a fresh configuration generated
  from the firmware's `sdkconfig.defaults` (kept in `build/<line>/sdkconfig`).
  A previously generated `sdkconfig` in the firmware checkout could silently
  override a change to the defaults.

### Removed
- The manifest-only `POST /api/dashboard/firmware/version` route. The
  board-checked firmware upload is now the only way to publish an image.
- The legacy `core/dashboard/page.html` fallback page (out of date with the
  current API). A missing `dist/` now returns a 404 that names the build step.

### Upgrading
- On the bot host, move the array track directory before restarting:
  `mv firmware/node firmware/array`. The old `/firmware/version` and
  `/firmware/<file>` URLs keep serving the array track permanently, so array
  nodes on firmware 1.2.8 or older keep updating.
- Upload API callers: `track: "node"` is now a 400 — send `"array"`.

## [0.6.3] — 2026-10-15 — Session leak, firmware safety, Whisper at startup

Hardening release — the server side of the firmware 1.2.8 hardening work.
The bot no longer grows by ~90 MB and 4 threads per WebRTC session;
firmware publishing can no longer cross-flash a node, leak the WiFi
password into an image or into serial logs; Whisper loads at boot instead
of inside the first question. Every fix ships with suite checks that fail
against the pre-fix code; suite 188 → 202 checks. Verified on both node
types after each change.

### Upgrading from 0.6.2
- **`deploy_firmware.sh` no longer takes WiFi credentials.** `WIFI_SSID` /
  `WIFI_PASSWORD` are ignored (with a note) and the build verifies both are
  empty before publishing — OTA images are served over plain HTTP to the
  whole LAN. Nodes read WiFi from NVS (dashboard WiFi flow). **Before
  deploying a cred-free image, every node on that track must already have
  WiFi in NVS** — a node running any cred-free image and online has proven
  it. A brand-new board needs one USB flash with credentials first (the
  firmware has no provisioning AP).
- **`deploy_firmware.sh` checks the firmware checkout first:** track `node`
  builds only from `main`, track `flex` only from `flex-xvf3800`; detached
  HEAD, uncommitted changes to tracked files or a hand-edited
  `deps/libpeer` refuse. Switch branches with the `git checkout` it prints.
- **Firmware uploads must match their board.** `POST /firmware/upload`
  reads the image's own OTA track (its compiled update URL) and refuses an
  image declared for the other track — or one it can't identify — with a
  400 that names the right track.
- **Bot startup takes ~2 s longer** and holds Whisper (~0.6 GB RAM, ~2.2 GB
  VRAM) from boot instead of from the first voice turn.
- Companion firmware (separate version stream): array `v1.2.8` / Flex
  `flex-v1.2.8` — OTA rollback, data-channel handshake fix (20/20 first-try
  connects), OTA download retry, 100 KB of internal RAM back. Recommended,
  not required by this release.

### Fixed
- **Per-session memory/thread leak**: every ended WebRTC
  session's pipeline was a reference cycle that Python 3.14.4's incremental
  GC never reclaimed (~110 sessions → 10.4 GB RSS / 406 threads). The bot
  now reclaims each ended session deterministically (~120 ms, logged), and
  the local STT closes the OpenAI client its cloud base class creates per
  session. 20-restart soak: threads and RSS flat.
- **First voice turn could grow the bot by ~2 GB:** Whisper loaded lazily
  inside the first transcription, and a long-running fragmented heap kept
  the ~1.2 GB load spike. It now loads + warms at startup (fresh heap,
  `malloc_trim`), which also removes ~2.5 s from the first wake word of
  the day.
- **`deploy_firmware.sh` builds logged every data-channel message to
  serial — including `set_wifi` passwords** (it exported
  `LOG_DATACHANNEL_MESSAGES` empty, which the firmware CMake treated as
  on). The script now unsets it; the firmware side requires `=1`.
- **Cross-flash guards:** a wrong firmware checkout (e.g. on
  `flex-xvf3800` with the default `node` track) would have published the
  other board's firmware; the upload route accepted a Flex image on the
  array track. Both refuse now (see Upgrading). `scripts/test_deploy_guard.sh`
  proves the checkout guard against a throwaway clone.
- WiFi credentials are no longer baked into OTA images (see Upgrading).

### Known issue
- A talking room (e.g. a TV) can keep the gate awake after one wake: room
  speech extends the follow-up window and every reply re-arms it.
  Multi-turn conversation is deliberate and stays uncapped; the planned fix
  is on the TV side (auto-mute/duck on wake).

## [0.6.2] — 2026-10-13 — Dashboard hardening + one provider, one variable

Dashboard hardening: two previously unreported bugs, the "one provider,
one variable" naming rule, and a batch of small fixes. Every fix ships with
suite checks that fail against the pre-fix code; suite 162 → 188 checks.

### Upgrading from 0.6.1
- **Config section `brain:` is now `intelligence:`** — rename it in
  `config.yaml` (no fallback reads the old name). Env overrides follow:
  `LVI_INTELLIGENCE_KIND` / `LVI_INTELLIGENCE_AGENT` / `LVI_INTELLIGENCE_MAX_TOKENS`.
- **`LVI_BRAIN_KEY` is gone.** Each lane reads exactly one variable:
  Hermes → `LVI_HERMES_KEY`, OpenClaw → `LVI_OPENCLAW_KEY`. No cross-kind
  fallback — a missing key is one clear error line, never a wrong-token 401.
- **API contract tightened** (scripts calling the dashboard API):
  `PUT /intelligence/key` requires `kind`; `POST /firmware/upload`
  requires `track` (no silent array default); every write payload
  rejects unknown fields (422); `POST /nodes/{room}/mute` requires an
  explicit `mute`; `/mapping` returns Sonos display names only with
  `?names=1`.

### Added
- **Voice catalog from the server** — `GET /tts` returns `catalog`
  (2 ElevenLabs models, 40 Aura, 36 Flux); the dashboard's pick-lists
  are built from it. All 76 Deepgram voices are now pickable (the UI
  listed only 28 — 48 were unreachable).
- **Per-kind Intelligence URL memory** — switching provider swaps in
  that lane's remembered URL; the OpenClaw lane can't be pointed at the
  Hermes api_server by accident.
- **Unmapped nodes are mappable** — the mapping table lists every
  connected node with an "unmapped" chip, so a fresh install (or a
  third node) can be mapped from the dashboard.
- **Dashboard token prompt** — with `LVI_DASHBOARD_TOKEN` set, a save
  prompts once, remembers the token, and retries (previously every save
  just failed).
- **Firmware upload safety** — no default track; confirm names the
  line and warns when the filename hints at the other one; after a push,
  pick which nodes restart (nothing pre-checked).
- `deploy_firmware.sh --track flex`, plus a version-from-image gate that
  refuses to ship on a manifest/binary mismatch.
- `effective_volumes` on `/mapping` — what each zone actually plays at.

### Fixed — dashboard
- Intelligence key save follows the provider on screen, not the one in
  config (the UI could write the OpenClaw token into `LVI_HERMES_KEY`).
- Adding a WiiM zone 422'd every time (`player_uid` was required for all
  backends) — now Sonos-only.
- Mute button after a node reboot: re-reads the node's state per
  connection; unknown state shows "Mute?" and a click mutes.
- Restart / Wi-Fi routes returned 200 when the node said no — now 502;
  the password is never echoed.
- Misspelled fields silently no-op'd (a typo'd tuning key rewrote
  `wake.threshold`); an empty mute body muted the node.
- Deepgram TTS first save 422'd (the voice menu held the ElevenLabs model).
- Tuning saves sent all six knobs and reverted edits made elsewhere —
  now only touched knobs.
- Polling: one refresh cycle at a time, hidden tabs skip, and the 5 s
  poll no longer runs Sonos lookups (it was probing the WiiM too).
- One volume default (35) for both output backends and the dashboard —
  Sonos defaulted to 70 when config omitted `clip_volume`; WiiM sliders
  showed the Sonos global.
- `fw=None` in the Nodes table (fw_push / offer-tee race); mute errors
  and tooltip tell the per-line truth (array = physical button).

### Fixed — security / robustness
- **Form-upload 422s returned 500** and **key-route 422s logged the full
  API key to the journal** — pipecat's app-wide validation handler read
  the request body and logged rejected values. Dashboard routes now
  answer their own 422s (no body read, rejected values stripped).
- Wake barge-in interrupt never ran (async callback was never awaited).
- Small fixes: config anchored to the repo root (cwd-proof), clip
  server can't half-bind, TTS secrets checked at construction, zone
  delete is one atomic multi-section write.
- `firmware/flex/` gitignored (flex images bake fallback Wi-Fi creds).

## [0.6.1] — 2026-10-07 — Software mute + ElevenLabs voice shaping

Node mute becomes a first-class control and the flash-v2.5 voice gets
tunable character.

### Added — software mic mute + per-model OTA
- Dashboard **Mute button** (Nodes card, per row): zeroes the mic at
  the node — same effect as the array board's physical button. The
  flex board has no physical mute, so this is software: flex fw 1.1.0
  adds the `set_mute` command (toggle or explicit) and reports
  `muted` in `get_info`; the mic is silenced in the same place the
  turn lock silences it. Button state is confirmed from the node's
  ack, never optimistic, and re-derived from the node on every page
  load (new `GET /nodes/{room}/info`) — a refresh can't lie about a
  muted mic. Online-gated; firmware 1.1.0+.
- **Per-model OTA tracks**: `/firmware/{track}/
  version` + `/firmware/{track}/{bin}` routes; the flex node reads
  `/firmware/flex/version`, the array node's legacy URLs stay
  byte-identical, and a track without a deployed manifest 404s = no
  update (safe). Flex firmware 1.1.0 is the first over-the-air update on
  the new track — no cable needed.
- **ElevenLabs flash-v2.5 speed + stability**: config keys
  `tts.elevenlabs_speed` (0.7–1.2) and `tts.elevenlabs_stability`
  (0.0–1.0) with dashboard sliders (draft law — synced once, local
  until saved). Absent config = API defaults, never a made-up value.
  The v3/v4 dialogue lane deliberately gets no knobs (ElevenLabs
  guidance: the model drives expressivity there).

### Fixed — dashboard
- Discover's "Fill into add form" silently dropped the Sonos UID —
  it read `d.player_uid` but the route returns `uid`. Now fills the
  complete zone (name, backend, IP, RINCON) in one click.
- Mute toggle double-fire race — rapid clicks during ack latency
  could flip the node twice; dedicated `muteBusy` flag + ask-once
  ref guard on the mount-time info fetch.

## [0.6.0] — 2026-10-07 — HeroUI dashboard + second node type (Flex)

The dashboard becomes a React app, and LenoxVI gets its second mic node
type.

### Added — HeroUI dashboard (replaces legacy page.html)
- React + Vite + Tailwind v4 + HeroUI v3 single-page dashboard
  (`dashboard-ui/`), built on the LenoxVI design kit; prebuilt `dist/`
  committed so a fresh clone needs zero node toolchain. Wireframe-C
  single page: Overview, Rooms, Nodes, Zones, Voice (TTS + tuning),
  Wake word model, Intelligence, Firmware.
- Common message strip — every section's status/error/success renders
  in one header area with explicit owner labels (no more int-msg debug
  output in the strip).
- Node row actions (inline forms, no `prompt()`): Restart (confirm-
  gated), Rename (pattern-validated), Wi-Fi (scan → RSSI-sorted SSID
  list → password → apply; auto-rollback on bad password). All
  online-gated; firmware 1.1.0+ required.
- Firmware upload panel ported (multipart POST, version read from the
  image's ESP app descriptor, atomic manifest write, optional
  per-node restart nudge) — the last legacy-page feature.
- Zones: add-zone form with Sonos/WiiM backend pick, Discover Sonos
  on LAN, per-zone volume sliders (live override — next clip, no
  restart), per-row test + remove.
- Statusbar duplicate-reconnect fix: last-good facts are kept during
  restart countdown; NET chatter no longer duplicates the line.
- Dashboard suite pins the new contracts (mapping-wipe guards
  included).

### Fixed — dashboard correctness (audit + live finds)
- Mapping wipe: the React save sent a BARE merged dict (no
  `room_zones` wrapper) — Pydantic's `default_factory` silently
  turned it into `{}` and the route wiped all mappings; three real
  wipes hit production config (2 user saves, 1 test harness). Fix at
  three layers: UI wraps the body; `MappingPayload` is
  `extra="forbid"` (unwrapped = loud 422); the route refuses an
  explicit empty `room_zones` (400). Suite pins both guards.
- Room mappings are LIVE — the bot reads `room_zones` per reply and
  the dashboard write clears the config cache in-process; the
  "applies on next bot restart" message was stale copy. UI now says
  the truth.
- Kind-aware intelligence key resolution: the hermes lane auths with
  `LVI_HERMES_KEY`, the openclaw lane with `LVI_BRAIN_KEY` — a kind
  flip can no longer cross tokens (suite checks pin both lanes). Same fix in the intelligence probe.
- Intelligence test button renders the body's `ok` field, never the
  HTTP status (the route answers 200 with `{ok: false}` on failure —
  caught live when the strip said "✓ ok" while the backend logged
  401).
- Supersede ack rate-limited: one "Hold on — switching." per wake
  window (`intelligence.supersede_ack_gap`, default 45s, re-armed on fresh
  turns) — a two-person math session triple-fired it in 10s.
- TTS provider switch sent a stale elevenlabs model string under
  deepgram (the Pydantic pattern correctly 422'd it) — provider-
  aware body restored; Flux speed/expressivity UI restored.

### Added — second node type: reSpeaker Flex
- Second mic node type supported end to end: wake, Whisper
  transcription, intelligence reply, zone playback — multi-turn with
  conversation memory.
- New firmware line `flex-xvf3800` (firmware repo `lenoxvi-firmware`,
  tagged `v1.0.0`): inthost XMOS image architecture — the XVF3800 is
  the I2S clock master (formatBCE inthost v1.0.7), ESP32 on the
  proven slave config. Stock Flex images + XIAO-as-master falsified
  at 48k (no APLL on S3) and 16k (stable bus, garbage data).
- Per-model OTA track: flex builds address `/firmware/flex/version`
  (404 today = no update, safe); unset track stays byte-identical to
  the legacy URL — cross-flashing is impossible.
- Dashboard Firmware column self-identifies the node model (1.0.0 =
  flex, 1.1.3 = array node).

### Docs
- README full rewrite: dashboard surface, WiiM backend, turn-taking,
  Intelligence lanes.

## [0.5.0] — 2026-10-05 — Intelligence + turn-taking hardening

Three feature arcs: a second intelligence provider, turn-taking, and
hardening.

### Added — Intelligence lane
- `intelligence.kind: openclaw` — voice turns answered by an OpenClaw Gateway
  agent (`model: openclaw/<agent>`, sticky rooms via
  `x-openclaw-session-key`, Hermes-only `conversation` field omitted).
  Requires `gateway.http.endpoints.chatCompletions.enabled: true` on the
  OpenClaw side (off by default, 2026.9.8).
- Key resolution `LVI_BRAIN_KEY` → `LVI_HERMES_KEY` fallback; a missing key
  no longer bricks construction — the turn fails
  with a clear message and the dashboard reports it.
- Dashboard "Intelligence" section (Settings): provider picker
  (Hermes / OpenClaw; Claude + custom OpenAI-compatible designed-for),
  per-kind fields, key set ✓, Test-connection button (health + one
  minimal completion, latency), system info line.
- Reasoning-preamble meter: OpenClaw/GLM planning text can merge into
  `content` (seen in testing) — logged with a counter, never
  silently stripped.

### Added — Turn-taking
- Epoch turns: wake-word speech runs as a background task with
  generation epochs; a new wake **supersedes** — old reply discarded at
  every await, no history write, spoken ack "Hold on — switching."
- Wake-word barge-in: 2 consecutive OWW frames over threshold interrupt
  the sounding clip (`wake.barge_in`, default false) — both
  backends `stop_current_clip()` + `_speech_epoch` bump.
- Load-anchored timers: speech/duck timers anchor at clip-load
  with epoch guard + generation-time fallback — the ring LED no longer
  desyncs from the speaker on long intelligence calls.
- Echo-gate relax: confirmed wake or barge-in relaxes the duration gate
  to a ~0.5s tail; text containment stays armed.

### Fixed
- Mic could go deaf: `process_frame`'s final passthrough was lost during
  the turn-taking rework; regression check added.
- `kind: openclaw` silently fell back to the echo stub — bot.py dispatch
  only recognized `hermes`; regression check added (construction
  dispatch AST).
- Dashboard 422s render as `[object Object]` — Pydantic detail arrays now
  stringify with fields; first hit: empty `agent` on Intelligence save.
- API URL hidden for Hermes — provider-agnostic plumbing now shows for
  every kind (any deployment's Hermes lives at its own URL).

## [0.4.0] — 2026-10-04

The config-editable dashboard release. The dashboard stops being
read-only-plus-sliders and becomes the primary way to operate LenoxVI:
TTS provider/voice/model, Flux's speed + expressivity, and the six
pipecat ear-tuning knobs all live in the GUI now, with a restart button
and a save→apply flow that never forces a tab hop.

### Added
- **TTS settings panel** — provider, voice and model configurable from
  the dashboard; ElevenLabs voice ID + model (eleven_flash_v2_5 / v2),
  keys stored in `.env` via a dedicated key route (set/unset status
  only — never echoed back, never in config.yaml), settings in
  config.yaml
- **Provider dropdown with three backends** — ElevenLabs, Deepgram
  Aura-2 (40 cloud voices, model IS the voice), Deepgram Flux
  (voice-agent-first, voices incl. rufus/hannah/bree); provider-aware
  routes with 422 on unknown voices; per-clip sample-rate reset on
  Sonos (24k↔16k chipmunk prevention)
- **Flux speed + expressivity knobs** — sliders (0.5–1.5× in 0.05
  steps; expressivity -2..2), server-side range validation, partial
  updates preserve tuned values
- **Voice Tuning panel** — the six ear-tuning knobs as sliders: wake
  sensitivity (0.30–0.60), awake timeout (5–60s), VAD confidence
  (0.30–0.90), VAD min volume (0.10–0.90), turn-end lull (0.2–2.0s),
  echo dedup window (2–30s). Writes MERGE per section — intelligence.fillers,
  max_tokens, wake.enabled can never be clobbered by a tuning save
- **Restart bot button** — POST /api/dashboard/restart via a detached
  systemd transient unit (survives the bot's own death); UI polls
  uptime reset, auto-reloads panels; honest error surfaces (no silent
  catch)
- **Post-save "restart now?" popup** — every Voice-tab save offers a
  one-click apply; cancel keeps apply-later
- **Three-tab dashboard** — Zones (mapping/nodes/zones) / Voice (TTS
  + tuning) / Settings (system info, bot control, firmware)
- **System info bar** atop Settings — Bot Version, TTS provider, STT
  model, OWW model, all resolved through the same config > env >
  default chains the consumers use (moves with the host, never static)
- **Live version in statusbar** — git describe at boot, updates every
  commit
- **intelligence.max_tokens: 300** — guardrail against runaway intelligence replies
  (config-gated, default 300)

### Fixed
- Key-save form natively submitted — page reloaded to Zones mid-save,
  masking the 200 OK
- Restart handler silently swallowed fetch errors — now retries once
  and surfaces real failures
- Statusbar selector lost its `#` — dumped raw template literal into
  the header

## [0.3.5] — 2026-10-04

The second-output-backend release. The WiiM Pro arrives and becomes a
first-class voice lane in one afternoon — plus the session-visibility fix
that makes every voice conversation auditable in the Hermes dashboard.

### Added
- **WiiM output backend** (`core/wiim_output.py`) — interrupt-no-restore
  reply playback on WiiM/LinkPlay streamers, ratified as the affordable
  dedicated AI-out lane (Sonos stays the full-integration lane). Same
  FrameProcessor contract as SonosOutput (speaking LEDs, echo gate,
  wake-gate speech hints), no duck holder — the interrupt IS the duck.
  Volume snapshot → set → play → restore around every clip. Note:
  `playPromptUrl` is a STUB on
  current firmware (Linkplay 4.8.827634) — acks OK, never fetches — so
  replies play via `setPlayerCmd:play` as main media. Music stops when
  the assistant speaks, nothing restores (client-owned sources are
  unresumable).
  `X-Hermes-Session-Key` rides every intelligence call: sticky rooms merge into
  ONE long-lived dashboard session per room, fresh pipelines get one
  session per connection — both visible and auditable in the Hermes
  admin dash (previously voice sessions were unkeyed and invisible there)
- **Per-zone backend dispatch** — a room mapped to a `wiim:` zone gets
  WiiMOutput, `sonos:` zones keep the audioClip overlay path. One merged
  zone namespace in the dashboard with backend tags; Add-zone takes a
  backend selector (WiiM zones need no player_uid); delete / volume
  slider / test tone all dispatch on backend. Adding a zone to a backend
  implies enabling that backend

### Fixed
- **WiiM hardware-fade compensation** — the Pro ramps volume in over the
  first ~1s of main-media playback and ramps out at the end; short
  replies ramped down before finishing. No firmware knob exists, so
  reply clips carry 0.25s
  lead-in silence + 0.35s tail. Sonos lane untouched
- **Voice sessions invisible in the Hermes dashboard** — see
  X-Hermes-Session-Key above
- Three WiiM-backend boot bugs from the first deploy: hallucinated
  `cfg_env` API (killed every pipeline construction — mic wouldn't wake),
  missing `enabled: true` on dashboard-added wiim zones (silent disabled
  backend), and the shared clip server never started when no SonosOutput
  existed in the pipeline (LEDs cycled, zero audio). Deploy gate added:
  an import smoke test before every restart that touches core/

### Changed
- **Dashboard zone UX** — native-name prefill from discovery (no more
  lowercase mangling), no parenthetical echo when key = native name,
  backend column without decorative markers

## [0.3.4] — 2026-10-04

The zone-tuning release: zone keys now match the players' native Sonos
names, and volume becomes a by-ear dashboard control instead of a
config-file number.

### Added
- **Per-zone volume sliders** — a Volume column in the dashboard zones table
  with a slider (0–100) per zone and a live numeric readout. Two layers, one
  write: durable `sonos.zone_volumes` in config.yaml PLUS a live in-memory
  override in `sonos_output`, so a slider change applies to the very NEXT
  clip — no bot restart. Volume tuning is a by-ear loop; the restart
  contract would make the feature useless. Resolution: live override >
  config per-zone > global `sonos.clip_volume`; sliding back to the global
  value removes the override (config stays minimal). All three play sites
  honor it — replies, duck-holder, and the test tone, so the tone IS the
  tuning instrument. New guarded `PUT /zones/{name}/volume`; mapping GET
  carries `zone_volumes` + `clip_volume`
- **`intelligence.zone` documented as the conversation label prefix** — fresh-mode
  pipelines mint `voice-<zone>-<id>` from it; with native-name zone keys the
  labels read sensibly in Hermes conversation history

### Fixed
- **Test tone silent on zone keys containing spaces** — the tone's filename
  embedded the raw zone key, and Sonos's audioClip fetcher fails silently
  on unencoded spaces: the tone never sounded on zone keys containing spaces
  while space-free keys worked, and replies dodged it by generating
  space-free names. Slugify the filename at the route and
  percent-encode the path in `url_for` — no future zone name can break a
  clip fetch

### Changed
- **Zone keys = native Sonos player names** across config (zones,
  default_zone, room_zones, `intelligence.zone` label prefix, zone_volumes
  overrides). The
  dashboard already displayed native names; now the keys match them, so a
  user reading Sonos's app and the dashboard sees one name per player.
  Keyed lookups all the way down (room_zones → zones → play), so a
  consistent rename is safe, and the slug fix means spaces in keys are fine
- **`sonos.clip_volume` default 70 → 35** — recalibrated by ear for a
  direct speaker path

## [0.3.3] — 2026-10-03

The rename + voice-UX release: the project takes its public name. One
silent-failure bug found by a live test,
one lying verify found by a deliberate wrong-password rollback test, and two
conversation features shipped and verified the same day.

### Added
- **Per-node session modes (fresh | sticky)** — dashboard checkbox per node.
  Sticky rooms keep conversation memory across node reconnects AND bot
  restarts: history stash `data/sessions.json` (atomic write after every
  successful turn — crash-safe, no teardown hook; gitignored) restored on
  pipeline construction, plus the stable conversation label `voice-<room>`
  so Hermes server-side conversation continuity applies. Fresh is the
  privacy default — unmapped rooms start every session clean. New guarded
  `POST /nodes/{room}/session-mode`; status carries `session_modes`.
  Spec: **sticky = stash + server-side continuity**. Verified: a
  "what's the last thing I asked you" test across a node restart AND a bot
  restart answered correctly from restored history
- **Tiered fillers** — one spoken line per latency tier so a slow intelligence turn
  no longer goes silent after the first ack: tier 1 acks at 3s (the classic
  pool), tier 2 reports progress at 12s, tier 3 reassures at 25s, then the
  assistant waits quietly. Config `intelligence.fillers` is a tiered list; a flat string list
  still parses as a single ack tier at `intelligence.filler_after_secs` (legacy
  configs unchanged). All lines <2s spoken; tier 2/3 lines meet the ≥3-word
  echo-containment contract. Verified: all three tiers fire in sequence on
  a long turn, and rotation never repeats a line within a session
- **Wake-window forensics** — an AWAKE window that closes without VAD now
  logs delivered-frame count, peak amplitude, echo-gate state, and
  whether VAD ever fired, so the next silent failure names its own cause
  (frames=0 = stalled track; low peak = below-threshold speech;
  echo_blocked = a Sonos clip swallowed it)

### Fixed
- **pc_id capture was a silent no-op** (regression) — `SmallWebRTCTransport`
  is a facade holding `._client`, not `._webrtc_connection`; the runner args
  carry the connection directly. Wakes had been recording `room: null` in
  the status API
- **Wi-Fi `set_wifi` lying verify** (firmware 1.1.1) — NVS writes never
  reached the live WiFi driver (config only pushed at boot), so a wrong
  password re-associated on the OLD creds and acked "connected" in 1.2s —
  rollback unreachable. 1.1.1 pushes creds into the driver on `set_wifi`
  AND after rollback restore; a wrong password now produces 3 auth strikes
  → auto-restore → rejoin. Found by a deliberate wrong-password rollback
  test
- **Rename sweep coherence** — project renamed across 25 files: the env
  prefix, the systemd unit example and the GitHub repo follow the new name;
  the firmware's factory default room name is the project name (fresh
  flashes boot with it; deployed nodes keep their dashboard names)

### Known issues
- Node command acks that fire while the node is off-network (rollback
  notifications) never reach the dashboard — the node reappearing online
  is the signal. Rider queued: queue the ack for delivery after rejoin
- A disconnect loop (22s session deaths, media-stream errors) was seen
  once on a bot process that started while a node was mid-restart; a
  fresh process held a clean session. Not reproduced; forensics in place

## [0.3.2] — 2026-10-01 — Multi-node foundation + resilience

Correctness, resilience and the multi-node foundation. Behavior is
unchanged on a single-node setup.

### Added
- **Zone capability audit at startup**: every configured zone is checked
  against the all-S2 audioClip scope at boot — an unsupported player is
  logged before it can eat a reply mid-conversation

### Fixed
- **Intelligence failure after the filler no longer goes silent**: the post-filler
  intelligence await has its own try/except (a sibling except clause cannot catch
  an exception raised in another handler's body) — the user hears
  "Sorry — I can't reach my intelligence right now" instead of dead air, and the
  outage reply never enters the server-side history as a fake memory
- **Duck-holder hardening**: every Sonos call is timeout-bounded; a dead
  websocket is dropped and reconnected on the next poll tick instead of
  retrying forever on the corpse; the wake gate's LOCKED state has a
  safety cap (refined by real clip duration via `note_speech`) so a lost
  stop-frame can no longer deafen the mic; the 8s silence tail is padded
  only when the holder is enabled and the turn is live, and lands AFTER
  the echo gate so the mic still reopens at the last syllable; duck
  ownership starts when the clip LOADS, not at generation end; the holder
  dies in `cleanup()`, not just on CancelFrame
- **Event loop unblocked**: MP3 encodes (reply clips, duck clip, dashboard
  test tones) and soco calls (name lookups, UPnP discovery) run in
  threads; dashboard node commands (restart/scan/rename/Wi-Fi) ride the
  direct data-channel wire via the output transport — a 40s intelligence call
  can no longer stall a command into a 504
- **Multi-node architecture**: room identity is per-pipeline — replies,
  wake records, and ducks resolve through THIS connection's pc_id instead
  of the global last-connected room; one openWakeWord Model per pipeline
  (the class-shared model mixed concurrent sessions' rolling buffers and
  every reconnect reset the live session's buffers); two physical nodes
  sharing a room name now log a loud rename warning instead of silently
  evicting each other into a reconnect loop

## [0.3.1] — 2026-09-30

Node management + audio UX — nodes get self-service and replies learn
to duck. All fixes and adjustments to existing features (per the
versioning rule: settings ship on main; a tag marks the day's shipped
state).

### Added
- **Duck-holder** (`sonos.duck_while_awake`, default on): the Sonos
  audioClip duck now spans the ENTIRE awake window, not just reply
  clips — an eternal loop holds a 30s silence clip on the wake room's
  zone while the gate is awake (refresh at 24s), so full-volume music/TV
  can no longer feed STT as phantom user turns (song lyrics transcribed
  as speech). Reply clips carry an 8s silence TAIL so the holder's
  refresh lands silence-on-silence — the duck is gapless from wake to
  sleep, no full-volume blips between reply and listening. Gate close
  cancels the holder and the music unducks once. Echo gate + LED timing
  stay tied to SPEECH-only duration
- **LED direct wire** (`core/led_state.py`): LED state messages ride
  the WebRTC data channel directly (output transport `send_message`),
  bypassing the pipeline — a blocked intelligence call stalls pipeline frames
  3-40s in both directions, which left the ring holding stale purple
  through the whole "On it." → answer gap. Speaking
  state now fires from SonosOutput's real-time TTS frames downstream
  of the intelligence; end-of-speaking is duration-timed to actual playback
- Dashboard: firmware push reads the version from the uploaded image's
  embedded app descriptor (magic-checked; manual version entry removed);
  uploads stage to a temp file and swap atomically — a rejected upload
  can never clobber the served image

### Changed
- Firmware binary renamed to the generic `node_esp32.bin` across
  the OTA chain (served name, manifest, deploy script, upload dest,
  firmware CMake project name) — generic naming;
  version untouched, node unaffected (equal-version skip)
- Zone keys are now the player's native Sonos name (a player's
  native name IS its name) — dashboard displays live Sonos names
  verbatim

### Fixed
- Command channel end-to-end: `on_app_message` transport handler
  (sender = pc_id string), awaited `queue_frame`, `"type":"cmd_result"`
  envelopes, room eviction for stale same-room sessions (504s into a
  zombie session), NVS writes on an internal-RAM stack (PSRAM stack +
  flash-cache suspend = double fault), asymmetric liveness protocol
  (probe/pong without reply-to-reply loop)
- Renames carry the `room_zones` mapping key — no ghost rows, no
  orphaned zone routing
- Sync pipeline: host `config.yaml` is now authoritative —
  `sync_host.sh` PULLS it to the dev machine, never pushes (push-every-sync
  clobbered dashboard-written `room_zones` twice)
- Stale-session disconnects no longer mark a live room offline; payload schemas drop the redundant `room` field

## [0.3.0] — 2026-09-29

Web dashboard v1 — LenoxVI gets a GUI. Mapping, node status, zone
management, and test clips, all served by the bot process itself.

### Added
- `core/dashboard/` package: web dashboard at `/dashboard` — room→zone
  mapping page, live node list, Sonos LAN discovery (soco), per-zone
  test clips, status strip. Served by the bot's own FastAPI app on
  :7860 (same pattern as firmware_server); no new process or port
- Offer tee (pure ASGI): correlates the node firmware's `room` field
  in POST /api/offer with pipecat's server-side pc_id at
  response-send time — the pipeline runs as the offer request's
  background task, so session-end correlation is minutes too late
  (measured live)
- Room-aware reply routing: wake gate `on_wake` hook + SonosOutput
  `zone_selector` — a wake in a mapped room plays the reply clip in
  that room's zone; unmapped falls back to `sonos.default_zone`
- Dashboard config writes: comment-preserving config.yaml round-trip
  (ruamel.yaml), atomic write + rolling backup, config cache
  invalidated so reads reflect writes immediately
- `room_zones:` and `dashboard.enabled:` config sections; new deps
  soco 0.31.4 + ruamel.yaml 0.19.1 (optional at boot — voice runs
  without them)
- `scripts/test_dashboard.py`: 20-check offline test harness (fakes /api/offer
  in both immediate and background-task shapes; exercises the tee,
  registry, config round-trips, validation, and a live Sonos test
  clip)

### Changed
- Comment de-personalization pass: the voice system
  prompt and code comments no longer name the user; the OWW model test
  docstring defers its positive case to a live test instead of a person
- Removed the "never address the user as boss" rule comment — how the
  intelligence addresses its user is Hermes-side config, not repo policy
- Comment accuracy + formatting sweep:
  wake_word docstring now matches the 2026-09-19 OWW-always-fed behavior
  and the permanent echo gate; sonos_output says MP3 not WAV; _is_own_echo
  describes the >=60%/3-word overlap it actually does; deploy_firmware
  drop the fictional check-ota message; config.example awake_timeout
  aligned with the code default (15.0); README glob/journald fixes;
  unused imports removed; import order tightened; no logic changes

## [0.2.2] — 2026-09-20 — Model caching + cleanups

Model caching and cleanups.

### Changed
- PipelineTask → PipelineWorker (deprecated alias, removed in pipecat 2.0);
  imports from `pipecat.pipeline.worker` — verified against pipecat 1.11.0
- Whisper + OWW models now cached per-process, shared across pipelines:
  every node reconnect used to reload large-v3-turbo onto the GPU (seconds
  of deaf STT + VRAM churn); OWW shared model resets its rolling buffers
  per pipeline (`reset()`)
- continuity_test reads intelligence.url via the config surface (was env-only,
  KeyError against a secrets-only .env)
- SonosOutput reads config via core/config's CONFIG_PATH (LVI_CONFIG split-brain)
- stt_local: dead `settings.language` branch → the real `self._language`
- .env.example: real voice ID replaced with placeholder (account data)
- Version comments drifted to pipecat 1.11 (were 1.10)

## [0.2.1] — 2026-09-20 — Fresh-clone fixes + tuning knobs

Cleanup and efficiency pass — fresh-clone fixes, wake-gate efficiency,
new tuning knobs.

### Fixed
- requirements.txt: fresh-clone booby traps — missing `lameenc`,
  `sonos-websocket`, `pipecat-ai-prebuilt` (fresh install died at the
  first spoken reply); TTS code default was the repo's own
  measured-broken `eleven_v3`
- OWW wake gate fed 640 samples per chunk (1280 *bytes* labeled "80ms")
  — half openWakeWord's canonical 1280-sample frame, 2x inference on
  the 24/7 hot path; now 2560 bytes
- containment_test Case 3 had `or True` — an assertion structurally
  unable to fail; now asserts real output
- intelligence outage now speaks a fallback line instead of filler-then-silence

### Added
- `wake.model`, `intelligence.lull_secs`, `intelligence.dedup_window` config knobs
  (were documented-but-ignored or buried in constructor defaults)
- README fresh-clone section (deps → config → .env → wake model → cert → run)

### Removed
- config.yaml untracked (was in the index despite .gitignore — baked LAN
  IPs/Sonos UID into history); template is config.example.yaml
- 888KB never-flashable slave XMOS bin
- Overdue debug scaffolding: aiortc DEBUG, once-per-second wake diag
  (~86k journald lines/day), dead attribute, no-op assignments

## [0.2.0] — 2026-09-20

First tagged snapshot. Full pipeline live (wake gate → VAD → local
whisper STT → Hermes intelligence → ElevenLabs TTS → Sonos audioClip overlay),
running as a systemd service.

### Added
- Initial bot: local whisper ears, stub intelligence, ElevenLabs mouth
- sonos_output: Sonos audioClip overlay — clip volume ~70, ~200ms load,
  opportunistic clip pruning at startup
- config.yaml as the single tuning surface (yaml > `LVI_*` env > code default)
- systemd service: boot survival, crash-restart, journald logging
- `scripts/sync_host.sh`: bundle-based host sync, no creds on hosts
- requirements.txt with pinned top-level deps (pipecat 1.11.0)

### Changed
- `.env` is secrets-only (3 lines); all behavior lives in config.yaml;
  `config.example.yaml` is the committed template
- Clip retention 7d → 48h (serve-once garbage)
- README rewritten: config surface and fresh-clone path documented
- AGENTS.md/CLAUDE.md carried by sync_host (reset deleted them)

### Removed
- Chatterbox local TTS lane removed entirely — production TTS is
  ElevenLabs only (added, then parked, then removed)
- Dead one-shot scripts: replay_clip, sonos_voice_test, ws_probe

### Fixed
- TTS voice clobber: yaml default overrode production — pinned
  eleven_flash_v2_5