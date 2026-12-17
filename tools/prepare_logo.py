"""Prepare the Typlore V9 logo assets from the supplied source image."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"F:\db1179b4bb086133d5629b61dd99a032.jpg")
ASSETS = ROOT / "assets"


def build() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    image = Image.open(SOURCE).convert("RGB")
    array = np.asarray(image).astype(np.int16)
    chroma = array.max(axis=2) - array.min(axis=2)
    alpha = np.clip((chroma - 8) * 4, 0, 255).astype(np.uint8)
    rgba = np.dstack([array.astype(np.uint8), alpha])
    logo = Image.fromarray(rgba, "RGBA")

    visible = logo.getchannel("A").point(lambda value: 255 if value > 20 else 0)
    bbox = visible.getbbox()
    if bbox is None:
        raise RuntimeError("未在源图中识别到品牌标志")
    logo = logo.crop(bbox)

    side = max(logo.width, logo.height)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(logo, ((side - logo.width) // 2, (side - logo.height) // 2))

    png = canvas.resize((512, 512), Image.Resampling.LANCZOS)
    png.save(ASSETS / "typlore_logo.png")
    canvas.resize((64, 64), Image.Resampling.LANCZOS).save(
        ASSETS / "typlore_logo_64.png"
    )

    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    canvas.save(ASSETS / "typlore_logo.ico", format="ICO", sizes=sizes)

    print(ASSETS / "typlore_logo.png")
    print(ASSETS / "typlore_logo.ico")


if __name__ == "__main__":
    build()
