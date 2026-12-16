# Matplotlib and seaborn (`tufte_mpl`)

Make this skill's `scripts/` directory (or a host-maintained equivalent) importable on `PYTHONPATH` and import what you need from `tufte_mpl`; never copy its rcParams or font loader into project scripts. From the installed `tufte-data-viz` directory:

```bash
PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}" python examples/matplotlib-minimal.py
```

**Font prerequisite:** Exact house typography expects `Noto Serif CJK` installed locally (with `DejaVu Serif` fallback). If `Noto Serif CJK` is absent, `save_figure()` emits a `font-fallback` warning and checks glyph coverage for rendered characters; pass custom font files via `tufte_style(extra_font_paths=[...])` when needed.

## Canonical API

- **`tufte_style(extra_font_paths=None, figsize=None, dpi=None, *, paper=False, preset=None)`** — registers `Noto Serif CJK` once per path, locks pure white `#ffffff` opaque ground, resets `savefig.bbox="standard"` and `savefig.transparent=False`, wires Cobalt Clarity into `axes.prop_cycle`, turns off top/right spines and gridlines, and enables `constrained_layout`.
  - Presets (`CANVAS_PRESETS`): `single` `(8.2, 4.6)`, `wide` `(12.4, 5.6)`, `grid` `(12.2, 8.2)`, `tall` `(8.4, 7.2)`, `paper_single` `(6.4, 3.8)` (A4 single-column 1:1), `paper_wide` `(6.45, 3.2)` (A4 2-panel 1:1), `paper_landscape` `(9.6, 4.4)`.
  - `paper=True` sets both `figure.dpi` and `savefig.dpi` to `300`, so figures retain their 300-DPI target even if a later call switches back to standalone mode.
  - Pass `layout="none"` to `plt.subplots` / `plt.figure` whenever tuning `subplots_adjust` or `add_gridspec` manually.
- **`THEME` tokens (Cobalt Clarity + A-share sign):**
  - Neutrals: `bg` `#ffffff`, `ink` `#14191f`, `secondary` `#475569`, `muted` `#667382`, `spine` `#cbd5e1`, `grid` `#e5e7eb`.
  - 6-color `categorical` cycle: `focal` Cobalt `#1a5390`, `alert` Vermilion `#c44123`, `control` Emerald Teal `#198066`, `warm` Marigold `#d69918`, `accent` Royal Plum `#7a4c94`, `context` Cool Gray `#667382`.
  - A-share financial sign: `positive` `#c44123` (Vermilion = up/gain), `negative` `#198066` (Emerald Teal = down/loss).
  - Text-safe darker tints for small labels on white: `text_warm` `#8f6306`, `text_control` / `text_negative` `#13634f`.
- **Colormaps & heatmap helpers:**
  - `SEQ_CMAP` (`get_seq_cmap(extended=False)`): `#ffffff` → exact Cobalt `#1a5390` (`extended=True` deepens to `#0d2b4d`).
  - `DIV_CMAP` (`get_div_cmap("ashare", extended=False)`): odd 255-entry LUT mapping `0.5` to exact `#ffffff`, Emerald Teal `#198066` (−) ← white → Vermilion `#c44123` (+). Use `DIV_CMAP_INSTITUTIONAL` (`get_div_cmap("institutional")`) when a non-P&L diagnostic needs Vermilion (−) ← white → Cobalt (+).
  - `centered_norm(values, symmetric=True, vcenter=0.0)`: ensures zero maps to white on signed heatmaps (`symmetric=False` uses `TwoSlopeNorm`).
  - `contrast_text_color(bg_color)`: picks dark ink or white for maximum WCAG contrast over any normalized cell RGBA.
- **Formatting & marks:** `HumanFormatter` (preserves positional `(prefix, unit, max_decimals)` and verifies final rendered tick-string uniqueness), `currency_formatter`, `bps_formatter`, `percent_formatter`, `concise_dates` (preserves axis `tzinfo`), `tufte_axes` (finite/categorical-safe range-frame spines), `direct_label` + `add_label_headroom` (linear and log-scale safe), `annotate_point`, `sparkline`, `rug_marks`.
- **Headers:** `add_titles(fig, title, subtitle=None, *, source=None, x=0.022, adjust_layout=True)` measures rendered text extents, replaces prior header/footer artists on repeated calls, and supports constrained, tight, and manual layouts. Skip `add_titles` for `paper=True` embeds where LaTeX `\caption` owns the main title; use `ax.set_title("A. ...", loc="left")`.
- **Export & warn-only QC:** `save_figure(fig, path, *, dpi=None, check=True, allow_custom_colors=False, allow_custom_fonts=False, allow_custom_ground=False, close=True) -> list[str]` saves at fixed opaque canvas dimensions (`bbox_inches=None`, `transparent=False`), audits at actual export DPI, verifies raster dimensions/opacity, prints provenance to stdout, emits each `[tufte-qc] WARN ...` once to stderr without raising (even under warnings-as-errors), and closes `fig` unless `close=False`.

See `examples/matplotlib-minimal.py`. For an explicitly requested external visual system (such as IBM Carbon), pass `allow_custom_colors=True, allow_custom_fonts=True, allow_custom_ground=True` to `save_figure()` and read [design-system integration](design-systems.md). For explicit web/HTML/JS deliverables, read [web and interactive](web.md).
