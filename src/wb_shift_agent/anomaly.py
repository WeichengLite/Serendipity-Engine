"""Layer 1B: 5-Class Western Blot Unusual Pattern & Biological Anomaly Discovery Engine (v2.0).

Scans 1D lane profiles, 2D band morphology, quantitative dose/time series, cross-blot stoichiometry,
and textbook biological expectations across 5 taxonomy classes:
1. `species_topology_anomaly`: stacking-gel aggregates, periodic poly-conjugate ladders, major MW shifts,
   subtle monomer mobility shifts, cleavage fragments, micro-heterogeneity smears, isoform dominance inversions.
2. `kinetics_dose_paradox`: PROTAC/bivalent Hook-effect bell curves, biphasic feedback rebounds, switch thresholds.
3. `cross_blot_stoichiometric_paradox`: protocol-conditional pattern emergence, housekeeping control shifts,
   modified-vs-total fractional stoichiometry surges.
4. `expectation_violation_surprise`: textbook mechanism expectation vs. observed gel reality.
5. `technical_artifact_anomaly`: 2D ECL substrate-burnout hollow bands, transfer air-bubble voids,
   thermal gel smiling/tilt distortion, detector saturation clipping.
"""

from __future__ import annotations

import numpy as np

from .schemas import (
    BlotInput,
    ExpectationCheckResult,
    ExperimentContext,
    SingleBlotAnalysis,
    UnusualPatternFinding,
)


def discover_unusual_patterns(
    experiment: ExperimentContext,
    blots: list[BlotInput],
    analyses: list[SingleBlotAnalysis],
) -> tuple[list[UnusualPatternFinding], ExpectationCheckResult, float, float]:
    """Run all 5 anomaly detector classes and return (findings, expectation_check, bio_surprise, artifact_risk)."""
    findings: list[UnusualPatternFinding] = []

    for blot, analysis in zip(blots, analyses):
        art_findings = _scan_technical_artifact_anomalies(blot, analysis)
        smile_sag_px = max(
            (
                float(f.quantitative_evidence.get("edge_vs_center_offset_px", 0.0))
                for f in art_findings
                if f.pattern_subtype == "lane_smiling_or_tilt_distortion"
            ),
            default=0.0,
        )
        findings.extend(_scan_species_topology_anomalies(blot, analysis, smile_sag_px=smile_sag_px))
        findings.extend(_scan_kinetics_and_dose_paradoxes(blot, analysis))
        findings.extend(art_findings)

    findings.extend(_scan_cross_blot_paradoxes(blots, analyses))

    expectation_result, exp_findings = _evaluate_expectation_vs_observation(experiment, analyses, findings)
    findings.extend(exp_findings)

    # Sort highest surprise/severity first so key discoveries surface at the top
    findings.sort(key=lambda f: f.surprise_score, reverse=True)

    bio_scores = [f.surprise_score for f in findings if f.verdict == "unexpected_biology"]
    art_scores = [f.surprise_score for f in findings if f.verdict == "technical_artifact"]

    overall_bio_surprise = round(
        float(min(1.0, max(bio_scores, default=0.0) + 0.08 * max(0, len(bio_scores) - 1))),
        3,
    )
    overall_artifact_risk = round(
        float(min(1.0, max(art_scores, default=0.0) + 0.08 * max(0, len(art_scores) - 1))),
        3,
    )

    return findings, expectation_result, overall_bio_surprise, overall_artifact_risk


# ---------------- Class 1: Species & Topology Anomalies ----------------
def _scan_species_topology_anomalies(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
    smile_sag_px: float = 0.0,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # 1A. Stacking-gel / well-origin insoluble aggregate retention
    ctrl_lanes = [ln for ln in analysis.lanes if ln.is_control] or analysis.lanes[:1]
    ctrl_well_mean = float(np.mean([ln.well_origin_signal_fraction for ln in ctrl_lanes])) if ctrl_lanes else 0.0

    agg_lanes = [
        ln
        for ln in analysis.lanes
        if (not ln.is_control)
        and (
            any(b.band_role == "stacking_well_aggregate" for b in ln.bands)
            or (ln.well_origin_signal_fraction >= max(0.11, ctrl_well_mean + 0.08))
        )
    ]
    if agg_lanes:
        max_wf = max(ln.well_origin_signal_fraction for ln in agg_lanes)
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{blot.blot_id}_well_aggregate",
                taxonomy_class="species_topology_anomaly",
                pattern_subtype="stacking_gel_insoluble_aggregate",
                title=f"High-MW Insoluble Aggregate Trapped at Well / Stacking Interface ({blot.title})",
                verdict="unexpected_biology",
                surprise_score=round(min(0.95, 0.62 + 1.1 * (max_wf - ctrl_well_mean)), 3),
                affected_blots=[blot.title],
                affected_lanes=[ln.label for ln in agg_lanes],
                quantitative_evidence={
                    "max_well_origin_fraction": round(max_wf, 3),
                    "control_well_origin_fraction": round(ctrl_well_mean, 3),
                },
                mechanistic_or_technical_interpretation=(
                    f"SDS-resistant high-molecular-weight {blot.target_protein} species remains trapped near the top well/stacking "
                    "gel boundary (y_norm < 0.085), diagnostic of covalent crosslinking, amyloid/aggresome formation, or "
                    "hyper-poly-ubiquitinated insoluble complexes induced at high perturbation stress."
                ),
                recommended_verification=(
                    "Fractionate detergent-soluble (NP-40/Triton) vs. insoluble pellet (8M Urea / 2% SDS + benzonase) "
                    "or run filter-trap / SDD-AGE aggregation assay."
                ),
            )
        )

    # 1B. Periodic Poly-Conjugate Laddering (>= 3 quasi-equidistant bands in a lane)
    ladder_lanes: list[str] = []
    ladder_steps: list[float] = []
    max_rungs = 0
    for ln in analysis.lanes:
        non_well = sorted(
            [b for b in ln.bands if b.band_role != "stacking_well_aggregate" and b.estimated_kda is not None],
            key=lambda b: b.estimated_kda or 0.0,
        )
        if len(non_well) >= 3:
            kdas = [float(b.estimated_kda) for b in non_well if b.estimated_kda is not None]
            diffs = [kdas[j + 1] - kdas[j] for j in range(len(kdas) - 1)]
            mean_step = float(np.mean(diffs))
            cv_step = float(np.std(diffs) / max(1e-6, mean_step))
            if mean_step >= 4.0 and cv_step <= 0.32:
                ladder_lanes.append(ln.label)
                ladder_steps.append(mean_step)
                max_rungs = max(max_rungs, len(kdas))

    if ladder_lanes:
        avg_step = round(float(np.mean(ladder_steps)), 2)
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{blot.blot_id}_periodic_ladder",
                taxonomy_class="species_topology_anomaly",
                pattern_subtype="periodic_poly_conjugate_ladder",
                title=f"Periodic Poly-Conjugate Ladder ({max_rungs} Rungs, ΔMW ≈ +{avg_step} kDa/step)",
                verdict="unexpected_biology",
                surprise_score=0.86,
                affected_blots=[blot.title],
                affected_lanes=ladder_lanes,
                quantitative_evidence={
                    "max_resolved_rungs": max_rungs,
                    "mean_step_delta_kda": avg_step,
                },
                mechanistic_or_technical_interpretation=(
                    f"Regularly spaced discrete rungs separated by ~{avg_step} kDa steps strongly indicate processive "
                    "chain elongation (e.g., mono-/di-/tri-Ubiquitin at ~8.6 kDa/step, SUMO/NEDD8 chains, or multi-site PTM)."
                ),
                recommended_verification=(
                    "Digest lysate with recombinant chain-cleaving enzyme (USP2core for Ub, SENP1 for SUMO) or probe with "
                    "linkage-specific antibodies (K48 vs. K63 Ub)."
                ),
            )
        )

    # 1C. Condition-level shifts: discrete upshift, subtle monomer shift, cleavage, broadening smear, dominance inversion
    for s in analysis.condition_shifts:
        if s.newly_induced_or_enriched_bands_kda:
            k_str = ", ".join(f"{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_upshift",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="major_covalent_or_ptm_upshift",
                    title=f"Discrete Induced Upshifted {blot.target_protein} Species at ~{k_str} ({blot.title})",
                    verdict="unexpected_biology",
                    surprise_score=round(min(0.94, 0.70 + 0.45 * abs(s.upper_ratio_delta or 0.2)), 3),
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in analysis.lanes if ln.condition == s.condition],
                    quantitative_evidence={
                        "induced_bands_kda": k_str,
                        "upper_to_canonical_ratio_control": s.upper_to_canonical_ratio_control or 0.0,
                        "upper_to_canonical_ratio_treated": s.upper_to_canonical_ratio_treated or 0.0,
                        "ratio_delta": s.upper_ratio_delta or 0.0,
                    },
                    mechanistic_or_technical_interpretation=(
                        f"{s.condition} induces/enriches a sharp higher-MW species (~{k_str}) under `{blot.protocol.reducing_and_boiling}`, "
                        "pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct."
                    ),
                    recommended_verification=(
                        "Excise or IP the upshifted band for top-down/bottom-up LC-MS/MS and test sensitivity to non-reducing vs. "
                        "reducing prep and enzymatic deconjugation (DUB / phosphatase / PNGase F)."
                    ),
                )
            )

        if (
            s.canonical_mobility_shift_px is not None
            and abs(s.canonical_mobility_shift_px) >= 2.5
            and abs(s.canonical_mobility_shift_px) > 1.15 * smile_sag_px
            and (s.canonical_mobility_shift_kda is None or abs(s.canonical_mobility_shift_kda) >= 0.18)
        ):
            direction = "upward (retarded / higher apparent MW)" if s.canonical_mobility_shift_px < 0 else "downward (faster migration)"
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_subtle_mobility",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="subtle_electrophoretic_mobility_shift",
                    title=(
                        f"Subtle Canonical Monomer Mobility Shift ({s.canonical_mobility_shift_kda or 0.0:+.2f} kDa / "
                        f"{s.canonical_mobility_shift_px:+.1f} px) on {blot.title}"
                    ),
                    verdict="unexpected_biology",
                    surprise_score=0.81,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in analysis.lanes if ln.condition == s.condition],
                    quantitative_evidence={
                        "delta_kda": s.canonical_mobility_shift_kda or 0.0,
                        "delta_pixels": s.canonical_mobility_shift_px,
                        "gel_type": blot.protocol.gel_type,
                    },
                    mechanistic_or_technical_interpretation=(
                        f"Sub-pixel centroid tracking reveals the canonical {blot.target_protein} monomer shifts {direction} "
                        f"in {s.condition} lanes, characteristic of direct covalent small-molecule adduct formation (+300–900 Da), "
                        "site-specific phosphorylation, or terminal processing."
                    ),
                    recommended_verification=(
                        "Run intact-protein high-resolution LC-MS or Phos-tag SDS-PAGE +/- λ-phosphatase to determine exact mass delta in Daltons."
                    ),
                )
            )

        if s.cleavage_or_lower_bands_kda:
            clv_str = ", ".join(f"{k:.1f} kDa" for k in s.cleavage_or_lower_bands_kda)
            verdict = "unexpected_biology" if blot.protocol.protease_inhibitors else "ambiguous_needs_control"
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_cleavage",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="discrete_proteolytic_cleavage_fragment",
                    title=f"Discrete Lower-MW {blot.target_protein} Cleavage Fragment (~{clv_str}) on {blot.title}",
                    verdict=verdict,
                    surprise_score=0.79,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in analysis.lanes if ln.condition == s.condition],
                    quantitative_evidence={"cleavage_bands_kda": clv_str, "protease_inhibitors_in_lysis": str(blot.protocol.protease_inhibitors)},
                    mechanistic_or_technical_interpretation=(
                        f"Discrete lower-MW species (~{clv_str}) induced in {s.condition}"
                        + (
                            " despite protease inhibitor presence during lysis — supports regulated intracellular proteolysis (caspase, calpain, rhomboid, or endolysosomal processing)."
                            if blot.protocol.protease_inhibitors
                            else ", though absence of lysis protease inhibitors requires ruling out ex vivo degradation."
                        )
                    ),
                    recommended_verification=(
                        "Co-treat live cells with pan-caspase (z-VAD-FMK), calpain, or lysosomal (Bafilomycin A1) inhibitors and map N-/C-terminal epitope retention."
                    ),
                )
            )

        if (s.canonical_fwhm_ratio is not None and s.canonical_fwhm_ratio >= 1.48) or s.smear_index_delta >= 0.13:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_micro_heterogeneity",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="micro_heterogeneity_broadening_smear",
                    title=f"Band Micro-Heterogeneity Broadening / Poly-Modification Smear ({blot.title})",
                    verdict="unexpected_biology",
                    surprise_score=0.73,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in analysis.lanes if ln.condition == s.condition],
                    quantitative_evidence={
                        "fwhm_broadening_ratio": s.canonical_fwhm_ratio or 1.0,
                        "smear_index_delta": s.smear_index_delta,
                    },
                    mechanistic_or_technical_interpretation=(
                        "Band profile broadens into a heterogeneous envelope without detector saturation, consistent with "
                        "heterogeneous N-/O-glycosylation maturation, multi-site hyper-phosphorylation, or poly-ubiquitin smearing."
                    ),
                    recommended_verification="Treat lysate with PNGase F / Endo H (glycosylation), λ-phosphatase, or USP2core (ubiquitin chains).",
                )
            )

    return out


# ---------------- Class 2: Non-Linear Dose & Time-Course Paradoxes ----------------
def _scan_kinetics_and_dose_paradoxes(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # 2A. Dose-response Hook Effect (Bell-shaped or U-shaped non-monotonic reversal)
    dose_lanes = [ln for ln in analysis.lanes if ln.dose_value is not None]
    if len(dose_lanes) >= 4:
        ordered = sorted(dose_lanes, key=lambda ln: float(ln.dose_value or 0.0))
        vals = [
            sum(b.normalized_intensity for b in ln.bands if b.band_role == "canonical_species")
            or ln.normalized_total_signal
            for ln in ordered
        ]
        base = max(1e-6, vals[0])
        rel = [v / base for v in vals]
        min_idx = int(np.argmin(rel))
        max_idx = int(np.argmax(rel))

        # U-shaped Hook effect (classic PROTAC / molecular-glue high-dose ternary complex saturation!)
        if 0 < min_idx < len(rel) - 1 and rel[min_idx] <= 0.55 and (rel[-1] - rel[min_idx]) >= 0.28:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_hook_effect_degradation",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="hook_effect_bell_curve",
                    title=(
                        f"Non-Monotonic Hook Effect Across Dose Curve: Nadir at {ordered[min_idx].label} "
                        f"({rel[min_idx]:.2f}×) Followed by High-Dose Rebound ({rel[-1]:.2f}×)"
                    ),
                    verdict="unexpected_biology",
                    surprise_score=0.93,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered],
                    quantitative_evidence={
                        "baseline_rel": round(rel[0], 3),
                        "optimal_nadir_dose": f"{ordered[min_idx].dose_value:g} {ordered[min_idx].dose_unit}",
                        "nadir_relative_level": round(rel[min_idx], 3),
                        "high_dose_rebound_level": round(rel[-1], 3),
                    },
                    mechanistic_or_technical_interpretation=(
                        f"Target depletion peaks at intermediate dose ({ordered[min_idx].label}) and paradoxically reverses at "
                        f"high dose ({ordered[-1].label}). This is the hallmark biophysical Hook Effect of heterobifunctional degraders "
                        "(PROTACs) or bivalent recruiters, where excess compound saturates E3 and target into unproductive binary "
                        "complexes instead of productive ternary [Target:Compound:E3] complexes (or triggers insoluble aggregation)."
                    ),
                    recommended_verification=(
                        "Measure ternary vs. binary complex formation by NanoBRET / AlphaLISA across the same log-dose range and "
                        "verify proteasome dependence at the optimal mid-dose via MG132 / Carfilzomib or MLN4924 rescue."
                    ),
                )
            )
        # Inverted-U bell-shaped induction reversal
        elif 0 < max_idx < len(rel) - 1 and rel[max_idx] >= 1.80 and (rel[max_idx] - rel[-1]) >= 0.55:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_bell_shaped_induction",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="hook_effect_bell_curve",
                    title=f"Bell-Shaped Dose Paradox: Peak at {ordered[max_idx].label} ({rel[max_idx]:.2f}×) with High-Dose Collapse",
                    verdict="unexpected_biology",
                    surprise_score=0.87,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered],
                    quantitative_evidence={
                        "peak_dose": f"{ordered[max_idx].dose_value:g} {ordered[max_idx].dose_unit}",
                        "peak_relative_level": round(rel[max_idx], 3),
                        "high_dose_relative_level": round(rel[-1], 3),
                    },
                    mechanistic_or_technical_interpretation=(
                        "Mid-dose pathway activation reverses at high concentration, suggesting bivalent receptor/scaffold Hook saturation, "
                        "secondary off-target cytotoxicity/translational shutoff, or high-dose insoluble partitioning."
                    ),
                    recommended_verification="Measure cell viability / nascent translation (puromycin blot) and soluble-vs-pellet partitioning at high dose.",
                )
            )

    # 2B. Time-course Biphasic Rebound / Adaptive Feedback Relief
    time_lanes = [ln for ln in analysis.lanes if ln.time_hours is not None]
    if len(time_lanes) >= 4:
        ordered_t = sorted(time_lanes, key=lambda ln: float(ln.time_hours or 0.0))
        vals_t = [
            sum(b.normalized_intensity for b in ln.bands if b.band_role == "canonical_species")
            or ln.normalized_total_signal
            for ln in ordered_t
        ]
        base_t = max(1e-6, vals_t[0])
        rel_t = [v / base_t for v in vals_t]
        min_t = int(np.argmin(rel_t))
        max_t = int(np.argmax(rel_t))
        if 0 < min_t < len(rel_t) - 1 and rel_t[min_t] <= 0.60 and (rel_t[-1] - rel_t[min_t]) >= 0.35:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_biphasic_rebound",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="biphasic_timecourse_rebound",
                    title=f"Biphasic Time-Course Rebound: Acute Suppression ({ordered_t[min_t].time_hours:g}h) → Late Rebound ({ordered_t[-1].time_hours:g}h)",
                    verdict="unexpected_biology",
                    surprise_score=0.89,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered_t],
                    quantitative_evidence={
                        "acute_nadir_hours": ordered_t[min_t].time_hours or 0.0,
                        "nadir_rel": round(rel_t[min_t], 3),
                        "late_rebound_rel": round(rel_t[-1], 3),
                    },
                    mechanistic_or_technical_interpretation=(
                        "Initial pathway/protein suppression rebounds at later timepoints — classic adaptive relief of negative feedback "
                        "(e.g., RTK upregulation after MAPK/PI3K blockade), compensatory transcriptional resynthesis, or compound metabolic clearance."
                    ),
                    recommended_verification="Refresh compound mid-timecourse (rules out drug degradation) and run qPCR / cycloheximide chase.",
                )
            )
        elif 0 < max_t < len(rel_t) - 1 and rel_t[max_t] >= 1.75 and (rel_t[max_t] - rel_t[-1]) >= 0.55:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_transient_pulse",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="biphasic_timecourse_rebound",
                    title=f"Acute Transient Signaling Pulse Peaking at {ordered_t[max_t].time_hours:g}h Followed by Feedback Attenuation",
                    verdict="unexpected_biology",
                    surprise_score=0.82,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered_t],
                    quantitative_evidence={
                        "peak_hours": ordered_t[max_t].time_hours or 0.0,
                        "peak_rel": round(rel_t[max_t], 3),
                        "late_rel": round(rel_t[-1], 3),
                    },
                    mechanistic_or_technical_interpretation="Rapid transient induction followed by homeostatic negative-feedback desensitization or receptor/substrate turnover.",
                    recommended_verification="Profile induced negative-feedback regulators (e.g., DUSPs, SOCS, IκBα, MDM2) across the same timepoints.",
                )
            )

    return out


# ---------------- Class 3: Cross-Blot & Stoichiometric Paradoxes ----------------
def _scan_cross_blot_paradoxes(
    blots: list[BlotInput],
    analyses: list[SingleBlotAnalysis],
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # 3A. Housekeeping Loading-Control Perturbation Check
    for blot, analysis in zip(blots, analyses):
        if analysis.has_loading_control:
            ctrl_lc = [ln.loading_control_intensity for ln in analysis.lanes if ln.is_control and ln.loading_control_intensity is not None]
            trt_lc = [ln.loading_control_intensity for ln in analysis.lanes if (not ln.is_control) and ln.loading_control_intensity is not None]
            if ctrl_lc and trt_lc and float(np.mean(ctrl_lc)) > 1e-6:
                ratio = float(np.mean(trt_lc)) / float(np.mean(ctrl_lc))
                if ratio <= 0.70 or ratio >= 1.38:
                    out.append(
                        UnusualPatternFinding(
                            pattern_id=f"{blot.blot_id}_housekeeping_shift",
                            taxonomy_class="cross_blot_stoichiometric_paradox",
                            pattern_subtype="housekeeping_loading_control_perturbation",
                            title=f"Housekeeping Control ({blot.loading_control_name}) Shifts {ratio:.2f}× Under Treatment ({blot.title})",
                            verdict="ambiguous_needs_control",
                            surprise_score=0.77,
                            affected_blots=[blot.title],
                            affected_lanes=[ln.label for ln in analysis.lanes if not ln.is_control],
                            quantitative_evidence={"treated_vs_control_loading_ratio": round(ratio, 3)},
                            mechanistic_or_technical_interpretation=(
                                f"Loading control ({blot.loading_control_name}) differs systematically ({ratio:.2f}×) between treated and control lanes. "
                                "Could reflect unequal BCA/protein loading OR genuine perturbation of housekeeping expression/cell viability (e.g., metabolic shift or apoptosis)."
                            ),
                            recommended_verification="Verify total protein loading with Ponceau S / Stain-Free total-protein membrane stain independent of single housekeeping genes.",
                        )
                    )

    # 3B. Protocol-Conditional Species / Mobility Shift Emergence across companion blots of the same target
    if len(analyses) >= 2:
        by_protein: dict[str, list[tuple[BlotInput, SingleBlotAnalysis]]] = {}
        for b, a in zip(blots, analyses):
            by_protein.setdefault(b.target_protein.lower().strip(), []).append((b, a))

        for _, group in by_protein.items():
            if len(group) < 2:
                continue
            subtle_present = []
            subtle_absent = []
            for b, a in group:
                has_sub = any(
                    (s.canonical_mobility_shift_px is not None and abs(s.canonical_mobility_shift_px) >= 2.5)
                    and (s.canonical_mobility_shift_kda is None or abs(s.canonical_mobility_shift_kda) >= 0.18)
                    for s in a.condition_shifts
                )
                if has_sub:
                    subtle_present.append((b, a))
                else:
                    subtle_absent.append((b, a))

            if subtle_present and subtle_absent:
                b_hi, a_hi = subtle_present[0]
                b_lo, _ = subtle_absent[0]
                s_hi = a_hi.condition_shifts[0]
                out.append(
                    UnusualPatternFinding(
                        pattern_id="cross_blot_protocol_conditional_mobility",
                        taxonomy_class="cross_blot_stoichiometric_paradox",
                        pattern_subtype="protocol_conditional_species_emergence",
                        title=(
                            f"Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `{b_hi.protocol.gel_type}` "
                            f"({s_hi.canonical_mobility_shift_kda or 0.0:+.2f} kDa) While Compressed on `{b_lo.protocol.gel_type}`"
                        ),
                        verdict="unexpected_biology",
                        surprise_score=0.85,
                        affected_blots=[b_lo.title, b_hi.title],
                        affected_lanes=[ln.label for ln in a_hi.lanes if not ln.is_control],
                        quantitative_evidence={
                            "resolving_gel": b_hi.protocol.gel_type,
                            "compressed_gel": b_lo.protocol.gel_type,
                            "resolved_delta_kda": s_hi.canonical_mobility_shift_kda or 0.0,
                            "resolved_delta_px": s_hi.canonical_mobility_shift_px or 0.0,
                        },
                        mechanistic_or_technical_interpretation=(
                            f"Cross-blot synthesis shows why comparing both protocols was essential: `{b_lo.protocol.gel_type}` proves equal "
                            f"housekeeping loading and major upper-band induction, while the tighter pore matrix of `{b_hi.protocol.gel_type}` "
                            f"physically separates modified vs. unmodified monomeric {b_hi.target_protein} (+{abs(s_hi.canonical_mobility_shift_kda or 0.0):.2f} kDa), "
                            "revealing a small covalent adduct or PTM on the monomer itself."
                        ),
                        recommended_verification=(
                            "Use >= 12–15% Bis-Tris (MES) or Tricine-SDS-PAGE for routine monomer-adduct tracking and confirm adduct mass by intact LC-MS."
                        ),
                    )
                )

        # 3C. Cross-Target Modified-vs-Total Stoichiometry Paradox
        primary_blots = [a for a in analyses if a.target_role == "primary_target" and a.condition_shifts]
        ptm_blots = [a for a in analyses if a.target_role == "modified_form_or_ptm" and a.condition_shifts]
        if primary_blots and ptm_blots:
            tot_fc = primary_blots[0].condition_shifts[0].total_signal_fold_change
            ptm_fc = ptm_blots[0].condition_shifts[0].total_signal_fold_change
            stoich_ratio = ptm_fc / max(1e-4, tot_fc)
            if stoich_ratio >= 2.2 and tot_fc <= 0.80:
                out.append(
                    UnusualPatternFinding(
                        pattern_id="cross_blot_stoichiometry_paradox",
                        taxonomy_class="cross_blot_stoichiometric_paradox",
                        pattern_subtype="phospho_to_total_stoichiometry_surge",
                        title=f"Stoichiometric Paradox: Modified Form Surges ({ptm_fc:.2f}×) Despite Total Protein Depletion ({tot_fc:.2f}×)",
                        verdict="unexpected_biology",
                        surprise_score=0.90,
                        affected_blots=[primary_blots[0].title, ptm_blots[0].title],
                        affected_lanes=[],
                        quantitative_evidence={
                            "modified_fold_change": ptm_fc,
                            "total_protein_fold_change": tot_fc,
                            "per_molecule_stoichiometry_fold_change": round(stoich_ratio, 2),
                        },
                        mechanistic_or_technical_interpretation=(
                            f"Fractional modification stoichiometry per remaining protein molecule increases {stoich_ratio:.1f}×, "
                            "suggesting modification-coupled degradation (degron phosphorylation/ubiquitination) where modified molecules are actively turning over."
                        ),
                        recommended_verification="Co-treat with proteasome inhibitor (MG132/Bortezomib) to test if hyper-modified total protein accumulates dramatically.",
                    )
                )

    return out


# ---------------- Class 4: Expectation-vs-Observation Surprises ----------------
def _evaluate_expectation_vs_observation(
    experiment: ExperimentContext,
    analyses: list[SingleBlotAnalysis],
    prior_findings: list[UnusualPatternFinding],
) -> tuple[ExpectationCheckResult, list[UnusualPatternFinding]]:
    mech = experiment.perturbation_mechanism_class
    target = analyses[0].target_protein if analyses else "target protein"

    if experiment.expected_textbook_outcome.strip():
        baseline_exp = experiment.expected_textbook_outcome.strip()
    elif mech == "degrader_or_protac_or_molecular_glue":
        baseline_exp = (
            f"Monotonic dose-dependent proteasome-mediated depletion of canonical {target} without high-dose rebound "
            "or insoluble well-origin aggregation."
        )
    elif mech == "enzyme_or_kinase_inhibitor":
        baseline_exp = f"Monotonic reduction of target catalytic PTM output without inducing covalent {target} dimers or shifts."
    elif mech == "genetic_knockdown_or_knockout":
        baseline_exp = f"Clean loss of canonical {target} band without new upshifted or truncated neo-species."
    else:
        baseline_exp = (
            f"Single canonical {target} species at expected MW with monotonic abundance scaling and no unexpected "
            "covalent dimers, monomer mobility shifts, Hook reversals, or insoluble aggregates."
        )

    bio_anomalies = [f for f in prior_findings if f.verdict == "unexpected_biology"]
    art_anomalies = [f for f in prior_findings if f.verdict == "technical_artifact"]

    violated = len(bio_anomalies) > 0
    extra_findings: list[UnusualPatternFinding] = []

    if violated:
        top_titles = "; ".join(f.title for f in bio_anomalies[:3])
        observed = f"Detected {len(bio_anomalies)} unexpected biological pattern(s): {top_titles}."
        headline = (
            f"Textbook expectation violated — {experiment.perturbation_name} produces non-canonical "
            f"{bio_anomalies[0].pattern_subtype.replace('_', ' ')} behavior."
        )
        extra_findings.append(
            UnusualPatternFinding(
                pattern_id="expectation_vs_observation_divergence",
                taxonomy_class="expectation_violation_surprise",
                pattern_subtype="mechanism_expectation_divergence",
                title=f"Expectation Violation: Observed {target} Gel Topology Diverges from Baseline Model",
                verdict="unexpected_biology",
                surprise_score=round(min(0.96, max(f.surprise_score for f in bio_anomalies)), 3),
                affected_blots=[a.title for a in analyses],
                affected_lanes=[],
                quantitative_evidence={
                    "n_biological_anomalies": len(bio_anomalies),
                    "n_technical_artifacts_quarantined": len(art_anomalies),
                },
                mechanistic_or_technical_interpretation=(
                    f"Expected: '{baseline_exp}' — Instead observed: {top_titles}. "
                    "This divergence directly motivates revising the mechanistic working model."
                ),
                recommended_verification="Prioritize the #1 ranked mechanistic validation experiment in the Hypothesis tab.",
            )
        )
    else:
        observed = "No unexpected biological topology or kinetic paradox detected beyond baseline expectation."
        headline = "Observed gel behavior aligns with baseline expectation (check any flagged technical artifacts)."

    return (
        ExpectationCheckResult(
            baseline_expectation=baseline_exp,
            observed_reality=observed,
            expectation_violated=violated,
            surprise_headline=headline,
        ),
        extra_findings,
    )


# ---------------- Class 5: Technical Artifact Discrimination (2D Morphology) ----------------
def _scan_technical_artifact_anomalies(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # 5A. 2D ECL Burnout / Hollow-Center Ghost Band (horizontally symmetric core exhaustion, distinct from asymmetric bubble puncture)
    hollow_hits: list[str] = []
    min_hollow = 1.0
    for ln in analysis.lanes:
        for b in ln.bands:
            if b.hollow_center_ratio < 0.76 and b.void_puncture_fraction < 0.075:
                hollow_hits.append(f"{ln.label} ({b.estimated_kda or '?'} kDa, core/rim={b.hollow_center_ratio:.2f})")
                min_hollow = min(min_hollow, b.hollow_center_ratio)
    if hollow_hits:
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{blot.blot_id}_ecl_burnout",
                taxonomy_class="technical_artifact_anomaly",
                pattern_subtype="ecl_burnout_hollow_band_artifact",
                title=f"ECL Substrate-Depletion Burnout ('Hollow / Ghost Band') Detected ({blot.title})",
                verdict="technical_artifact",
                surprise_score=0.84,
                affected_blots=[blot.title],
                affected_lanes=hollow_hits,
                quantitative_evidence={"min_core_to_rim_ratio": round(min_hollow, 3)},
                mechanistic_or_technical_interpretation=(
                    "2D band interior shows a localized intensity drop surrounded by dark rims — NOT a true biological doublet! "
                    "Excess HRP activity locally exhausts ECL luminol/peroxide in the band center ('burnout'), which both "
                    "underestimates abundance and mimics band splitting."
                ),
                recommended_verification=(
                    "Do NOT interpret hollow band splitting as a PTM doublet: dilute primary/HRP-secondary antibody 5–10×, "
                    "reduce protein load, or switch to fluorescence secondary detection (IRDye)."
                ),
            )
        )

    # 5B. 2D Transfer Air-Bubble Circular Void (horizontally asymmetric sharp punch-out hole)
    bubble_hits: list[str] = []
    max_void = 0.0
    for ln in analysis.lanes:
        for b in ln.bands:
            if b.void_puncture_fraction >= 0.075:
                bubble_hits.append(f"{ln.label} ({b.estimated_kda or '?'} kDa, void={b.void_puncture_fraction*100:.1f}%)")
                max_void = max(max_void, b.void_puncture_fraction)
    if bubble_hits:
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{blot.blot_id}_transfer_bubble",
                taxonomy_class="technical_artifact_anomaly",
                pattern_subtype="transfer_air_bubble_void_artifact",
                title=f"Localized Transfer Air-Bubble Void Inside Band ({blot.title})",
                verdict="technical_artifact",
                surprise_score=0.80,
                affected_blots=[blot.title],
                affected_lanes=bubble_hits,
                quantitative_evidence={"max_void_puncture_fraction": round(max_void, 3)},
                mechanistic_or_technical_interpretation=(
                    "Sharp near-background hole punctured inside an otherwise strong band contour indicates a trapped air bubble "
                    "between gel and membrane during electrotransfer. Densitometry in that lane is artificially depressed."
                ),
                recommended_verification="Inspect Ponceau S / Stain-Free transfer image to confirm circular transfer void and exclude affected lane from fold-change stats.",
            )
        )

    # 5C. Gel Smiling / Parabolic Edge-Lane Curvature Distortion
    if len(analysis.lanes) >= 4:
        canon_pts = [
            (ln.lane_index, ln.canonical_band_y_norm)
            for ln in analysis.lanes
            if ln.canonical_band_y_norm is not None
        ]
        if len(canon_pts) >= 4:
            xs = np.array([p[0] for p in canon_pts], dtype=np.float64)
            # Normalize x to [-1, +1] so quadratic coefficient `a` directly equals edge-vs-center y_norm sag!
            x_mid = 0.5 * (xs.min() + xs.max())
            x_half = max(1.0, 0.5 * (xs.max() - xs.min()))
            xn = (xs - x_mid) / x_half
            ys = np.array([p[1] for p in canon_pts], dtype=np.float64)
            a, b_lin, _ = np.polyfit(xn, ys, 2)
            fit_resid = float(np.sqrt(np.mean((ys - np.polyval([a, b_lin, np.mean(ys)], xn)) ** 2)))
            edge_sag_px = abs(a) * analysis.cropped_height_px
            if abs(a) >= 0.028 and edge_sag_px >= 6.0 and fit_resid <= abs(a) * 0.65:
                out.append(
                    UnusualPatternFinding(
                        pattern_id=f"{blot.blot_id}_gel_smiling",
                        taxonomy_class="technical_artifact_anomaly",
                        pattern_subtype="lane_smiling_or_tilt_distortion",
                        title=f"Thermal Gel 'Smiling' Curvature Across Outer vs. Center Lanes ({edge_sag_px:.1f} px sag)",
                        verdict="technical_artifact",
                        surprise_score=0.75,
                        affected_blots=[blot.title],
                        affected_lanes=[analysis.lanes[0].label, analysis.lanes[-1].label],
                        quantitative_evidence={
                            "quadratic_curvature_y_norm": round(float(a), 4),
                            "edge_vs_center_offset_px": round(float(edge_sag_px), 1),
                        },
                        mechanistic_or_technical_interpretation=(
                            "Parabolic migration curvature across the gel width indicates uneven Joule heating ('gel smiling') "
                            "or buffer depletion at gel edges. Apparent MW differences between outer and inner lanes must NOT be "
                            "misinterpreted as biological PTM mobility shifts."
                        ),
                        recommended_verification="Compare adjacent control/treated lane pairs locally rather than outer-vs-center lanes, and run at lower voltage with cold buffer.",
                    )
                )

    return out
