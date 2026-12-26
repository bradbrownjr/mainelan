#!/usr/bin/env python3
"""Write the radio's arrangement of "Simple Gifts" to games/stradio/downeast/simple_gifts.mid.

Elder Joseph Brackett wrote the tune at the Shaker village in Alfred, Maine, in 1848:
https://en.wikipedia.org/wiki/Simple_Gifts
The notes were checked against https://thesession.org/tunes/8033. The arrangement is original.
MIDI file format: https://midi.org/standard-midi-files-specification
"""
from pathlib import Path
import re
import struct

# ABC notation in C, one group per bar: https://abcnotation.com/wiki/abc:standard:v2.1
TUNE = """c2cd ecef|g2gg e2dc|d2d2 d2d2|dedB G2G2|cBcd e2dd|e2f2 g3g|d2de d2cc|d2cB c4|
g4 e3d|efed c3d|e2ef g2e2|d2de d3G|c4 c3d|e2ef g2gg|d2d2 e2ed|c2c2 c4"""
CHORDS = "C C|C Am|G G|G G|C C|C C|G C|G C|C C|C C|C C|G G|C C|C C|G C|C C"  # Two in each bar.
STEP = 240  # Ticks in an eighth note.
UP = 5  # Play it in F.
SCALE = {"G": 67, "B": 71, "c": 72, "d": 74, "e": 76, "f": 77, "g": 79}
NOTES = {"C": (48, 52, 55), "Am": (45, 48, 52), "G": (43, 47, 50)}


def tune(start, channel, loud, shift=0):
    out, at = [], start
    for letter, length in re.findall(r"([A-Ga-g])(\d?)", TUNE):
        length = int(length or 1) * STEP
        out.append((at, length * 9 // 10, channel, SCALE[letter] + UP + shift, loud))
        at += length
    return out


def chords(start, harp, bass, loud):
    out = []
    for n, name in enumerate(CHORDS.replace("|", " ").split()):
        at = start + n * 4 * STEP
        low, middle, high = (note + UP for note in NOTES[name])
        out.append((at, 4 * STEP - 20, bass, low - 12, loud))
        for step, note in enumerate((low + 12, high + 12, middle + 24, high + 12)):
            out.append((at + step * STEP, STEP * 2, harp, note, loud - 14))
    return out


def number(value):
    """A MIDI variable-length number."""
    out = bytes([value & 127])
    while value := value >> 7:
        out = bytes([value & 127 | 128]) + out
    return out


def song():
    verse = 16 * 8 * STEP
    notes = tune(0, 0, 84) + chords(0, 3, 4, 62)  # A flute with a harp and cello.
    notes += tune(verse, 1, 80) + tune(verse, 2, 58, -12) + chords(verse, 3, 4, 68)  # An oboe over strings.
    notes += tune(2 * verse, 0, 90) + tune(2 * verse, 2, 70) + tune(2 * verse, 1, 62, -12) + chords(2 * verse, 3, 4, 74)
    end = 3 * verse
    notes += [(end, 8 * STEP, channel, note + UP, 60) for channel, note in ((0, 72), (2, 64), (3, 55), (4, 36))]
    # At the same moment, end notes before starting new ones.
    events = [(0, 0, bytes([0xC0 | channel, program])) for channel, program in enumerate((73, 68, 48, 46, 42))]
    for at, length, channel, note, loud in notes:
        events += [(at, 2, bytes([0x90 | channel, note, loud])), (at + length, 1, bytes([0x80 | channel, note, 0]))]
    track, last = b"\0\xff\x51\x03" + (60_000_000 // 92).to_bytes(3, "big"), 0
    for at, _, event in sorted(events):
        track, last = track + number(at - last) + event, at
    track += number(4 * STEP) + b"\xff\x2f\0"
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, STEP * 2) + b"MTrk" + struct.pack(">I", len(track)) + track


if __name__ == "__main__":
    Path(__file__).with_name("games").joinpath("stradio/downeast/simple_gifts.mid").write_bytes(song())
