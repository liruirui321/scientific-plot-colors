---
name: scientific-plot-colors
description: Use when creating or revising scientific data visualization colors for publication-style figures, including bar charts, line plots, scatter plots, box/violin plots, heatmaps, stacked charts, network plots, multi-panel figures, transparent-background exports, and figures where users ask for softer, more stable, less garish colors.
---

# Scientific Plot Colors

Use this skill to make scientific figures look controlled, readable, and publication-appropriate while still visually pleasant. This is a general scientific color skill, not only a bar/line plotting skill.

## Automation Script

When the user asks to automatically choose colors, requests a specific number of colors, asks for same-hue/high-contrast palettes, or wants colors based on reference papers, use `scripts/scientific_plot_color_picker.py`.

Preferred examples:

```bash
python3 scripts/scientific_plot_color_picker.py -n 6 --mode distinct --transparency low --preview palette.png
python3 scripts/scientific_plot_color_picker.py -n 5 --mode same-hue --hue green --transparency medium --preview green_palette.png
python3 scripts/scientific_plot_color_picker.py -n 7 --mode sequential --hue blue --source built-in
python3 scripts/scientific_plot_color_picker.py -n 5 --mode diverging --hue blue --transparency high
```

Script modes:

- `distinct`: categorical colors with stronger visual separation.
- `same-hue`: one hue family with varied lightness.
- `sequential`: ordered light-to-dark ramp for continuous nonnegative values.
- `diverging`: two-sided ramp around a meaningful center.

Use `--papers-dir` when the user provides a directory of PDF papers to sample figure colors from. Use `--source built-in` when the user needs a fast deterministic palette without reading PDFs. Use `--json`, `--csv`, or `--preview` when the user needs reusable outputs.

## Core Principles

- Use color to support interpretation, not decoration.
- Avoid random high-saturation palettes when many categories are shown.
- For many species or samples, use a coordinated palette with related hue groups rather than unrelated rainbow colors.
- Match palette type to data type:
  - **Categorical**: distinct hues with balanced lightness.
  - **Sequential**: one hue family or perceptually uniform light-to-dark ramp.
  - **Diverging**: two hue families around a meaningful center, often zero or control.
  - **Highlight**: mostly neutral marks with one or two accent colors.
- Keep labels and axes high contrast. Use pure black text when requested.
- Keep data encodings visually comparable. Avoid dual y-axes unless explicitly needed; if comparing bar and line heights, put them on the same y-axis.
- Use integer y-axis ticks for count data.
- If transparent output is requested, make the canvas and axes backgrounds transparent, but keep data marks opaque unless the user asks otherwise.
- Preserve vector-editable fonts in PDF when possible, e.g. `pdf.fonttype = 42`.
- Prefer colorblind-aware combinations. Avoid relying only on red/green contrast.

## Recommended Workflow

1. Identify what colors encode:
   - If color encodes species/sample identity, use one color per species.
   - If species identity does not matter, use one color per class/panel to reduce visual noise.
   - If species have biological or experimental groups, assign related colors within each group.

2. Choose palette style:
   - **Publication stable**: muted but not gray; use blue-green, teal, olive, rose, and soft gold.
   - **Fresh but controlled**: slightly brighter low-saturation colors; avoid neon, pure red, pure green, and saturated rainbow order.
   - **Morandi soft**: grayish low-saturation colors; use only when the user wants quiet and understated.
   - **Jelly/pastel**: high-lightness colors; use carefully, because too many pastel colors can look childish or low-contrast.

3. Tune marks separately:
   - Bars: usually opaque (`alpha=1.0`) for clean export and reliable color.
   - Lines: use one stable dark color, often blue-gray or charcoal, so the line reads consistently over all bars.
   - Grid: very light gray, low alpha.
   - Background: usually white or transparent. If using panel background, make it subtle and non-gradient unless requested.

4. Typography:
   - For scientific manuscripts, prefer Times New Roman or the journal-required serif font.
   - Keep font color black unless the background requires otherwise.
   - Keep panel headers simple, with a light rectangular backing if needed for separation.

## Plot-Type Guidance

### Bar Charts

- Use opaque bars for reliable export.
- Use white or very light edges only when bars touch or are tightly spaced.
- For 3-8 groups, use distinct categorical colors.
- For 15+ species/samples, use grouped related hues or use one neutral bar color plus highlighted samples.
- Avoid transparency unless overlapping bars require it.

### Line Plots

- Use fewer colors than bars; too many colored lines become unreadable.
- For multiple conditions, combine color with line style or marker style.
- Use medium-dark line colors on white or transparent backgrounds.
- Keep markers small and use white marker fill when lines cross colored bars.

### Scatter Plots

- For categories, use distinct but balanced colors and add alpha only for overplotting.
- For continuous values, use perceptually uniform sequential maps such as viridis, cividis, mako, or rocket-like palettes.
- Use neutral gray points for background populations and accent colors for highlighted groups.
- Avoid using both color and size for unrelated variables unless the legend is clear.

### Box, Violin, and Strip Plots

- Use soft fills with darker outlines.
- If overlaid points are shown, make the distribution fill lighter and points darker.
- Keep the same category colors across related panels.
- Avoid very saturated fills; they obscure medians, whiskers, and point overlays.

### Heatmaps

- Use sequential palettes for nonnegative abundance or intensity.
- Use diverging palettes only when there is a meaningful midpoint, usually zero, log2 fold change 0, or z-score 0.
- For missing values, use a neutral light gray distinct from the low end of the scale.
- Avoid rainbow heatmaps; they create false boundaries.
- Good defaults:
  - Sequential: `viridis`, `cividis`, `YlGnBu`, blue-teal ramps.
  - Diverging: blue-white-red, purple-white-green, or blue-white-orange with muted endpoints.

### Stacked Bars and Area Charts

- Limit the number of stacked colors. If many categories exist, group rare categories into “Other”.
- Order colors by perceptual weight: darker or more important categories near the baseline.
- Avoid using many similarly light colors in a stack; boundaries become ambiguous.

### Network and Tree Plots

- Use neutral edges first; reserve color for node groups or highlighted paths.
- For dense networks, reduce edge alpha but keep node colors opaque.
- Use consistent group colors across nodes, legends, and related panels.

### Multi-Panel Figures

- Keep a shared palette across panels.
- Use panel-specific titles and light title strips only if they improve scanning.
- Do not change the meaning of a color between panels.
- Use the same y-axis scale when panels are directly compared; otherwise label clearly.

## Palette Recipes

### Small Categorical Palette

Use for 3-8 groups:

```python
category_colors = [
    "#4E79A7",  # blue
    "#59A14F",  # green
    "#E15759",  # muted red
    "#F28E2B",  # orange
    "#76B7B2",  # teal
    "#B07AA1",  # purple
    "#EDC948",  # yellow
    "#9C755F",  # brown
]
```

### Fresh Low-Saturation Categorical Palette

Use when the user wants a fresh figure but not a playful one:

```python
category_colors = [
    "#74B3CE", "#9AD7D1", "#B8DD8A", "#F1D36F",
    "#F4B183", "#EFA3B3", "#C7A8E2", "#93A8D8",
]
```

### Grouped Species Palette

Use this when the user wants one species/sample per color but the figure should still look coherent:

```python
species_colors = [
    # muted rose-purple group
    "#B65F73", "#D0818C", "#E5A7A1", "#8AA6C1",
    # teal-blue group
    "#5FA8A3", "#73B9B4", "#88C7C2", "#9DD4CF",
    "#6CA6CD", "#7DB8DA", "#8BC8E6", "#A2D6EE",
    # green-blue group
    "#4E9F85", "#64B596", "#7BC7A8", "#91D3B8",
    "#6D8FB9", "#83A2C8", "#99B4D5", "#AFC5E0",
    # olive-gold group
    "#9FBC68", "#B4C978", "#CBD887", "#D8C16B",
    "#C59C5D", "#A9C47A",
]
```

### Fresh Controlled Palette

Use when the user says the colors are too gray but still wants a scientific look:

```python
species_colors = [
    "#74B3CE", "#9AD7D1", "#B8DD8A", "#F1D36F",
    "#F4B183", "#EFA3B3", "#C7A8E2", "#93A8D8",
    "#6FC3A5", "#A9D18E", "#FFD166", "#E6A06F",
    "#D88CA7", "#B39DDB", "#7DB9DE", "#80CBC4",
    "#C5E384", "#F6C85F", "#F0A77D", "#E89BB5",
    "#BAA6E8", "#89C2D9", "#8DD6C4", "#C9E27D",
    "#F7D37A", "#E7A2A2",
]
```

### Line and Grid Defaults

```python
line_color = "#2F4A5A"      # stable blue-gray
grid_color = "#D7DEE3"      # light neutral grid
text_color = "#000000"      # publication-safe text
missing_color = "#D9D9D9"   # missing values in heatmaps
```

## Matplotlib Pattern

### Figure Defaults

```python
import matplotlib as mpl
from matplotlib.ticker import MaxNLocator

mpl.rcParams["font.family"] = "Times New Roman"
mpl.rcParams["pdf.fonttype"] = 42
mpl.rcParams["ps.fonttype"] = 42
```

### Transparent Bar/Line Figure

```python
fig.patch.set_alpha(0)          # transparent canvas
ax.set_facecolor((1, 1, 1, 0))  # transparent axes

ax.bar(x, values, color=species_colors, alpha=1.0, edgecolor="white", linewidth=0.35)
ax.plot(x, line_values, color=line_color, marker="o", markerfacecolor="white")
ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
ax.yaxis.grid(True, color=grid_color, linewidth=0.58, alpha=0.62)
```

### Heatmap Defaults

```python
import seaborn as sns

cmap = "viridis"       # sequential data
# cmap = "vlag"        # diverging data with center=0

sns.heatmap(
    data,
    cmap=cmap,
    center=None,       # use 0 only for diverging data
    linewidths=0.2,
    linecolor="white",
    cbar_kws={"label": colorbar_label},
)
```

### Highlight Pattern

```python
colors = ["#C9CED3"] * len(items)
colors[highlight_index] = "#4E79A7"
```

## Avoid

- High-saturation rainbow palettes for 20+ categories.
- Many unrelated pastel colors with no grouping logic.
- Gray palettes when the user wants a fresh, living figure.
- Gradients in panel backgrounds unless explicitly requested.
- Transparent bars on transparent backgrounds unless the user specifically asks for a washed-out effect.
- Dual y-axes when the visual comparison depends on relative height.
- Diverging heatmaps without a meaningful center.
- Reusing the same color for different meanings across panels.
