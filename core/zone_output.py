"""What the Sonos and WiiM speaker outputs share.

Both play a reply as an MP3 clip on a zone and time the node's LED to it.
The pieces that are the same for both live here once; what differs per
backend (the play call, volume handling, timing margins) stays in its
own module.
"""

from __future__ import annotations

import asyncio

from loguru import logger

from zone_config import LiveZoneConfig


def encode_mp3(pcm: bytes, sample_rate: int, channels: int) -> bytes:
    """16-bit PCM -> MP3 at 96 kbps. CPU-bound and blocking: a caller on
    the event loop runs it in a thread."""
    import lameenc

    encoder = lameenc.Encoder()
    encoder.set_bit_rate(96)
    encoder.set_in_sample_rate(sample_rate)
    encoder.set_channels(channels)
    encoder.set_quality(2)  # highest quality; the slower encode is fine here
    return bytes(encoder.encode(pcm)) + bytes(encoder.flush())


class ZoneOutput(LiveZoneConfig):
    """Reply plumbing SonosOutput and WiiMOutput both use. The subclass
    constructor sets the fields read here (`_sample_rate`, `_channels`,
    `_wake_gate`, `_barge_epoch`, `_zone_selector`, `_led`,
    `_end_of_speech_timer`)."""

    def _reply_zone_name(self):
        """The reply's zone from the room mapping, or None. None means the
        room has no speaker: the reply is not played and nothing is ducked
        (default_zone is not a fallback)."""
        if not self._zone_selector:
            return None
        try:
            return self._zone_selector() or None
        except Exception as e:  # noqa: BLE001 — a routing hint must never break the reply
            logger.debug(f"{self._section_name}_output: zone_selector failed: {e}")
            return None

    def _seconds(self, pcm) -> float:
        """Playing time of 16-bit PCM at this reply's rate and channel count."""
        return len(pcm) / (2 * self._sample_rate * max(self._channels, 1))

    def _gate_state(self):
        """The wake gate's live state as a plain value; None with no gate."""
        state = getattr(self._wake_gate, "state", None)
        return getattr(state, "value", state)

    def _barged(self, barge: int | None) -> bool:
        return barge is not None and barge != self._barge_epoch

    # ── end-of-speech LED ────────────────────────────────────────────

    def _schedule_end_of_speech(self, delay: float) -> None:
        """End-of-speaking LED fires `delay` seconds from now (clip
        duration + load margin). Loop-native timer: no pipeline frames, no
        processors — can't be stalled by a blocked intelligence."""
        self._cancel_end_of_speech()
        try:
            self._end_of_speech_timer = asyncio.get_running_loop().call_later(
                delay, self._fire_end_of_speech
            )
        except RuntimeError:  # no running loop (sync/test context)
            pass

    def _cancel_end_of_speech(self) -> None:
        if self._end_of_speech_timer is not None:
            self._end_of_speech_timer.cancel()
            self._end_of_speech_timer = None

    def _fire_end_of_speech(self) -> None:
        self._end_of_speech_timer = None
        if not self._led:
            return
        # Honest end state = the gate's LIVE state at the moment speech
        # stops sounding: purple while the turn lives on, dark when the
        # gate already timed out mid-intelligence-call.
        self._led.send("bot-stopped-speaking"
                       if self._gate_state() not in (None, "idle")
                       else "oww-sleeping")
