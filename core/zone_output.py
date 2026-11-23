"""What the Sonos and WiiM speaker outputs share.

Both play a reply as an MP3 clip on a zone and time the node's LED to it.
The pieces that are the same for both live here once; what differs per
backend (the play call, volume handling, timing margins) stays in its
own module.
"""

from __future__ import annotations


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
