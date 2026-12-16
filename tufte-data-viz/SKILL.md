---
name: tufte-data-viz
description: Create, review, or revise charts, tables, and data visualizations for reports, notebooks, web, and static export. Use for readable comparisons, honest scales, consistent house styling, and final-size visual checks.
---

# Tufte data visualization

Start with the question the reader needs answered. Identify the finding, the comparison that supports it, and the main limit on its interpretation. Give each figure one job. Use a table for exact lookups.

## Compose before styling

- State the reader's question and the one comparison that answers it. Start with the simplest arrangement that makes that comparison visible.
- Give each panel a distinct purpose. Combine panels only when shared alignment helps the reader compare evidence; split independent questions into separate figures.
- Draw and label the evidence first. Add a callout only when it identifies a fact, event, or qualification the reader would otherwise miss.
- Explain each essential fact once, near the marks it explains, in plain words with minimal jargon. Preserve units, signs, reference values, denominators, time zones, uncertainty, dates, and material limitations. Move formulas, secondary findings, and repeated explanations to accompanying prose.
- Use one focal color with quiet context when one series carries the finding; give equal visual weight to genuine peers. Never rely on color alone — pair with position, line style, shape, or direct labels. Keep one meaning per color within a figure (do not mix A-share positive Vermilion bars with a Vermilion declining baseline in the same view).
- At the intended reading width, check whether the comparison is apparent before reading explanatory prose. If the figure feels crowded, simplify the arrangement, split the question, or reflow — never shrink, truncate, or drop essential decoding cues to fit.

## Keep the chart readable on its own

- **Headline & guide.** For a standalone finding, state it plainly in the title (use a neutral title for exploratory or monitoring views) and put a one-line `How to read:` guide beneath it explaining the hardest decoding step without repeating the title. For a LaTeX/PDF embed (`tufte_style(paper=True)`), use short `A.` / `B.` panel headers and let the document caption own the finding.
- **Axes & marks.** Name both axes with units and time zone where relevant. For gaps, state reference, denominator, and zero meaning. Distinguish levels from changes, and mean uncertainty from dispersion. Identify every series, band, and interval via direct labels or a compact frameless key.
- **Context.** Put sample, dates, and weighting in a quiet footer line (`source=...`) when they change the reading. Ground abstract modeling choices with one concrete example.

## House visual style (single source of truth)

All visual tokens live in the bundled `scripts/tufte_mpl.py` (or a host-maintained equivalent) — do not duplicate rcParams, override fonts or ground color, build decorative header banners, or invent ad-hoc hex palettes unless the user explicitly asks for another visual system (such as `ibm-design`).

- **Locked look:** Pure white `#ffffff` ground and `Noto Serif CJK` serif typography (falling back to `DejaVu Serif` with a `font-fallback` warning if absent) for both standalone PNGs (`150 DPI`) and LaTeX/PDF embeds (`paper=True`, `300 DPI`), zero default gridlines, and open range-frame spines (`tufte_axes`).
- **Cobalt Clarity (`THEME`) & A-share sign:** Wired automatically into `axes.prop_cycle` (`THEME.focal`, `THEME.alert`, `THEME.control`, `THEME.warm`, `THEME.accent`, `THEME.context`). For signed P&L/return charts use A-share convention (`THEME.positive` Vermilion = up/gain, `THEME.negative` Emerald Teal = down/loss) and `DIV_CMAP` with `centered_norm()`; use `SEQ_CMAP` for magnitude heatmaps and `contrast_text_color()` for cell labels. See [libraries](references/libraries.md) for the full token and preset inventory.
- **Honest scales:** Common scales for magnitude comparisons; start magnitude bars at zero; never use independent dual axes; show axis breaks and cropped tails explicitly and keep the full distribution in a table.

## Build and verify

- Derive titles, callouts, denominators, dates, and prose from the same computed data. Print headline values and sample counts to stdout; never transcribe numbers from rendered pixels.
- Call `tufte_style(preset="single")` (presets: `single`, `wide`, `grid`, `tall`, `paper_single`, `paper_wide`, `paper_landscape`; pass `paper=True` for 300-DPI embeds), `add_titles(fig, title, guide, source=...)`, `HumanFormatter` / `bps_formatter` / `currency_formatter` / `concise_dates`, and export via `save_figure(fig, path)` (fixed opaque canvas, never `bbox_inches="tight"`). Pass `layout="none"` when setting manual `subplots_adjust` / `gridspec`. See [standalone example](examples/matplotlib-minimal.py).
- **Warn-only QC:** `save_figure()` always writes the file and emits non-blocking `[tufte-qc] WARN ...` diagnostics for clipping, cross-panel/legend overlap, font fallback/drift, ground/palette drift, uncentered diverging colormaps, duplicate ticks, tiny text, output-size drift, or cramped plot area. Inspect warnings, fix layout or tokens, and re-run.
- Visually inspect every exported PNG at its intended reading width before zooming. Cover surrounding prose and read one mark aloud: can the reader identify quantity, unit, reference, group, and takeaway?

Load only what the task needs: [static figures](references/static-figures.md), [encoding](references/encoding.md), [libraries](references/libraries.md), [web and interactive](references/web.md), or [design systems](references/design-systems.md). IBM design remains opt-in.
