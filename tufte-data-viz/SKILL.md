---
name: tufte-data-viz
description: Create, review, or revise charts, tables, and data visualizations for reports, notebooks, web, and static export. Built for illustrative, informative, clear, concise figures that serve reading—one idea per plot, plain words without jargon, explicit reading guides, honest encoding, and mandatory visual inspection.
---

# Tufte data visualization

Design every figure to serve the reader: **illustrative, informative, clear, and concise**. Make the main finding obvious in three seconds, explain how to read the marks right on the chart, and put methodological mechanics in accompanying text.

## Core principles

1. **One clear idea per figure.** If a figure asks the reader to decode two separate questions, split it into two figures rather than crowding multiple concepts, dense scorecards, and sidebars onto one canvas.
2. **Illustrate abstract choices with real examples.** Before jumping straight to pooled summary curves, show 2–3 concrete typical cases (e.g., actual trading days) whenever a reader needs to *see* why a modeling choice matters.
3. **Guide the reader directly on the figure:**
   - **Title:** State the main finding in plain words (not a generic label like "Results by Group").
   - **Reading guide (one line under the title):** Tell the reader plainly how to read the axes, bars, or colors (`How to read: ...`).
   - **Direct callouts:** Place short, concrete callouts right beside key inflection points, thresholds, or danger zones.
4. **Use plain words—minimize abbreviations and jargon.** Spell out units and terms (`basis points`, `million`, `thousand`, `30-minute moving center`, `1-minute profit`, `median / mean`, `25th percentile`) instead of internal shorthand (`ewma_30m`, `MO`, `Rel MO`, `common_3h`, `eq-day`, `1w`, `RT`, `tight | buf`). Only abbreviate when the audience uses the short form universally and it is unambiguous on first sight.
5. **Preserve truthful encoding and visual hierarchy:**
   - Start bars and filled magnitudes at zero. Never use independent dual y-axes. Never rely on color alone.
   - Use one focal color against calm gray context, or distinct peer colors when comparing equal groups. Keep legends compact and free of data collisions; prefer direct labels when clean.
   - Keep full-size typography legible (labels `>= 9–10 pt`, titles `13–16 pt`), use generous whitespace, and never truncate titles, labels, or notes to make a layout fit.
   - Preserve uncertainty and regime splits honestly. If omitting rare extreme tails (`< 1%` of mass) keeps the core `99%` readable, state the omission plainly in a 1-line note and keep the full range in the table.

## Static export and verification

- Reuse `scripts/tufte_mpl.py` for Matplotlib styling when appropriate. When adjusting spacing manually with `subplots_adjust`, pass `layout="none"` to `plt.subplots` so `constrained_layout` does not ignore margins.
- Export static PNGs at fixed canvas dimensions without `bbox_inches="tight"`.
- Bind chart numbers, callouts, and accompanying prose from the exact same computed data—never hardcode findings before running. Print headline values to stdout.
- Visually inspect every rendered PNG (at resized detail by default) for label collisions, clipping, cramped legends, or mismatched numbers, and fix before delivery.

## References

Read only what the task needs: [encoding](references/encoding.md), [static figures](references/static-figures.md), [accessibility and interaction](references/accessibility-interaction.md), [libraries](references/libraries.md), or [selected design systems](references/design-systems.md). `examples/` holds one Matplotlib and one responsive web pattern.
