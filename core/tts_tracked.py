"""Health tracking for a room's TTS service.

TTSTracked relays pipecat's usability verdicts to the dashboard and gives
a dead websocket voice one bounded reconnect at the next speak. The cloud
services carry it here; Kokoro and LocalAI apply it to their own classes.
"""

import time

from loguru import logger
from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
try:
    from pipecat.services.elevenlabs.dialogue.tts import ElevenLabsDialogueTTSService
except ImportError:  # older pipecat without the Text-to-Dialogue service
    ElevenLabsDialogueTTSService = None
try:
    from pipecat.services.deepgram.tts import DeepgramTTSService
    from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService
except ImportError:  # older pipecat without the Deepgram services
    DeepgramTTSService = None
    DeepgramFluxTTSService = None


def _revive_cooldown_secs(raw, key: str) -> float:
    """A revive_cooldown_secs value in seconds: unset or blank = 30, any
    number 0 or more as given (0 = retry every utterance — never `or 30`,
    a YAML 0 is falsy). Anything else warns and means 30. Uses no global
    but logger: the suite runs it straight from this file's source."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return 30.0
    try:
        secs = float("nan") if isinstance(raw, bool) else float(raw)
    except (TypeError, ValueError, OverflowError):
        secs = float("nan")
    if 0 <= secs < float("inf"):  # NaN fails both bounds
        return secs
    logger.warning(f"{key}: {raw!r} is not a number of seconds (0 or more) — using 30")
    return 30.0


class TTSTracked:
    """Mixin: relay pipecat's set_usable() verdicts to the dashboard
    registry for this pipeline's room. An ElevenLabs websocket death makes
    pipecat mark the
    service PERMANENTLY unusable after 3 failed reconnects — the node
    keeps hearing, replies silently vanish, and the only clue sat in
    journald. Fail-open by design: observability must never take down
    the voice pipeline.

    Reconnect-on-next-utterance (follow-on fix): an unusable
    websocket service refuses every speak, so its own run_tts reconnect
    never fires and the room stays mute until a node/bot restart.
    _synthesize_text gives a dead service one bounded websocket retry AT
    the next speak — only a socket that actually opens clears the
    verdict, and the health note below carries the revival to the
    dashboard chip."""

    _tts_room: str | None = None
    _tts_provider: str = "elevenlabs"
    _revive_last_attempt: float = 0.0

    def bind_tts_room(self, room: str | None) -> None:
        self._tts_room = room
        try:
            from dashboard import registry
            registry.note_tts(room, self._tts_provider, True)
        except Exception:
            logger.opt(exception=True).warning("tts health: initial note failed")

    async def set_usable(self, is_usable: bool):
        await super().set_usable(is_usable)
        # While the Kokoro standby is speaking for this room, the switcher owns
        # the chip; a recovery probe's verdict must not repaint it early.
        if getattr(self, "_tts_note_suppressed", False):
            return
        try:
            from dashboard import registry
            registry.note_tts(self._tts_room, self._tts_provider, is_usable)
        except Exception:
            logger.opt(exception=True).warning("tts health: note failed")

    async def _try_revive(self) -> None:
        """One bounded websocket retry for a service pipecat wrote off.

        Called from _synthesize_text when a speak arrives while the
        service is unusable. The retry is the same _connect() run_tts
        would have done, hoisted above the usability gate — with a
        _disconnect() first, because the death spiral leaves finished
        receive/keepalive tasks that a bare _connect() would trust as
        alive. A cooldown (config tts.revive_cooldown_secs) keeps a live
        outage from taxing every utterance with a connect timeout.
        Never raises: a failed revive just leaves the service dead and
        the speak falls through to pipecat's silent skip."""
        try:
            from config import cfg_env
            cooldown = _revive_cooldown_secs(cfg_env("tts", "revive_cooldown_secs", "LVI_TTS_REVIVE_COOLDOWN"),
                                             "tts.revive_cooldown_secs")
        except Exception:
            cooldown = 30.0
        now = time.monotonic()
        if now - self._revive_last_attempt < cooldown:
            return
        self._revive_last_attempt = now
        logger.warning(f"tts revive: {self._tts_provider} TTS is marked unusable — "
                       "retrying the websocket")
        try:
            await self._disconnect()
            await self._connect()
            if self._websocket is not None:
                await self.set_usable(True)
                logger.info(f"tts revive: {self._tts_provider} websocket is back — "
                            "service usable again")
        except Exception:
            logger.opt(exception=True).warning("tts revive: attempt failed "
                                               "(staying unusable)")

    async def _synthesize_text(self, text, context_id):
        # Every speak funnels through here — the one place TTSService calls
        # run_tts (pipecat >= 1.13), and it holds the usability gate. The suite
        # pins this exact name on TTSService itself.
        # A dead service normally skips silently at that gate; the revive
        # gives it one bounded shot at the websocket first. Fail-open:
        # _try_revive never raises, so a revive bug can never eat the speak.
        if not self.is_usable:
            await self._try_revive()
        return await super()._synthesize_text(text, context_id)


class TrackedElevenLabsTTSService(TTSTracked, ElevenLabsTTSService):
    _tts_provider = "elevenlabs"


if ElevenLabsDialogueTTSService is not None:
    class TrackedElevenLabsDialogueTTSService(TTSTracked, ElevenLabsDialogueTTSService):
        _tts_provider = "elevenlabs"
else:
    TrackedElevenLabsDialogueTTSService = None

if DeepgramTTSService is not None:
    class TrackedDeepgramTTSService(TTSTracked, DeepgramTTSService):
        _tts_provider = "deepgram"
else:
    TrackedDeepgramTTSService = None

if DeepgramFluxTTSService is not None:
    class TrackedDeepgramFluxTTSService(TTSTracked, DeepgramFluxTTSService):
        _tts_provider = "deepgram"
else:
    TrackedDeepgramFluxTTSService = None
