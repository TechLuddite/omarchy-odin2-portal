#!/usr/bin/env python3
"""Create original, nonprivate app fixtures; needs Pillow, fontconfig and FFmpeg."""
import argparse
import gzip
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    text = "ODIN PORTAL APP CHECK\nNative ARM applications\nDocument save and reopen 12345\n"
    (directory / "document.txt").write_text(text)
    image = Image.new("RGB", (1280, 720), "white")
    draw = ImageDraw.Draw(image)
    font_path = subprocess.check_output(["fc-match", "-f", "%{file}", "sans"], text=True)
    font = ImageFont.truetype(font_path, 42)
    draw.multiline_text((60, 60), text, font=font, fill="black", spacing=24)
    for i, color in enumerate(["#de4545", "#38a169", "#3182ce", "#d69e2e"]):
        draw.rectangle((60 + i * 290, 380, 310 + i * 290, 630), fill=color)
    image.save(directory / "image.png")

    # Small two-page PDF with selectable text; no external PDF library needed.
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for page in (1, 2):
        stream = f"BT /F1 22 Tf 60 700 Td (ODIN PORTAL APP CHECK - page {page}) Tj 0 -45 Td (Native ARM PDF zoom and scroll fixture) Tj ET".encode()
        objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
    start = len(pdf)
    pdf += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    (directory / "document.pdf").write_bytes(pdf)
    xopp = b'''<?xml version="1.0" standalone="no"?>
<xournal creator="Odin app fixture" fileversion="4">
<title>Original synthetic application test</title>
<page width="595.28" height="841.89"><background type="solid" color="#ffffffff" style="lined"/>
<layer><text font="Sans" size="24" x="55" y="70" color="#000000ff">ODIN PORTAL APP CHECK</text>
<stroke tool="pen" color="#3182ceff" width="4.00">60 160 150 190 260 145 380 210</stroke>
</layer></page></xournal>'''
    with gzip.open(directory / "annotation.xopp", "wb") as output:
        output.write(xopp)
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
        "testsrc2=size=1280x720:rate=30", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", "-threads", "2",
        "-c:a", "aac", "-pix_fmt", "yuv420p", str(directory / "clip.mp4"),
    ], check=True)
    print(directory)


if __name__ == "__main__":
    main()
