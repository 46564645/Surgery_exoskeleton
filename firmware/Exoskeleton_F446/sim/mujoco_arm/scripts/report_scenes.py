#!/usr/bin/env python3
"""Report screenshots: key poses of the built model, rendered headless.

Same scene and camera conventions as ``plot_scene.py``; MyoSim's room (floor,
wall, poster, sofa) is hidden so the exoskeleton, the arm and the table are
readable. Two labelled contact sheets are written for the report:

  09_poses.png         hanging arm, elbow 90, P1, P4, P5, exoskeleton alone
  10_details.png       shoulder and elbow close-ups, stand and clamp from behind
  11_burst_frames.png  the two burst motions at their start and peak
  12_muscles.png       the 63 MyoArm muscles (tendon paths) at P4

Usage (from firmware/Exoskeleton_F446):
    build\\sim-venv\\Scripts\\python.exe sim\\mujoco_arm\\scripts\\report_scenes.py
    ... --out build\\sim\\scene
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import mujoco
from PIL import Image, ImageDraw, ImageFont

SCRIPTS = Path(__file__).resolve().parent
SIM_ROOT = SCRIPTS.parent
sys.path.insert(0, str(SIM_ROOT / "model"))
sys.path.insert(0, str(SCRIPTS))
import build_model as bm  # noqa: E402
import plot_scene as ps  # noqa: E402

OUT_DIR = SIM_ROOT / "docs" / "figures"
VIEWS = {name: (azimuth, elevation) for name, azimuth, elevation in ps.VIEWS}

GUTTER = 14
LABEL_H = 30
PANEL = (620, 482)


def frames(info) -> tuple[tuple, tuple, tuple]:
    """(label, pose, view, lookat, distance, hide) for each sheet."""
    shoulder = tuple(info["exo_shoulder_world"])
    elbow = tuple(info["exo_elbow_world"])
    full = (-0.24, 0.03, 1.25)
    arm = (-0.24, 0.02, 1.15)
    poses = (
        ("hanging  0/0", (0, 0), "oblique", full, 1.5, "none"),
        ("elbow 90 hanging  0/90", (0, 90), "right", arm, 1.6, "none"),
        ("P1  20/100", (20, 100), "oblique", arm, 1.6, "none"),
        ("P4  30/110", (30, 110), "oblique", arm, 1.6, "none"),
        ("P5  60/70", (60, 70), "oblique", arm, 1.6, "none"),
        ("exoskeleton only (P4)", (30, 110), "oblique", arm, 1.6, "human"),
    )
    details = (
        ("shoulder joint + strap", (30, 110), (45, -15), shoulder, 0.9, "none"),
        ("elbow joint", (30, 110), (45, -15), elbow, 0.85, "none"),
        ("stand and clamp, from behind", (30, 110), (270, -10), (-0.25, 0.10, 1.25), 1.6, "none"),
    )
    bursts = (
        ("G1 start  elbow 100", (20, 100), "oblique", arm, 1.6, "none"),
        ("G2 start  shoulder 5", (5, 90), "right", arm, 1.6, "none"),
        ("G2 peak  shoulder 45", (45, 90), "right", arm, 1.6, "none"),
    )
    muscles = (
        ("63 muscles at P4 (oblique)", (30, 110), "oblique", arm, 1.6, "none"),
        ("63 muscles at P4 (side)", (30, 110), "right", arm, 1.6, "none"),
    )
    return poses, details, bursts, muscles


def hide_room(model: mujoco.MjModel) -> None:
    """MyoSim ships a room; the report needs the device, not the furniture."""
    for gid in range(model.ngeom):
        if model.body(int(model.geom_bodyid[gid])).name == "world":
            model.geom_rgba[gid, 3] = 0.0


def font(size: int = 20):
    for name in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(model, data, renderer, frame, scene_option=None) -> Image.Image:
    _, (shoulder, elbow), view, lookat, distance, hidden = frame
    ps.set_pose(model, data, shoulder, elbow)
    azimuth, elevation = VIEWS[view] if isinstance(view, str) else view
    cam = mujoco.MjvCamera()
    cam.lookat[:] = lookat
    cam.distance = distance
    cam.azimuth, cam.elevation = azimuth, elevation
    renderer.update_scene(data, cam, scene_option)
    return Image.fromarray(renderer.render())


def sheet(images, out_path: Path, cols: int = 3) -> None:
    rows = math.ceil(len(images) / cols)
    width = cols * PANEL[0] + (cols + 1) * GUTTER
    height = rows * (PANEL[1] + LABEL_H) + (rows + 1) * GUTTER
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    text_font = font()
    for index, (label, image) in enumerate(images):
        row, column = divmod(index, cols)
        x = GUTTER + column * (PANEL[0] + GUTTER)
        y = GUTTER + row * (PANEL[1] + LABEL_H + GUTTER)
        draw.text((x + 2, y + 4), label, fill=(45, 45, 45, 255), font=text_font)
        canvas.alpha_composite(image.convert("RGBA").resize(PANEL, Image.LANCZOS),
                               (x, y + LABEL_H))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    print(f"  wrote {out_path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(OUT_DIR))
    parser.add_argument("--width", type=int, default=900)
    parser.add_argument("--height", type=int, default=700)
    args = parser.parse_args()

    model, info = bm.build(write=False)
    data = mujoco.MjData(model)
    hide_room(model)
    base_alpha = model.geom_rgba[:, 3].copy()
    renderer = mujoco.Renderer(model, args.height, args.width)
    out = Path(args.out)
    poses, details, bursts, muscles = frames(info)
    print(f"model nq={model.nq} nbody={model.nbody}, "
          f"{len(poses) + len(details) + len(bursts) + len(muscles)} frames")

    for name, group in (("09_poses.png", poses), ("10_details.png", details),
                        ("11_burst_frames.png", bursts)):
        images = []
        for frame in group:
            model.geom_rgba[:, 3] = base_alpha
            if frame[5] != "none":
                ps.hide(model, frame[5])
            images.append((frame[0], render(model, data, renderer, frame)))
        sheet(images, out / name)

    # Muscle view: MyoArm's muscles are tendon paths with no geometry, so they
    # only appear when the model keeps its actuators and tendons and the tendon
    # flag is on. The colour is MuJoCo's fixed tendon colour, not activation.
    renderer.close()
    muscle_model, _ = bm.build(write=False, keep_muscles=True)
    hide_room(muscle_model)
    muscle_data = mujoco.MjData(muscle_model)
    renderer = mujoco.Renderer(muscle_model, args.height, args.width)
    option = mujoco.MjvOption()
    option.flags[mujoco.mjtVisFlag.mjVIS_TENDON] = 1
    images = [(frame[0], render(muscle_model, muscle_data, renderer, frame, option))
              for frame in muscles]
    sheet(images, out / "12_muscles.png", cols=2)
    renderer.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
