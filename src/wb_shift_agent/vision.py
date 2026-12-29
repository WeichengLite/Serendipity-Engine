"""Layer 1: Computer Vision Western Blot Band-Shift & Densitometry Engine.

Extracts:
- Auto-trimmed blot ROI and Gaussian-weighted vertical lane intensity profiles
- Log-MW ladder calibration (piecewise log10(kDa) vs migration y_norm)
- Sub-pixel band centroids (detecting subtle mobility shifts < 1 kDa on high-% gels)
- Major MW / PTM / conjugate shifts (e.g., +8.5 kDa mono-Ub -> di-Ub)
- Doublet / upper-to-canonical species ratios, lower-MW cleavage products, smear index, and loading normalization
- Publication-style diagnostic figures (annotated gel + overlaid lane profiles)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, percentile_filter
from scipy.signal import find_peaks, peak_widths

from .schemas import (
    BlotInput,
    ConditionShiftSummary,
    DetectedBand,
    LadderMarker,
    LaneMeasurement,
    SingleBlotAnalysis,
)


def load_grayscale_roi(
    image_path: str | Path,
    roi_box: Optional[tuple[float, float, float, float]] = None,
    auto_trim_border: bool = True,
) -> np.ndarray:
    """Load an image as float64 grayscale in [0, 1], apply optional normalized crop, and trim dark border frames."""
    img = Image.open(image_path).convert("L")
    arr = np.asarray(img, dtype=np.float64) / 255.0

    if roi_box is not None:
        x0, y0, x1, y1 = roi_box
        h, w = arr.shape
        ix0 = max(0, min(w - 2, int(round(x0 * w))))
        ix1 = max(ix0 + 2, min(w, int(round(x1 * w))))
        iy0 = max(0, min(h - 2, int(round(y0 * h))))
        iy1 = max(iy0 + 2, min(h, int(round(y1 * h))))
        arr = arr[iy0:iy1, ix0:ix1]

    if auto_trim_border and min(arr.shape) >= 30:
        arr = _trim_rectangular_border(arr)

    return arr


def _trim_rectangular_border(arr: np.ndarray) -> np.ndarray:
    """Trim thin black/dark publication box borders around a cropped blot panel if present."""
    h, w = arr.shape
    margin_y = max(3, int(round(h * 0.06)))
    margin_x = max(3, int(round(w * 0.06)))

    # A border line typically has low intensity (< 0.45) across > 70% of the span
    row_dark_frac = np.mean(arr < 0.50, axis=1)
    col_dark_frac = np.mean(arr < 0.50, axis=0)

    top = 0
    for r in range(margin_y):
        if row_dark_frac[r] > 0.65:
            top = r + 1
    bottom = h
    for r in range(h - 1, h - 1 - margin_y, -1):
        if row_dark_frac[r] > 0.65:
            bottom = r
    left = 0
    for c in range(margin_x):
        if col_dark_frac[c] > 0.65:
            left = c + 1
    right = w
    for c in range(w - 1, w - 1 - margin_x, -1):
        if col_dark_frac[c] > 0.65:
            right = c

    # Add 2 px safety inset when a border was trimmed so anti-aliased frame pixels don't pollute edges
    if top > 0:
        top = min(h - 10, top + 2)
    if bottom < h:
        bottom = max(top + 10, bottom - 2)
    if left > 0:
        left = min(w - 10, left + 2)
    if right < w:
        right = max(left + 10, right - 2)

    return arr[top:bottom, left:right]


def to_absorption_signal(gray_roi: np.ndarray) -> tuple[np.ndarray, bool]:
    """Convert grayscale ROI into positive signal above background, auto-detecting dark-on-light vs light-on-dark."""
    median_val = float(np.median(gray_roi))
    dark_bands_on_light_bg = median_val >= 0.45
    if dark_bands_on_light_bg:
        raw_sig = 1.0 - gray_roi
    else:
        raw_sig = gray_roi.copy()
    return raw_sig, dark_bands_on_light_bg


def estimate_kda_from_y(y_norm: float, markers: list[LadderMarker]) -> Optional[float]:
    """Interpolate/extrapolate apparent molecular weight (kDa) from normalized vertical coordinate y_norm."""
    if len(markers) < 2:
        return None
    sorted_m = sorted(markers, key=lambda m: m.y_norm)
    ys = np.array([m.y_norm for m in sorted_m], dtype=np.float64)
    log_kdas = np.array([np.log10(m.kda) for m in sorted_m], dtype=np.float64)

    if y_norm <= ys[0]:
        # Extrapolate using first two rungs
        slope = (log_kdas[1] - log_kdas[0]) / max(1e-6, ys[1] - ys[0])
        lk = log_kdas[0] + slope * (y_norm - ys[0])
    elif y_norm >= ys[-1]:
        # Extrapolate using last two rungs
        slope = (log_kdas[-1] - log_kdas[-2]) / max(1e-6, ys[-1] - ys[-2])
        lk = log_kdas[-1] + slope * (y_norm - ys[-1])
    else:
        lk = float(np.interp(y_norm, ys, log_kdas))

    kda = float(10.0**lk)
    return round(max(0.5, min(1500.0, kda)), 2)


def estimate_y_from_kda(kda: float, markers: list[LadderMarker]) -> Optional[float]:
    """Inverse ladder mapping from kDa to expected y_norm (for plotting ladder guide ticks)."""
    if len(markers) < 2 or kda <= 0:
        return None
    sorted_m = sorted(markers, key=lambda m: m.kda, reverse=True)  # High kDa (top, low y) -> Low kDa (bottom, high y)
    log_kdas = np.array([np.log10(m.kda) for m in sorted_m], dtype=np.float64)
    ys = np.array([m.y_norm for m in sorted_m], dtype=np.float64)
    # Reverse so x-axis (log_kdas) is ascending for np.interp
    log_asc = log_kdas[::-1]
    ys_asc = ys[::-1]
    target_lk = np.log10(kda)
    if target_lk < log_asc[0] or target_lk > log_asc[-1]:
        slope, intercept = np.polyfit(log_asc, ys_asc, 1)
        return float(np.clip(slope * target_lk + intercept, 0.0, 1.0))
    return float(np.clip(np.interp(target_lk, log_asc, ys_asc), 0.0, 1.0))


def _extract_lane_profile(
    signal_img: np.ndarray,
    lane_idx: int,
    n_lanes: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Extract baseline-subtracted 1D vertical intensity profile and corresponding 2D lane strip."""
    h, w = signal_img.shape
    lane_w = w / max(1, n_lanes)
    cx = (lane_idx + 0.5) * lane_w
    # Sample central 58% of lane width with Gaussian horizontal weights to reject inter-lane bleed
    half_span = max(2.0, 0.29 * lane_w)
    x0 = max(0, int(round(cx - half_span)))
    x1 = min(w, int(round(cx + half_span)))
    strip = signal_img[:, x0:x1]

    xs = np.arange(x0, x1, dtype=np.float64)
    sigma_x = max(1.0, 0.18 * lane_w)
    weights = np.exp(-0.5 * ((xs - cx) / sigma_x) ** 2)
    weights /= np.sum(weights)

    raw_1d = strip @ weights

    # Smooth high-frequency pixel grain slightly, then remove local rolling baseline
    smooth_sigma = max(1.0, h * 0.008)
    smoothed = gaussian_filter1d(raw_1d, sigma=smooth_sigma)
    bg_window = max(25, int(round(h * 0.45)))
    baseline = gaussian_filter1d(
        percentile_filter(smoothed, percentile=20, size=bg_window, mode="nearest"),
        sigma=max(2.0, h * 0.03),
    )
    corrected = np.clip(smoothed - baseline, 0.0, None)
    # Zero out edge 1.5% to avoid residual crop artifacts
    edge = max(1, int(round(h * 0.015)))
    corrected[:edge] = 0.0
    corrected[-edge:] = 0.0
    return corrected, strip


def _measure_loading_controls(blot: BlotInput) -> Optional[list[float]]:
    """Quantify integrated band intensity per lane from an optional loading-control panel (e.g. GAPDH)."""
    if not blot.loading_control_image_path and blot.loading_roi_box is None:
        return None
    lc_path = blot.loading_control_image_path or blot.image_path
    lc_gray = load_grayscale_roi(lc_path, roi_box=blot.loading_roi_box, auto_trim_border=True)
    lc_sig, _ = to_absorption_signal(lc_gray)
    n_lanes = len(blot.lanes)
    intensities: list[float] = []
    for i in range(n_lanes):
        prof, _ = _extract_lane_profile(lc_sig, i, n_lanes)
        intensities.append(float(np.trapezoid(prof, dx=1.0 / max(1, len(prof)))))
    return intensities


def analyze_single_blot(blot: BlotInput) -> SingleBlotAnalysis:
    """Run deterministic computer-vision band detection, shift calibration, and lane densitometry on one blot."""
    gray = load_grayscale_roi(blot.image_path, roi_box=blot.roi_box, auto_trim_border=True)
    sig_img, _ = to_absorption_signal(gray)
    h, w = sig_img.shape
    n_lanes = len(blot.lanes)

    lc_vals = _measure_loading_controls(blot)
    lc_mean = float(np.mean(lc_vals)) if lc_vals and np.mean(lc_vals) > 1e-6 else None

    # Extract all lane profiles first so peak thresholds scale consistently across the entire membrane
    profiles: list[np.ndarray] = []
    strips: list[np.ndarray] = []
    for i in range(n_lanes):
        prof, strip = _extract_lane_profile(sig_img, i, n_lanes)
        profiles.append(prof)
        strips.append(strip)

    global_max = max(1e-6, max(float(np.max(p)) for p in profiles))
    min_prominence = max(0.022, 0.065 * global_max)
    min_distance = max(4, int(round(h * 0.055)))

    lane_measurements: list[LaneMeasurement] = []
    dy = 1.0 / max(1, h - 1)

    for i, lane_spec in enumerate(blot.lanes):
        prof = profiles[i]
        strip = strips[i]
        peaks, props = find_peaks(
            prof,
            prominence=min_prominence,
            height=min_prominence * 0.85,
            distance=min_distance,
        )
        widths, _, left_ips, right_ips = peak_widths(prof, peaks, rel_height=0.5)
        _, _, base_left, base_right = peak_widths(prof, peaks, rel_height=0.88)

        lc_int = lc_vals[i] if lc_vals is not None else None
        norm_factor = (lc_int / lc_mean) if (lc_int is not None and lc_mean is not None and lc_int > 1e-6) else 1.0

        detected_bands: list[DetectedBand] = []
        band_mask = np.zeros(h, dtype=bool)

        for b_idx, pk in enumerate(peaks):
            l_idx = max(0, int(np.floor(base_left[b_idx])))
            r_idx = min(h - 1, int(np.ceil(base_right[b_idx])))
            band_mask[l_idx : r_idx + 1] = True

            # Sub-pixel centroid refinement inside the half-maximum window for precise mobility-shift tracking
            hl = max(0, int(np.floor(left_ips[b_idx])))
            hr = min(h - 1, int(np.ceil(right_ips[b_idx])))
            ys_win = np.arange(hl, hr + 1, dtype=np.float64)
            w_win = prof[hl : hr + 1]
            if float(np.sum(w_win)) > 1e-9:
                y_sub_px = float(np.sum(ys_win * w_win) / np.sum(w_win))
            else:
                y_sub_px = float(pk)

            y_norm = float(np.clip(y_sub_px / max(1, h - 1), 0.0, 1.0))
            est_kda = estimate_kda_from_y(y_norm, blot.ladder_markers)
            delta_kda = (
                round(est_kda - blot.expected_canonical_kda, 2)
                if (est_kda is not None and blot.expected_canonical_kda is not None)
                else None
            )

            area = float(np.trapezoid(prof[l_idx : r_idx + 1], dx=dy))
            norm_area = area / max(1e-6, norm_factor)
            fwhm_norm = float(widths[b_idx] / max(1, h - 1))

            # Saturation check on raw strip inside half-max window (> 0.96 absorption)
            roi_pixels = strip[hl : hr + 1, :]
            sat_frac = float(np.mean(roi_pixels >= 0.96)) if roi_pixels.size > 0 else 0.0

            detected_bands.append(
                DetectedBand(
                    band_id=f"{blot.blot_id}_L{i+1}_B{b_idx+1}",
                    y_norm=round(y_norm, 4),
                    y_px=round(y_sub_px, 2),
                    estimated_kda=est_kda,
                    delta_kda_from_canonical=delta_kda,
                    integrated_intensity=round(area, 6),
                    normalized_intensity=round(norm_area, 6),
                    peak_height=round(float(prof[pk]), 4),
                    fwhm_y_norm=round(fwhm_norm, 4),
                    saturated_pixel_fraction=round(sat_frac, 4),
                )
            )

        # Assign biological band roles relative to expected_canonical_kda (or dominant control band)
        canonical_band = _assign_band_roles(detected_bands, blot.expected_canonical_kda)

        total_sig = float(np.trapezoid(prof, dx=dy))
        outside_peaks_sig = float(np.trapezoid(np.where(band_mask, 0.0, prof), dx=dy))
        smear_idx = round(float(np.clip(outside_peaks_sig / max(1e-6, total_sig), 0.0, 1.0)), 3)

        upper_sig = sum(b.normalized_intensity for b in detected_bands if b.band_role == "upshifted_species")
        lower_sig = sum(
            b.normalized_intensity for b in detected_bands if b.band_role == "downshifted_cleavage_species"
        )
        canon_sig = canonical_band.normalized_intensity if canonical_band is not None else None

        upper_ratio = (
            round(upper_sig / max(1e-6, canon_sig), 4) if (canon_sig is not None and canon_sig > 1e-6) else None
        )
        lower_ratio = (
            round(lower_sig / max(1e-6, canon_sig), 4) if (canon_sig is not None and canon_sig > 1e-6) else None
        )

        # Downsample profile to <= 160 points for compact JSON & fast UI plotting
        grid_n = min(160, h)
        sample_idx = np.linspace(0, h - 1, grid_n).astype(int)
        y_grid = [round(float(idx / max(1, h - 1)), 4) for idx in sample_idx]
        sig_grid = [round(float(prof[idx]), 4) for idx in sample_idx]

        lane_measurements.append(
            LaneMeasurement(
                lane_index=i,
                label=lane_spec.label,
                condition=lane_spec.condition,
                is_control=lane_spec.is_control,
                replicate_id=lane_spec.replicate_id,
                loading_control_intensity=round(lc_int, 6) if lc_int is not None else None,
                loading_norm_factor=round(norm_factor, 4),
                total_lane_signal=round(total_sig, 6),
                normalized_total_signal=round(total_sig / max(1e-6, norm_factor), 6),
                smear_index=smear_idx,
                bands=detected_bands,
                canonical_band_kda=canonical_band.estimated_kda if canonical_band else None,
                canonical_band_y_norm=canonical_band.y_norm if canonical_band else None,
                upper_to_canonical_ratio=upper_ratio,
                lower_to_canonical_ratio=lower_ratio,
                profile_y_norm=y_grid,
                profile_signal=sig_grid,
            )
        )

    shifts = _summarize_condition_shifts(lane_measurements, h)

    return SingleBlotAnalysis(
        blot_id=blot.blot_id,
        title=blot.title,
        target_protein=blot.target_protein,
        gel_type=blot.protocol.gel_type,
        cropped_width_px=w,
        cropped_height_px=h,
        has_loading_control=lc_vals is not None,
        loading_control_name=blot.loading_control_name if lc_vals is not None else None,
        lanes=lane_measurements,
        condition_shifts=shifts,
        qc_flags=[],
    )


def _assign_band_roles(
    bands: list[DetectedBand],
    expected_canonical_kda: Optional[float],
) -> Optional[DetectedBand]:
    """Classify bands into canonical, upshifted (PTM/conjugate), or downshifted (cleavage/truncation)."""
    if not bands:
        return None

    if expected_canonical_kda is not None and any(b.estimated_kda is not None for b in bands):
        # Pick band closest in log-MW to expected_canonical_kda (within +/- 35% MW tolerance if possible)
        candidates = [b for b in bands if b.estimated_kda is not None]
        canonical = min(
            candidates,
            key=lambda b: abs(np.log10(max(0.5, b.estimated_kda or 1.0)) - np.log10(expected_canonical_kda)),
        )
        # Verify it's reasonably close (within 1.55x factor), otherwise fall back to strongest band
        ratio = max(canonical.estimated_kda or 1.0, expected_canonical_kda) / max(
            0.5, min(canonical.estimated_kda or 1.0, expected_canonical_kda)
        )
        if ratio > 1.55:
            canonical = max(bands, key=lambda b: b.normalized_intensity)
    else:
        canonical = max(bands, key=lambda b: b.normalized_intensity)

    canonical.band_role = "canonical_species"
    for b in bands:
        if b is canonical:
            continue
        # Smaller y_norm = higher up on gel = higher molecular weight (upshifted)
        if b.y_norm < canonical.y_norm - 0.03:
            b.band_role = "upshifted_species"
        elif b.y_norm > canonical.y_norm + 0.03:
            b.band_role = "downshifted_cleavage_species"
        else:
            b.band_role = "secondary_species"

    return canonical


def _cluster_kdas(kdas: list[float], rel_tol: float = 0.14) -> list[float]:
    """Cluster nearby kDa detections across replicates into representative mean kDa values."""
    if not kdas:
        return []
    sorted_k = sorted(kdas)
    clusters: list[list[float]] = [[sorted_k[0]]]
    for k in sorted_k[1:]:
        mean_c = float(np.mean(clusters[-1]))
        if abs(k - mean_c) / max(1.0, mean_c) <= rel_tol:
            clusters[-1].append(k)
        else:
            clusters.append([k])
    return [round(float(np.mean(c)), 2) for c in clusters]


def _summarize_condition_shifts(
    lanes: list[LaneMeasurement],
    height_px: int,
) -> list[ConditionShiftSummary]:
    """Compare each non-control condition against control lanes across ALL protein shift dimensions."""
    controls = [ln for ln in lanes if ln.is_control]
    if not controls and lanes:
        controls = [lanes[0]]
    if not controls:
        return []

    ctrl_cond_name = controls[0].condition
    treated_by_cond: dict[str, list[LaneMeasurement]] = {}
    for ln in lanes:
        if ln in controls:
            continue
        treated_by_cond.setdefault(ln.condition, []).append(ln)

    ctrl_total_mean = float(np.mean([ln.normalized_total_signal for ln in controls]))
    ctrl_canon_ints = [
        b.normalized_intensity
        for ln in controls
        for b in ln.bands
        if b.band_role == "canonical_species"
    ]
    ctrl_canon_mean = float(np.mean(ctrl_canon_ints)) if ctrl_canon_ints else None

    ctrl_upper_kdas = _cluster_kdas(
        [
            b.estimated_kda
            for ln in controls
            for b in ln.bands
            if b.band_role == "upshifted_species" and b.estimated_kda is not None
        ]
    )
    ctrl_upper_ints_by_kda: dict[float, float] = {}
    for ck in ctrl_upper_kdas:
        vals = [
            b.normalized_intensity
            for ln in controls
            for b in ln.bands
            if b.band_role == "upshifted_species"
            and b.estimated_kda is not None
            and abs(b.estimated_kda - ck) / max(1.0, ck) <= 0.16
        ]
        ctrl_upper_ints_by_kda[ck] = float(np.mean(vals)) if vals else 0.0

    ctrl_ratios = [ln.upper_to_canonical_ratio for ln in controls if ln.upper_to_canonical_ratio is not None]
    ctrl_ratio_mean = round(float(np.mean(ctrl_ratios)), 4) if ctrl_ratios else 0.0

    ctrl_canon_y = [ln.canonical_band_y_norm for ln in controls if ln.canonical_band_y_norm is not None]
    ctrl_canon_kda = [ln.canonical_band_kda for ln in controls if ln.canonical_band_kda is not None]
    ctrl_smear = float(np.mean([ln.smear_index for ln in controls]))

    summaries: list[ConditionShiftSummary] = []
    for cond, t_lanes in treated_by_cond.items():
        t_total_mean = float(np.mean([ln.normalized_total_signal for ln in t_lanes]))
        total_fc = round(t_total_mean / max(1e-6, ctrl_total_mean), 3)

        t_canon_ints = [
            b.normalized_intensity
            for ln in t_lanes
            for b in ln.bands
            if b.band_role == "canonical_species"
        ]
        canon_fc = (
            round(float(np.mean(t_canon_ints)) / max(1e-6, ctrl_canon_mean), 3)
            if (t_canon_ints and ctrl_canon_mean and ctrl_canon_mean > 1e-6)
            else None
        )

        # Check newly induced or >= 1.8x enriched upper bands
        t_upper_kdas = _cluster_kdas(
            [
                b.estimated_kda
                for ln in t_lanes
                for b in ln.bands
                if b.band_role == "upshifted_species" and b.estimated_kda is not None
            ]
        )
        enriched_upper: list[float] = []
        for tk in t_upper_kdas:
            t_vals = [
                b.normalized_intensity
                for ln in t_lanes
                for b in ln.bands
                if b.band_role == "upshifted_species"
                and b.estimated_kda is not None
                and abs(b.estimated_kda - tk) / max(1.0, tk) <= 0.16
            ]
            t_mean_int = float(np.mean(t_vals)) if t_vals else 0.0
            # Find matching control band if any
            matched_ctrl = 0.0
            for ck, cint in ctrl_upper_ints_by_kda.items():
                if abs(tk - ck) / max(1.0, ck) <= 0.16:
                    matched_ctrl = cint
                    break
            if matched_ctrl <= 1e-6 or (t_mean_int / matched_ctrl) >= 1.6:
                enriched_upper.append(tk)

        # Check depleted bands present in control
        depleted: list[float] = []
        for ck, cint in ctrl_upper_ints_by_kda.items():
            t_vals = [
                b.normalized_intensity
                for ln in t_lanes
                for b in ln.bands
                if b.estimated_kda is not None and abs(b.estimated_kda - ck) / max(1.0, ck) <= 0.16
            ]
            t_mean_int = float(np.mean(t_vals)) if t_vals else 0.0
            if cint > 1e-6 and (t_mean_int / cint) <= 0.55:
                depleted.append(ck)

        # Lower-MW cleavage bands in treated lanes
        cleavage_kdas = _cluster_kdas(
            [
                b.estimated_kda
                for ln in t_lanes
                for b in ln.bands
                if b.band_role == "downshifted_cleavage_species" and b.estimated_kda is not None
            ]
        )

        t_ratios = [ln.upper_to_canonical_ratio for ln in t_lanes if ln.upper_to_canonical_ratio is not None]
        t_ratio_mean = round(float(np.mean(t_ratios)), 4) if t_ratios else 0.0
        ratio_delta = round(t_ratio_mean - ctrl_ratio_mean, 4)

        # Subtle electrophoretic mobility shift of the canonical band itself
        t_canon_y = [ln.canonical_band_y_norm for ln in t_lanes if ln.canonical_band_y_norm is not None]
        t_canon_kda = [ln.canonical_band_kda for ln in t_lanes if ln.canonical_band_kda is not None]

        mob_shift_px: Optional[float] = None
        mob_shift_kda: Optional[float] = None
        if ctrl_canon_y and t_canon_y:
            dy_norm = float(np.mean(t_canon_y) - np.mean(ctrl_canon_y))
            mob_shift_px = round(dy_norm * max(1, height_px - 1), 2)
        if ctrl_canon_kda and t_canon_kda:
            mob_shift_kda = round(float(np.mean(t_canon_kda) - np.mean(ctrl_canon_kda)), 2)

        t_smear = float(np.mean([ln.smear_index for ln in t_lanes]))
        smear_delta = round(t_smear - ctrl_smear, 3)

        categories: list[str] = []
        if enriched_upper:
            categories.append("MW / PTM / Conjugate Upshift")
        if abs(ratio_delta) >= 0.08:
            categories.append("Upper-to-Canonical Species Ratio Shift")
        if mob_shift_px is not None and abs(mob_shift_px) >= 2.5 and (
            mob_shift_kda is None or abs(mob_shift_kda) >= 0.18
        ):
            categories.append("Subtle Canonical Band Mobility Shift")
        if cleavage_kdas:
            categories.append("Lower-MW Cleavage / Truncation Product")
        if abs(smear_delta) >= 0.10:
            categories.append("Poly-Modification / Degradation Smear Shift")
        if total_fc >= 1.35 or total_fc <= 0.72 or (canon_fc is not None and (canon_fc >= 1.35 or canon_fc <= 0.72)):
            categories.append("Expression / Abundance Shift")

        if len(t_lanes) >= 2:
            if t_ratios and float(np.std(t_ratios)) <= max(0.05, 0.25 * max(1e-4, t_ratio_mean)):
                rep_note = f"Consistent across {len(t_lanes)} treated replicates (upper/canonical ratio SD={np.std(t_ratios):.3f})."
            else:
                rep_note = f"Measured across {len(t_lanes)} treated replicates; moderate inter-replicate variance."
        else:
            rep_note = "Single treated lane on this blot (verify reproducibility on companion blot/replicates)."

        summaries.append(
            ConditionShiftSummary(
                condition=cond,
                control_condition=ctrl_cond_name,
                n_treated_lanes=len(t_lanes),
                n_control_lanes=len(controls),
                total_signal_fold_change=total_fc,
                canonical_band_fold_change=canon_fc,
                newly_induced_or_enriched_bands_kda=enriched_upper,
                depleted_bands_kda=depleted,
                cleavage_or_lower_bands_kda=cleavage_kdas,
                upper_to_canonical_ratio_control=ctrl_ratio_mean,
                upper_to_canonical_ratio_treated=t_ratio_mean,
                upper_ratio_delta=ratio_delta,
                canonical_mobility_shift_kda=mob_shift_kda,
                canonical_mobility_shift_px=mob_shift_px,
                smear_index_delta=smear_delta,
                detected_shift_categories=categories,
                replicate_consistency_note=rep_note,
            )
        )

    return summaries


def render_blot_diagnostic_figure(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
    output_path: Optional[str | Path] = None,
) -> plt.Figure:
    """Create a 2-panel diagnostic figure: (left) annotated gel image, (right) lane migration profiles."""
    gray = load_grayscale_roi(blot.image_path, roi_box=blot.roi_box, auto_trim_border=True)
    h, w = gray.shape
    n_lanes = max(1, len(blot.lanes))
    lane_w = w / n_lanes

    fig, (ax_img, ax_prof) = plt.subplots(
        1,
        2,
        figsize=(10.2, 4.8),
        gridspec_kw={"width_ratios": [1.05, 1.25]},
    )
    fig.patch.set_facecolor("#FFFFFF")

    # Panel 1: Gel image + lane overlays + detected band centroids + ladder rungs
    ax_img.imshow(gray, cmap="gray", vmin=0.0, vmax=1.0, aspect="auto")
    role_colors = {
        "canonical_species": "#2563EB",
        "upshifted_species": "#DC2626",
        "downshifted_cleavage_species": "#D97706",
        "secondary_species": "#059669",
    }

    for i, ln in enumerate(analysis.lanes):
        if i > 0:
            ax_img.axvline(i * lane_w, color="#94A3B8", linestyle="--", linewidth=0.9, alpha=0.7)
        cx = (i + 0.5) * lane_w
        ax_img.text(
            cx,
            -max(4, h * 0.03),
            ln.label,
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )
        for b in ln.bands:
            col = role_colors.get(b.band_role, "#059669")
            ax_img.plot([cx - 0.24 * lane_w, cx + 0.24 * lane_w], [b.y_px, b.y_px], color=col, linewidth=2.0)
            if b.estimated_kda is not None:
                ax_img.text(
                    cx + 0.26 * lane_w,
                    b.y_px,
                    f"{b.estimated_kda:.1f}",
                    va="center",
                    ha="left",
                    fontsize=7.2,
                    color=col,
                    fontweight="bold",
                    bbox={"boxstyle": "round,pad=0.12", "facecolor": "white", "alpha": 0.78, "edgecolor": "none"},
                )

    if blot.ladder_markers:
        ax_img.set_yticks([m.y_norm * (h - 1) for m in blot.ladder_markers])
        ax_img.set_yticklabels([f"{m.kda:g} kDa" for m in blot.ladder_markers], fontsize=8)
    else:
        ax_img.set_yticks([])
    ax_img.set_xticks([])
    ax_img.set_title(f"{blot.title}\n({blot.protocol.gel_type})", fontsize=9.8, fontweight="bold", pad=18)

    # Panel 2: Lane intensity profiles vs vertical migration (top-to-bottom matching the gel!)
    palette = ["#64748B", "#DC2626", "#94A3B8", "#B91C1C", "#0284C7", "#7C3AED"]
    for i, ln in enumerate(analysis.lanes):
        col = "#475569" if ln.is_control else palette[i % len(palette)]
        ls = "--" if ln.is_control else "-"
        lw = 1.6 if ln.is_control else 2.1
        ax_prof.plot(
            ln.profile_signal,
            ln.profile_y_norm,
            label=f"{ln.label} ({ln.condition})",
            color=col,
            linestyle=ls,
            linewidth=lw,
            alpha=0.92,
        )

    max_prof_sig = max((max(ln.profile_signal) for ln in analysis.lanes if ln.profile_signal), default=0.5)
    ax_prof.set_xlim(-0.01 * max_prof_sig, max_prof_sig * 1.24)
    ax_prof.set_ylim(1.0, 0.0)
    if blot.ladder_markers:
        for m in blot.ladder_markers:
            ax_prof.axhline(m.y_norm, color="#E2E8F0", linestyle=":", linewidth=0.9)
            ax_prof.text(
                0.99,
                m.y_norm,
                f" {m.kda:g} kDa ",
                transform=ax_prof.get_yaxis_transform(),
                ha="right",
                va="center",
                fontsize=7.5,
                color="#64748B",
            )
    ax_prof.set_xlabel("Baseline-Subtracted Band Signal", fontsize=8.8)
    ax_prof.set_ylabel("Relative Migration (y_norm, Top → Bottom)", fontsize=8.8)
    ax_prof.set_title("Vertical Migration & Shift Profiles", fontsize=9.8, fontweight="bold")
    ax_prof.grid(True, alpha=0.22)
    ax_prof.legend(loc="center right", fontsize=7.6, framealpha=0.92)

    fig.tight_layout()
    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=160, bbox_inches="tight")
    return fig
