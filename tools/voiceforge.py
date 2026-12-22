#!/usr/bin/env python3
"""Build data/arena/voice.snd: announcer lines for menus and rounds.

Source: Kenney's "Voiceover Pack (Fighter)", CC0 (https://kenney.nl/assets/voiceover-pack-fighter).
Each line is loudness-matched and stored as 16-bit mono WAV in an Elecbyte SND file.

    python3 tools/voiceforge.py <folder with the pack's .ogg files>

Sound numbers (group 0) are read by data/arena/arena.lua:
    0 choose your character (select screen)   1 prepare yourself (Versus screen)
    2 flawless victory (a perfect round)       3 arcade mode   4 story mode   5 survival mode
    6 sudden death                              7 you win      8 you lose
"""
import os, struct, subprocess, sys, tempfile

LINES = ["choose_your_character", "prepare_yourself", "flawless_victory", "arcade_mode", "story_mode",
         "survival_mode", "sudden_death", "you_win", "you_lose"]

def wav_of(path):
    with tempfile.NamedTemporaryFile(suffix=".wav") as t:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", "loudnorm=I=-14:TP=-1.0:LRA=7",
                        "-ac", "1", "-ar", "22050", "-sample_fmt", "s16", t.name], check=True)
        return open(t.name, "rb").read()

def write_snd(out, clips):
    head = bytearray(b"ElecbyteSnd\x00") + struct.pack("<4B", 1, 0, 1, 0)
    head += struct.pack("<II", len(clips), 512)
    head += b"QuantumAI Arena voice (Kenney CC0)".ljust(488, b"\x00")
    body = bytearray()
    off = 512
    for k, (g, n, wav) in enumerate(clips):
        nxt = off + 16 + len(wav) if k + 1 < len(clips) else 0
        body += struct.pack("<IIII", nxt, len(wav), g, n) + wav
        off += 16 + len(wav)
    open(out, "wb").write(bytes(head) + bytes(body))

if __name__ == "__main__":
    src = sys.argv[1]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    clips = [(0, i, wav_of(os.path.join(src, n + ".ogg"))) for i, n in enumerate(LINES)]
    out = os.path.join(root, "data", "arena", "voice.snd")
    write_snd(out, clips)
    print(out, os.path.getsize(out))
