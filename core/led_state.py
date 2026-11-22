"""led_state — direct data-channel LED sends, pipeline-free.

Why this exists: LED messages must not ride the pipecat pipeline — a
processor stalls frames in BOTH directions while it works
(IntelligenceAgent blocks 3-40s on intelligence calls), so a
pipeline-ridden LED message arrives as one late burst and the node's
ring holds stale state through the whole "On it." -> answer gap.

The fix: send straight to the WebRTC connection via the output
transport's send_message (SmallWebRTCClient.send_message ->
send_app_message — no pipeline, no processor queues). Same
{"type": ...} wire the firmware's RTVI dispatcher already hashes, so
the node needs no changes. Messages sent before the data channel opens
are buffered by the connection and flushed in order; on a closing
connection they're discarded by the client's own guards.

Per-pipeline: each WebRTC connection gets its own pipeline AND its own
LedSender (bot.py wires them), so a wake in room A lights room A's
ring and nothing else — no global routing needed.

Who sends what (state ownership):
  - wake_word.WakeWordFilter: oww-awake / oww-sleeping (its own state
    changes — it IS the authority on awake vs idle).
  - sonos_output.SonosOutput: bot-started-speaking / bot-stopped-
    speaking — it sits directly downstream of TTS, so TTSStarted/
    TTSStopped frames reach it the instant speech begins/ends, even
    while IntelligenceAgent is blocked upstream (the filler "On it." proved
    it: TTS generated and Sonos played while the intelligence ground on
    for another ~30 s). End-of-speech maps to the GATE's actual
    state: purple when the turn continues, dark when the gate already
    timed out mid-intelligence-call. It also sends the teardown
    oww-sleeping, and is the only sender of the start and teardown
    messages: both speaker outputs see every frame.
  - wiim_output.WiiMOutput: the end-of-speech message for a reply that
    sounds on a WiiM zone, timed to its clip. Nothing else.
"""

from loguru import logger

# In-flight sends: the loop keeps only weak references to tasks, so an
# unreferenced one can be garbage-collected mid-send.
_inflight: set = set()


class LedSender:
    """Fire-and-forget LED state sender bound to one pipeline's transport."""

    def __init__(self, output_transport):
        self._out = output_transport

    def send(self, msg_type: str) -> None:
        """Schedule a send on the running loop. Never raises — LED state
        is cosmetic and must never break a turn (same contract the old
        pipeline-path sender had)."""
        import asyncio

        try:
            task = asyncio.get_running_loop().create_task(self._send(msg_type))
            _inflight.add(task)
            task.add_done_callback(_inflight.discard)
        except RuntimeError:  # no running loop (sync/test context)
            logger.debug(f"led_state: no running loop for '{msg_type}'")
        except Exception as e:
            logger.debug(f"led_state: schedule '{msg_type}' failed: {e}")

    async def _send(self, msg_type: str) -> None:
        from pipecat.frames.frames import OutputTransportMessageFrame

        try:
            await self._out.send_message(
                OutputTransportMessageFrame(message={"type": msg_type})
            )
            logger.info(f"led_state: -> node '{msg_type}'")
        except Exception as e:
            logger.debug(f"led_state: send '{msg_type}' failed: {e}")