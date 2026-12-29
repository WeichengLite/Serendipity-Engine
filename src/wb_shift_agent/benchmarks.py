"""Deterministic Synthetic Western Blot Benchmark Image Generator for v2.0 Demos & Automated Tests.

Generates realistic grayscale blot membranes (with physical Gaussian band spreads, subtle membrane texture,
and calibrated anomalies) to demonstrate and test all 5 Unusual Pattern & Anomaly Discovery classes:
1. PROTAC Dose-Response Benchmark: Hook-effect U-curve + Mid-Dose Poly-Ub Ladder + High-Dose Stacking Aggregate
2. Technical Artifact vs. True Biology Triage Benchmark: ECL Burnout Hollow Band + Transfer Air-Bubble Void +
   Gel Smiling Curvature alongside a genuine regulated proteolytic cleavage fragment.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def _render_base_membrane(height: int, width: int, seed: int = 42) -> np.ndarray:
    """Create a realistic light-gray Western blot background in [0, 1] (dark bands = lower intensity)."""
    rng = np.random.default_rng(seed)
    bg = np.full((height, width), 0.90, dtype=np.float64)
    # Gentle low-frequency illumination gradient + fine film grain
    yy, xx = np.mgrid[0:height, 0:width]
    bg += 0.015 * np.sin(2.0 * np.pi * xx / max(1, width)) + 0.01 * np.cos(np.pi * yy / max(1, height))
    bg += rng.normal(0.0, 0.008, size=(height, width))
    return np.clip(bg, 0.0, 1.0)


def _stamp_band(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    lane_w: float,
    sigma_y: float,
    amplitude: float,
    hollow_burnout: bool = False,
    bubble_void: bool = False,
) -> None:
    """Subtract a realistic super-Gaussian 2D protein band (with optional physical artifacts) onto canvas."""
    h, w = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Flat-topped horizontal lane profile (exponent 4) × Gaussian vertical profile
    horiz = np.exp(-0.5 * (np.abs((xx - cx) / (0.31 * lane_w)) ** 3.6))
    vert = np.exp(-0.5 * (((yy - cy) / sigma_y) ** 2))
    band = amplitude * horiz * vert

    if hollow_burnout:
        # ECL substrate exhaustion in band core creates an elliptical central trough surrounded by intact dark rims
        core_hole = 0.72 * amplitude * np.exp(
            -0.5 * (((xx - cx) / (0.19 * lane_w)) ** 2 + ((yy - cy) / (0.55 * sigma_y)) ** 2)
        )
        band = np.clip(band - core_hole, 0.0, None)

    if bubble_void:
        # Circular air bubble trapped during electrotransfer punches an off-center crisp hole inside the band
        bx = cx + 0.14 * lane_w
        by = cy + 0.15 * sigma_y
        rad_x = 0.14 * lane_w
        rad_y = max(3.5, 0.90 * sigma_y)
        in_bubble = (((xx - bx) / rad_x) ** 2 + ((yy - by) / rad_y) ** 2) <= 1.0
        band = np.where(in_bubble, 0.01 * band, band)

    canvas -= band
    np.clip(canvas, 0.02, 0.99, out=canvas)


def ensure_v2_benchmark_images(base_dir: Path) -> dict[str, Path]:
    """Generate (if missing or out-of-date) the v2 synthetic benchmark Western blot PNGs."""
    bench_dir = base_dir / "examples" / "v2_benchmarks"
    bench_dir.mkdir(parents=True, exist_ok=True)

    # ---- Benchmark 1: PROTAC Hook Effect + Poly-Ub Ladder + High-Dose Well Aggregate (6 lanes) ----
    h1, w1, n1 = 360, 480, 6
    lw1 = w1 / n1
    protac_img = _render_base_membrane(h1, w1, seed=101)
    # Canonical target (~65 kDa) at y = 0.62 * h1 = 223 px
    # Doses: [0, 0.02, 0.1, 0.5, 2.5, 10.0 µM] -> Hook U-curve amplitudes!
    canon_amps = [0.72, 0.44, 0.15, 0.13, 0.41, 0.66]
    # Mid-dose transient poly-Ub ladder rungs above canonical (y = 175, 134, 98 px -> periodic +8.5 kDa rungs!)
    ladder_amps = [0.0, 0.09, 0.24, 0.26, 0.10, 0.0]
    # High-dose insoluble aggregate trapped at top stacking/resolving well interface (y = 16 px, y_norm = 0.044)
    well_amps = [0.0, 0.0, 0.0, 0.02, 0.16, 0.52]

    for i in range(n1):
        cx = (i + 0.5) * lw1
        _stamp_band(protac_img, cx=cx, cy=224.0, lane_w=lw1, sigma_y=7.5, amplitude=canon_amps[i])
        if ladder_amps[i] > 0:
            for r_idx, ry in enumerate([178.0, 137.0, 99.0]):
                _stamp_band(
                    protac_img,
                    cx=cx,
                    cy=ry,
                    lane_w=lw1,
                    sigma_y=6.2,
                    amplitude=ladder_amps[i] * (0.85**r_idx),
                )
        if well_amps[i] > 0:
            _stamp_band(protac_img, cx=cx, cy=15.5, lane_w=lw1, sigma_y=5.2, amplitude=well_amps[i])

    protac_lc = _render_base_membrane(110, w1, seed=102)
    for i in range(n1):
        _stamp_band(protac_lc, cx=(i + 0.5) * lw1, cy=55.0, lane_w=lw1, sigma_y=6.5, amplitude=0.68)

    p_target = bench_dir / "protac_hook_aggregate_target.png"
    p_actin = bench_dir / "protac_hook_aggregate_actin.png"
    Image.fromarray((protac_img * 255.0).astype(np.uint8)).save(p_target)
    Image.fromarray((protac_lc * 255.0).astype(np.uint8)).save(p_actin)

    # ---- Benchmark 2: Technical Artifact Triage vs. True Regulated Cleavage (5 lanes) ----
    # Lanes: [Ctrl-1 (Outer Smile + Normal), Ctrl-2 (ECL Burnout Hollow Band!), Drug-1 (True Cleavage),
    #         Drug-2 (Transfer Air Bubble + True Cleavage), Ctrl-3 (Outer Smile + Normal)]
    h2, w2, n2 = 340, 425, 5
    lw2 = w2 / n2
    triage_img = _render_base_membrane(h2, w2, seed=203)
    x_norm = np.linspace(-1.0, 1.0, n2)
    # Parabolic thermal gel smiling: outer lanes sag upward by -16 px (a = -0.047 in y_norm!)
    smile_offsets = -16.0 * (x_norm**2)

    for i in range(n2):
        cx = (i + 0.5) * lw2
        cy_canon = 135.0 + smile_offsets[i]
        is_burnout = i == 1
        is_bubble = i == 3
        is_treated = i in (2, 3)

        _stamp_band(
            triage_img,
            cx=cx,
            cy=cy_canon,
            lane_w=lw2,
            sigma_y=9.0 if is_burnout else 7.5,
            amplitude=0.82 if is_burnout else (0.58 if is_treated else 0.68),
            hollow_burnout=is_burnout,
            bubble_void=is_bubble,
        )
        # True regulated caspase-like proteolytic cleavage fragment at lower MW (~24 kDa, y = 248 px) in treated lanes
        if is_treated:
            _stamp_band(
                triage_img,
                cx=cx,
                cy=248.0 + smile_offsets[i],
                lane_w=lw2,
                sigma_y=6.8,
                amplitude=0.48,
            )

    p_triage = bench_dir / "artifact_vs_biology_triage.png"
    Image.fromarray((triage_img * 255.0).astype(np.uint8)).save(p_triage)

    return {
        "protac_target": p_target,
        "protac_actin": p_actin,
        "artifact_triage": p_triage,
    }
