"""Minimal fixed-canvas figure under the locked tufte-data-viz house defaults.

Pure white #ffffff ground, Noto Serif CJK typography, Cobalt Clarity tokens (THEME),
open Tufte range-frame spines, direct endpoint labels, unified add_titles(), and
warn-only QC export via save_figure(). Zero manual rcParams overrides.

Run from the installed skill directory with its bundled helper on PYTHONPATH:
    PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}" python examples/matplotlib-minimal.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from tufte_mpl import (
    THEME,
    HumanFormatter,
    add_label_headroom,
    add_titles,
    direct_label,
    save_figure,
    tufte_axes,
    tufte_style,
)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("minimal.png")

months = np.arange(1, 13)
revenue = np.array([42, 48, 51, 49, 56, 62, 58, 65, 71, 68, 75, 82]) * 1e3
target = np.linspace(40e3, 62e3, 12)
beat = revenue - target
above = int((beat > 0).sum())
print(f"months_above_target={above}/{len(months)} dec_gap={beat[-1]:.0f}")

tufte_style(preset="single")
fig, ax = plt.subplots()

ax.plot(months, target, color=THEME.context, linewidth=1.3, linestyle="--")
ax.plot(months, revenue, color=THEME.focal, linewidth=2.0)
direct_label(ax, months, revenue, "Revenue", color=THEME.focal)
direct_label(ax, months, target, "Target", color=THEME.context)

ax.set_xticks(months)
ax.set_xticklabels(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
)
ax.yaxis.set_major_formatter(HumanFormatter(prefix="$"))
ax.set_xlabel("Month in 2025")
ax.set_ylabel("Monthly revenue (USD)")
tufte_axes(ax, x_data=months, y_data=[40e3, 85e3])
add_label_headroom(ax, frac=0.16)

add_titles(
    fig,
    f"Revenue beat target in {above} of {len(months)} months",
    "How to read: Revenue exceeded target wherever the solid line sits above the dashed line.",
)

save_figure(fig, OUT)
