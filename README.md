# Scientific Plot Colors

An agent skill for choosing publication-ready colors for scientific figures.

The skill supports two workflows:

- Use `SKILL.md` as agent guidance for improving scientific plot colors.
- Use `scripts/scientific_plot_color_picker.py` to automatically generate palettes from reference papers or built-in scientific palettes.

## What It Does

- Creates categorical palettes with strong visual separation.
- Creates same-hue palettes for related groups or ordered categories.
- Creates sequential palettes for continuous nonnegative values.
- Creates diverging palettes for values centered around zero or a control.
- Converts transparency requests such as `high`, `medium`, and `low` into usable alpha values.
- Can sample colors from PDF reference papers and use them as candidates.
- Can fall back to built-in colorblind-aware and publication-style palettes.

## Quick Start

Generate six high-contrast colors:

```bash
python3 scripts/scientific_plot_color_picker.py -n 6 --mode distinct --transparency low
```

Generate five green same-hue colors and a PNG preview:

```bash
python3 scripts/scientific_plot_color_picker.py -n 5 --mode same-hue --hue green --transparency medium --preview green_palette.png
```

Generate a blue sequential palette without reading PDFs:

```bash
python3 scripts/scientific_plot_color_picker.py -n 7 --mode sequential --hue blue --source built-in
```

Generate a diverging palette:

```bash
python3 scripts/scientific_plot_color_picker.py -n 5 --mode diverging --hue blue --transparency high
```

## Using Reference Papers

Pass a directory containing PDF papers:

```bash
python3 scripts/scientific_plot_color_picker.py \
  -n 6 \
  --mode distinct \
  --papers-dir "/path/to/papers" \
  --preview palette.png \
  --json palette.json \
  --csv palette.csv
```

The script samples rendered PDF pages, filters out likely background or text colors, clusters remaining plot colors, then selects a palette based on the requested mode.

## Outputs

The script prints:

- hex colors
- CSS-style RGBA strings
- source information
- a copy-ready Python list for matplotlib

Optional files:

- `--preview palette.png`
- `--json palette.json`
- `--csv palette.csv`

## Requirements

Required:

- Python 3
- Pillow

Optional:

- PyMuPDF, for reading PDFs
- scikit-learn and numpy, for better color clustering

If optional packages are missing, the script falls back to built-in palettes or frequency-based color extraction where possible.
