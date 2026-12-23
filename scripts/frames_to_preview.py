#!/usr/bin/env python3
"""Turn a rendered PNG sequence into a looping GIF or a labelled contact sheet (needs Pillow).

    python frames_to_preview.py --frames out/frames --gif out/title.gif --width 480 --fps 12
    python frames_to_preview.py --frames out/frames --sheet out/sheet.png --columns 3
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GIF or contact sheet from a folder of PNG frames.")
    parser.add_argument("--frames", required=True, help="folder of PNG files, used in name order")
    parser.add_argument("--gif")
    parser.add_argument("--sheet")
    parser.add_argument("--width", type=int, default=480, help="width of each frame")
    parser.add_argument("--columns", type=int, default=3)
    parser.add_argument("--count", type=int, help="pick this many evenly spaced frames for the sheet")
    parser.add_argument("--labels", nargs="*", help="one label per sheet cell (default: file stem)")
    parser.add_argument("--fps", type=float, default=12.0)
    parser.add_argument("--hold", type=float, default=1.5, help="seconds to hold the last GIF frame")
    args = parser.parse_args(argv)
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        sys.exit("frames_to_preview: Pillow is required: python -m pip install pillow")
    if not (args.gif or args.sheet):
        parser.error("give --gif or --sheet")
    files = sorted(Path(args.frames).glob("*.png"))
    if not files:
        sys.exit(f"frames_to_preview: no PNG files in {args.frames}")

    def load(path):
        image = Image.open(path).convert("RGB")
        return image.resize((args.width, round(image.height * args.width / image.width)), Image.LANCZOS)

    if args.gif:
        images = [load(f) for f in files]
        durations = [round(1000 / args.fps)] * len(images)
        durations[-1] = round(args.hold * 1000)
        Path(args.gif).parent.mkdir(parents=True, exist_ok=True)
        images[0].save(args.gif, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=True)
        print(f"wrote {args.gif} ({len(images)} frames)")
    if args.sheet:
        chosen = files
        if args.count and args.count < len(files):
            chosen = [files[round(i * (len(files) - 1) / (args.count - 1))] for i in range(args.count)]
        images = [load(f) for f in chosen]
        labels = args.labels or [f.stem for f in chosen]
        cell_w, cell_h = images[0].size
        rows = -(-len(images) // args.columns)
        sheet = Image.new("RGB", (cell_w * args.columns, (cell_h + 20) * rows), (24, 24, 28))
        draw = ImageDraw.Draw(sheet)
        for i, image in enumerate(images):
            x, y = (i % args.columns) * cell_w, (i // args.columns) * (cell_h + 20)
            sheet.paste(image, (x, y + 20))
            draw.text((x + 6, y + 5), labels[i] if i < len(labels) else "", fill=(235, 235, 235))
        Path(args.sheet).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(args.sheet, optimize=True)
        print(f"wrote {args.sheet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
