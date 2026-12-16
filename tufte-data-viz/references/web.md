# Web, interactive, and JS chart libraries

Use only when the user explicitly requests HTML, SVG, or an interactive dashboard (default deliverables remain static PNGs and Markdown).

## Accessibility and interaction

- Give every chart a concise accessible name stating subject and takeaway. Provide an adjacent semantic HTML table (`text-align: right` numbers, `font-variant-numeric: tabular-nums`, restrained horizontal rules, no zebra striping) whenever exact values matter or the renderer uses `<canvas>`.
- Never encode category or status by color alone; pair with labels, shapes, line styles, or position. Verify text and mark contrast against the actual rendered background.
- Make interactive marks reachable by keyboard with visible focus (`:focus-visible`) and adequate touch targets. Expose hover tooltip data on focus, tap, or persistent text. Keep tooltips limited to label, value, unit, and decision-relevant context.
- Reflow on narrow breakpoints (reduce ticks, switch endpoint labels to a compact legend, stack panels) rather than scaling an SVG until text becomes unreadable.
- Animate only to clarify state transitions, honor `prefers-reduced-motion`, and build dark mode from semantic tokens rather than mechanically inverting light colors.

## Library checklist

- **Fonts & server export:** Fonts used by browser or Kaleido exports must be installed locally; CSS fallbacks do not guarantee deterministic server renders. Remove remote font links for offline pages, wait for fonts before capturing, and inspect the exported image rather than only the live view.
- **Plotly:** Configure axes, grid, legend, margins, hover, and mode bar explicitly; pin width, height, and scale for static exports; verify autorange does not truncate bars.
- **Chart.js / ECharts:** Configure scales, grid, legend, tooltip, and animation explicitly; add an external summary table for `<canvas>`; use ECharts `endLabel` for few series and `media` queries for narrow viewports.
- **Recharts:** Wrap in `ResponsiveContainer` or a measured parent; keep transforms outside render components; test empty data and narrow widths.
- **D3 / SVG:** Give `<svg>` an accessible `role="img"` + `aria-labelledby`, match `viewBox` to CSS pixels on resize (`ResizeObserver`) so type stays legible at narrow widths, and do not strip `<rect>` elements mechanically.
- **With IBM Carbon:** Load IBM's semantic/data CSS variables and font stacks (`scripts/new_page.sh ... --fonts` bundles Latin Plex; CJK still needs a local or bundled face), pin `data-theme` for static exports or inspect both light and dark themes when both ship, and inspect the rendered output visually after any automated contrast check.
