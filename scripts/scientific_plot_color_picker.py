#!/usr/bin/env python3
"""
Choose scientific plotting colors from reference papers or built-in palettes.

The script can:
- sample colors from PDF pages with PyMuPDF
- return distinct, same-hue, sequential, or diverging palettes
- apply opacity based on a transparency level
- write JSON/CSV outputs and a PNG swatch preview
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import colorsys

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Pillow is required: python3 -m pip install pillow") from exc

try:
    from sklearn.cluster import MiniBatchKMeans
except ImportError:  # pragma: no cover
    MiniBatchKMeans = None

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


DEFAULT_PAPERS_DIR = Path(
    "/Users/cherry/Library/CloudStorage/OneDrive-\u4e2a\u4eba/00.Cherry/01.BGIwork/"
    "03.\u534e\u5927\u5b66\u4e60/\u534e\u5927\u65b0\u751f\u96c6\u8bad/2024\u5e74\u6625\u5b63\u65b0\u751f\u96c6\u8bad/"
    "\u6587\u732e\u9605\u8bfb\uff08\u85cf\u7ecf\u7814\u4e60\uff09/8.\u7cbe\u51c6\u80b2\u79cd\u4f53\u7cfb"
)


BUILT_IN_PALETTES = {
    "okabe_ito": [
        "#0072B2",
        "#D55E00",
        "#009E73",
        "#CC79A7",
        "#E69F00",
        "#56B4E9",
        "#F0E442",
        "#000000",
    ],
    "tableau": [
        "#4E79A7",
        "#F28E2B",
        "#59A14F",
        "#E15759",
        "#76B7B2",
        "#EDC948",
        "#B07AA1",
        "#FF9DA7",
        "#9C755F",
        "#BAB0AC",
    ],
    "nature_muted": [
        "#2F6B9A",
        "#D9822B",
        "#4C956C",
        "#B53D3A",
        "#6C5B7B",
        "#2A9D8F",
        "#E9C46A",
        "#8D99AE",
    ],
}


@dataclass(frozen=True)
class ColorCandidate:
    rgb: tuple[int, int, int]
    weight: float = 1.0
    source: str = "paper"

    @property
    def hex(self) -> str:
        return rgb_to_hex(self.rgb)

    @property
    def hls(self) -> tuple[float, float, float]:
        r, g, b = (v / 255 for v in self.rgb)
        return colorsys.rgb_to_hls(r, g, b)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {value!r}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def clamp_channel(value: float) -> int:
    return max(0, min(255, int(round(value))))


def hls_to_rgb(hue: float, lightness: float, saturation: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hls_to_rgb(hue % 1.0, lightness, saturation)
    return (clamp_channel(r * 255), clamp_channel(g * 255), clamp_channel(b * 255))


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    channels = []
    for channel in rgb:
        value = channel / 255
        channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.6761 * channels[1] + 0.0722 * channels[2]


def is_plot_color(rgb: tuple[int, int, int]) -> bool:
    r, g, b = (v / 255 for v in rgb)
    h, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    if lightness > 0.86 or lightness < 0.12:
        return False
    if saturation < 0.18:
        return False
    if max(rgb) - min(rgb) < 28:
        return False
    return True


def sample_pdf_pixels(pdf_path: Path, pages_per_pdf: int, zoom: float, max_pixels: int) -> list[tuple[int, int, int]]:
    if fitz is None:
        return []

    pixels: list[tuple[int, int, int]] = []
    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        print(f"Warning: cannot open {pdf_path}: {exc}", file=sys.stderr)
        return []

    with doc:
        page_count = min(len(doc), pages_per_pdf)
        for page_index in range(page_count):
            try:
                pix = doc[page_index].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            except Exception as exc:
                print(f"Warning: cannot render {pdf_path.name} page {page_index + 1}: {exc}", file=sys.stderr)
                continue
            image.thumbnail((900, 900))
            page_pixels = list(image.getdata())
            if not page_pixels:
                continue
            stride = max(1, len(page_pixels) // max_pixels)
            pixels.extend(pixel for pixel in page_pixels[::stride] if is_plot_color(pixel))
    return pixels


def collect_paper_colors(
    papers_dir: Path,
    pages_per_pdf: int,
    pdf_limit: int,
    clusters: int,
    max_pixels_per_page: int,
    seed: int,
) -> list[ColorCandidate]:
    pdfs = sorted(papers_dir.glob("*.pdf"))[:pdf_limit]
    if not pdfs:
        return []

    pixels: list[tuple[int, int, int]] = []
    for pdf_path in pdfs:
        pixels.extend(sample_pdf_pixels(pdf_path, pages_per_pdf, zoom=1.2, max_pixels=max_pixels_per_page))

    if len(pixels) < 20:
        return []

    random.Random(seed).shuffle(pixels)
    pixels = pixels[: min(len(pixels), 60000)]

    if MiniBatchKMeans is None:
        return frequency_candidates(pixels, clusters)

    cluster_count = max(3, min(clusters, len(pixels)))
    if np is None:
        return frequency_candidates(pixels, clusters)

    pixel_array = np.asarray(pixels, dtype=np.float32)
    model = MiniBatchKMeans(n_clusters=cluster_count, random_state=seed, batch_size=4096, n_init=3)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        labels = model.fit_predict(pixel_array)
    counts = [0] * cluster_count
    for label in labels:
        counts[int(label)] += 1

    candidates: list[ColorCandidate] = []
    for center, count in zip(model.cluster_centers_, counts):
        rgb = tuple(clamp_channel(v) for v in center)
        if is_plot_color(rgb):
            candidates.append(ColorCandidate(rgb=rgb, weight=count / len(pixels), source="paper"))

    return sorted(dedupe_candidates(candidates), key=lambda item: item.weight, reverse=True)


def frequency_candidates(pixels: list[tuple[int, int, int]], limit: int) -> list[ColorCandidate]:
    buckets: dict[tuple[int, int, int], int] = {}
    for rgb in pixels:
        bucket = tuple((channel // 16) * 16 + 8 for channel in rgb)
        buckets[bucket] = buckets.get(bucket, 0) + 1
    total = sum(buckets.values()) or 1
    candidates = [
        ColorCandidate(rgb=bucket, weight=count / total, source="paper")
        for bucket, count in sorted(buckets.items(), key=lambda item: item[1], reverse=True)
        if is_plot_color(bucket)
    ]
    return dedupe_candidates(candidates[: limit * 3])[:limit]


def dedupe_candidates(candidates: Iterable[ColorCandidate], min_distance: float = 18.0) -> list[ColorCandidate]:
    kept: list[ColorCandidate] = []
    for candidate in candidates:
        if all(rgb_distance(candidate.rgb, existing.rgb) >= min_distance for existing in kept):
            kept.append(candidate)
    return kept


def rgb_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def lab_distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(rgb_to_lab(a), rgb_to_lab(b))))


def rgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    def pivot_rgb(value: float) -> float:
        value /= 255
        return value ** 2.4 if value > 0.04045 else value / 12.92

    r, g, b = (pivot_rgb(v) for v in rgb)
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505

    def pivot_xyz(value: float) -> float:
        return value ** (1 / 3) if value > 0.008856 else 7.787 * value + 16 / 116

    x = pivot_xyz(x / 0.95047)
    y = pivot_xyz(y / 1.00000)
    z = pivot_xyz(z / 1.08883)
    return (116 * y - 16, 500 * (x - y), 200 * (y - z))


def built_in_candidates() -> list[ColorCandidate]:
    candidates = []
    for palette_name, colors in BUILT_IN_PALETTES.items():
        for color in colors:
            candidates.append(ColorCandidate(hex_to_rgb(color), weight=0.1, source=palette_name))
    return dedupe_candidates(candidates, min_distance=12.0)


def choose_distinct(candidates: list[ColorCandidate], n: int) -> list[ColorCandidate]:
    if not candidates:
        candidates = built_in_candidates()
    selected = [max(candidates, key=lambda item: item.weight)]
    remaining = [item for item in candidates if item != selected[0]]

    while remaining and len(selected) < n:
        next_color = max(
            remaining,
            key=lambda item: min(lab_distance(item.rgb, chosen.rgb) for chosen in selected) + 20 * item.weight,
        )
        selected.append(next_color)
        remaining.remove(next_color)

    if len(selected) < n:
        selected.extend(generate_distinct(n - len(selected), selected))
    return selected[:n]


def generate_distinct(n: int, existing: list[ColorCandidate] | None = None) -> list[ColorCandidate]:
    existing = existing or []
    generated: list[ColorCandidate] = []
    hue = 0.08
    step = 0.61803398875
    for _ in range(n * 4):
        rgb = hls_to_rgb(hue, 0.50, 0.70)
        hue = (hue + step) % 1.0
        candidate = ColorCandidate(rgb, weight=0.05, source="generated")
        all_prior = existing + generated
        if not all_prior or min(lab_distance(candidate.rgb, item.rgb) for item in all_prior) > 28:
            generated.append(candidate)
        if len(generated) == n:
            break
    return generated[:n]


def circular_hue_distance(a: float, b: float) -> float:
    diff = abs(a - b) % 1.0
    return min(diff, 1.0 - diff)


def parse_hue(value: str | None, candidates: list[ColorCandidate]) -> float:
    named = {
        "blue": 210 / 360,
        "green": 145 / 360,
        "teal": 180 / 360,
        "red": 8 / 360,
        "orange": 30 / 360,
        "purple": 275 / 360,
        "pink": 330 / 360,
        "yellow": 52 / 360,
    }
    if value:
        key = value.strip().lower()
        if key in named:
            return named[key]
        try:
            return (float(key) % 360) / 360
        except ValueError as exc:
            raise SystemExit(f"Unknown hue {value!r}; use a name or degree 0-360") from exc

    if candidates:
        return max(candidates, key=lambda item: item.weight).hls[0]
    return named["blue"]


def choose_same_hue(candidates: list[ColorCandidate], n: int, hue: float) -> list[ColorCandidate]:
    nearby = sorted(
        candidates,
        key=lambda item: (circular_hue_distance(item.hls[0], hue), -item.weight),
    )
    selected: list[ColorCandidate] = []
    for candidate in nearby:
        if circular_hue_distance(candidate.hls[0], hue) <= 0.12:
            if all(abs(candidate.hls[1] - item.hls[1]) > 0.08 for item in selected):
                selected.append(candidate)
        if len(selected) == n:
            break

    if len(selected) < n:
        selected.extend(generate_same_hue(n - len(selected), hue, selected))
    return selected[:n]


def generate_same_hue(
    n: int, hue: float, existing: list[ColorCandidate] | None = None
) -> list[ColorCandidate]:
    existing = existing or []
    lightness_values = evenly_spaced_values(n + len(existing), 0.30, 0.78)
    used_lightness = {round(item.hls[1], 2) for item in existing}
    generated = []
    for lightness in lightness_values:
        if round(lightness, 2) in used_lightness:
            continue
        saturation = 0.68 if lightness < 0.65 else 0.58
        generated.append(ColorCandidate(hls_to_rgb(hue, lightness, saturation), weight=0.05, source="generated"))
        if len(generated) == n:
            break
    return generated


def choose_sequential(n: int, hue: float) -> list[ColorCandidate]:
    return [
        ColorCandidate(hls_to_rgb(hue, lightness, 0.62), weight=0.05, source="generated")
        for lightness in evenly_spaced_values(n, 0.82, 0.28)
    ]


def choose_diverging(n: int, hue: float) -> list[ColorCandidate]:
    opposite = (hue + 0.5) % 1.0
    left_count = n // 2
    right_count = n // 2
    middle = n % 2
    colors: list[ColorCandidate] = []
    colors.extend(
        ColorCandidate(hls_to_rgb(hue, lightness, 0.66), weight=0.05, source="generated")
        for lightness in evenly_spaced_values(left_count, 0.32, 0.70)
    )
    if middle:
        colors.append(ColorCandidate((238, 238, 238), weight=0.05, source="generated"))
    colors.extend(
        ColorCandidate(hls_to_rgb(opposite, lightness, 0.66), weight=0.05, source="generated")
        for lightness in evenly_spaced_values(right_count, 0.70, 0.32)
    )
    return colors[:n]


def evenly_spaced_values(n: int, start: float, end: float) -> list[float]:
    if n <= 0:
        return []
    if n == 1:
        return [(start + end) / 2]
    return [start + (end - start) * index / (n - 1) for index in range(n)]


def transparency_to_alpha(value: str) -> float:
    levels = {
        "high": 0.35,
        "medium": 0.65,
        "low": 0.90,
        "none": 1.00,
    }
    key = value.strip().lower()
    if key in levels:
        return levels[key]
    try:
        alpha = float(key)
    except ValueError as exc:
        raise SystemExit("--transparency must be high, medium, low, none, or a numeric alpha") from exc
    if not 0 <= alpha <= 1:
        raise SystemExit("Numeric alpha must be between 0 and 1")
    return alpha


def format_rgba(rgb: tuple[int, int, int], alpha: float) -> str:
    return "rgba({}, {}, {}, {:.2f})".format(*rgb, alpha)


def write_json(path: Path, colors: list[ColorCandidate], alpha: float, args: argparse.Namespace) -> None:
    payload = {
        "mode": args.mode,
        "n": args.n,
        "alpha": alpha,
        "colors": [
            {
                "hex": color.hex,
                "rgb": color.rgb,
                "rgba": format_rgba(color.rgb, alpha),
                "source": color.source,
                "weight": round(color.weight, 4),
            }
            for color in colors
        ],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_csv(path: Path, colors: list[ColorCandidate], alpha: float) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index", "hex", "r", "g", "b", "alpha", "rgba", "source", "weight"])
        for index, color in enumerate(colors, start=1):
            writer.writerow(
                [
                    index,
                    color.hex,
                    *color.rgb,
                    f"{alpha:.2f}",
                    format_rgba(color.rgb, alpha),
                    color.source,
                    f"{color.weight:.4f}",
                ]
            )


def draw_preview(path: Path, colors: list[ColorCandidate], alpha: float) -> None:
    swatch_width = 150
    swatch_height = 96
    label_height = 44
    width = max(1, len(colors)) * swatch_width
    height = swatch_height + label_height
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    for index, color in enumerate(colors):
        x0 = index * swatch_width
        overlay = Image.new("RGBA", (swatch_width, swatch_height), (*color.rgb, int(alpha * 255)))
        base = Image.new("RGB", (swatch_width, swatch_height), "white")
        base.paste(overlay, (0, 0), overlay)
        image.paste(base, (x0, 0))
        text_color = "black" if relative_luminance(color.rgb) > 0.45 or alpha < 0.55 else "white"
        draw.text((x0 + 8, 12), str(index + 1), fill=text_color, font=font)
        draw.text((x0 + 8, swatch_height + 8), color.hex, fill="black", font=font)
        draw.text((x0 + 8, swatch_height + 24), f"a={alpha:.2f}", fill="black", font=font)

    image.save(path)


def print_palette(colors: list[ColorCandidate], alpha: float) -> None:
    print("Palette")
    for index, color in enumerate(colors, start=1):
        print(
            f"{index:02d}  {color.hex}  {format_rgba(color.rgb, alpha)}  "
            f"source={color.source} weight={color.weight:.4f}"
        )
    print()
    print("Python / matplotlib:")
    print("colors = [" + ", ".join(repr(color.hex) for color in colors) + "]")
    print("colors_rgba = [" + ", ".join(repr(format_rgba(color.rgb, alpha)) for color in colors) + "]")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pick scientific plotting colors from reference-paper PDFs or built-in palettes."
    )
    parser.add_argument("-n", "--n", type=int, default=6, help="Number of colors to return.")
    parser.add_argument(
        "--mode",
        choices=["distinct", "same-hue", "sequential", "diverging"],
        default="distinct",
        help="Palette type: high contrast, same-hue, ordered gradient, or two-sided gradient.",
    )
    parser.add_argument(
        "--papers-dir",
        type=Path,
        default=DEFAULT_PAPERS_DIR,
        help="Directory containing reference-paper PDFs.",
    )
    parser.add_argument(
        "--source",
        choices=["auto", "papers", "built-in"],
        default="auto",
        help="Use paper-extracted colors, built-in palettes, or auto fallback.",
    )
    parser.add_argument(
        "--hue",
        help="Hue for same-hue/sequential/diverging palettes: blue, green, teal, red, orange, purple, pink, yellow, or degree 0-360.",
    )
    parser.add_argument(
        "--transparency",
        default="low",
        help="high, medium, low, none, or numeric alpha. High transparency means lower alpha.",
    )
    parser.add_argument("--pages-per-pdf", type=int, default=1, help="Pages sampled from each PDF.")
    parser.add_argument("--pdf-limit", type=int, default=6, help="Maximum PDFs sampled.")
    parser.add_argument("--clusters", type=int, default=20, help="Color clusters extracted from PDFs.")
    parser.add_argument("--max-pixels-per-page", type=int, default=2500, help="Sampled pixels per PDF page.")
    parser.add_argument("--seed", type=int, default=7, help="Random seed for stable extraction.")
    parser.add_argument("--json", type=Path, help="Optional JSON output path.")
    parser.add_argument("--csv", type=Path, help="Optional CSV output path.")
    parser.add_argument("--preview", type=Path, help="Optional PNG swatch preview path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.n < 1:
        raise SystemExit("--n must be at least 1")

    alpha = transparency_to_alpha(args.transparency)

    paper_candidates: list[ColorCandidate] = []
    if args.source in {"auto", "papers"}:
        if not args.papers_dir.exists():
            if args.source == "papers":
                raise SystemExit(f"Papers directory not found: {args.papers_dir}")
            print(f"Warning: papers directory not found, using built-in palettes: {args.papers_dir}", file=sys.stderr)
        else:
            paper_candidates = collect_paper_colors(
                args.papers_dir,
                pages_per_pdf=max(1, args.pages_per_pdf),
                pdf_limit=max(1, args.pdf_limit),
                clusters=max(args.n * 3, args.clusters),
                max_pixels_per_page=max(500, args.max_pixels_per_page),
                seed=args.seed,
            )

    if args.source == "papers" and not paper_candidates:
        raise SystemExit("Could not extract enough colors from PDFs. Try --source auto or increase --pages-per-pdf.")

    candidates = paper_candidates if paper_candidates else built_in_candidates()
    if args.source == "built-in":
        candidates = built_in_candidates()

    hue = parse_hue(args.hue, candidates)
    if args.mode == "distinct":
        colors = choose_distinct(candidates, args.n)
    elif args.mode == "same-hue":
        colors = choose_same_hue(candidates, args.n, hue)
    elif args.mode == "sequential":
        colors = choose_sequential(args.n, hue)
    elif args.mode == "diverging":
        colors = choose_diverging(args.n, hue)
    else:  # pragma: no cover
        raise AssertionError(args.mode)

    print_palette(colors, alpha)

    if args.json:
        write_json(args.json, colors, alpha, args)
        print(f"Wrote JSON: {args.json}")
    if args.csv:
        write_csv(args.csv, colors, alpha)
        print(f"Wrote CSV: {args.csv}")
    if args.preview:
        draw_preview(args.preview, colors, alpha)
        print(f"Wrote preview: {args.preview}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
