"""Tufte-style Matplotlib setup, Cobalt Clarity theme, helpers, and warn-only QC.

Single source of truth for the tufte-data-viz skill:
  - Pure white (#ffffff) ground for standalone PNGs (150 DPI) and LaTeX/PDF
    paper embeds (300 DPI).
  - Noto Serif CJK serif stack (bilingual English + Simplified Chinese) with
    explicit fallback reporting when Noto Serif CJK is not installed.
  - Cobalt Clarity 6-color categorical palette wired into axes.prop_cycle in
    every mode, paired with A-share financial sign tokens (Vermilion = positive,
    Emerald Teal = negative) and exact-endpoint sequential/diverging colormaps.
  - Non-blocking warn-only quality control via ``audit_figure()`` and
    ``save_figure()``.

Usage:
    # Make the directory containing tufte_mpl.py importable via PYTHONPATH, then:
    import matplotlib.pyplot as plt
    from tufte_mpl import (
        THEME, HumanFormatter, add_titles, direct_label,
        save_figure, tufte_axes, tufte_style,
    )

    tufte_style(preset="single")
    fig, ax = plt.subplots()
    ...
    add_titles(fig, "Headline states the finding", "How to read: ...")
    save_figure(fig, "out.png")
"""

from __future__ import annotations

import datetime as dt
import sys
import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
import matplotlib.category as mcat
import matplotlib.dates as mdates
import numpy as np
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm, to_rgba
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.ft2font import FT2Font
from matplotlib.layout_engine import ConstrainedLayoutEngine, TightLayoutEngine
from matplotlib.text import Annotation, Text
from matplotlib.ticker import Formatter, PercentFormatter
from PIL import Image


@dataclass(frozen=True)
class TufteTheme:
    """Locked visual tokens for the White + Noto Serif CJK + Cobalt Clarity house look."""

    bg: str = "#ffffff"
    ink: str = "#14191f"
    secondary: str = "#475569"
    muted: str = "#667382"
    spine: str = "#cbd5e1"
    grid: str = "#e5e7eb"

    focal: str = "#1a5390"
    alert: str = "#c44123"
    control: str = "#198066"
    warm: str = "#d69918"
    accent: str = "#7a4c94"
    context: str = "#667382"

    # A-share financial sign convention: Vermilion = up/gain, Emerald Teal = down/loss
    positive: str = "#c44123"
    negative: str = "#198066"

    # Darker text-safe variants for small colored labels on white
    text_warm: str = "#8f6306"
    text_control: str = "#13634f"
    text_negative: str = "#13634f"

    categorical: tuple[str, ...] = (
        "#1a5390",
        "#c44123",
        "#198066",
        "#d69918",
        "#7a4c94",
        "#667382",
    )


THEME = TufteTheme()

# Backwards-compatible color dictionaries sharing the locked Cobalt Clarity tokens
COLORS: dict[str, object] = {
    "bg": THEME.bg,
    "text": THEME.ink,
    "text_secondary": THEME.secondary,
    "text_tertiary": THEME.muted,
    "axis": THEME.spine,
    "grid": THEME.grid,
    "series_default": THEME.context,
    "highlight": THEME.alert,
    "focal": THEME.focal,
    "positive": THEME.positive,
    "negative": THEME.negative,
    "categorical": list(THEME.categorical),
}

PAPER_COLORS: dict[str, object] = dict(COLORS)

CANVAS_PRESETS: dict[str, tuple[float, float]] = {
    "single": (8.2, 4.6),
    "wide": (12.4, 5.6),
    "grid": (12.2, 8.2),
    "tall": (8.4, 7.2),
    "paper_single": (6.4, 3.8),
    "paper_wide": (6.45, 3.2),
    "paper_landscape": (9.6, 4.4),
}

# Preferred serif/CJK font paths, best first. Registering by path avoids .ttc
# name-lookup surprises across Linux distributions.
CJK_SERIF_CANDIDATES: list[str] = [
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]

TUFTE_RC: dict[str, object] = {
    "font.size": 10.5,
    "text.color": THEME.ink,
    "figure.facecolor": THEME.bg,
    "figure.figsize": CANVAS_PRESETS["single"],
    "figure.dpi": 150,
    "figure.constrained_layout.use": True,
    "axes.facecolor": THEME.bg,
    "axes.edgecolor": THEME.spine,
    "axes.linewidth": 0.7,
    "axes.labelcolor": THEME.secondary,
    "axes.labelsize": 10.0,
    "axes.titlecolor": THEME.ink,
    "axes.titlesize": 11.0,
    "axes.titleweight": "normal",
    "axes.titlepad": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "xtick.color": THEME.secondary,
    "ytick.color": THEME.secondary,
    "xtick.labelsize": 9.2,
    "ytick.labelsize": 9.2,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.size": 3.0,
    "ytick.major.size": 3.0,
    "xtick.major.width": 0.65,
    "ytick.major.width": 0.65,
    "lines.linewidth": 1.8,
    "lines.markersize": 3.5,
    "legend.frameon": False,
    "legend.fontsize": 8.8,
    "grid.color": THEME.grid,
    "grid.linewidth": 0.5,
    "grid.alpha": 0.65,
    "savefig.facecolor": THEME.bg,
    "savefig.dpi": 150,
    "savefig.bbox": "standard",
    "savefig.transparent": False,
    "savefig.pad_inches": 0.05,
}

PAPER_RC: dict[str, object] = {
    "font.size": 9.5,
    "figure.dpi": 300,
    "axes.labelsize": 9.0,
    "axes.titlesize": 10.0,
    "axes.titleweight": "normal",
    "axes.titlepad": 7,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "legend.fontsize": 8.0,
    "savefig.dpi": 300,
}

_REGISTERED_FONT_PATHS: dict[str, str] = {}
_APPROVED_FONT_FAMILIES: list[str] = []
_PRIMARY_SERIF_FOUND: bool = False
_PLOT_HEIGHT_MIN_RATIO: float = 0.55


def get_seq_cmap(*, extended: bool = False) -> LinearSegmentedColormap:
    """Return the Cobalt Clarity sequential colormap.

    Args:
        extended: If False (default), ramps cleanly from pure white ``#ffffff`` to
            exact Cobalt ``#1a5390``. If True, extends the top end to midnight
            ``#0d2b4d`` for high-dynamic-range density plots.
    """
    stops = (
        ["#ffffff", "#e4eff7", "#8cb6db", THEME.focal, "#0d2b4d"]
        if extended
        else ["#ffffff", "#e2edf7", "#89b2d8", THEME.focal]
    )
    name = "tufte_cobalt_seq_ext" if extended else "tufte_cobalt_seq"
    return LinearSegmentedColormap.from_list(name, stops, N=255)


def get_div_cmap(
    convention: str = "ashare", *, extended: bool = False
) -> LinearSegmentedColormap:
    """Return an odd-LUT diverging colormap with exact pure white ``#ffffff`` at 0.5.

    Args:
        convention: ``"ashare"`` (default: Emerald Teal negative <- white -> Vermilion
            positive) or ``"institutional"`` (Vermilion negative <- white -> Cobalt
            positive).
        extended: If True, darkens the outer endpoints for wide dynamic ranges.
    """
    if convention == "ashare":
        stops = (
            ["#0d4f3e", THEME.negative, "#c7e5dc", "#ffffff", "#f4cfc6", THEME.positive, "#8c2511"]
            if extended
            else [THEME.negative, "#96cfc0", "#ffffff", "#ebb5a8", THEME.positive]
        )
        name = "tufte_div_ashare_ext" if extended else "tufte_div_ashare"
        return LinearSegmentedColormap.from_list(name, stops, N=255)
    if convention == "institutional":
        stops = (
            ["#8c2511", THEME.alert, "#f4cfc6", "#ffffff", "#cde0f0", THEME.focal, "#0d2b4d"]
            if extended
            else [THEME.alert, "#ebb5a8", "#ffffff", "#9bbfe0", THEME.focal]
        )
        name = "tufte_div_inst_ext" if extended else "tufte_div_institutional"
        return LinearSegmentedColormap.from_list(name, stops, N=255)
    raise ValueError(
        f"Unknown diverging convention {convention!r}; use 'ashare' or 'institutional'."
    )


SEQ_CMAP = get_seq_cmap()
DIV_CMAP = get_div_cmap("ashare")
DIV_CMAP_INSTITUTIONAL = get_div_cmap("institutional")


def centered_norm(
    values: Sequence[float] | np.ndarray,
    *,
    symmetric: bool = True,
    vcenter: float = 0.0,
) -> Normalize:
    """Return a zero-centered normalization so signed colormaps map ``vcenter`` to white.

    Args:
        values: Numeric array or sequence of plotted values.
        symmetric: If True (default), uses symmetric bounds ``[vcenter - m, vcenter + m]``
            so equal positive and negative magnitudes have equal color intensity.
            If False, uses ``TwoSlopeNorm`` over the actual min/max around ``vcenter``.
        vcenter: Neutral midpoint value (default ``0.0``).
    """
    arr = np.asarray(values, dtype=float)
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return Normalize(vmin=vcenter - 1.0, vmax=vcenter + 1.0)
    lo, hi = float(np.min(finite)), float(np.max(finite))
    if symmetric:
        half = max(abs(lo - vcenter), abs(hi - vcenter), 1e-12)
        return Normalize(vmin=vcenter - half, vmax=vcenter + half)
    vmin = min(lo, vcenter - 1e-12)
    vmax = max(hi, vcenter + 1e-12)
    return TwoSlopeNorm(vmin=vmin, vcenter=vcenter, vmax=vmax)


def _srgb_to_linear(channel: float) -> float:
    """Convert one sRGB channel in [0, 1] to linear light."""
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _relative_luminance(color: object) -> float:
    """Compute WCAG 2.1 relative luminance for any Matplotlib color."""
    r, g, b, _ = to_rgba(color)
    return (
        0.2126 * _srgb_to_linear(r)
        + 0.7152 * _srgb_to_linear(g)
        + 0.0722 * _srgb_to_linear(b)
    )


def contrast_text_color(
    bg_color: object, *, dark: str = THEME.ink, light: str = "#ffffff"
) -> str:
    """Choose ``dark`` or ``light`` text for maximum WCAG contrast over ``bg_color``."""
    lum_bg = _relative_luminance(bg_color)
    lum_dark = _relative_luminance(dark)
    lum_light = _relative_luminance(light)
    cr_dark = (max(lum_bg, lum_dark) + 0.05) / (min(lum_bg, lum_dark) + 0.05)
    cr_light = (max(lum_bg, lum_light) + 0.05) / (min(lum_bg, lum_light) + 0.05)
    return light if cr_light > cr_dark else dark


def _discover_installed_noto_serif() -> list[str]:
    """Find any already-indexed Noto Serif CJK family names on non-Linux hosts."""
    found: list[str] = []
    for entry in fontManager.ttflist:
        if "noto serif cjk" in entry.name.lower() and entry.name not in found:
            found.append(entry.name)
    return found


def setup_fonts(extra_paths: list[str] | None = None) -> list[str]:
    """Register the Noto Serif CJK font stack without duplicating registry entries.

    Sets ``font.family`` and ``axes.unicode_minus`` on global rcParams.

    Args:
        extra_paths: Optional font file paths tried before the built-in candidates.

    Returns:
        The resolved ``font.family`` list applied to rcParams.
    """
    global _PRIMARY_SERIF_FOUND
    families: list[str] = []
    primary_found = False

    for raw_path in (extra_paths or []) + CJK_SERIF_CANDIDATES:
        path_key = str(Path(raw_path))
        if path_key in _REGISTERED_FONT_PATHS:
            name = _REGISTERED_FONT_PATHS[path_key]
        else:
            if not Path(path_key).is_file():
                continue
            try:
                fontManager.addfont(path_key)
                name = FontProperties(fname=path_key).get_name()
            except (FileNotFoundError, OSError):
                continue
            _REGISTERED_FONT_PATHS[path_key] = name
        if name not in families:
            families.append(name)
        if "noto serif cjk" in name.lower() or (extra_paths and raw_path in extra_paths):
            primary_found = True

    if not primary_found:
        for installed in _discover_installed_noto_serif():
            if installed not in families:
                families.insert(0, installed)
            primary_found = True

    if "DejaVu Serif" not in families:
        families.append("DejaVu Serif")

    mpl.rcParams["font.family"] = families
    mpl.rcParams["axes.unicode_minus"] = False
    _APPROVED_FONT_FAMILIES.clear()
    _APPROVED_FONT_FAMILIES.extend(families)
    _PRIMARY_SERIF_FOUND = primary_found
    return list(families)


def tufte_style(
    extra_font_paths: list[str] | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int | None = None,
    *,
    paper: bool = False,
    preset: str | None = None,
) -> list[str]:
    """Apply the locked White + Noto Serif CJK + Cobalt Clarity house style. Call once.

    Args:
        extra_font_paths: Extra font file paths tried before the built-in serif stack.
        figsize: Explicit figure size in inches (overrides ``preset`` if both are passed).
        dpi: Override both figure and savefig DPI.
        paper: If True, switch to 300-DPI print typography (same pure-white ground,
            serif stack, and Cobalt Clarity palette).
        preset: Optional named canvas size from ``CANVAS_PRESETS`` (``"single"``,
            ``"wide"``, ``"grid"``, ``"tall"``, ``"paper_single"``, ``"paper_wide"``,
            ``"paper_landscape"``).

    Returns:
        The resolved ``font.family`` list.
    """
    family = setup_fonts(extra_font_paths)
    rc = dict(TUFTE_RC)
    if paper:
        rc.update(PAPER_RC)
    rc["axes.prop_cycle"] = mpl.cycler(color=list(THEME.categorical))

    if preset is not None:
        if preset not in CANVAS_PRESETS:
            valid = ", ".join(sorted(CANVAS_PRESETS))
            raise ValueError(f"Unknown canvas preset {preset!r}; choose from: {valid}")
        rc["figure.figsize"] = CANVAS_PRESETS[preset]
    elif paper and figsize is None:
        rc["figure.figsize"] = CANVAS_PRESETS["paper_single"]

    if figsize is not None:
        rc["figure.figsize"] = figsize
    if dpi is not None:
        rc["figure.dpi"] = dpi
        rc["savefig.dpi"] = dpi

    mpl.rcParams.update(rc)
    return family


def human_format(x: float, pos: object = None) -> str:
    """Abbreviate a single number: 1_200_000 -> '1.2M', 4300 -> '4.3K'.

    For axis ticks, prefer ``HumanFormatter`` so every tick remains unambiguous.
    """
    for unit, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(x) >= div:
            return f"{x / div:,.1f}".rstrip("0").rstrip(".") + unit
    return f"{x:,.0f}"


class HumanFormatter(Formatter):
    """Abbreviate axis ticks (1.2M, 4.3K) with minimum precision needed to stay distinct.

    Preserves the original positional signature ``(prefix, unit, max_decimals)`` while
    supporting keyword-only ``suffix``, ``signed``, and ``decimals``.
    """

    _UNITS: tuple[tuple[str, float], ...] = (
        ("B", 1e9),
        ("M", 1e6),
        ("K", 1e3),
        ("", 1.0),
    )

    def __init__(
        self,
        prefix: str = "",
        unit: str | None = None,
        max_decimals: int = 4,
        *,
        suffix: str = "",
        signed: bool = False,
        decimals: int | None = None,
    ) -> None:
        self.prefix = prefix
        self.unit = unit
        self.max_decimals = max_decimals
        self.suffix = suffix
        self.signed = signed
        self.fixed_decimals = decimals
        self._unit_suffix = ""
        self._div = 1.0
        self._decimals = decimals if decimals is not None else 0

    def _render(self, x: float, div: float, unit_suffix: str, decimals: int) -> str:
        """Format a single value under the candidate divisor, unit suffix, and decimals."""
        value = round(x / div, decimals)
        if value == 0:
            if unit_suffix:
                return f"{self.prefix}0{self.suffix}"
            return f"{self.prefix}{0.0:,.{decimals}f}{self.suffix}"
        if value < 0:
            sign = "-"
            mag = abs(value)
        else:
            sign = "+" if self.signed else ""
            mag = value
        return f"{sign}{self.prefix}{mag:,.{decimals}f}{unit_suffix}{self.suffix}"

    def _candidate_units(self, values: list[float]) -> list[tuple[str, float]]:
        """Ordered (suffix, divisor) options from preferred scale down to plain numbers."""
        unit_map = dict(self._UNITS)
        if self.unit is not None:
            return [(self.unit, unit_map.get(self.unit, 1.0))]
        peak = max((abs(v) for v in values), default=0.0)
        start_idx = len(self._UNITS) - 1
        for idx, (_, div) in enumerate(self._UNITS):
            if peak >= div:
                start_idx = idx
                break
        return list(self._UNITS[start_idx:])

    def set_locs(self, locs: Sequence[float]) -> None:
        """Select scale and decimals verifying final rendered tick-string uniqueness."""
        self.locs = locs
        values = [float(v) for v in locs if np.isfinite(v)]
        if not values:
            self._unit_suffix, self._div, self._decimals = "", 1.0, 0
            return

        candidates = self._candidate_units(values)
        unique_vals = sorted(set(values))
        target = len(unique_vals)

        if self.fixed_decimals is not None:
            unit_suffix, div = candidates[0]
            self._unit_suffix, self._div, self._decimals = unit_suffix, div, self.fixed_decimals
            return

        # Pass 1: exact + distinct rendered strings across candidate units (largest first)
        for unit_suffix, div in candidates:
            for dec in range(self.max_decimals + 1):
                rendered = {self._render(v, div, unit_suffix, dec) for v in unique_vals}
                exact = all(abs((v / div) - round(v / div, dec)) <= 1e-6 for v in unique_vals)
                if len(rendered) == target and exact:
                    self._unit_suffix, self._div, self._decimals = unit_suffix, div, dec
                    return

        # Pass 2: distinct rendered strings across candidate units within max_decimals
        for unit_suffix, div in candidates:
            for dec in range(self.max_decimals + 1):
                rendered = {self._render(v, div, unit_suffix, dec) for v in unique_vals}
                if len(rendered) == target:
                    self._unit_suffix, self._div, self._decimals = unit_suffix, div, dec
                    return

        # Pass 3: expand plain-number decimals (up to 12) for narrow ranges
        unit_suffix, div = candidates[-1]
        for dec in range(self.max_decimals + 1, 13):
            rendered = {self._render(v, div, unit_suffix, dec) for v in unique_vals}
            if len(rendered) == target:
                self._unit_suffix, self._div, self._decimals = unit_suffix, div, dec
                return

        self._unit_suffix, self._div, self._decimals = unit_suffix, div, max(self.max_decimals, 12)

    def __call__(self, x: float, pos: object = None) -> str:
        return self._render(x, self._div, self._unit_suffix, self._decimals)


def currency_formatter(symbol: str = "¥", signed: bool = False) -> HumanFormatter:
    """Return a range-aware human formatter prefixed with a currency symbol."""
    return HumanFormatter(prefix=symbol, signed=signed)


def bps_formatter(
    signed: bool = False, show_unit: bool = True, decimals: int | None = None
) -> HumanFormatter:
    """Return a range-aware basis-point formatter (no K/M scaling, optional +/- sign)."""
    return HumanFormatter(
        unit="",
        suffix=" bp" if show_unit else "",
        signed=signed,
        decimals=decimals,
    )


def percent_formatter(xmax: float = 1.0, decimals: int = 1) -> PercentFormatter:
    """Return a PercentFormatter; xmax=1.0 treats 0.123 as 12.3%, xmax=100 treats 12.3 as 12.3%."""
    return PercentFormatter(xmax=xmax, decimals=decimals)


def _explicit_bounds(ax: Axes, which: str, values: Sequence[object]) -> tuple[float, float] | None:
    """Numeric finite (min, max) using axis units; skips numeric coercion on categorical axes."""
    arr = list(values)
    if not arr:
        return None
    axis = ax.xaxis if which == "x" else ax.yaxis
    if isinstance(axis.get_converter(), mcat.StrCategoryConverter):
        return _data_bounds(ax, which)
    if isinstance(arr[0], (dt.date, dt.datetime, np.datetime64)):
        nums = np.asarray(mdates.date2num(arr), dtype=float)
    elif isinstance(arr[0], str):
        return None  # do not turn string categories like "510300" into numeric coordinates
    else:
        try:
            nums = np.asarray(arr, dtype=float)
        except (TypeError, ValueError):
            return None
    finite = nums[np.isfinite(nums)]
    if finite.size == 0:
        return None
    lo, hi = float(np.min(finite)), float(np.max(finite))
    if lo == hi:
        return None
    return lo, hi


def _data_bounds(ax: Axes, which: str) -> tuple[float, float] | None:
    """Range-frame bounds from the axes' own finite data limits."""
    interval = ax.dataLim.intervalx if which == "x" else ax.dataLim.intervaly
    lo, hi = float(interval[0]), float(interval[1])
    if not (np.isfinite(lo) and np.isfinite(hi)) or lo == hi:
        return None
    return lo, hi


def tufte_axes(
    ax: Axes,
    x_data: Sequence[object] | None = None,
    y_data: Sequence[object] | None = None,
) -> Axes:
    """Apply Tufte range-frame spines spanning only the finite data range.

    Pass ``x_data``/``y_data`` to clamp spines explicitly; omit them to use the axes'
    own data limits. Preserves hidden spines and categorical axes.
    """
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    xb = _explicit_bounds(ax, "x", x_data) if x_data is not None else _data_bounds(ax, "x")
    yb = _explicit_bounds(ax, "y", y_data) if y_data is not None else _data_bounds(ax, "y")
    if xb is not None and ax.spines["bottom"].get_visible():
        ax.spines["bottom"].set_bounds(*xb)
    if yb is not None and ax.spines["left"].get_visible():
        ax.spines["left"].set_bounds(*yb)

    ax.tick_params(direction="in", length=3.0, width=0.65)
    return ax


def _rc_font_pt(key: str, default: float) -> float:
    """Resolve a numeric or symbolic Matplotlib rcParams font size to points."""
    val = mpl.rcParams.get(key, default)
    try:
        return float(val)
    except (TypeError, ValueError):
        return float(FontProperties(size=val).get_size_in_points())


def direct_label(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    label: str,
    color: str | None = None,
    offset: tuple[float, float] = (6, 0),
    fontsize: float | None = None,
) -> Text | None:
    """Label a series at its final observation, inheriting active theme styling.

    Returns None without raising when the series is empty or its final point is non-finite.
    """
    if len(x) == 0 or len(y) == 0:
        return None
    x_end, y_end = x[-1], y[-1]
    try:
        if not (np.isfinite(float(x_end)) and np.isfinite(float(y_end))):
            return None
    except (TypeError, ValueError):
        pass  # datetime or categorical x coordinate

    resolved_color = THEME.ink if color is None else color
    resolved_size = _rc_font_pt("xtick.labelsize", 9.2) if fontsize is None else float(fontsize)
    return ax.annotate(
        label,
        xy=(x_end, y_end),
        xytext=offset,
        textcoords="offset points",
        fontsize=resolved_size,
        color=resolved_color,
        va="center",
    )


def add_label_headroom(ax: Axes, frac: float = 0.14) -> None:
    """Extend the right x-limit (linear or log scale) so direct endpoint labels fit cleanly."""
    x0, x1 = ax.get_xlim()
    if ax.get_xscale() == "log" and x0 > 0 and x1 > 0:
        ratio = (x1 / x0) ** frac
        ax.set_xlim(x0, x1 * ratio)
        return
    ax.set_xlim(x0, x1 + (x1 - x0) * frac)


def annotate_point(
    ax: Axes,
    x: float,
    y: float,
    text: str,
    color: str | None = None,
    offset: tuple[float, float] = (0, 22),
    fontsize: float | None = None,
) -> Text:
    """Annotate a notable point with a thin leader line in active theme styling."""
    resolved_color = THEME.secondary if color is None else color
    resolved_size = (
        max(8.0, _rc_font_pt("xtick.labelsize", 9.2) - 0.4) if fontsize is None else float(fontsize)
    )
    return ax.annotate(
        text,
        xy=(x, y),
        xytext=offset,
        textcoords="offset points",
        fontsize=resolved_size,
        color=resolved_color,
        ha="center",
        arrowprops=dict(arrowstyle="-", color=resolved_color, lw=0.7, alpha=0.8),
    )


def _ensure_renderer(fig: Figure) -> object:
    """Ensure ``fig`` has a drawable Agg-capable canvas and return its renderer."""
    canvas = getattr(fig, "canvas", None)
    if canvas is None or not hasattr(canvas, "get_renderer"):
        canvas = FigureCanvasAgg(fig)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        canvas.draw()
    return canvas.get_renderer()


def add_titles(
    fig: Figure,
    title: str,
    subtitle: str | None = None,
    *,
    source: str | None = None,
    x: float = 0.022,
    adjust_layout: bool = True,
) -> None:
    """Place a left-aligned finding headline, reading guide, and optional quiet source line.

    Replaces any previously placed ``add_titles`` artists on repeated calls and adapts
    cleanly to constrained, tight, and manual (``layout="none"``) figures. For paper
    embeds where LaTeX owns the caption, skip ``add_titles`` and set short ``A.``/``B.``
    panel headers via ``ax.set_title``.
    """
    # Replace prior header/footer artists if add_titles() is called more than once
    for existing in list(fig.texts):
        if getattr(existing, "_tufte_role", None) in {"header", "footer"}:
            existing.remove()

    fig_h = max(float(fig.get_figheight()), 1.0)
    is_paper_fig = float(fig.get_dpi()) >= 250.0
    title_pt = 11.8 if is_paper_fig else 13.6
    sub_pt = 8.6 if is_paper_fig else 9.3
    src_pt = 8.2

    top_pad_in = 0.14
    y_title = 1.0 - top_pad_in / fig_h
    t_artist = fig.text(
        x,
        y_title,
        title,
        ha="left",
        va="top",
        fontsize=title_pt,
        fontweight="normal",
        color=THEME.ink,
    )
    t_artist._tufte_role = "header"  # type: ignore[attr-defined]

    # Measure actual rendered title height (handles wrapping/CJK metrics faithfully)
    renderer = _ensure_renderer(fig)
    fig_h_px = max(fig_h * float(fig.get_dpi()), 1.0)
    t_bb = Text.get_window_extent(t_artist, renderer=renderer)
    y_after_header = float(t_bb.y0) / fig_h_px

    if subtitle:
        gap_frac = 0.075 / fig_h
        s_artist = fig.text(
            x,
            y_after_header - gap_frac,
            subtitle,
            ha="left",
            va="top",
            fontsize=sub_pt,
            color=THEME.secondary,
        )
        s_artist._tufte_role = "header"  # type: ignore[attr-defined]
        renderer = _ensure_renderer(fig)
        s_bb = Text.get_window_extent(s_artist, renderer=renderer)
        y_after_header = float(s_bb.y0) / fig_h_px

    rect_top = y_after_header - (0.20 / fig_h)
    rect_bottom = 0.0
    if source:
        src_artist = fig.text(
            x,
            0.09 / fig_h,
            source,
            ha="left",
            va="bottom",
            fontsize=src_pt,
            color=THEME.muted,
        )
        src_artist._tufte_role = "footer"  # type: ignore[attr-defined]
        renderer = _ensure_renderer(fig)
        src_bb = Text.get_window_extent(src_artist, renderer=renderer)
        rect_bottom = float(src_bb.y1) / fig_h_px + (0.10 / fig_h)

    if rect_top - rect_bottom < 0.45:
        print(
            f"[tufte-qc] WARN header-space: header/footer leave only "
            f"{max(rect_top - rect_bottom, 0.0) * 100:.0f}% height for plots",
            file=sys.stderr,
            flush=True,
        )

    if not adjust_layout:
        return

    engine = fig.get_layout_engine()
    if isinstance(engine, ConstrainedLayoutEngine):
        height = max(0.35, rect_top - rect_bottom)
        engine.set(rect=(0.0, rect_bottom, 1.0, height))
    elif isinstance(engine, TightLayoutEngine):
        engine.set(rect=(0.0, rect_bottom, 1.0, max(rect_bottom + 0.35, rect_top)))
    elif engine is None:
        axes_boxes = [ax.get_position() for ax in fig.axes if ax.get_visible()]
        cur_top = max((b.y1 for b in axes_boxes), default=1.0)
        cur_bot = min((b.y0 for b in axes_boxes), default=0.0)
        has_panel_titles = any(
            ax.get_title(loc="left") or ax.get_title(loc="center") or ax.get_title(loc="right")
            for ax in fig.axes
        )
        needed_top = rect_top - (0.045 if has_panel_titles else 0.0)
        kwargs: dict[str, float] = {}
        if cur_top > needed_top > 0.35:
            kwargs["top"] = needed_top
        if source:
            renderer = _ensure_renderer(fig)
            lowest_px = min(
                (
                    float(ax.get_tightbbox(renderer).y0)
                    for ax in fig.axes
                    if ax.get_visible() and ax.get_tightbbox(renderer) is not None
                ),
                default=fig_h_px,
            )
            lowest_frac = lowest_px / fig_h_px
            if lowest_frac < rect_bottom + 0.015:
                shift = (rect_bottom + 0.025) - lowest_frac
                kwargs["bottom"] = min(cur_bot + shift, 0.35)
        if kwargs:
            try:
                fig.subplots_adjust(**kwargs)
            except ValueError:
                pass


def concise_dates(ax: Axes, axis: str = "x", tz: dt.tzinfo | None = None) -> None:
    """Format a date axis with ConciseDateFormatter while preserving its time zone."""
    target = ax.xaxis if axis == "x" else ax.yaxis
    resolved_tz = tz
    if resolved_tz is None:
        units = target.get_units()
        if isinstance(units, dt.tzinfo):
            resolved_tz = units
        else:
            resolved_tz = getattr(target.get_major_locator(), "tz", None) or getattr(
                target.get_major_formatter(), "tz", None
            )
    locator = mdates.AutoDateLocator(tz=resolved_tz)
    target.set_major_locator(locator)
    target.set_major_formatter(mdates.ConciseDateFormatter(locator, tz=resolved_tz))


def sparkline(
    ax: Axes,
    data: Sequence[float],
    color: str | None = None,
    highlight_endpoints: bool = True,
) -> None:
    """Draw a minimal sparkline (no axes/labels/gridlines) using house theme tokens."""
    values = list(data)
    line_color = THEME.context if color is None else color
    ax.plot(values, color=line_color, linewidth=1.1)
    ax.set_xlim(0, max(len(values) - 1, 1))
    if highlight_endpoints and values:
        min_idx = values.index(min(values))
        max_idx = values.index(max(values))
        ax.plot(len(values) - 1, values[-1], "o", color=line_color, markersize=2.5)
        ax.plot(min_idx, values[min_idx], "o", color=THEME.negative, markersize=2.5)
        ax.plot(max_idx, values[max_idx], "o", color=THEME.positive, markersize=2.5)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def rug_marks(
    ax: Axes,
    x_data: Sequence[float],
    y_data: Sequence[float],
    color: str | None = None,
    size: float = 3.0,
) -> None:
    """Add rug marks along the axes showing marginal distributions."""
    mark_color = THEME.muted if color is None else color
    y_min = ax.get_ylim()[0]
    x_min = ax.get_xlim()[0]
    ax.plot(x_data, [y_min] * len(x_data), "|", color=mark_color, markersize=size, alpha=0.55)
    ax.plot([x_min] * len(y_data), y_data, "_", color=mark_color, markersize=size, alpha=0.55)


def _rgba_hex(color: object) -> str | None:
    """Convert any matplotlib color specification to lowercase #rrggbb (None if transparent)."""
    if color is None:
        return None
    if isinstance(color, str) and color.lower() in {"none", "auto", ""}:
        return None
    try:
        r, g, b, a = to_rgba(color)
    except (ValueError, TypeError):
        return None
    if a <= 0.02:
        return None
    return f"#{int(round(r * 255)):02x}{int(round(g * 255)):02x}{int(round(b * 255)):02x}"


def _is_neutral_gray(hx: str) -> bool:
    """Return True if #rrggbb is white, black, or low-chroma neutral gray."""
    r = int(hx[1:3], 16)
    g = int(hx[3:5], 16)
    b = int(hx[5:7], 16)
    return max(r, g, b) - min(r, g, b) <= 22


def _build_approved_hex_set() -> set[str]:
    """Approved house hexes including semantic tokens and built-in colormap ramp samples."""
    approved = {
        THEME.bg,
        THEME.ink,
        THEME.secondary,
        THEME.muted,
        THEME.spine,
        THEME.grid,
        THEME.focal,
        THEME.alert,
        THEME.control,
        THEME.warm,
        THEME.accent,
        THEME.context,
        THEME.positive,
        THEME.negative,
        THEME.text_warm,
        THEME.text_control,
        THEME.text_negative,
    }
    for cmap in (
        SEQ_CMAP,
        get_seq_cmap(extended=True),
        DIV_CMAP,
        get_div_cmap("ashare", extended=True),
        DIV_CMAP_INSTITUTIONAL,
        get_div_cmap("institutional", extended=True),
    ):
        for val in np.linspace(0.0, 1.0, 255):
            hx = _rgba_hex(cmap(float(val)))
            if hx:
                approved.add(hx)
    return approved


_APPROVED_HEX_CACHE: set[str] | None = None


def _approved_hex_set() -> set[str]:
    global _APPROVED_HEX_CACHE
    if _APPROVED_HEX_CACHE is None:
        _APPROVED_HEX_CACHE = _build_approved_hex_set()
    return _APPROVED_HEX_CACHE


def _all_visible_axes(fig: Figure) -> list[Axes]:
    """Collect all visible axes including nested child inset axes."""
    found: list[Axes] = []
    seen: set[int] = set()

    def _visit(ax: Axes) -> None:
        if id(ax) in seen or not ax.get_visible():
            return
        seen.add(id(ax))
        found.append(ax)
        for child in getattr(ax, "child_axes", ()):
            _visit(child)

    for ax in fig.axes:
        _visit(ax)
    return found


def _collect_visible_texts(fig: Figure) -> list[tuple[str, Axes | None, Text]]:
    """Collect visible, non-empty Text artists across figure, axes, legends, and insets."""
    items: list[tuple[str, Axes | None, Text]] = []
    seen: set[int] = set()

    def _add(group: str, parent_ax: Axes | None, txt: Text | None) -> None:
        if txt is None or id(txt) in seen:
            return
        if not txt.get_visible() or not txt.get_text().strip():
            return
        seen.add(id(txt))
        items.append((group, parent_ax, txt))

    for txt in fig.texts:
        _add("fig", None, txt)
    _add("fig", None, fig._suptitle)
    for leg in fig.legends:
        if leg.get_visible():
            for txt in leg.get_texts():
                _add("fig_leg", None, txt)
            _add("fig_leg", None, leg.get_title())

    for idx, ax in enumerate(_all_visible_axes(fig)):
        grp = f"ax{idx}"
        for txt in (ax.title, ax._left_title, ax._right_title):
            _add(grp, ax, txt)
        for txt in ax.texts:
            _add(grp, ax, txt)
        if ax.axison:
            _add(grp, ax, ax.xaxis.label)
            _add(grp, ax, ax.yaxis.label)
            _add(grp, ax, ax.xaxis.get_offset_text())
            _add(grp, ax, ax.yaxis.get_offset_text())

            xlo, xhi = sorted(ax.get_xlim())
            for tick in list(ax.xaxis.get_major_ticks()) + list(ax.xaxis.get_minor_ticks()):
                loc = float(tick.get_loc())
                if xlo - 1e-9 <= loc <= xhi + 1e-9:
                    _add(grp, ax, tick.label1)
                    _add(grp, ax, tick.label2)
            ylo, yhi = sorted(ax.get_ylim())
            for tick in list(ax.yaxis.get_major_ticks()) + list(ax.yaxis.get_minor_ticks()):
                loc = float(tick.get_loc())
                if ylo - 1e-9 <= loc <= yhi + 1e-9:
                    _add(grp, ax, tick.label1)
                    _add(grp, ax, tick.label2)

        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            for txt in leg.get_texts():
                _add(f"{grp}_leg", ax, txt)
            _add(f"{grp}_leg", ax, leg.get_title())
    return items


def _missing_glyphs_for_stack(texts: list[tuple[str, Axes | None, Text]]) -> list[str]:
    """Check whether any rendered characters are missing from the resolved font stack."""
    font_paths: list[str] = []
    for fam in _APPROVED_FONT_FAMILIES or ["DejaVu Serif"]:
        try:
            path = fontManager.findfont(FontProperties(family=fam), fallback_to_default=False)
            if path not in font_paths:
                font_paths.append(path)
        except ValueError:
            continue
    if not font_paths:
        return []

    charmaps: list[set[int]] = []
    for path in font_paths:
        try:
            charmaps.append(set(FT2Font(path).get_charmap().keys()))
        except OSError:
            continue
    if not charmaps:
        return []
    covered = set().union(*charmaps)

    missing: list[str] = []
    seen_ch: set[str] = set()
    for _, _, txt in texts:
        raw = txt.get_text()
        if "$" in raw:
            continue  # mathtext is rendered by Matplotlib's own math font stack
        for ch in raw:
            if ch.isspace() or ord(ch) < 32 or ch in seen_ch:
                continue
            if ord(ch) not in covered:
                seen_ch.add(ch)
                missing.append(ch)
                if len(missing) >= 6:
                    return missing
    return missing


def _union_span(intervals: list[tuple[float, float]]) -> float:
    """Measure the union length of 1D intervals, excluding gaps between disjoint intervals."""
    if not intervals:
        return 0.0
    ordered = sorted(intervals)
    total = 0.0
    cur_lo, cur_hi = ordered[0]
    for lo, hi in ordered[1:]:
        if lo <= cur_hi:
            cur_hi = max(cur_hi, hi)
        else:
            total += max(0.0, cur_hi - cur_lo)
            cur_lo, cur_hi = lo, hi
    total += max(0.0, cur_hi - cur_lo)
    return total


def _resolve_dpi(fig: Figure, dpi: int | float | str | None) -> int:
    """Resolve explicit DPI or symmetrically preserve the figure's own DPI."""
    if dpi is None or (isinstance(dpi, str) and dpi.lower() == "figure"):
        return int(round(float(fig.get_dpi())))
    return int(round(float(dpi)))


def audit_figure(
    fig: Figure,
    *,
    allow_custom_colors: bool = False,
    allow_custom_fonts: bool = False,
    allow_custom_ground: bool = False,
) -> list[str]:
    """Run non-blocking visual QC checks on a rendered figure and return warning strings.

    Checks ground opacity/color, primary font availability and drift, glyph coverage,
    off-palette colors (per-artist, preserving colormap exemptions), diverging colormap
    centering, duplicate visible ticks, tiny text, canvas bounds, canvas/axes clipping,
    cross-panel text overlaps (measuring annotation text without leader arrows), and
    union plot-area height ratio. Never raises on QC findings.
    """
    issues: list[str] = []
    renderer = _ensure_renderer(fig)
    fig_w_in, fig_h_in = float(fig.get_figwidth()), float(fig.get_figheight())
    dpi = float(fig.get_dpi())
    fig_w_px = fig_w_in * dpi
    fig_h_px = fig_h_in * dpi
    clip_pad_px = max(2.0, 2.0 * dpi / 72.0)  # physical 2 pt tolerance

    visible_axes = _all_visible_axes(fig)

    # 1. Ground color and opacity check (figure + visible axes)
    if not allow_custom_ground:
        fig_rgba = to_rgba(fig.get_facecolor())
        fig_bg = _rgba_hex(fig_rgba)
        if fig_rgba[3] < 0.99 or fig_bg != THEME.bg:
            issues.append(
                f"ground-drift: figure facecolor is {fig_bg} (alpha={fig_rgba[3]:.2f}), expected opaque {THEME.bg}"
            )
        bad_ax_bg: set[str] = set()
        for ax in visible_axes:
            if not ax.get_frame_on():
                continue
            ax_rgba = to_rgba(ax.get_facecolor())
            ax_bg = _rgba_hex(ax_rgba)
            if ax_rgba[3] > 0.02 and ax_bg != THEME.bg:
                bad_ax_bg.add(f"{ax_bg} (alpha={ax_rgba[3]:.2f})")
        if bad_ax_bg:
            issues.append(
                f"ground-drift: axes facecolor(s) {sorted(bad_ax_bg)}, expected {THEME.bg}"
            )

    # 2. Canvas width band check
    if fig_w_in > 13.8:
        issues.append(
            f"oversized-canvas: width {fig_w_in:.1f} in > 13.8 in; small text shrinks at reading width"
        )
    elif fig_w_in < 4.5:
        issues.append(f"undersized-canvas: width {fig_w_in:.1f} in < 4.5 in")

    # 3. Font availability check
    if not allow_custom_fonts and _APPROVED_FONT_FAMILIES and not _PRIMARY_SERIF_FOUND:
        issues.append(
            f"font-fallback: Noto Serif CJK not found; using fallback stack {_APPROVED_FONT_FAMILIES}"
        )

    # 4. Text audits: font drift, glyph coverage, tiny text, clipping, cross-panel overlap
    approved_primary = set(_APPROVED_FONT_FAMILIES) - {"DejaVu Serif"}
    if not _PRIMARY_SERIF_FOUND:
        approved_primary = set(_APPROVED_FONT_FAMILIES) or {"DejaVu Serif"}

    texts = _collect_visible_texts(fig)
    rogue_fonts: set[str] = set()
    tiny_samples: list[str] = []
    clipped_samples: list[str] = []
    bboxes: list[tuple[str, str, tuple[float, float, float, float]]] = []

    for grp, parent_ax, txt in texts:
        snippet = txt.get_text().strip().replace("\n", " ")[:36]
        size_pt = float(txt.get_fontsize())
        eff_pt_900 = size_pt * min(1.0, 9.375 / max(fig_w_in, 1.0))
        if size_pt < 7.2 or eff_pt_900 < 5.6:
            tiny_samples.append(f"'{snippet}' ({size_pt:.1f} pt)")

        if not allow_custom_fonts:
            fams = txt.get_fontfamily()
            primary_fam = fams[0] if isinstance(fams, list) and fams else str(fams)
            if primary_fam not in approved_primary:
                rogue_fonts.add(primary_fam)

        try:
            # Measure text extent without Annotation leader arrow to prevent false overlaps
            if isinstance(txt, Annotation):
                bb = Text.get_window_extent(txt, renderer=renderer)
            else:
                bb = txt.get_window_extent(renderer=renderer)
        except Exception:
            continue
        if bb.width <= 0.5 or bb.height <= 0.5:
            continue

        if (
            bb.x0 < -clip_pad_px
            or bb.y0 < -clip_pad_px
            or bb.x1 > fig_w_px + clip_pad_px
            or bb.y1 > fig_h_px + clip_pad_px
        ):
            clipped_samples.append(f"'{snippet}'")
        elif parent_ax is not None and txt in parent_ax.texts and txt.get_clip_on():
            clip_box = txt.get_clip_box()
            if clip_box is not None and (
                bb.x0 < clip_box.x0 - clip_pad_px
                or bb.y0 < clip_box.y0 - clip_pad_px
                or bb.x1 > clip_box.x1 + clip_pad_px
                or bb.y1 > clip_box.y1 + clip_pad_px
            ):
                clipped_samples.append(f"'{snippet}' (axes-clipped)")

        bboxes.append((grp, snippet, (float(bb.x0), float(bb.y0), float(bb.x1), float(bb.y1))))

    if rogue_fonts:
        issues.append(
            f"font-drift: non-house font(s) {sorted(rogue_fonts)} (expected Noto Serif CJK via tufte_style)"
        )
    if not allow_custom_fonts:
        missing_ch = _missing_glyphs_for_stack(texts)
        if missing_ch:
            issues.append(f"font-fallback: missing glyph(s) for {''.join(missing_ch)!r}")
    if tiny_samples:
        issues.append(
            f"tiny-text: {len(tiny_samples)} label(s) too small, e.g. {', '.join(tiny_samples[:3])}"
        )
    if clipped_samples:
        issues.append(
            f"clipping: {len(clipped_samples)} text artist(s) clipped, e.g. {', '.join(clipped_samples[:3])}"
        )

    # Cross-panel and intra-panel overlap detection in shared display coordinates
    min_ov_px = max(3.0, 2.5 * dpi / 72.0)
    overlaps: list[str] = []
    for i in range(len(bboxes)):
        g1, s1, (ax0, ay0, ax1, ay1) = bboxes[i]
        a_area = (ax1 - ax0) * (ay1 - ay0)
        for j in range(i + 1, len(bboxes)):
            g2, s2, (bx0, by0, bx1, by1) = bboxes[j]
            ix = min(ax1, bx1) - max(ax0, bx0)
            iy = min(ay1, by1) - max(ay0, by0)
            if ix < min_ov_px or iy < min_ov_px:
                continue
            b_area = (bx1 - bx0) * (by1 - by0)
            frac = (ix * iy) / max(min(a_area, b_area), 1.0)
            if frac >= 0.25:
                tag = "cross-panel " if g1 != g2 and "fig" not in (g1, g2) else ""
                overlaps.append(f"{tag}'{s1}' x '{s2}'")
                if len(overlaps) >= 3:
                    break
        if len(overlaps) >= 3:
            break
    if overlaps:
        issues.append(f"text-overlap: {'; '.join(overlaps)}")

    # 5. Duplicate visible tick labels check
    dup_axes: list[str] = []
    for idx, ax in enumerate(visible_axes):
        if not ax.axison:
            continue
        for axis_name, axis_obj, lim in (
            ("x", ax.xaxis, sorted(ax.get_xlim())),
            ("y", ax.yaxis, sorted(ax.get_ylim())),
        ):
            fmt = axis_obj.get_major_formatter()
            loc_obj = axis_obj.get_major_locator()
            if isinstance(axis_obj.get_converter(), mcat.StrCategoryConverter):
                continue
            if isinstance(fmt, (mpl.ticker.FixedFormatter, mpl.ticker.FuncFormatter)) and isinstance(
                loc_obj, mpl.ticker.FixedLocator
            ):
                continue  # explicit manual/grouped category labels may repeat intentionally
            loc_to_lbl: dict[float, str] = {}
            for tick in axis_obj.get_major_ticks():
                loc = float(tick.get_loc())
                if not (lim[0] - 1e-12 <= loc <= lim[1] + 1e-12):
                    continue
                if tick.label1.get_visible():
                    txt_val = tick.label1.get_text().strip()
                    if txt_val:
                        loc_to_lbl[loc] = txt_val
            if len(loc_to_lbl) > 1 and len(set(loc_to_lbl.values())) < len(loc_to_lbl):
                dup_axes.append(f"ax{idx}.{axis_name}")
    if dup_axes:
        issues.append(f"duplicate-tick-labels: collapsed tick labels on {', '.join(dup_axes)}")

    # 6. Per-artist palette compliance & diverging colormap centering check
    approved_hex = _approved_hex_set()
    off_palette: set[str] = set()
    off_center_cmaps: list[str] = []

    def _check_color(col: object) -> None:
        hx = _rgba_hex(col)
        if hx and hx not in approved_hex and not _is_neutral_gray(hx):
            off_palette.add(hx)

    for idx, ax in enumerate(visible_axes):
        # Check diverging colormap centering on images & colormapped collections
        for mappable in list(ax.images) + [c for c in ax.collections if c.get_array() is not None]:
            if not mappable.get_visible():
                continue
            cmap_name = getattr(mappable.cmap, "name", "")
            arr = mappable.get_array()
            if "tufte_div_" in cmap_name and arr is not None:
                vals = np.asarray(arr, dtype=float)
                finite = vals[np.isfinite(vals)]
                if finite.size:
                    zero_pos = float(mappable.norm(0.0))
                    if abs(zero_pos - 0.5) > 0.04:
                        off_center_cmaps.append(f"ax{idx} (0 maps to {zero_pos:.2f}, expected 0.50)")

        if allow_custom_colors:
            continue

        for line in ax.lines:
            if not line.get_visible():
                continue
            _check_color(line.get_color())
            if line.get_marker() not in {None, "", "None", " "}:
                _check_color(line.get_markerfacecolor())
                _check_color(line.get_markeredgecolor())
        for patch in ax.patches:
            if not patch.get_visible():
                continue
            _check_color(patch.get_facecolor())
            if patch.get_linewidth() > 0:
                _check_color(patch.get_edgecolor())
        for coll in ax.collections:
            if not coll.get_visible() or coll.get_array() is not None:
                continue  # continuous colormapped artists exempt from discrete hex list
            for fc in coll.get_facecolor():
                _check_color(fc)
            for ec in coll.get_edgecolor():
                _check_color(ec)
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            for handle in getattr(leg, "legend_handles", ()):
                if hasattr(handle, "get_color"):
                    _check_color(handle.get_color())
                if hasattr(handle, "get_facecolor"):
                    fc = handle.get_facecolor()
                    if isinstance(fc, np.ndarray) and fc.ndim == 2:
                        for row in fc:
                            _check_color(row)
                    else:
                        _check_color(fc)

    if not allow_custom_colors:
        for _, _, txt in texts:
            _check_color(txt.get_color())
        if off_palette:
            sample = ", ".join(sorted(off_palette)[:6])
            issues.append(
                f"palette-drift: off-theme color(s) [{sample}]; prefer THEME tokens (or pass allow_custom_colors=True)"
            )
    if off_center_cmaps:
        issues.append(
            f"colormap-center: diverging colormap not zero-centered on {', '.join(off_center_cmaps)}; use centered_norm()"
        )

    # 7. Union plot-area height ratio check (excludes inter-row gaps, colorbars, and axis-off cards)
    data_intervals = [
        (float(ax.get_position().y0), float(ax.get_position().y1))
        for ax in fig.axes
        if ax.get_visible() and ax.axison and ax.get_position().width > 0.08
    ]
    if data_intervals:
        y_span = _union_span(data_intervals)
        if y_span < _PLOT_HEIGHT_MIN_RATIO:
            issues.append(
                f"low-plot-ratio: data axes cover {y_span * 100:.0f}% of canvas height "
                f"(target >= {_PLOT_HEIGHT_MIN_RATIO * 100:.0f}%)"
            )

    return issues


def save_figure(
    fig: Figure,
    path: str | Path,
    *,
    dpi: int | float | str | None = None,
    check: bool = True,
    allow_custom_colors: bool = False,
    allow_custom_fonts: bool = False,
    allow_custom_ground: bool = False,
    close: bool = True,
) -> list[str]:
    """Save a fixed-canvas opaque figure (no tight cropping), verify size, and emit warn-only QC.

    QC diagnostics never raise exceptions and never block saving (even when callers
    enable warnings-as-errors or use non-Agg canvases). Genuine rendering or filesystem
    errors still propagate normally.

    Args:
        fig: Matplotlib Figure to export.
        path: Output file path (PNG, PDF, etc.).
        dpi: Optional DPI override (numeric or ``"figure"``; defaults to figure/paper DPI).
        check: If True, run ``audit_figure()`` at the actual export resolution.
        allow_custom_colors: Skip discrete off-palette checks.
        allow_custom_fonts: Skip house serif font checks.
        allow_custom_ground: Skip opaque white background checks (e.g., dark themes).
        close: Close ``fig`` after export (default True).

    Returns:
        List of QC warning strings (empty when clean).
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    save_dpi = _resolve_dpi(fig, dpi)
    fig_w, fig_h = float(fig.get_figwidth()), float(fig.get_figheight())

    issues: list[str] = []
    if check:
        prev_dpi = float(fig.get_dpi())
        prev_canvas = getattr(fig, "canvas", None)
        try:
            if abs(prev_dpi - save_dpi) > 0.5:
                fig.set_dpi(save_dpi)
            with warnings.catch_warnings():
                warnings.simplefilter("always")
                issues = audit_figure(
                    fig,
                    allow_custom_colors=allow_custom_colors,
                    allow_custom_fonts=allow_custom_fonts,
                    allow_custom_ground=allow_custom_ground,
                )
        except Exception as exc:
            issues = [f"qc-unavailable: audit failed safely ({type(exc).__name__}: {exc})"]
        finally:
            if prev_canvas is not None and getattr(fig, "canvas", None) is not prev_canvas:
                fig.set_canvas(prev_canvas)
            if abs(float(fig.get_dpi()) - prev_dpi) > 0.5:
                fig.set_dpi(prev_dpi)

    transparent = False if not allow_custom_ground else bool(mpl.rcParams.get("savefig.transparent", False))
    render_warns: list[str] = []
    with warnings.catch_warnings(record=True) as caught_export:
        warnings.simplefilter("always")
        with mpl.rc_context({"savefig.bbox": "standard"}):
            fig.savefig(
                out,
                dpi=save_dpi,
                bbox_inches=None,
                transparent=transparent,
                facecolor=fig.get_facecolor(),
            )
    for rec in caught_export:
        text = str(rec.message)
        if "missing from font" in text.lower() or "glyph" in text.lower():
            if not any(m.startswith("font-fallback:") for m in issues) and text not in render_warns:
                render_warns.append(text)
    if render_warns:
        issues.append(f"font-fallback: {render_warns[0]}")
    if close:
        import matplotlib.pyplot as plt

        plt.close(fig)

    px_info = ""
    if out.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        with Image.open(out) as im:
            actual_px = im.size
            px_info = f" px={actual_px}"
            if check:
                expected_px = (int(round(fig_w * save_dpi)), int(round(fig_h * save_dpi)))
                if abs(actual_px[0] - expected_px[0]) > 2 or abs(actual_px[1] - expected_px[1]) > 2:
                    issues.append(
                        f"output-size-drift: exported {actual_px} px, expected {expected_px} px"
                    )
                if not allow_custom_ground and "A" in im.getbands():
                    alpha_min, _ = im.getchannel("A").getextrema()
                    if alpha_min < 255:
                        issues.append(
                            f"output-size-drift: exported raster has transparency (min alpha={alpha_min})"
                        )

    print(
        f"saved={out}{px_info} fig_in=({fig_w:.2f},{fig_h:.2f}) dpi={save_dpi} qc_warnings={len(issues)}",
        flush=True,
    )
    for msg in issues:
        print(f"[tufte-qc] WARN {msg}", file=sys.stderr, flush=True)
    return issues
