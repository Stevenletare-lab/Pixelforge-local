"""Image pixelation engine.

Pipeline (see docs/ARCHITECTURE.md):
  load -> rotate/flip -> brightness/contrast/saturation -> target size
  -> downscale to pixel grid -> palette mapping (+ dithering) -> upscale (nearest)
  -> optional background color.

Images use ``process_image`` (palette derived from that image).
Video frames use ``process_frame`` with one palette shared by all frames.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Literal

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

from backend.app import config
from backend.app.engine.palettes import PALETTES

SUPPORTED_FORMATS = {"PNG", "JPEG", "WEBP", "BMP", "TIFF"}
DitherMode = Literal["none", "floyd", "bayer"]

# 4x4 Bayer threshold matrix (values 0..15).
_BAYER_4 = np.array(
    [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
    dtype=np.float32,
)
_BAYER_AMPLITUDE = 64.0  # max +/- RGB offset applied at intensity 1.0
_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


class ImageValidationError(ValueError):
    """Raised when an uploaded file is not a supported, safe image."""


@dataclass
class LoadedImage:
    image: Image.Image  # RGBA
    format: str
    original_size: tuple[int, int]


def load_image(data: bytes) -> LoadedImage:
    """Validate and decode image bytes. Checks real content, not just extension."""
    try:
        probe = Image.open(io.BytesIO(data))
        fmt = probe.format or ""
        probe.verify()
    except Exception as exc:  # Pillow raises several exception types
        raise ImageValidationError("File bukan gambar yang valid.") from exc

    if fmt not in SUPPORTED_FORMATS:
        raise ImageValidationError(f"Format {fmt or 'tidak dikenal'} tidak didukung.")

    img = Image.open(io.BytesIO(data))
    if img.width * img.height > config.MAX_IMAGE_PIXELS:
        raise ImageValidationError("Resolusi gambar terlalu besar.")

    img = ImageOps.exif_transpose(img)
    rgba = img.convert("RGBA")
    return LoadedImage(image=rgba, format=fmt, original_size=img.size)


def parse_hex(value: str) -> tuple[int, int, int]:
    match = _HEX_RE.match(value.strip())
    if not match:
        raise ValueError(f"Warna hex tidak valid: {value}")
    h = match.group(1)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def target_size(src: tuple[int, int], width: int | None, height: int | None) -> tuple[int, int]:
    """Output size. Missing dimension is derived from aspect ratio."""
    sw, sh = src
    if width and height:
        return width, height
    if width:
        return width, max(1, round(sh * width / sw))
    if height:
        return max(1, round(sw * height / sh)), height
    return sw, sh


def _transform(img: Image.Image, rotate: int, flip_h: bool, flip_v: bool) -> Image.Image:
    if rotate:
        # PIL rotates counter-clockwise; negate for clockwise rotation.
        img = img.rotate(-rotate, expand=True)
    if flip_h:
        img = ImageOps.mirror(img)
    if flip_v:
        img = ImageOps.flip(img)
    return img


def _adjust(img: Image.Image, brightness: float, contrast: float, saturation: float) -> Image.Image:
    alpha = img.getchannel("A")
    rgb = img.convert("RGB")
    if brightness != 1.0:
        rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    if contrast != 1.0:
        rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    if saturation != 1.0:
        rgb = ImageEnhance.Color(rgb).enhance(saturation)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def pixelate(img: Image.Image, block: int) -> Image.Image:
    """Blocky pixel effect at the same output size: downscale by block, then nearest upscale."""
    if block <= 1:
        return img
    w, h = img.size
    small = img.resize((max(1, round(w / block)), max(1, round(h / block))), Image.Resampling.BOX)
    return small.resize((w, h), Image.Resampling.NEAREST)


_KMEANS_SAMPLES = 6000
_KMEANS_ITERS = 12


def _kmeans_pp_init(pixels: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """k-means++ seeding: spreads starting centers so mid-tones get their own slot."""
    centers = [pixels[rng.integers(len(pixels))]]
    for _ in range(1, k):
        dist = np.min(((pixels[:, None, :] - np.array(centers)[None]) ** 2).sum(axis=2), axis=1)
        total = float(dist.sum())
        if total <= 0:
            centers.append(pixels[rng.integers(len(pixels))])
        else:
            centers.append(pixels[rng.choice(len(pixels), p=dist / total)])
    return np.array(centers, dtype=np.float32)


def extract_palette(rgb: Image.Image, colors: int) -> list[tuple[int, int, int]]:
    """Palette from the image using k-means on RGB samples.

    Median cut gave bright areas most of the slots, so similar skin and cream
    tones merged into white. k-means++ spreads centers across the color space.
    Seeded RNG keeps the result the same for the same image.
    """
    pixels = np.asarray(rgb, dtype=np.float32).reshape(-1, 3)
    if len(pixels) == 0:
        return [(0, 0, 0), (255, 255, 255)]
    rng = np.random.default_rng(0)
    if len(pixels) > _KMEANS_SAMPLES:
        pixels = pixels[rng.choice(len(pixels), _KMEANS_SAMPLES, replace=False)]

    unique = np.unique(pixels.astype(np.uint8), axis=0)
    if len(unique) <= colors:
        return [tuple(int(c) for c in row) for row in unique]

    centers = _kmeans_pp_init(pixels, colors, rng)
    for _ in range(_KMEANS_ITERS):
        dist = ((pixels[:, None, :] - centers[None]) ** 2).sum(axis=2)
        labels = dist.argmin(axis=1)
        for k in range(colors):
            members = pixels[labels == k]
            if len(members):
                centers[k] = members.mean(axis=0)
            else:  # empty cluster: move it to the worst-fitted pixel
                centers[k] = pixels[dist.min(axis=1).argmax()]

    result: list[tuple[int, int, int]] = []
    for row in np.clip(np.round(centers), 0, 255).astype(np.uint8):
        color = tuple(int(c) for c in row)
        if color not in result:
            result.append(color)
    return result


def _nearest(arr: np.ndarray, pal: np.ndarray) -> np.ndarray:
    """Map every pixel to its closest palette color (chunked to limit memory)."""
    flat = np.clip(arr, 0, 255).reshape(-1, 3)
    pal_f = pal.astype(np.float32)
    out = np.empty_like(flat, dtype=np.uint8)
    chunk = 65536
    for start in range(0, len(flat), chunk):
        part = flat[start:start + chunk]
        dist = ((part[:, None, :] - pal_f[None, :, :]) ** 2).sum(axis=2)
        out[start:start + chunk] = pal[dist.argmin(axis=1)]
    return out.reshape(arr.shape)


def _floyd_steinberg(rgb: Image.Image, pal: np.ndarray) -> Image.Image:
    flat = [0] * 768
    for i, color in enumerate(pal[:256]):
        flat[i * 3:i * 3 + 3] = [int(c) for c in color]
    palette_img = Image.new("P", (1, 1))
    palette_img.putpalette(flat)
    return rgb.quantize(palette=palette_img, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")


def apply_palette(rgb: Image.Image, pal: np.ndarray, dither: DitherMode, intensity: float) -> Image.Image:
    if dither == "floyd":
        return _floyd_steinberg(rgb, pal)
    arr = np.asarray(rgb, dtype=np.float32)
    if dither == "bayer" and intensity > 0:
        h, w = arr.shape[:2]
        tiles = np.tile(_BAYER_4, (h // 4 + 1, w // 4 + 1))[:h, :w]
        bias = ((tiles + 0.5) / 16.0 - 0.5) * intensity * _BAYER_AMPLITUDE
        arr = arr + bias[:, :, None]
    return Image.fromarray(_nearest(arr, pal), "RGB")


@dataclass
class ProcessOptions:
    pixel_size: int = 1
    width: int | None = None
    height: int | None = None
    colors: int = 16
    palette: str = "auto"
    custom_palette: list[str] | None = None
    dither: DitherMode = "none"
    dither_intensity: float = 1.0
    brightness: float = 1.0
    contrast: float = 1.0
    saturation: float = 1.0
    rotate: int = 0
    flip_h: bool = False
    flip_v: bool = False
    background: str | None = None


def resolve_palette(rgb: Image.Image, opts: ProcessOptions) -> np.ndarray:
    if opts.custom_palette:
        colors = [parse_hex(c) for c in opts.custom_palette]
    elif opts.palette == "auto":
        colors = extract_palette(rgb, opts.colors)
    elif opts.palette in PALETTES:
        colors = PALETTES[opts.palette]
    else:
        raise ValueError(f"Palet tidak dikenal: {opts.palette}")
    return np.array(colors, dtype=np.uint8)


def output_size(src: tuple[int, int], opts: ProcessOptions) -> tuple[int, int]:
    """Final output size for a source of ``src`` (accounts for rotation)."""
    w, h = src
    if opts.rotate in (90, 270):
        w, h = h, w
    return target_size((w, h), opts.width, opts.height)


def _grid(img: Image.Image, opts: ProcessOptions, max_side: int | None):
    """Transform, adjust and reduce to the pixel grid. Returns (grid_rgba, output_size)."""
    img = img.convert("RGBA")
    img = _transform(img, opts.rotate, opts.flip_h, opts.flip_v)
    img = _adjust(img, opts.brightness, opts.contrast, opts.saturation)

    tw, th = target_size(img.size, opts.width, opts.height)
    ratio = 1.0
    if max_side and max(tw, th) > max_side:
        ratio = max_side / max(tw, th)
        tw, th = max(1, round(tw * ratio)), max(1, round(th * ratio))
    block = max(1, round(opts.pixel_size * ratio))

    grid_size = (max(1, round(tw / block)), max(1, round(th / block)))
    grid = img.resize(grid_size, Image.Resampling.BOX)
    return grid, (tw, th)


def _render(grid: Image.Image, size: tuple[int, int], pal: np.ndarray, opts: ProcessOptions) -> Image.Image:
    alpha = grid.getchannel("A")
    rgb = grid.convert("RGB")
    mapped = apply_palette(rgb, pal, opts.dither, opts.dither_intensity)
    out = mapped.convert("RGBA")
    out.putalpha(alpha)
    out = out.resize(size, Image.Resampling.NEAREST)
    if opts.background:
        bg = Image.new("RGBA", size, parse_hex(opts.background) + (255,))
        out = Image.alpha_composite(bg, out)
    return out


def process_image(loaded: LoadedImage | Image.Image, opts: ProcessOptions,
                  max_side: int | None = None) -> Image.Image:
    """Full pipeline for one still image. Palette is derived from this image.
    If max_side is set, the output is scaled down (preview)."""
    img = loaded.image if isinstance(loaded, LoadedImage) else loaded.convert("RGBA")
    grid, size = _grid(img, opts, max_side)
    pal = resolve_palette(grid.convert("RGB"), opts)
    return _render(grid, size, pal, opts)


def palette_for_frames(frames: list[Image.Image], opts: ProcessOptions) -> np.ndarray:
    """One palette for a set of sampled video frames (same source size).
    Always computed at full export scale so preview and export share colors."""
    grids = [np.asarray(_grid(f, opts, None)[0].convert("RGB")) for f in frames]
    montage = Image.fromarray(np.vstack(grids), "RGB")
    return resolve_palette(montage, opts)


def process_frame(frame: Image.Image, opts: ProcessOptions, pal: np.ndarray,
                  max_side: int | None = None) -> Image.Image:
    """Render one video frame with a fixed palette (no per-frame palette changes)."""
    grid, size = _grid(frame.convert("RGBA"), opts, max_side)
    return _render(grid, size, pal, opts)
