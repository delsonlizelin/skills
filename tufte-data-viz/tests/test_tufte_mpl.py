"""Deterministic synthetic regression tests for tufte_mpl.py.

Run from the tufte-data-viz directory without any private host paths or datasets:
    PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}" python -m unittest discover -s tests -v
"""

from __future__ import annotations

import datetime as dt
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.backends.backend_pdf import FigureCanvasPdf  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.font_manager import fontManager  # noqa: E402
from PIL import Image  # noqa: E402

import tufte_mpl  # noqa: E402
from tufte_mpl import (  # noqa: E402
    DIV_CMAP,
    SEQ_CMAP,
    THEME,
    HumanFormatter,
    add_label_headroom,
    add_titles,
    audit_figure,
    centered_norm,
    concise_dates,
    contrast_text_color,
    direct_label,
    save_figure,
    tufte_axes,
    tufte_style,
)


def _non_fallback(issues: list[str]) -> list[str]:
    """Filter out host-dependent font-fallback warnings when testing unrelated invariants."""
    return [msg for msg in issues if not msg.startswith("font-fallback:")]


class TestHumanFormatter(unittest.TestCase):
    def test_positional_backwards_compatibility(self) -> None:
        fmt1 = HumanFormatter("$", "K", 2)
        fmt1.set_locs([1000.0, 2000.0])
        self.assertEqual([fmt1(1000.0), fmt1(2000.0)], ["$1K", "$2K"])

        fmt2 = HumanFormatter("$", "K")
        fmt2.set_locs([1000.0, 2000.0])
        self.assertEqual([fmt2(1000.0), fmt2(2000.0)], ["$1K", "$2K"])

    def test_final_rendered_string_uniqueness(self) -> None:
        fmt_b = HumanFormatter()
        locs_b = [1_000_000_000.0, 1_000_000_001.0]
        fmt_b.set_locs(locs_b)
        labels_b = [fmt_b(v) for v in locs_b]
        self.assertEqual(len(set(labels_b)), 2, f"Collapsed billion ticks: {labels_b}")

        fmt_tiny = HumanFormatter()
        locs_tiny = [-0.00001, 0.0, 0.00001]
        fmt_tiny.set_locs(locs_tiny)
        labels_tiny = [fmt_tiny(v) for v in locs_tiny]
        self.assertEqual(len(set(labels_tiny)), 3, f"Collapsed tiny ticks: {labels_tiny}")


class TestConciseDates(unittest.TestCase):
    def test_preserves_aware_timezone(self) -> None:
        tufte_style(preset="single")
        cst = dt.timezone(dt.timedelta(hours=8))
        ts = [
            dt.datetime(2026, 12, 14, 9, 30, tzinfo=cst),
            dt.datetime(2026, 12, 14, 10, 30, tzinfo=cst),
            dt.datetime(2026, 12, 14, 11, 30, tzinfo=cst),
        ]
        fig, ax = plt.subplots()
        ax.plot(ts, [1.0, 2.0, 1.5])
        concise_dates(ax)
        fig.canvas.draw()
        labels = [lbl.get_text() for lbl in ax.get_xticklabels() if lbl.get_text().strip()]
        joined = " ".join(labels)
        plt.close(fig)
        self.assertIn("09:30", joined)
        self.assertNotIn("01:30", joined)


class TestColormapsAndContrast(unittest.TestCase):
    def test_exact_endpoints_and_neutral_center(self) -> None:
        self.assertEqual(tufte_mpl._rgba_hex(SEQ_CMAP(0.0)), "#ffffff")
        self.assertEqual(tufte_mpl._rgba_hex(SEQ_CMAP(1.0)), THEME.focal)
        self.assertEqual(tufte_mpl._rgba_hex(DIV_CMAP(0.0)), THEME.negative)
        self.assertEqual(tufte_mpl._rgba_hex(DIV_CMAP(0.5)), "#ffffff")
        self.assertEqual(tufte_mpl._rgba_hex(DIV_CMAP(1.0)), THEME.positive)

    def test_centered_norm_maps_zero_to_midpoint(self) -> None:
        norm_sym = centered_norm([-1.0, 9.0], symmetric=True)
        self.assertAlmostEqual(float(norm_sym(0.0)), 0.5, places=6)
        norm_asym = centered_norm([-1.0, 9.0], symmetric=False)
        self.assertAlmostEqual(float(norm_asym(0.0)), 0.5, places=6)

    def test_contrast_text_color(self) -> None:
        self.assertEqual(contrast_text_color("#ffffff"), THEME.ink)
        self.assertEqual(contrast_text_color(THEME.focal), "#ffffff")
        self.assertEqual(contrast_text_color(THEME.positive), "#ffffff")


class TestHelpersEdgeCases(unittest.TestCase):
    def test_tufte_axes_nan_and_numeric_string_categories(self) -> None:
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        cats = ["510300", "510500"]
        ax.bar(cats, [1.0, 2.0])
        tufte_axes(ax, x_data=cats, y_data=[1.0, 2.0, float("nan")])
        x_bounds = ax.spines["bottom"].get_bounds()
        y_bounds = ax.spines["left"].get_bounds()
        plt.close(fig)
        assert x_bounds is not None and y_bounds is not None
        self.assertLess(abs(x_bounds[1]), 10.0)
        self.assertEqual(y_bounds, (1.0, 2.0))

    def test_direct_label_and_log_headroom(self) -> None:
        tufte_style(preset="single")
        mpl.rcParams["xtick.labelsize"] = "medium"
        fig, ax = plt.subplots()
        ax.set_xscale("log")
        ax.plot([1.0, 100.0, 10_000.0], [1.0, 2.0, 3.0])
        self.assertIsNone(direct_label(ax, [], [], "Empty"))
        self.assertIsNone(direct_label(ax, [1.0], [float("nan")], "NaN"))
        lbl = direct_label(ax, [1.0, 10_000.0], [1.0, 3.0], "Valid")
        self.assertIsNotNone(lbl)
        add_label_headroom(ax, frac=0.14)
        _, x1 = ax.get_xlim()
        plt.close(fig)
        self.assertGreater(x1, 30_000.0)

    def test_add_titles_replaces_and_handles_manual_footer(self) -> None:
        tufte_style(preset="single")
        fig, ax = plt.subplots(layout="none")
        ax.plot([0, 1], [0, 1])
        ax.set_xlabel("Time")
        add_titles(fig, "First title", "First guide", source="First source")
        add_titles(fig, "Second title", "Second guide", source="Second source")
        header_texts = [t.get_text() for t in fig.texts]
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertEqual(len(header_texts), 3)
        self.assertNotIn("First title", header_texts)
        self.assertEqual(_non_fallback(issues), [])

    def test_font_registration_is_idempotent(self) -> None:
        tufte_style(preset="single")
        n_before = len(fontManager.ttflist)
        tufte_style(preset="wide")
        tufte_style(paper=True)
        n_after = len(fontManager.ttflist)
        self.assertEqual(n_before, n_after)


class TestSaveFigureAndQC(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_nonblocking_on_direct_figure_pdf_warnings_as_errors_and_dpi_figure(self) -> None:
        tufte_style(preset="single")
        # Direct Figure() without pyplot
        fig_direct = Figure(figsize=(8.2, 4.6), dpi=150)
        ax_d = fig_direct.add_subplot(111)
        ax_d.plot([0, 1], [0, 1], color=THEME.focal)
        out_png = self.tmp_dir / "direct.png"
        save_figure(fig_direct, out_png)
        self.assertTrue(out_png.exists() and out_png.stat().st_size > 0)

        # FigureCanvasPdf + warnings-as-errors + dpi="figure"
        fig_pdf = Figure(figsize=(8.2, 4.6), dpi=150)
        FigureCanvasPdf(fig_pdf)
        ax_p = fig_pdf.add_subplot(111)
        ax_p.plot([0, 1], [0, 1], color="#ff00ff")  # intentional QC warning
        out_pdf = self.tmp_dir / "direct.pdf"
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            issues = save_figure(fig_pdf, out_pdf, dpi="figure")
        self.assertTrue(out_pdf.exists() and out_pdf.stat().st_size > 0)
        self.assertTrue(any(m.startswith("palette-drift:") for m in issues))

    def test_fixed_canvas_opaque_ground_and_mixed_paper_dpi(self) -> None:
        # Ambient tight bbox + transparent=True must not corrupt house export
        tufte_style(preset="single")
        mpl.rcParams["savefig.bbox"] = "tight"
        mpl.rcParams["savefig.transparent"] = True
        fig_s, ax_s = plt.subplots()
        ax_s.plot([0, 1], [0, 1], color=THEME.focal)
        out_s = self.tmp_dir / "fixed.png"
        issues_s = save_figure(fig_s, out_s)
        with Image.open(out_s) as im:
            self.assertEqual(im.size, (1230, 690))
            if "A" in im.getbands():
                self.assertEqual(im.getchannel("A").getextrema()[0], 255)
        self.assertEqual(_non_fallback(issues_s), [])

        # Direction 1: Create paper (300 DPI) -> switch standalone (150 DPI) -> save paper
        tufte_style(paper=True, preset="paper_single")
        fig_p, ax_p = plt.subplots()
        ax_p.plot([0, 1], [0, 1], color=THEME.focal)
        tufte_style(preset="single")
        out_p = self.tmp_dir / "paper.png"
        issues_p = save_figure(fig_p, out_p)
        with Image.open(out_p) as im:
            self.assertEqual(im.size, (1920, 1140))
        self.assertEqual(_non_fallback(issues_p), [])

        # Direction 2: Create standalone (150 DPI) -> switch paper (300 DPI) -> title & save standalone
        tufte_style(preset="single")
        fig_rev, ax_rev = plt.subplots()
        ax_rev.plot([0, 1], [0, 1], color=THEME.focal)
        tufte_style(paper=True, preset="paper_single")
        add_titles(fig_rev, "Standalone headline stays 13.6 pt")
        self.assertAlmostEqual(float(fig_rev.texts[0].get_fontsize()), 13.6, places=1)
        out_rev = self.tmp_dir / "standalone_after_paper.png"
        issues_rev = save_figure(fig_rev, out_rev)
        with Image.open(out_rev) as im:
            self.assertEqual(im.size, (1230, 690))
        self.assertEqual(_non_fallback(issues_rev), [])

    def test_missing_noto_cjk_chinese_under_warnings_as_errors(self) -> None:
        with (
            mock.patch.object(tufte_mpl, "CJK_SERIF_CANDIDATES", []),
            mock.patch.object(tufte_mpl, "_discover_installed_noto_serif", return_value=[]),
            mock.patch.dict(tufte_mpl._REGISTERED_FONT_PATHS, {}, clear=True),
        ):
            tufte_style(preset="single")
            fig, ax = plt.subplots()
            ax.plot([0, 1], [0, 1], color=THEME.focal)
            out_cjk = self.tmp_dir / "missing_cjk.png"
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                add_titles(fig, "中文标题测试")
                issues = save_figure(fig, out_cjk)
            self.assertTrue(out_cjk.exists() and out_cjk.stat().st_size > 0)
            self.assertTrue(any(m.startswith("font-fallback:") for m in issues))
        tufte_style(preset="single")

    def test_isolated_qc_detectors(self) -> None:
        # 1. Axes non-white background
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.set_facecolor("#fffff8")
        ax.plot([0, 1], [0, 1], color=THEME.focal)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertEqual({m.split(":", 1)[0] for m in _non_fallback(issues)}, {"ground-drift"})

        # 2. Magenta line over heatmap still caught; invisible magenta line ignored
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.imshow(np.array([[0.0, 1.0], [0.5, 0.8]]), cmap=SEQ_CMAP, vmin=0, vmax=1)
        ax.plot([0, 1], [0, 1], color="#ff00ff")
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("palette-drift", {m.split(":", 1)[0] for m in issues})

        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], color=THEME.focal)
        ax.plot([0, 1], [1, 0], color="#ff00ff", visible=False)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertEqual(_non_fallback(issues), [])

        # 3. Uncentered diverging heatmap (mixed-sign AND positive-only) caught; centered_norm passes
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.imshow(np.array([[-1.0, 9.0], [0.0, 4.0]]), cmap=DIV_CMAP)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("colormap-center", {m.split(":", 1)[0] for m in issues})

        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.imshow(np.array([[1.0, 2.0], [3.0, 4.0]]), cmap=DIV_CMAP)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("colormap-center", {m.split(":", 1)[0] for m in issues})

        tufte_style(preset="single")
        fig, ax = plt.subplots()
        mat = np.array([[-1.0, 9.0], [0.0, 4.0]])
        ax.imshow(mat, cmap=DIV_CMAP, norm=centered_norm(mat))
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertNotIn("colormap-center", {m.split(":", 1)[0] for m in issues})

        # 4. Cross-panel overlap caught; annotation leader does not cause false overlap
        tufte_style(preset="wide")
        fig, (ax1, ax2) = plt.subplots(1, 2, layout="none")
        fig.subplots_adjust(left=0.08, right=0.95, top=0.85, bottom=0.15, wspace=0.05)
        ax1.plot([0, 1], [0, 1], color=THEME.focal)
        ax2.plot([0, 1], [0, 1], color=THEME.focal)
        ax1.text(1.05, 0.5, "Collision text across panels", transform=ax1.transAxes)
        ax2.text(0.02, 0.5, "Collision text across panels", transform=ax2.transAxes)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("text-overlap", {m.split(":", 1)[0] for m in issues})

        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], color=THEME.focal)
        ax.annotate(
            "Top note",
            xy=(0.9, 0.9),
            xytext=(0.1, 0.15),
            arrowprops=dict(arrowstyle="-", color=THEME.focal, lw=0.7),
        )
        ax.text(0.5, 0.5, "Middle label")
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertNotIn("text-overlap", {m.split(":", 1)[0] for m in issues})

        # 5. Union plot-area height check catches two 15% rows separated by a big gap
        tufte_style(preset="single")
        fig = plt.figure(figsize=(8.2, 4.6), layout="none")
        ax_top = fig.add_axes([0.12, 0.72, 0.80, 0.15])
        ax_bot = fig.add_axes([0.12, 0.12, 0.80, 0.15])
        ax_top.plot([0, 1], [0, 1], color=THEME.focal)
        ax_bot.plot([0, 1], [0, 1], color=THEME.focal)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("low-plot-ratio", {m.split(":", 1)[0] for m in issues})

        # 6. Axes-clipped text inside axes is caught while outside axis/tick labels pass
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], color=THEME.focal)
        ax.text(0.95, 0.5, "Clipped inside axes edge", clip_on=True)
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("clipping", {m.split(":", 1)[0] for m in issues})

        # 7. Duplicate numeric tick labels caught; intentional grouped FixedFormatter passes
        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.plot([0.0, 0.4], [0.0, 0.4], color=THEME.focal)
        ax.set_xticks([0.0, 0.2, 0.4])
        ax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%.0f"))
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertIn("duplicate-tick-labels", {m.split(":", 1)[0] for m in issues})

        tufte_style(preset="single")
        fig, ax = plt.subplots()
        ax.bar([0, 1, 3, 4], [1, 2, 3, 4], color=THEME.focal)
        ax.set_xticks([0, 1, 3, 4])
        ax.set_xticklabels(["Q1", "Q2", "Q1", "Q2"])
        issues = audit_figure(fig)
        plt.close(fig)
        self.assertNotIn("duplicate-tick-labels", {m.split(":", 1)[0] for m in issues})

        # 8. Simulated missing Noto Serif triggers font-fallback warning
        with mock.patch.object(tufte_mpl, "_PRIMARY_SERIF_FOUND", False):
            tufte_style(preset="single")
            tufte_mpl._PRIMARY_SERIF_FOUND = False
            fig, ax = plt.subplots()
            ax.plot([0, 1], [0, 1], color=THEME.focal)
            issues = audit_figure(fig)
            plt.close(fig)
            self.assertIn("font-fallback", {m.split(":", 1)[0] for m in issues})
        tufte_style(preset="single")  # restore host primary flag


if __name__ == "__main__":
    unittest.main()
