#!/usr/bin/env python3
"""Generate placeholder sound files."""
import struct
import wave
import math
import os

RATE, DURATION, FREQ = 44100, 0.3, 880


def generate():
    """Generate completion sound WAV."""
    os.makedirs("assets/sounds", exist_ok=True)
    frames = []
    for i in range(int(RATE * DURATION)):
        val = int(32767 * 0.5 * math.sin(2 * math.pi * FREQ * i / RATE))
        fade = 1.0 - (i / (RATE * DURATION))
        frames.append(struct.pack("<h", int(val * fade)))
    with wave.open("assets/sounds/complete_01.wav", "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(frames))
    print("Generated completion sound: assets/sounds/complete_01.wav")


if __name__ == "__main__":
    generate()
