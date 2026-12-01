"""
Visual QA Verification Script for Pixel Science Reels.
Extracts a 6-panel contact sheet at key narrative beats so the agent/creator
can inspect leader lines, HUD alignment, swelling, macrophages, lymph drainage, and ending.
"""
import argparse
import json
import subprocess
from pathlib import Path
from PIL import Image


def run_qa(project_dir: Path) -> Path:
    sb = json.loads((project_dir / "storyboard.json").read_text(encoding="utf-8"))
    slug = sb.get("slug", project_dir.name)
    mp4 = project_dir / f"output_{slug}.mp4"
    if not mp4.exists():
        raise FileNotFoundError(f"Rendered video not found: {mp4}")

    out_dir = project_dir / "build" / "qa"
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [1.8, 7.6, 11.4, 17.5, 22.3, 26.6]
    panels = []
    for i, t in enumerate(times, 1):
        p = out_dir / f"panel_{i}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(mp4), "-vframes", "1", str(p)],
            capture_output=True,
            check=True,
        )
        panels.append(Image.open(p).resize((360, 640), Image.Resampling.NEAREST))

    strip = Image.new("RGB", (360 * len(panels), 640))
    for i, im in enumerate(panels):
        strip.paste(im, (i * 360, 0))
    sheet_path = project_dir / "build" / "contact_sheet.png"
    strip.save(sheet_path)
    print(f"QA contact sheet saved: {sheet_path}")
    return sheet_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract 6-panel QA contact sheet")
    parser.add_argument("--project", required=True, help="Project directory")
    args = parser.parse_args()
    run_qa(Path(args.project).resolve())
