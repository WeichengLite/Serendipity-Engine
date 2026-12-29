"""Layer 1A: Computer Vision Western Blot Densitometry, 2D Morphology & Kinetic Profile Engine (v2.0).

Extracts:
- Auto-trimmed blot ROI and Gaussian-weighted vertical lane intensity profiles
- Log-MW ladder calibration (piecewise log10(kDa) vs migration y_norm)
- Sub-pixel band centroids (detecting subtle mobility shifts < 1 kDa on high-% gels)
- Top-of-gel well/stacking-interface retention (`well_origin_signal_fraction`)
- 2D band patch morphology: ECL burnout hollow-center ratio & transfer air-bubble void puncture fraction
- Dose-response / time-course kinetic subplots when quantitative lane metadata is present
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
        slope = (log_kdas[1] - log_kdas[0]) / max(1e-6, ys[1] - ys[0])
        lk = log_kdas[0] + slope * (y_norm - ys[0])
    elif y_norm >= ys[-1]:
        slope = (log_kdas[-1] - log_kdas[-2]) / max(1e-6, ys[-1] - ys[-2])
        lk = log_kdas[-1] + slope * (y_norm - ys[-1])
    else:
        lk = float(np.interp(y_norm, ys, log_kdas))

    kda = float(10.0**lk)
    return round(max(0.5, min(1500.0, kda)), 2)


def _extract_lane_profile(
    signal_img: np.ndarray,
    lane_idx: int,
    n_lanes: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Extract baseline-subtracted 1D vertical intensity profile and baseline-subtracted 2D lane strip."""
    h, w = signal_img.shape
    lane_w = w / max(1, n_lanes)
    cx = (lane_idx + 0.5) * lane_w
    half_span = max(2.0, 0.29 * lane_w)
    x0 = max(0, int(round(cx - half_span)))
    x1 = min(w, int(round(cx + half_span)))
    raw_strip = signal_img[:, x0:x1]

    xs = np.arange(x0, x1, dtype=np.float64)
    sigma_x = max(1.0, 0.18 * lane_w)
    weights = np.exp(-0.5 * ((xs - cx) / sigma_x) ** 2)
    weights /= np.sum(weights)

    raw_1d = raw_strip @ weights

    smooth_sigma = max(1.0, h * 0.007)
    smoothed = gaussian_filter1d(raw_1d, sigma=smooth_sigma)
    bg_window = max(25, int(round(h * 0.45)))
    baseline = gaussian_filter1d(
        percentile_filter(smoothed, percentile=20, size=bg_window, mode="nearest"),
        sigma=max(2.0, h * 0.03),
    )
    corrected = np.clip(smoothed - baseline, 0.0, None)
    edge = max(1, int(round(h * 0.008)))
    corrected[:edge] = 0.0
    corrected[-edge:] = 0.0

    # Baseline-subtracted 2D strip for 2D morphological artifact checks (ECL burnout, bubble voids)
    strip_bg = np.clip(raw_strip - baseline[:, None], 0.0, None)
    return corrected, strip_bg


def _measure_2d_band_morphology(
    raw_strip: np.ndarray,
    bg_strip: np.ndarray,
    l_idx: int,
    r_idx: int,
) -> tuple[float, float, float]:
    """Compute (saturated_fraction, hollow_center_ratio, void_puncture_fraction) on a 2D band patch."""
    patch_raw = raw_strip[l_idx : r_idx + 1, :]
    patch_bg = bg_strip[l_idx : r_idx + 1, :]
    ph, pw = patch_bg.shape
    if ph < 5 or pw < 5:
        sat = float(np.mean(patch_raw >= 0.96)) if patch_raw.size > 0 else 0.0
        return sat, 1.0, 0.0

    sat_frac = float(np.mean(patch_raw >= 0.96))

    # 1. Hollow-center ratio (ECL substrate depletion / burnout produces a white dip in the band core surrounded by dark rims)
    cy0, cy1 = max(1, int(round(ph * 0.32))), min(ph - 1, max(2, int(round(ph * 0.68))))
    cx0, cx1 = max(1, int(round(pw * 0.25))), min(pw - 1, max(2, int(round(pw * 0.75))))
    core = patch_bg[cy0:cy1, cx0:cx1]
    top_rim = patch_bg[: max(1, cy0), cx0:cx1]
    bot_rim = patch_bg[min(ph - 1, cy1) :, cx0:cx1]
    left_rim = patch_bg[cy0:cy1, : max(1, cx0)]
    right_rim = patch_bg[cy0:cy1, min(pw - 1, cx1) :]

    rim_peaks = [
        float(np.percentile(r, 85))
        for r in (top_rim, bot_rim, left_rim, right_rim)
        if r.size > 0
    ]
    rim_ref = float(np.mean(sorted(rim_peaks, reverse=True)[:2])) if len(rim_peaks) >= 2 else 0.0
    core_min_q = float(np.percentile(core, 25)) if core.size > 0 else rim_ref
    if rim_ref >= 0.14:
        hollow_ratio = float(np.clip(core_min_q / max(1e-6, rim_ref), 0.0, 2.0))
    else:
        hollow_ratio = 1.0

    # 2. Transfer air-bubble circular void puncture fraction
    # Look inside the active horizontal/vertical band body for sharp near-zero holes surrounded by strong signal
    iy0, iy1 = max(0, int(round(ph * 0.22))), min(ph, max(1, int(round(ph * 0.78))))
    ix0, ix1 = max(0, int(round(pw * 0.12))), min(pw, max(1, int(round(pw * 0.88))))
    interior = patch_bg[iy0:iy1, ix0:ix1]
    p80 = float(np.percentile(interior, 80)) if interior.size > 0 else 0.0
    if p80 >= 0.18 and interior.size >= 16:
        # Differentiate localized circular bubble void from uniform hollow-core burnout:
        # A bubble void creates strong left-vs-right horizontal asymmetry across the band interior!
        void_mask = interior <= (0.18 * p80)
        raw_void_frac = float(np.mean(void_mask))
        mid_x = max(1, interior.shape[1] // 2)
        left_half_mean = float(np.mean(interior[:, :mid_x]))
        right_half_mean = float(np.mean(interior[:, mid_x:]))
        lr_asymmetry = abs(left_half_mean - right_half_mean) / max(1e-6, p80)
        # Also check column-wise sharp drop: at least some columns stay intact while bubble columns drop near zero
        col_mins = np.min(interior, axis=0)
        col_contrast = float((np.percentile(col_mins, 85) - np.percentile(col_mins, 15)) / max(1e-6, p80))
        if lr_asymmetry >= 0.12 or col_contrast >= 0.42:
            void_frac = raw_void_frac
        else:
            void_frac = 0.0
    else:
        void_frac = 0.0

    return sat_frac, hollow_ratio, void_frac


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
    """Run deterministic CV band detection, 2D morphology analysis, and lane densitometry on one blot."""
    gray = load_grayscale_roi(blot.image_path, roi_box=blot.roi_box, auto_trim_border=True)
    sig_img, _ = to_absorption_signal(gray)
    h, w = sig_img.shape
    n_lanes = len(blot.lanes)
    lane_w = w / max(1, n_lanes)

    lc_vals = _measure_loading_controls(blot)
    lc_mean = float(np.mean(lc_vals)) if lc_vals and np.mean(lc_vals) > 1e-6 else None

    profiles: list[np.ndarray] = []
    bg_strips: list[np.ndarray] = []
    raw_strips: list[np.ndarray] = []
    for i in range(n_lanes):
        prof, bg_strip = _extract_lane_profile(sig_img, i, n_lanes)
        cx = (i + 0.5) * lane_w
        half_span = max(2.0, 0.29 * lane_w)
        x0 = max(0, int(round(cx - half_span)))
        x1 = min(w, int(round(cx + half_span)))
        profiles.append(prof)
        bg_strips.append(bg_strip)
        raw_strips.append(sig_img[:, x0:x1])

    global_max = max(1e-6, max(float(np.max(p)) for p in profiles))
    min_prominence = max(0.022, 0.062 * global_max)
    min_distance = max(4, int(round(h * 0.05)))

    lane_measurements: list[LaneMeasurement] = []
    dy = 1.0 / max(1, h - 1)
    well_limit_idx = max(2, int(round(h * 0.085)))

    for i, lane_spec in enumerate(blot.lanes):
        prof = profiles[i]
        bg_strip = bg_strips[i]
        raw_strip = raw_strips[i]

        peaks, _ = find_peaks(
            prof,
            prominence=min_prominence,
            height=min_prominence * 0.82,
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

            sat_frac, hollow_ratio, void_frac = _measure_2d_band_morphology(
                raw_strip=raw_strip,
                bg_strip=bg_strip,
                l_idx=max(0, hl - 2),
                r_idx=min(h - 1, hr + 2),
            )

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
                    hollow_center_ratio=round(hollow_ratio, 4),
                    void_puncture_fraction=round(void_frac, 4),
                )
            )

        canonical_band = _assign_band_roles(detected_bands, blot.expected_canonical_kda)

        total_sig = float(np.trapezoid(prof, dx=dy))
        well_sig = float(np.trapezoid(prof[:well_limit_idx], dx=dy))
        well_frac = round(float(np.clip(well_sig / max(1e-6, total_sig), 0.0, 1.0)), 4)

        outside_peaks_sig = float(np.trapezoid(np.where(band_mask, 0.0, prof), dx=dy))
        smear_idx = round(float(np.clip(outside_peaks_sig / max(1e-6, total_sig), 0.0, 1.0)), 3)

        upper_sig = sum(
            b.normalized_intensity
            for b in detected_bands
            if b.band_role in ("upshifted_species", "stacking_well_aggregate")
        )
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
                dose_value=lane_spec.dose_value,
                dose_unit=lane_spec.dose_unit,
                time_hours=lane_spec.time_hours,
                loading_control_intensity=round(lc_int, 6) if lc_int is not None else None,
                loading_norm_factor=round(norm_factor, 4),
                total_lane_signal=round(total_sig, 6),
                normalized_total_signal=round(total_sig / max(1e-6, norm_factor), 6),
                well_origin_signal_fraction=well_frac,
                smear_index=smear_idx,
                bands=detected_bands,
                canonical_band_kda=canonical_band.estimated_kda if canonical_band else None,
                canonical_band_y_norm=canonical_band.y_norm if canonical_band else None,
                canonical_band_fwhm=canonical_band.fwhm_y_norm if canonical_band else None,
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
        target_role=blot.target_role,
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
    """Classify bands into canonical, stacking_well_aggregate, upshifted, or downshifted cleavage species."""
    if not bands:
        return None

    # First exclude extreme top-of-well aggregate peaks (y_norm <= 0.075) from canonical candidates when another band exists
    non_well_bands = [b for b in bands if b.y_norm > 0.075] or bands

    if expected_canonical_kda is not None and any(b.estimated_kda is not None for b in non_well_bands):
        candidates = [b for b in non_well_bands if b.estimated_kda is not None]
        canonical = min(
            candidates,
            key=lambda b: abs(np.log10(max(0.5, b.estimated_kda or 1.0)) - np.log10(expected_canonical_kda)),
        )
        ratio = max(canonical.estimated_kda or 1.0, expected_canonical_kda) / max(
            0.5, min(canonical.estimated_kda or 1.0, expected_canonical_kda)
        )
        if ratio > 1.55:
            canonical = max(non_well_bands, key=lambda b: b.normalized_intensity)
    else:
        canonical = max(non_well_bands, key=lambda b: b.normalized_intensity)

    canonical.band_role = "canonical_species"
    for b in bands:
        if b is canonical:
            continue
        if b.y_norm <= 0.075 and canonical.y_norm > 0.16:
            b.band_role = "stacking_well_aggregate"
        elif b.y_norm < canonical.y_norm - 0.03:
            b.band_role = "upshifted_species"
        elif b.y_norm > canonical.y_norm + 0.03:
            b.band_role = "downshifted_cleavage_species"
        else:
            b.band_role = "secondary_species"

    return canonical


def _cluster_kdas(kdas: list[float], rel_tol: float = 0.14) -> list[float]:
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
    """Compare each non-control condition against control lanes across all shift & broadening dimensions."""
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
        b.normalized_intensity for ln in controls for b in ln.bands if b.band_role == "canonical_species"
    ]
    ctrl_canon_mean = float(np.mean(ctrl_canon_ints)) if ctrl_canon_ints else None

    ctrl_upper_kdas = _cluster_kdas(
        [
            b.estimated_kda
            for ln in controls
            for b in ln.bands
            if b.band_role in ("upshifted_species", "stacking_well_aggregate") and b.estimated_kda is not None
        ]
    )
    ctrl_upper_ints_by_kda: dict[float, float] = {}
    for ck in ctrl_upper_kdas:
        vals = [
            b.normalized_intensity
            for ln in controls
            for b in ln.bands
            if b.band_role in ("upshifted_species", "stacking_well_aggregate")
            and b.estimated_kda is not None
            and abs(b.estimated_kda - ck) / max(1.0, ck) <= 0.16
        ]
        ctrl_upper_ints_by_kda[ck] = float(np.mean(vals)) if vals else 0.0

    ctrl_ratios = [ln.upper_to_canonical_ratio for ln in controls if ln.upper_to_canonical_ratio is not None]
    ctrl_ratio_mean = round(float(np.mean(ctrl_ratios)), 4) if ctrl_ratios else 0.0

    ctrl_canon_y = [ln.canonical_band_y_norm for ln in controls if ln.canonical_band_y_norm is not None]
    ctrl_canon_kda = [ln.canonical_band_kda for ln in controls if ln.canonical_band_kda is not None]
    ctrl_canon_fwhm = [ln.canonical_band_fwhm for ln in controls if ln.canonical_band_fwhm is not None]
    ctrl_smear = float(np.mean([ln.smear_index for ln in controls]))
    ctrl_well = float(np.mean([ln.well_origin_signal_fraction for ln in controls]))

    summaries: list[ConditionShiftSummary] = []
    for cond, t_lanes in treated_by_cond.items():
        t_total_mean = float(np.mean([ln.normalized_total_signal for ln in t_lanes]))
        total_fc = round(t_total_mean / max(1e-6, ctrl_total_mean), 3)

        t_canon_ints = [
            b.normalized_intensity for ln in t_lanes for b in ln.bands if b.band_role == "canonical_species"
        ]
        canon_fc = (
            round(float(np.mean(t_canon_ints)) / max(1e-6, ctrl_canon_mean), 3)
            if (t_canon_ints and ctrl_canon_mean and ctrl_canon_mean > 1e-6)
            else None
        )

        t_upper_kdas = _cluster_kdas(
            [
                b.estimated_kda
                for ln in t_lanes
                for b in ln.bands
                if b.band_role in ("upshifted_species", "stacking_well_aggregate") and b.estimated_kda is not None
            ]
        )
        enriched_upper: list[float] = []
        for tk in t_upper_kdas:
            t_vals = [
                b.normalized_intensity
                for ln in t_lanes
                for b in ln.bands
                if b.band_role in ("upshifted_species", "stacking_well_aggregate")
                and b.estimated_kda is not None
                and abs(b.estimated_kda - tk) / max(1.0, tk) <= 0.16
            ]
            t_mean_int = float(np.mean(t_vals)) if t_vals else 0.0
            matched_ctrl = 0.0
            for ck, cint in ctrl_upper_ints_by_kda.items():
                if abs(tk - ck) / max(1.0, ck) <= 0.16:
                    matched_ctrl = cint
                    break
            if matched_ctrl <= 1e-6 or (t_mean_int / matched_ctrl) >= 1.6:
                enriched_upper.append(tk)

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

        t_canon_y = [ln.canonical_band_y_norm for ln in t_lanes if ln.canonical_band_y_norm is not None]
        t_canon_kda = [ln.canonical_band_kda for ln in t_lanes if ln.canonical_band_kda is not None]
        t_canon_fwhm = [ln.canonical_band_fwhm for ln in t_lanes if ln.canonical_band_fwhm is not None]

        mob_shift_px: Optional[float] = None
        mob_shift_kda: Optional[float] = None
        if ctrl_canon_y and t_canon_y:
            dy_norm = float(np.mean(t_canon_y) - np.mean(ctrl_canon_y))
            mob_shift_px = round(dy_norm * max(1, height_px - 1), 2)
        if ctrl_canon_kda and t_canon_kda:
            mob_shift_kda = round(float(np.mean(t_canon_kda) - np.mean(ctrl_canon_kda)), 2)

        fwhm_ratio: Optional[float] = None
        if ctrl_canon_fwhm and t_canon_fwhm and float(np.mean(ctrl_canon_fwhm)) > 1e-5:
            fwhm_ratio = round(float(np.mean(t_canon_fwhm)) / float(np.mean(ctrl_canon_fwhm)), 3)

        t_smear = float(np.mean([ln.smear_index for ln in t_lanes]))
        smear_delta = round(t_smear - ctrl_smear, 3)

        t_well = float(np.mean([ln.well_origin_signal_fraction for ln in t_lanes]))
        well_delta = round(t_well - ctrl_well, 4)

        categories: list[str] = []
        if any(b.band_role == "stacking_well_aggregate" for ln in t_lanes for b in ln.bands) or well_delta >= 0.08:
            categories.append("Stacking-Gel / Well Aggregate Retention")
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
        if (fwhm_ratio is not None and fwhm_ratio >= 1.45) or abs(smear_delta) >= 0.10:
            categories.append("Micro-Heterogeneity Broadening / Smear")
        if total_fc >= 1.35 or total_fc <= 0.72 or (canon_fc is not None and (canon_fc >= 1.35 or canon_fc <= 0.72)):
            categories.append("Expression / Abundance Shift")

        if len(t_lanes) >= 2:
            if t_ratios and float(np.std(t_ratios)) <= max(0.05, 0.25 * max(1e-4, t_ratio_mean)):
                rep_note = f"Consistent across {len(t_lanes)} treated replicates (upper/canonical ratio SD={np.std(t_ratios):.3f})."
            else:
                rep_note = f"Measured across {len(t_lanes)} treated replicates; moderate inter-replicate variance."
        else:
            rep_note = "Single lane for this condition on this blot."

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
                canonical_fwhm_ratio=fwhm_ratio,
                well_aggregate_delta=well_delta,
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
    """Create a 2- or 3-panel diagnostic figure (adds Dose/Time Kinetic panel when quantitative series present)."""
    gray = load_grayscale_roi(blot.image_path, roi_box=blot.roi_box, auto_trim_border=True)
    h, w = gray.shape
    n_lanes = max(1, len(blot.lanes))
    lane_w = w / n_lanes

    has_dose_series = sum(1 for ln in analysis.lanes if ln.dose_value is not None) >= 3
    has_time_series = sum(1 for ln in analysis.lanes if ln.time_hours is not None) >= 3
    show_kinetics = has_dose_series or has_time_series

    if show_kinetics:
        fig, (ax_img, ax_prof, ax_kin) = plt.subplots(
            1,
            3,
            figsize=(14.2, 4.9),
            gridspec_kw={"width_ratios": [1.08, 1.18, 0.95]},
        )
    else:
        fig, (ax_img, ax_prof) = plt.subplots(
            1,
            2,
            figsize=(10.4, 4.8),
            gridspec_kw={"width_ratios": [1.05, 1.25]},
        )
        ax_kin = None

    fig.patch.set_facecolor("#FFFFFF")

    role_colors = {
        "canonical_species": "#2563EB",
        "upshifted_species": "#DC2626",
        "downshifted_cleavage_species": "#D97706",
        "stacking_well_aggregate": "#7C3AED",
        "secondary_species": "#059669",
    }

    ax_img.imshow(gray, cmap="gray", vmin=0.0, vmax=1.0, aspect="auto")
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
            fontsize=8.0 if n_lanes <= 4 else 7.2,
            fontweight="bold",
            color="#0F172A",
        )
        for b in ln.bands:
            is_artifact = b.hollow_center_ratio < 0.76 or b.void_puncture_fraction >= 0.075
            col = "#EA580C" if is_artifact else role_colors.get(b.band_role, "#059669")
            ls = ":" if is_artifact else "-"
            ax_img.plot([cx - 0.24 * lane_w, cx + 0.24 * lane_w], [b.y_px, b.y_px], color=col, linestyle=ls, linewidth=2.1)
            lbl = f"{b.estimated_kda:.1f}" if b.estimated_kda is not None else ""
            if is_artifact:
                lbl = f"⚠{lbl}"
            if lbl:
                ax_img.text(
                    cx + 0.25 * lane_w,
                    b.y_px,
                    lbl,
                    va="center",
                    ha="left",
                    fontsize=6.9,
                    color=col,
                    fontweight="bold",
                    bbox={"boxstyle": "round,pad=0.11", "facecolor": "white", "alpha": 0.80, "edgecolor": "none"},
                )

    if blot.ladder_markers:
        ax_img.set_yticks([m.y_norm * (h - 1) for m in blot.ladder_markers])
        ax_img.set_yticklabels([f"{m.kda:g} kDa" for m in blot.ladder_markers], fontsize=8)
    else:
        ax_img.set_yticks([])
    ax_img.set_xticks([])
    ax_img.set_title(f"{blot.title}\n({blot.protocol.gel_type})", fontsize=9.6, fontweight="bold", pad=18)

    # Panel 2: Migration profiles
    palette = ["#64748B", "#DC2626", "#0284C7", "#B91C1C", "#7C3AED", "#059669", "#D97706"]
    for i, ln in enumerate(analysis.lanes):
        col = "#475569" if ln.is_control else palette[i % len(palette)]
        ls = "--" if ln.is_control else "-"
        lw = 1.5 if ln.is_control else 1.9
        ax_prof.plot(
            ln.profile_signal,
            ln.profile_y_norm,
            label=ln.label,
            color=col,
            linestyle=ls,
            linewidth=lw,
            alpha=0.90,
        )

    max_prof_sig = max((max(ln.profile_signal) for ln in analysis.lanes if ln.profile_signal), default=0.5)
    ax_prof.set_xlim(-0.01 * max_prof_sig, max_prof_sig * 1.25)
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
                fontsize=7.3,
                color="#64748B",
            )
    ax_prof.set_xlabel("Baseline-Subtracted Band Signal", fontsize=8.6)
    ax_prof.set_ylabel("Relative Migration (y_norm, Top → Bottom)", fontsize=8.6)
    ax_prof.set_title("Vertical Migration & Anomaly Profiles", fontsize=9.6, fontweight="bold")
    ax_prof.grid(True, alpha=0.22)
    ax_prof.legend(loc="center right", fontsize=7.4, framealpha=0.92)

    # Optional Panel 3: Dose-Response / Time-Course Kinetic Paradox Curve
    if ax_kin is not None:
        if has_dose_series:
            pts = [ln for ln in analysis.lanes if ln.dose_value is not None]
            xs_labels = [f"{ln.dose_value:g}" for ln in pts]
            x_idx = np.arange(len(pts))
            xlabel = f"Dose ({pts[0].dose_unit})"
        else:
            pts = [ln for ln in analysis.lanes if ln.time_hours is not None]
            xs_labels = [f"{ln.time_hours:g}h" for ln in pts]
            x_idx = np.arange(len(pts))
            xlabel = "Time (hours)"

        canon_vals = []
        well_vals = []
        for ln in pts:
            c_int = sum(b.normalized_intensity for b in ln.bands if b.band_role == "canonical_species")
            w_int = sum(b.normalized_intensity for b in ln.bands if b.band_role == "stacking_well_aggregate")
            canon_vals.append(c_int)
            well_vals.append(w_int)

        base_c = canon_vals[0] if canon_vals and canon_vals[0] > 1e-6 else max(1e-6, max(canon_vals, default=1.0))
        rel_canon = [v / base_c for v in canon_vals]
        ax_kin.plot(x_idx, rel_canon, marker="o", color="#2563EB", linewidth=2.2, label="Canonical Band (rel.)")
        if any(w > 1e-4 for w in well_vals):
            rel_well = [w / base_c for w in well_vals]
            ax_kin.plot(
                x_idx,
                rel_well,
                marker="s",
                linestyle="--",
                color="#7C3AED",
                linewidth=1.9,
                label="Well Aggregate (rel.)",
            )
        ax_kin.axhline(1.0, color="#94A3B8", linestyle=":", linewidth=1.0)
        ax_kin.set_xticks(x_idx)
        ax_kin.set_xticklabels(xs_labels, fontsize=8)
        ax_kin.set_xlabel(xlabel, fontsize=8.6)
        ax_kin.set_ylabel("Normalized Abundance vs Lane 1", fontsize=8.6)
        ax_kin.set_title("Dose / Time Kinetic Response", fontsize=9.6, fontweight="bold")
        ax_kin.grid(True, alpha=0.22)
        ax_kin.legend(loc="best", fontsize=7.4)

    fig.tight_layout()
    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=160, bbox_inches="tight")
    return fig
