"""Generate placeholder monster GIF and tray icon using Pillow."""
import math
import os

from PIL import Image, ImageDraw

ASSETS = os.path.join(os.path.dirname(__file__), "assets")


def _draw_monster_frame(size: int, tick: int, state: str = "idle") -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    bounce = int(math.sin(tick * 0.4) * 6)
    cx, cy = size // 2, size // 2 + bounce

    if state == "idle":
        body_color = (100, 200, 120, 255)
        eye_color = (30, 30, 30, 255)
    elif state == "warning":
        body_color = (240, 180, 40, 255)
        eye_color = (200, 50, 50, 255)
    else:  # alert
        body_color = (220, 60, 60, 255)
        eye_color = (255, 255, 50, 255)

    r = size // 3
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=body_color)

    # Horns
    horn_w, horn_h = 10, 18
    d.polygon(
        [(cx - r + 10, cy - r + 4),
         (cx - r + 10 + horn_w, cy - r + 4),
         (cx - r + 10 + horn_w // 2, cy - r + 4 - horn_h)],
        fill=(180, 80, 180, 255),
    )
    d.polygon(
        [(cx + r - 20, cy - r + 4),
         (cx + r - 20 + horn_w, cy - r + 4),
         (cx + r - 20 + horn_w // 2, cy - r + 4 - horn_h)],
        fill=(180, 80, 180, 255),
    )

    # Eyes
    er = 10
    blink = tick % 20 == 0
    if blink:
        d.line([(cx - 22, cy - 8), (cx - 10, cy - 8)], fill=eye_color, width=3)
        d.line([(cx + 10, cy - 8), (cx + 22, cy - 8)], fill=eye_color, width=3)
    else:
        d.ellipse([cx - 22, cy - 18, cx - 10, cy - 8], fill=(255, 255, 255, 255))
        d.ellipse([cx + 10, cy - 18, cx + 22, cy - 8], fill=(255, 255, 255, 255))
        d.ellipse([cx - 19, cy - 16, cx - 13, cy - 10], fill=eye_color)
        d.ellipse([cx + 13, cy - 16, cx + 19, cy - 10], fill=eye_color)

    # Mouth — wider / more alarmed for warning/alert
    if state == "idle":
        d.arc([cx - 16, cy + 4, cx + 16, cy + 18], start=0, end=180, fill=(30, 30, 30, 255), width=3)
    else:
        d.ellipse([cx - 16, cy + 2, cx + 16, cy + 18], fill=(30, 30, 30, 255))
        d.ellipse([cx - 10, cy + 6, cx + 10, cy + 14], fill=body_color)

    return img


def make_monster_gif(path: str, size: int = 200, n_frames: int = 24) -> None:
    frames = [_draw_monster_frame(size, i) for i in range(n_frames)]
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        loop=0,
        duration=80,
        format="GIF",
    )
    print(f"Saved {path}")


def make_tray_icon(path: str, size: int = 22) -> None:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = size // 2 - 2
    cx, cy = size // 2, size // 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 220))
    d.ellipse([cx - 5, cy - 5, cx - 1, cy - 1], fill=(255, 255, 255, 255))
    d.ellipse([cx + 1, cy - 5, cx + 5, cy - 1], fill=(255, 255, 255, 255))
    d.arc([cx - 5, cy + 1, cx + 5, cy + 6], start=0, end=180, fill=(255, 255, 255, 220), width=2)
    img.save(path, format="PNG")
    print(f"Saved {path}")


if __name__ == "__main__":
    os.makedirs(os.path.join(ASSETS, "images"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "sounds"), exist_ok=True)
    make_monster_gif(os.path.join(ASSETS, "images", "monster.gif"))
    make_tray_icon(os.path.join(ASSETS, "images", "tray_icon.png"))
    print("Done. Replace assets/images/monster.gif and tray_icon.png with real art when ready.")
