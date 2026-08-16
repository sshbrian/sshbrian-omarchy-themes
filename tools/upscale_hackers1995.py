#!/usr/bin/env python3
"""4x-AnimeSharp upscale, then Lanczos to 3840x2160.

Run with the ComfyUI venv (needs torch, spandrel, pillow):

  /home/neo/Projects/ai-workspace/ComfyUI/.venv/bin/python \\
    tools/upscale_hackers1995.py [src.jpg] [-o dest-4k.jpg]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from spandrel import ModelLoader

DEFAULT_SRC = Path(
    "/home/neo/.config/omarchy/themes/hackers-1995/backgrounds/KateLibbyWallpaper.jpg"
)
MODEL = Path("/home/neo/Projects/ai-workspace/models/upscale_models/4x-AnimeSharp.pth")
TARGET = (3840, 2160)
TILE = 512
OVERLAP = 32


def to_tensor(img: Image.Image, device: torch.device) -> torch.Tensor:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(device)


def to_image(t: torch.Tensor) -> Image.Image:
    t = t.detach().clamp(0, 1).squeeze(0).permute(1, 2, 0).cpu().numpy()
    return Image.fromarray((t * 255.0 + 0.5).astype(np.uint8), mode="RGB")


@torch.inference_mode()
def upscale_tiled(model, img: torch.Tensor, scale: int, tile: int, overlap: int) -> torch.Tensor:
    _, _, h, w = img.shape
    if h <= tile and w <= tile:
        return model(img)

    step = tile - overlap
    out_h, out_w = h * scale, w * scale
    acc = torch.zeros((1, 3, out_h, out_w), device=img.device, dtype=torch.float32)
    weight = torch.zeros_like(acc)

    ys = list(range(0, h - overlap, step))
    xs = list(range(0, w - overlap, step))
    if ys[-1] + tile < h:
        ys.append(h - tile)
    if xs[-1] + tile < w:
        xs.append(w - tile)
    ys = sorted(set(max(0, y) for y in ys))
    xs = sorted(set(max(0, x) for x in xs))

    # Hann-ish weights so overlaps blend
    wy = torch.hann_window(tile, periodic=False, device=img.device)
    wx = torch.hann_window(tile, periodic=False, device=img.device)
    window = (wy[:, None] * wx[None, :]).clamp_min(1e-4)

    total = len(ys) * len(xs)
    n = 0
    for y in ys:
        for x in xs:
            n += 1
            y2, x2 = min(y + tile, h), min(x + tile, w)
            y1, x1 = y2 - tile, x2 - tile
            crop = img[:, :, y1:y2, x1:x2]
            pred = model(crop)
            ph, pw = pred.shape[-2:]
            # window may need crop if tile was clipped (shouldn't after y1 adjust)
            wgt = window
            if ph != tile * scale or pw != tile * scale:
                wgt = torch.ones((ph, pw), device=img.device)
            else:
                wgt = torch.nn.functional.interpolate(
                    window[None, None], size=(ph, pw), mode="bilinear", align_corners=False
                )[0, 0]
            oy, ox = y1 * scale, x1 * scale
            acc[:, :, oy : oy + ph, ox : ox + pw] += pred * wgt
            weight[:, :, oy : oy + ph, ox : ox + pw] += wgt
            print(f"  tile {n}/{total} @ ({x1},{y1})", flush=True)

    return acc / weight.clamp_min(1e-6)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="4x-AnimeSharp upscale, then Lanczos to 4K")
    p.add_argument("src", nargs="?", type=Path, default=DEFAULT_SRC, help="source image")
    p.add_argument("-o", "--output", type=Path, help="4K JPEG path (default: <stem>-4k.jpg next to src)")
    p.add_argument("--keep-4x", action="store_true", help="also write the raw 4x JPEG next to the 4K file")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    src = args.src
    if not src.is_file():
        print(f"missing source: {src}", file=sys.stderr)
        return 1
    if not MODEL.is_file():
        print(f"missing model: {MODEL}", file=sys.stderr)
        return 1

    out_4k = args.output or src.with_name(f"{src.stem}-4k.jpg")
    out_4x = out_4k.with_name(f"{out_4k.stem.replace('-4k', '')}-4x.jpg")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device={device} src={src}", flush=True)

    src_img = Image.open(src)
    print(f"source size={src_img.size} mode={src_img.mode}", flush=True)

    print("loading 4x-AnimeSharp...", flush=True)
    model = ModelLoader().load_from_file(str(MODEL))
    model = model.eval().to(device)
    scale = int(getattr(model, "scale", 4))
    print(f"model scale={scale} architecture={getattr(model, 'architecture', '?')}", flush=True)

    t = to_tensor(src_img, device)
    print(f"upscaling {tuple(t.shape)} ...", flush=True)
    try:
        out = upscale_tiled(model, t, scale=scale, tile=TILE, overlap=OVERLAP)
    except torch.cuda.OutOfMemoryError:
        print("OOM at tile 512, retrying 256", flush=True)
        torch.cuda.empty_cache()
        out = upscale_tiled(model, t, scale=scale, tile=256, overlap=16)

    up = to_image(out)
    print(f"4x size={up.size}", flush=True)
    if args.keep_4x:
        up.save(out_4x, quality=95, subsampling=0, optimize=True)
        print(f"wrote {out_4x} ({out_4x.stat().st_size} bytes)", flush=True)

    four_k = up.resize(TARGET, Image.Resampling.LANCZOS)
    four_k.save(out_4k, quality=95, subsampling=0, optimize=True)
    print(f"wrote {out_4k} size={four_k.size} ({out_4k.stat().st_size} bytes)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
