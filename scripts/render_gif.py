#!/usr/bin/env python3
"""Render a README-safe animated GIF from the profile SVG."""
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVG = ROOT / "assets" / "fetch.svg"
GIF = ROOT / "assets" / "fetch.gif"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    tree = ET.parse(SVG)
    root = tree.getroot()
    parents = {child: parent for parent in root.iter() for child in parent}
    for node in list(root.iter()):
        if node.tag.rsplit("}", 1)[-1] in {"animate", "set"}:
            parents[node].remove(node)
            continue
        if node.get("opacity") == "0":
            node.set("opacity", "1")
        if node.tag == f"{{{NS}}}text":
            node.attrib.pop("clip-path", None)
    # The SVG cursor is replaced with a blinking cursor in the GIF frames.
    for node in list(root.iter()):
        if node.tag == f"{{{NS}}}rect" and node.get("width") == "8.4" and node.get("height") == "16":
            parent = parents.get(node)
            if parent is not None:
                parent.remove(node)
    prompt = [n for n in root.iter(f"{{{NS}}}text") if (n.text or "").startswith("jsah-mc@jsah-mc:~$ ")]
    if not prompt:
        raise SystemExit("Could not find the terminal prompt in fetch.svg")
    final_prompt = prompt[-1]
    cursor_x = float(final_prompt.get("x", "40")) + len(final_prompt.text) * 8.4
    baseline = float(final_prompt.get("y", "770"))
    cursor_y = baseline - 13

    static_svg = tmp / "profile.svg"
    base_png = tmp / "base.png"
    cursor_png = tmp / "cursor.png"
    tree.write(static_svg, encoding="utf-8", xml_declaration=True)
    subprocess.run(["rsvg-convert", "-o", str(base_png), str(static_svg)], check=True)
    subprocess.run([
        "convert", str(base_png), "-fill", "#c0caf5", "-draw",
        f"rectangle {cursor_x:.0f},{cursor_y:.0f} {cursor_x + 8:.0f},{cursor_y + 16:.0f}",
        str(cursor_png),
    ], check=True)
    subprocess.run([
        "convert", "-delay", "55", str(base_png), "-delay", "55", str(cursor_png),
        "-loop", "0", str(GIF),
    ], check=True)
print(f"wrote {GIF}")
