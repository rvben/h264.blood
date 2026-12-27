"""Recompute the expected pixel hashes from the original Annex B clips with FFmpeg."""

import json
import re
import subprocess
from pathlib import Path


def fnv(data):
    value = 0xCBF29CE484222325
    for byte in data:
        value = (value ^ byte) * 0x100000001B3 & 0xFFFFFFFFFFFFFFFF
    return value


def reference(clip):
    # FFmpeg returns frames in display order. Sort by input packet position to
    # compare the decoder's output in decoding order, including B pictures.
    # Allow exact left cropping. Otherwise ffprobe can round the visible
    # width up for alignment, such as 36 instead of 28 in gaps.h264.
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-flags",
            "+unaligned",
            "-threads",
            "1",
            "-select_streams",
            "v:0",
            "-show_frames",
            "-show_entries",
            "frame=pkt_pos,width,height,pix_fmt",
            "-of",
            "json",
            clip,
        ],
        timeout=30,
    )
    frames = json.loads(result)["frames"]
    positions = [int(f["pkt_pos"]) for f in frames]
    if not positions or len(set(positions)) != len(positions):
        raise ValueError(f"{clip} needs a unique packet position for each frame")
    width, height = frames[0]["width"], frames[0]["height"]
    if any(
        (f["width"], f["height"], f["pix_fmt"]) != (width, height, "yuv420p")
        for f in frames
    ):
        raise ValueError(f"{clip} needs a fixed 8-bit 4:2:0 layout")
    pixels = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-flags",
            "+unaligned",
            "-threads",
            "1",
            "-i",
            clip,
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-threads",
            "1",
            "-",
        ],
        timeout=30,
    )
    size = width * height + 2 * ((width + 1) // 2) * ((height + 1) // 2)
    if len(pixels) != len(frames) * size:
        raise ValueError(f"{clip} has an unexpected decoded size")
    return [
        fnv(pixels[i * size : (i + 1) * size])
        for i in sorted(range(len(frames)), key=positions.__getitem__)
    ]


def main():
    root = Path(__file__).resolve().parents[1]
    source = (root / "clips_tests.blood").read_text()
    constants = dict(
        re.findall(r"const (\w+): \[u64; \d+\] = \[(.*?)\]", source, re.DOTALL)
    )
    cases = dict(re.findall(r'check_clip\("(\w+)", \d+, \d+, (\w+)\)', source))
    clips = sorted((root / "testdata").glob("*.h264"))
    if not clips or set(cases) != {p.stem for p in clips}:
        raise ValueError("Reference cases and clips must match")
    total = 0
    for clip in clips:
        expected = [
            int(x, 16) for x in re.findall(r"0x[0-9a-f]+", constants[cases[clip.stem]])
        ]
        actual = reference(clip)
        for i, (got, want) in enumerate(zip(actual, expected, strict=True)):
            if got != want:
                raise ValueError(
                    f"{clip.name} picture {i} has hash {got:#x}, expected {want:#x}"
                )
        total += len(actual)
        print(f"{clip.name}  {len(actual)} pictures")
    print(f"Matched {total} pictures in {len(clips)} clips")


if __name__ == "__main__":
    main()
