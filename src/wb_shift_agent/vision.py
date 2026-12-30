"""Layer 1A (v3.0): Computer Vision Gel/Blot Densitometry, Sub-Pixel Centroid-vs-Thickening Symmetry,
2D Artifact Forensics & Kinetic Profile Engine.

Key v3.0 Additions:
- Sub-pixel Upper & Lower Half-Maximum Edges (`y_top_hm_norm`, `y_bot_hm_norm`) alongside intensity-weighted
  `y_norm` centroid to mathematically distinguish TRUE centroid shifts (e.g., BRD1732 Ub adduct, Li et al. Nat Chem Bio)
  from symmetrical band thickening / overloading (`Δy_top < 0` and `Δy_bot > 0` with `Δy_centroid ≈ 0`).
- SAR / Stereoisomer & Genetic Knockout `perturbation_role` tracking across 12–16 lane screening blots.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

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
    median_val = float(np.median(gray_roi))
    dark_bands_on_light_bg = median_val >= 0.45
    if dark_bands_on_light_bg:
        raw_sig = 1.0 - gray_roi
    else:
        raw_sig = gray_roi.copy()
    return raw_sig, dark_bands_on_light_bg


def estimate_kda_from_y(y_norm: float, markers: list[LadderMarker]) -> Optional[float]:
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

    smooth_sigma = max(0.8, h * 0.007)
    smoothed = gaussian_filter1d(raw_1d, sigma=smooth_sigma)
    bg_window = max(21, int(round(h * 0.45)))
    baseline = gaussian_filter1d(
        percentile_filter(smoothed, percentile=20, size=bg_window, mode="nearest"),
        sigma=max(1.8, h * 0.03),
    )
    corrected = np.clip(smoothed - baseline, 0.0, None)
    edge = max(1, int(round(h * 0.008)))
    corrected[:edge] = 0.0
    corrected[-edge:] = 0.0

    strip_bg = np.clip(raw_strip - baseline[:, None], 0.0, None)
    return corrected, strip_bg


def _measure_2d_band_morphology(
    raw_strip: np.ndarray,
    bg_strip: np.ndarray,
    l_idx: int,
    r_idx: int,
) -> tuple[float, float, float]:
    patch_raw = raw_strip[l_idx : r_idx + 1, :]
    patch_bg = bg_strip[l_idx : r_idx + 1, :]
    ph, pw = patch_bg.shape
    if ph < 5 or pw < 5:
        sat = float(np.mean(patch_raw >= 0.96)) if patch_raw.size > 0 else 0.0
        return sat, 1.0, 0.0

    sat_frac = float(np.mean(patch_raw >= 0.96))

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

    iy0, iy1 = max(0, int(round(ph * 0.22))), min(ph, max(1, int(round(ph * 0.78))))
    ix0, ix1 = max(0, int(round(pw * 0.12))), min(pw, max(1, int(round(pw * 0.88))))
    interior = patch_bg[iy0:iy1, ix0:ix1]
    p80 = float(np.percentile(interior, 80)) if interior.size > 0 else 0.0
    if p80 >= 0.18 and interior.size >= 16:
        void_mask = interior <= (0.18 * p80)
        raw_void_frac = float(np.mean(void_mask))
        mid_x = max(1, interior.shape[1] // 2)
        left_half_mean = float(np.mean(interior[:, :mid_x]))
        right_half_mean = float(np.mean(interior[:, mid_x:]))
        lr_asymmetry = abs(left_half_mean - right_half_mean) / max(1e-6, p80)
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
    """Run v3.0 deterministic CV band detection, Centroid-vs-Thickening edge math, and 2D morphology forensics."""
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
    min_prominence = max(0.020, 0.060 * global_max)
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
            height=min_prominence * 0.80,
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
            y_top_hm = float(np.clip(left_ips[b_idx] / max(1, h - 1), 0.0, 1.0))
            y_bot_hm = float(np.clip(right_ips[b_idx] / max(1, h - 1), 0.0, 1.0))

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
                    y_top_hm_norm=round(y_top_hm, 4),
                    y_bot_hm_norm=round(y_bot_hm, 4),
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

        role_val = "vehicle_control" if lane_spec.is_control else lane_spec.perturbation_role

        lane_measurements.append(
            LaneMeasurement(
                lane_index=i,
                label=lane_spec.label,
                condition=lane_spec.condition,
                is_control=lane_spec.is_control,
                perturbation_role=role_val,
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
                canonical_band_top_hm_norm=canonical_band.y_top_hm_norm if canonical_band else None,
                canonical_band_bot_hm_norm=canonical_band.y_bot_hm_norm if canonical_band else None,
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
    if not bands:
        return None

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
    """Compare each non-control condition against its matched/global control lanes, including Centroid-vs-Thickening symmetry."""
    all_controls = [ln for ln in lanes if ln.is_control]
    if not all_controls and lanes:
        all_controls = [lanes[0]]
    if not all_controls:
        return []

    treated_by_cond: dict[str, list[LaneMeasurement]] = {}
    for ln in lanes:
        if ln.is_control:
            continue
        treated_by_cond.setdefault(ln.condition, []).append(ln)

    summaries: list[ConditionShiftSummary] = []
    for cond, t_lanes in treated_by_cond.items():
        # Match nearest local control lane(s) if multiple group-specific controls exist (e.g. 0 µM inside each 4-lane block!)
        # If there are >= 3 control lanes across a multi-block gel (like 12-lane SAR/KO screens), use the nearest control
        # immediately preceding this condition block to eliminate slight left-to-right membrane tilt!
        if len(all_controls) >= 3:
            first_t_idx = min(ln.lane_index for ln in t_lanes)
            preceding_ctrls = [c for c in all_controls if c.lane_index < first_t_idx]
            local_ctrl = [max(preceding_ctrls, key=lambda c: c.lane_index)] if preceding_ctrls else [all_controls[0]]
            controls = local_ctrl
        else:
            controls = all_controls

        ctrl_cond_name = controls[0].condition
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
        ctrl_top_hm = [ln.canonical_band_top_hm_norm for ln in controls if ln.canonical_band_top_hm_norm is not None]
        ctrl_bot_hm = [ln.canonical_band_bot_hm_norm for ln in controls if ln.canonical_band_bot_hm_norm is not None]
        ctrl_canon_kda = [ln.canonical_band_kda for ln in controls if ln.canonical_band_kda is not None]
        ctrl_canon_fwhm = [ln.canonical_band_fwhm for ln in controls if ln.canonical_band_fwhm is not None]
        ctrl_smear = float(np.mean([ln.smear_index for ln in controls]))
        ctrl_well = float(np.mean([ln.well_origin_signal_fraction for ln in controls]))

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

        # For dose titrations inside a condition block, inspect the highest-dose or strongest-shifted half of treated lanes
        # so low 0.02/1 µM onset lanes don't dilute a clear 5–10 µM centroid shift
        eval_t_lanes = t_lanes
        if len(t_lanes) >= 3 and all(ln.dose_value is not None for ln in t_lanes):
            sorted_d = sorted(t_lanes, key=lambda ln: float(ln.dose_value or 0.0))
            eval_t_lanes = sorted_d[-2:]

        t_canon_y = [ln.canonical_band_y_norm for ln in eval_t_lanes if ln.canonical_band_y_norm is not None]
        t_top_hm = [ln.canonical_band_top_hm_norm for ln in eval_t_lanes if ln.canonical_band_top_hm_norm is not None]
        t_bot_hm = [ln.canonical_band_bot_hm_norm for ln in eval_t_lanes if ln.canonical_band_bot_hm_norm is not None]
        t_canon_kda = [ln.canonical_band_kda for ln in eval_t_lanes if ln.canonical_band_kda is not None]
        t_canon_fwhm = [ln.canonical_band_fwhm for ln in eval_t_lanes if ln.canonical_band_fwhm is not None]

        mob_shift_px: Optional[float] = None
        mob_shift_kda: Optional[float] = None
        top_edge_px: Optional[float] = None
        bot_edge_px: Optional[float] = None
        cvt_ratio: Optional[float] = None
        symmetry_verdict: Literal[
            "true_centroid_displacement",
            "symmetrical_band_thickening",
            "no_significant_shift",
        ] = "no_significant_shift"

        scale_h = max(1, height_px - 1)
        if ctrl_canon_y and t_canon_y:
            dy_norm = float(np.mean(t_canon_y) - np.mean(ctrl_canon_y))
            mob_shift_px = round(dy_norm * scale_h, 2)
        if ctrl_top_hm and t_top_hm:
            top_edge_px = round(float(np.mean(t_top_hm) - np.mean(ctrl_top_hm)) * scale_h, 2)
        if ctrl_bot_hm and t_bot_hm:
            bot_edge_px = round(float(np.mean(t_bot_hm) - np.mean(ctrl_bot_hm)) * scale_h, 2)
        if ctrl_canon_kda and t_canon_kda:
            mob_shift_kda = round(float(np.mean(t_canon_kda) - np.mean(ctrl_canon_kda)), 2)

        fwhm_ratio: Optional[float] = None
        if ctrl_canon_fwhm and t_canon_fwhm and float(np.mean(ctrl_canon_fwhm)) > 1e-5:
            fwhm_ratio = round(float(np.mean(t_canon_fwhm)) / float(np.mean(ctrl_canon_fwhm)), 3)

        # Mathematical Centroid-vs-Thickening Symmetry Test (Li et al., Nature Chemical Biology BRD1732 rule!)
        if mob_shift_px is not None and top_edge_px is not None and bot_edge_px is not None:
            delta_width_px = bot_edge_px - top_edge_px
            cvt_ratio = round(abs(mob_shift_px) / max(0.75, 0.5 * abs(delta_width_px)), 3)
            # True centroid shift: center shifts >= 1.8 px (or >= 2.2% of gel height) AND either both edges shift
            # in the same direction OR centroid shift exceeds 55% of half-width expansion!
            min_px_thresh = min(2.2, max(1.45, 0.022 * height_px))
            both_edges_same_dir = (top_edge_px * bot_edge_px) > 0
            if abs(mob_shift_px) >= min_px_thresh and (both_edges_same_dir or cvt_ratio >= 0.55):
                symmetry_verdict = "true_centroid_displacement"
            elif (fwhm_ratio or 1.0) >= 1.28 and abs(mob_shift_px) < min_px_thresh:
                symmetry_verdict = "symmetrical_band_thickening"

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
        if symmetry_verdict == "true_centroid_displacement":
            if (mob_shift_px or 0.0) < 0:
                categories.append("True Upward Centroid Shift (Not Thickening)")
            else:
                categories.append("Reverse Faster-Migrating Centroid Shift")
        elif symmetry_verdict == "symmetrical_band_thickening":
            categories.append("Symmetrical Band Thickening (No Centroid Shift)")
        if cleavage_kdas:
            categories.append("Lower-MW Cleavage / Truncation Product")
        if (fwhm_ratio is not None and fwhm_ratio >= 1.45) or abs(smear_delta) >= 0.10:
            categories.append("Micro-Heterogeneity Broadening / Smear")
        if (canon_fc is not None and canon_fc <= 0.28) or total_fc <= 0.28:
            categories.append("Selective Band Erasure / Degradation")
        elif total_fc >= 1.35 or total_fc <= 0.72 or (canon_fc is not None and (canon_fc >= 1.35 or canon_fc <= 0.72)):
            categories.append("Expression / Abundance Shift")

        if len(t_lanes) >= 2:
            if t_ratios and float(np.std(t_ratios)) <= max(0.05, 0.25 * max(1e-4, t_ratio_mean)):
                rep_note = f"Consistent across {len(t_lanes)} lanes (upper/canonical ratio SD={np.std(t_ratios):.3f})."
            else:
                rep_note = f"Profiled across {len(t_lanes)} lanes for {cond}."
        else:
            rep_note = "Single lane for this condition on this blot."

        cond_role = t_lanes[0].perturbation_role

        summaries.append(
            ConditionShiftSummary(
                condition=cond,
                control_condition=ctrl_cond_name,
                perturbation_role=cond_role,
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
                top_edge_shift_px=top_edge_px,
                bottom_edge_shift_px=bot_edge_px,
                centroid_vs_thickening_ratio=cvt_ratio,
                centroid_shift_symmetry_verdict=symmetry_verdict,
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
    """Create a Google-Cloud styled 2- or 3-panel diagnostic figure."""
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
            figsize=(14.4, 4.9),
            gridspec_kw={"width_ratios": [1.12, 1.15, 0.98]},
        )
    else:
        fig, (ax_img, ax_prof) = plt.subplots(
            1,
            2,
            figsize=(10.5, 4.8),
            gridspec_kw={"width_ratios": [1.06, 1.24]},
        )
        ax_kin = None

    fig.patch.set_facecolor("#FFFFFF")

    role_colors = {
        "canonical_species": "#1A73E8",
        "upshifted_species": "#D93025",
        "downshifted_cleavage_species": "#E37400",
        "stacking_well_aggregate": "#9334E6",
        "secondary_species": "#1E8E3E",
    }

    ax_img.imshow(gray, cmap="gray", vmin=0.0, vmax=1.0, aspect="auto")
    lbl_font = 8.0 if n_lanes <= 4 else (6.8 if n_lanes <= 6 else 5.6)
    rot_angle = 0 if n_lanes <= 6 else 32

    for i, ln in enumerate(analysis.lanes):
        if i > 0:
            ax_img.axvline(i * lane_w, color="#9AA0A6", linestyle="--", linewidth=0.8, alpha=0.65)
        cx = (i + 0.5) * lane_w
        ax_img.text(
            cx,
            -max(3, h * 0.025),
            ln.label,
            ha="center" if rot_angle == 0 else "left",
            va="bottom",
            fontsize=lbl_font,
            rotation=rot_angle,
            fontweight="bold",
            color="#202124",
        )
        for b in ln.bands:
            is_artifact = b.hollow_center_ratio < 0.76 or b.void_puncture_fraction >= 0.075
            col = "#EA580C" if is_artifact else role_colors.get(b.band_role, "#1E8E3E")
            ls = ":" if is_artifact else "-"
            ax_img.plot([cx - 0.24 * lane_w, cx + 0.24 * lane_w], [b.y_px, b.y_px], color=col, linestyle=ls, linewidth=2.0)
            if n_lanes <= 8 or i in (0, 3, 4, 7, 8, 11):
                lbl = f"{b.estimated_kda:.1f}" if b.estimated_kda is not None else ""
                if is_artifact:
                    lbl = f"⚠{lbl}"
                if lbl:
                    ax_img.text(
                        cx + 0.24 * lane_w,
                        b.y_px,
                        lbl,
                        va="center",
                        ha="left",
                        fontsize=6.6 if n_lanes <= 6 else 5.7,
                        color=col,
                        fontweight="bold",
                        bbox={"boxstyle": "round,pad=0.10", "facecolor": "white", "alpha": 0.78, "edgecolor": "none"},
                    )

    if blot.ladder_markers:
        ax_img.set_yticks([m.y_norm * (h - 1) for m in blot.ladder_markers])
        ax_img.set_yticklabels([f"{m.kda:g} kDa" for m in blot.ladder_markers], fontsize=8)
    else:
        ax_img.set_yticks([])
    ax_img.set_xticks([])
    ax_img.set_title(f"{blot.title}\n({blot.protocol.gel_type})", fontsize=9.5, fontweight="bold", pad=22 if rot_angle else 16)

    palette = ["#5F6368", "#1A73E8", "#D93025", "#1E8E3E", "#9334E6", "#E37400", "#00ACC1"]
    # Plot up to 8 representative lanes if n_lanes > 8 so legend stays readable
    plot_lanes = analysis.lanes if n_lanes <= 8 else [analysis.lanes[j] for j in range(n_lanes) if j % 2 == 1 or j == 0]
    for i, ln in enumerate(plot_lanes):
        col = "#5F6368" if ln.is_control else palette[(i + 1) % len(palette)]
        ls = "--" if ln.is_control else "-"
        lw = 1.45 if ln.is_control else 1.9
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
    ax_prof.set_xlim(-0.01 * max_prof_sig, max_prof_sig * 1.26)
    ax_prof.set_ylim(1.0, 0.0)
    if blot.ladder_markers:
        for m in blot.ladder_markers:
            ax_prof.axhline(m.y_norm, color="#E8EAED", linestyle=":", linewidth=0.9)
            ax_prof.text(
                0.99,
                m.y_norm,
                f" {m.kda:g} kDa ",
                transform=ax_prof.get_yaxis_transform(),
                ha="right",
                va="center",
                fontsize=7.2,
                color="#5F6368",
            )
    ax_prof.set_xlabel("Baseline-Subtracted Band Signal", fontsize=8.5)
    ax_prof.set_ylabel("Relative Migration (y_norm, Top → Bottom)", fontsize=8.5)
    ax_prof.set_title("Sub-Pixel Centroid & Migration Profiles", fontsize=9.5, fontweight="bold")
    ax_prof.grid(True, alpha=0.22)
    ax_prof.legend(loc="center right", fontsize=7.1, framealpha=0.92)

    if ax_kin is not None:
        # Group by condition if multi-group dose series (e.g., BRD vs BRD-E vs BRD-D, or WT vs E2-KO!)
        cond_order: list[str] = []
        for ln in analysis.lanes:
            if (ln.dose_value is not None or ln.time_hours is not None):
                # Pair each control lane with its condition block if multi-block
                pass
        unique_non_ctrl = list(dict.fromkeys(ln.condition for ln in analysis.lanes if not ln.is_control))
        multi_group_dose = len(unique_non_ctrl) >= 2 and n_lanes >= 8 and has_dose_series

        if multi_group_dose:
            # Plot per-group dose trajectory (e.g. BRD vs BRD-E vs BRD-D mono-Ub centroid shift or upper/canon ratio!)
            block_size = n_lanes // len(unique_non_ctrl)
            g_colors = ["#1A73E8", "#9AA0A6", "#BDC1C6", "#9334E6"]
            for g_idx, g_name in enumerate(unique_non_ctrl):
                blk = analysis.lanes[g_idx * block_size : (g_idx + 1) * block_size]
                if not blk:
                    continue
                xs_d = [f"{ln.dose_value:g}" for ln in blk]
                base_y = blk[0].canonical_band_y_norm or 0.85
                # Plot upward centroid displacement in pixels (-Δy_px = upward shift!)
                upward_px = [
                    round(-( (ln.canonical_band_y_norm or base_y) - base_y ) * max(1, h - 1), 2)
                    for ln in blk
                ]
                ax_kin.plot(
                    np.arange(len(blk)),
                    upward_px,
                    marker="o",
                    linewidth=2.2 if g_idx == 0 else 1.6,
                    linestyle="-" if g_idx == 0 else "--",
                    color=g_colors[g_idx % len(g_colors)],
                    label=f"{g_name} (Centroid ↑px)",
                )
                ax_kin.set_xticks(np.arange(len(blk)))
                ax_kin.set_xticklabels(xs_d, fontsize=8)
            ax_kin.axhline(0.0, color="#DADCE0", linestyle=":", linewidth=1.0)
            ax_kin.set_xlabel(f"Dose ({analysis.lanes[0].dose_unit})", fontsize=8.5)
            ax_kin.set_ylabel("Upward Monomer Centroid Shift (+px)", fontsize=8.5)
            ax_kin.set_title("SAR / KO Centroid Shift Specificity", fontsize=9.5, fontweight="bold")
        else:
            if has_dose_series:
                pts = [ln for ln in analysis.lanes if ln.dose_value is not None]
                xs_labels = [f"{ln.dose_value:g}" for ln in pts]
                xlabel = f"Dose ({pts[0].dose_unit})"
            else:
                pts = [ln for ln in analysis.lanes if ln.time_hours is not None]
                xs_labels = [f"{ln.time_hours:g}h" for ln in pts]
                xlabel = "Time (hours)"
            x_idx = np.arange(len(pts))
            canon_vals = [
                sum(b.normalized_intensity for b in ln.bands if b.band_role == "canonical_species") for ln in pts
            ]
            well_vals = [
                sum(b.normalized_intensity for b in ln.bands if b.band_role == "stacking_well_aggregate") for ln in pts
            ]
            base_c = canon_vals[0] if canon_vals and canon_vals[0] > 1e-6 else max(1e-6, max(canon_vals, default=1.0))
            rel_canon = [v / base_c for v in canon_vals]
            ax_kin.plot(x_idx, rel_canon, marker="o", color="#1A73E8", linewidth=2.2, label="Canonical Band (rel.)")
            if any(wv > 1e-4 for wv in well_vals):
                rel_well = [wv / base_c for wv in well_vals]
                ax_kin.plot(
                    x_idx,
                    rel_well,
                    marker="s",
                    linestyle="--",
                    color="#9334E6",
                    linewidth=1.9,
                    label="Well Aggregate (rel.)",
                )
            ax_kin.axhline(1.0, color="#9AA0A6", linestyle=":", linewidth=1.0)
            ax_kin.set_xticks(x_idx)
            ax_kin.set_xticklabels(xs_labels, fontsize=8)
            ax_kin.set_xlabel(xlabel, fontsize=8.5)
            ax_kin.set_ylabel("Normalized Abundance vs Baseline", fontsize=8.5)
            ax_kin.set_title("Dose / Time Kinetic Response", fontsize=9.5, fontweight="bold")

        ax_kin.grid(True, alpha=0.22)
        ax_kin.legend(loc="best", fontsize=7.3)

    fig.tight_layout()
    if output_path is not None:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=160, bbox_inches="tight")
    return fig
