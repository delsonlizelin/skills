# Static figures

For PNG, PDF, print, and report figures.

## Editorial starting points

Use these as defaults before expanding complexity — never as excuses to trim units, signs, qualifications, or necessary decoding cues:

| Element | Useful starting point | Reason to expand |
|---|---|---|
| Headline | One finding, normally one line (neutral for exploratory/monitoring views) | A material qualification changes the interpretation |
| Reading guide | One `How to read:` sentence explaining the hardest decoding step | Multiple unfamiliar encodings genuinely require explanation |
| Panels | Start with one; add a second when shared alignment creates a comparison | Aligned small multiples expose a cross-group pattern |
| Callouts | Start with none; usually at most one meaningful callout per panel | Distinct events independently change the reading |
| Color | One focal hue plus quiet context | Genuine peers or meaningful signed quantities |
| Numerical labels | Label values central to the finding | Exact lookup is a primary reader task |
| Footer (`source`) | Source and essential sample context in 1–2 lines (`>= 8.2 pt`) | Additional scope restrictions affect interpretation |

Before removing or adding any text artist, ask: **if I remove this text, what precisely becomes harder to understand or easier to misinterpret?** Keep units, sign conventions, conditions, and material limits; move repeated explanations, formulas, and secondary estimates to accompanying prose.

## Text placement

One title per figure — integrated via `add_titles()` or in the document `\caption`, never both. A finding-led title requires a quantity or comparison emitted by the plotting script; derive every occurrence of a number and date from the same computed source.

Panel headings (`A. ...`, `B. ...`) state what differs between panels in a few words. Axis and legend text are noun phrases with units. Callouts name an event, threshold, or endpoint that changes the reading — never a paragraph repeating the axes or headline.

## Canvas and layout

Pick a physical canvas preset from `CANVAS_PRESETS` before laying out panels (`single`, `wide`, `grid`, `tall` for 150-DPI standalone PNGs; `paper_single` `6.4 × 3.8 in` or `paper_wide` `6.45 × 3.2 in` for 1:1 placement in A4 LaTeX columns at 300 DPI; `paper_landscape` `9.6 × 4.4 in` for wide slides/landscape).

As a starting target, visible data axes should cover at least **55%** of canvas height (measured as the union of vertical axis intervals, excluding inter-row gaps — matching `tufte_mpl.audit_figure()`). Size panels by the evidence they carry, not by symmetry; drop any panel that says no more than a sentence. Share axes only for compatible quantities. Carry a shared event band through aligned panels at identical extents and keep it quieter than the data paths.

Design type sizes for the final physical or display reading width, not the working screen. Wide and multi-panel canvases shrink proportionally when placed in a narrow column; if labels only fit after shrinking below readable size, change the arrangement or split the figure rather than truncating or compressing words into jargon.

A selected external visual system supplies title typography, not the finding. Tufte retains title wording and evidence requirements. See [design-system integration](design-systems.md).

## Export

Export through `save_figure(fig, path)` with fixed canvas bounds (never `bbox_inches="tight"` or ambient transparency). For raster exports (PNG/WebP/JPEG), `save_figure()` verifies actual pixel dimensions and opacity against the requested `figsize` and DPI automatically; for PDF/vector exports (generated only when explicitly requested), verify page dimensions and rendering visually.

## Final-size checks

1. Read every `[tufte-qc] WARN ...` emitted by `save_figure()` and fix clipping, cross-panel/legend overlaps, font fallback/drift, ground/palette drift, uncentered diverging colormaps, duplicate ticks, tiny text, output-size drift, or cramped plot height.
2. Open the exported PNG at its intended reading width and inspect it whole before zooming.
3. Confirm the main comparison is visible before reading explanatory prose, and check glyph coverage (including CJK and minus signs) and contrast on `#ffffff`.
4. Check grayscale or color-vision deficiency when fine distinctions carry the argument.
5. Emit headline values, dates, and sample counts from program stdout; never transcribe them from rendered pixels.
