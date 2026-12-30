"""Layer 1B (v3.0): General Gel/Blot Unusual Pattern & Serendipity Scanner Across All 51 Published Archetypes.

Covers:
1. Centroid-vs-Thickening Symmetry Discrimination (`#0 BRD1732`, `#2 KRAS G12C`, `#3 PINK1 pSer65-Ub`, `#10 GPX4`)
2. Paradoxical Faster / Reverse Lipidation Migration (`#1 LC3-II`, `#9 RAS CAAX`)
3. SAR Stereoisomer & Genetic Knockout Specificity Gate (`BRD` vs `BRD-E`/`BRD-D`; `WT` vs `UBE2L3 E2-KO` / `RNF19A/B KO`)
4. Stacking-Gel Aggregates (`#16 Huntingtin PolyQ`), Periodic Poly-Ladders (`#11–#14`), Discrete Cleavages (`#29–#36`)
5. Selective Rapid Band Erasure (`#21–#25` Molecular Glues & SERDs) & Paradoxical Inhibitor-Hijacked Surges (`#26`, `#38`, `#39`)
6. Hook-Effect Rebounds (`#37`), Biphasic Feedback Waves & Multi-Peak Damped Oscillations (`#40 NF-κB`, `#41 p53`)
7. 2D Pixel Artifact Forensics: ECL Hollow Burnout, Transfer Air-Bubble Voids & Thermal Gel Smiling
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
    extra_findings: list[UnusualPatternFinding] | None = None,
) -> tuple[list[UnusualPatternFinding], ExpectationCheckResult, float, float]:
    """Run all v3.0 serendipity & artifact detectors and return (findings, expectation_check, bio_surprise, artifact_risk)."""
    findings: list[UnusualPatternFinding] = list(extra_findings or [])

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
        findings.extend(_scan_species_topology_anomalies(experiment, blot, analysis, smile_sag_px=smile_sag_px))
        findings.extend(_scan_kinetics_and_dose_paradoxes(blot, analysis))
        findings.extend(_scan_sar_and_genetic_ko_specificity(blot, analysis))
        findings.extend(art_findings)

    findings.extend(_scan_cross_blot_paradoxes(blots, analyses))

    expectation_result, exp_findings = _evaluate_expectation_vs_observation(experiment, analyses, findings)
    findings.extend(exp_findings)

    findings.sort(key=lambda f: f.surprise_score, reverse=True)

    bio_scores = [f.surprise_score for f in findings if f.verdict == "unexpected_biology"]
    art_scores = [f.surprise_score for f in findings if f.verdict == "technical_artifact"]

    overall_bio_surprise = round(
        float(min(1.0, max(bio_scores, default=0.0) + 0.07 * max(0, len(bio_scores) - 1))),
        3,
    )
    overall_artifact_risk = round(
        float(min(1.0, max(art_scores, default=0.0) + 0.08 * max(0, len(art_scores) - 1))),
        3,
    )

    return findings, expectation_result, overall_bio_surprise, overall_artifact_risk


# ---------------- Class 1: Species Topology, Centroid-vs-Thickening, Glues & Paradoxical Priming ----------------
def _scan_species_topology_anomalies(
    experiment: ExperimentContext,
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
    smile_sag_px: float = 0.0,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # 1A. Stacking-gel / well-origin insoluble aggregate retention (#16 Huntingtin PolyQ / aggresome trapping)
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
                surprise_score=round(min(0.95, 0.64 + 1.1 * (max_wf - ctrl_well_mean)), 3),
                affected_blots=[blot.title],
                affected_lanes=[ln.label for ln in agg_lanes],
                quantitative_evidence={
                    "max_well_origin_fraction": round(max_wf, 3),
                    "control_well_origin_fraction": round(ctrl_well_mean, 3),
                },
                mechanistic_or_technical_interpretation=(
                    f"SDS-resistant high-MW {blot.target_protein} complex remains trapped at the sample-well boundary "
                    "(y_norm < 0.085), diagnostic of amyloid/polyQ-like polymer trapping, covalent crosslinking, or UPS overload."
                ),
                recommended_verification=(
                    "Fractionate 1% Triton-soluble supernatant vs. 8M Urea / 2% SDS pellet (+benzonase) or run SDD-AGE / filter-trap assay."
                ),
            )
        )

    # 1B. Periodic Poly-Conjugate Laddering (#11 Ubiquitin ladders, #12 SUMO, #14 ISG15, #18 BAX oligomers)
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
                    f"Equidistant discrete rungs (~+{avg_step} kDa/step) reveal processive chain elongation "
                    "(e.g., mono-/di-/tri-Ubiquitin at ~8.6 kDa, SUMO/NEDD8/ISG15 conjugation, or homo-oligomerization)."
                ),
                recommended_verification=(
                    "Digest lysate with chain-specific isopeptidases (USP2core for Ub, SENP1 for SUMO) or probe K48/K63 linkage specificity."
                ),
            )
        )

    # 1C. Condition-level discoveries (skipping negative SAR / KO control blocks except inside SAR comparison!)
    for s in analysis.condition_shifts:
        if s.perturbation_role in ("inactive_analog_or_enantiomer", "genetic_ko_or_rescue_control"):
            continue

        cond_lanes = [ln.label for ln in analysis.lanes if ln.condition == s.condition]

        # Discrete newly induced upper species (#12 SUMO +20 kDa, #13 NEDD8 +10 kDa, #19 5-FU ternary, #0 di-Ub +8.5 kDa)
        if s.newly_induced_or_enriched_bands_kda:
            k_str = ", ".join(f"{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_upshift",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="major_covalent_or_ptm_upshift",
                    title=f"Discrete Induced Upshifted {blot.target_protein} Species at ~{k_str} ({blot.title})",
                    verdict="unexpected_biology",
                    surprise_score=round(min(0.94, 0.72 + 0.42 * abs(s.upper_ratio_delta or 0.2)), 3),
                    affected_blots=[blot.title],
                    affected_lanes=cond_lanes,
                    quantitative_evidence={
                        "induced_bands_kda": k_str,
                        "upper_to_canonical_ratio_control": s.upper_to_canonical_ratio_control or 0.0,
                        "upper_to_canonical_ratio_treated": s.upper_to_canonical_ratio_treated or 0.0,
                        "ratio_delta": s.upper_ratio_delta or 0.0,
                    },
                    mechanistic_or_technical_interpretation=(
                        f"{s.condition} induces a sharp higher-MW species (~{k_str}) surviving `{blot.protocol.reducing_and_boiling}`, "
                        "diagnostic of covalent homodimerization, UBL conjugation (Ub/SUMO/NEDD8/ISG15), or suicide-inhibitor complex."
                    ),
                    recommended_verification=(
                        "Excise/IP the upshifted species for LC-MS/MS and test deconjugation with USP2core (Ub), SENP (SUMO), or NEDP1 (NEDD8)."
                    ),
                )
            )

        # Mathematical Centroid-vs-Thickening Symmetry Test (#0 BRD1732 true upward shift vs #1 LC3-II reverse faster shift!)
        if (
            s.centroid_shift_symmetry_verdict == "true_centroid_displacement"
            and s.canonical_mobility_shift_px is not None
            and abs(s.canonical_mobility_shift_px) > 1.15 * smile_sag_px
        ):
            if s.canonical_mobility_shift_px < 0:
                # True Upward Centroid Displacement (#0 BRD1732, #2 KRAS G12C, #3 pSer65-Ub, #10 GPX4-RSL3)
                out.append(
                    UnusualPatternFinding(
                        pattern_id=f"{blot.blot_id}_{s.condition}_true_centroid_upshift",
                        taxonomy_class="species_topology_anomaly",
                        pattern_subtype="subtle_electrophoretic_mobility_shift",
                        title=(
                            f"True Upward Band-Centroid Shift ({s.canonical_mobility_shift_kda or 0.0:+.2f} kDa / "
                            f"{s.canonical_mobility_shift_px:+.1f} px — Proven Not Thickening) on {blot.title}"
                        ),
                        verdict="unexpected_biology",
                        surprise_score=0.88,
                        affected_blots=[blot.title],
                        affected_lanes=cond_lanes,
                        quantitative_evidence={
                            "centroid_shift_px": s.canonical_mobility_shift_px,
                            "top_halfmax_edge_shift_px": s.top_edge_shift_px or 0.0,
                            "bottom_halfmax_edge_shift_px": s.bottom_edge_shift_px or 0.0,
                            "centroid_vs_thickening_ratio": s.centroid_vs_thickening_ratio or 1.0,
                            "apparent_delta_kda": s.canonical_mobility_shift_kda or 0.0,
                        },
                        mechanistic_or_technical_interpretation=(
                            f"Centroid-vs-Thickening Symmetry Proof: Overloading widens a band symmetrically around Δy_centroid ≈ 0, "
                            f"whereas here the intensity-weighted centroid shifts upward by {s.canonical_mobility_shift_px:+.2f} px "
                            f"(top edge {s.top_edge_shift_px or 0.0:+.2f} px, bottom edge {s.bottom_edge_shift_px or 0.0:+.2f} px; "
                            f"symmetry ratio = {s.centroid_vs_thickening_ratio or 1.0:.2f}). This proves genuine covalent small-molecule "
                            f"adduct formation on {blot.target_protein} (as in Ub-BRD1732 / KRAS-G12C) or site-specific PTM."
                        ),
                        recommended_verification=(
                            "Run top-down intact-protein LC-MS to measure the exact +Dalton covalent adduct mass on the monomer, "
                            "and verify stereoisomer/catalytic-mutant specificity."
                        ),
                    )
                )
            else:
                # Reverse / Faster Downward Centroid Migration (#1 LC3-I -> LC3-II lipidation, #9 RAS CAAX prenylation)
                out.append(
                    UnusualPatternFinding(
                        pattern_id=f"{blot.blot_id}_{s.condition}_reverse_faster_migration",
                        taxonomy_class="species_topology_anomaly",
                        pattern_subtype="reverse_faster_migration_lipidation_shift",
                        title=(
                            f"Paradoxical Faster (Downward) Centroid Shift ({s.canonical_mobility_shift_kda or 0.0:+.2f} kDa / "
                            f"+{s.canonical_mobility_shift_px:.1f} px) Without Fragment Loss ({blot.title})"
                        ),
                        verdict="unexpected_biology",
                        surprise_score=0.85,
                        affected_blots=[blot.title],
                        affected_lanes=cond_lanes,
                        quantitative_evidence={
                            "downward_centroid_shift_px": s.canonical_mobility_shift_px,
                            "apparent_delta_kda": s.canonical_mobility_shift_kda or 0.0,
                            "centroid_vs_thickening_ratio": s.centroid_vs_thickening_ratio or 1.0,
                        },
                        mechanistic_or_technical_interpretation=(
                            f"Canonical {blot.target_protein} band migrates FASTER (lower apparent MW) without splitting into small "
                            "proteolytic fragments. Classic signature of hydrophobic lipidation (e.g., LC3-II PE conjugation or RAS "
                            "prenylation/methylation binding excess negatively charged SDS) or terminal peptide processing."
                        ),
                        recommended_verification=(
                            "Test sensitivity to phospholipase D / hydroxylamine (delipidation), urea-SDS-PAGE mobility inversion, "
                            "or intact-mass LC-MS."
                        ),
                    )
                )
        elif s.centroid_shift_symmetry_verdict == "symmetrical_band_thickening":
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_symmetrical_thickening",
                    taxonomy_class="technical_artifact_anomaly",
                    pattern_subtype="symmetrical_band_thickening_not_shift",
                    title=f"Symmetrical Band Broadening Without Centroid Shift ({blot.title})",
                    verdict="ambiguous_needs_control",
                    surprise_score=0.58,
                    affected_blots=[blot.title],
                    affected_lanes=cond_lanes,
                    quantitative_evidence={
                        "centroid_shift_px": s.canonical_mobility_shift_px or 0.0,
                        "top_edge_px": s.top_edge_shift_px or 0.0,
                        "bottom_edge_px": s.bottom_edge_shift_px or 0.0,
                        "fwhm_ratio": s.canonical_fwhm_ratio or 1.0,
                    },
                    mechanistic_or_technical_interpretation=(
                        "Upper edge moved upward while lower edge expanded downward equally (Δy_centroid ≈ 0). "
                        "Reflects higher abundance / overloading bloom rather than a true molecular-weight shift."
                    ),
                    recommended_verification="Dilute sample 2–4× to match control band intensity before claiming an electrophoretic shift.",
                )
            )

        # Discrete lower-MW proteolytic cleavage switch (#29 GSDMD, #30 PARP, #31 SREBP, #33 ATF6, #35 TDP-43)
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
                    surprise_score=0.80,
                    affected_blots=[blot.title],
                    affected_lanes=cond_lanes,
                    quantitative_evidence={
                        "cleavage_bands_kda": clv_str,
                        "protease_inhibitors_in_lysis": str(blot.protocol.protease_inhibitors),
                    },
                    mechanistic_or_technical_interpretation=(
                        f"Sharp stoichiometric lower-MW species (~{clv_str}) induced by {s.condition} despite lysis protease "
                        "inhibition — hallmark of regulated intracellular cleavage (caspase/gasdermin pore switch, S1P/S2P RIP, or OMA1)."
                    ),
                    recommended_verification=(
                        "Test rescue with z-VAD-FMK (caspases), VX-765, or Bafilomycin A1, and check nuclear/membrane fractionation."
                    ),
                )
            )

        # Selective Rapid Band Erasure — Cryptic Molecular Glue / SERD / Degrader (#21 IMiDs, #22 CR8/Cyclin K, #23 Indisulam)
        if (
            ((s.canonical_band_fold_change is not None and s.canonical_band_fold_change <= 0.28) or s.total_signal_fold_change <= 0.28)
            and not s.cleavage_or_lower_bands_kda
            and not any(ln.dose_value is not None for ln in analysis.lanes)
        ):
            is_surprise_glue = experiment.perturbation_mechanism_class not in (
                "degrader_or_protac_or_molecular_glue",
                "genetic_knockdown_or_knockout",
            )
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_band_erasure",
                    taxonomy_class="species_topology_anomaly",
                    pattern_subtype="selective_band_erasure_degradation",
                    title=f"Rapid Selective {blot.target_protein} Band Erasure ({s.total_signal_fold_change:.2f}× Remaining) on {blot.title}",
                    verdict="unexpected_biology",
                    surprise_score=0.92 if is_surprise_glue else 0.76,
                    affected_blots=[blot.title],
                    affected_lanes=cond_lanes,
                    quantitative_evidence={
                        "remaining_fold_change": s.total_signal_fold_change,
                        "mechanism_class_prior": experiment.perturbation_mechanism_class,
                    },
                    mechanistic_or_technical_interpretation=(
                        f"{blot.target_protein} protein band vanishes without lower-MW cleavage fragments. "
                        + (
                            "Because the perturbation was NOT expected to be a degrader, strongly suspect cryptic **molecular glue "
                            "degradation** (like CR8 → DDB1 → Cyclin K or IMiD → CRBN → IKZF1/3), polymerization-triggered turnover (BI-3802), "
                            "or hydrophobic unfolding (SERD)!"
                            if is_surprise_glue
                            else "Consistent with targeted proteasomal or autophagic protein clearance."
                        )
                    ),
                    recommended_verification=(
                        "Check mRNA stability by RT-qPCR and test rescue with MG132/Carfilzomib (proteasome) + MLN4924 (Cullin-RING NEDDylation)."
                    ),
                )
            )

        # Paradoxical Inhibitor-Induced Surge ("Inhibitor-Hijacked Priming" #26 AKT, #38 BRAF Dimer Paradox, #39 mTOR/p-AKT)
        if (
            experiment.perturbation_mechanism_class == "enzyme_or_kinase_inhibitor"
            and s.total_signal_fold_change >= 1.65
        ):
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_{s.condition}_inhibitor_paradox_surge",
                    taxonomy_class="expectation_violation_surprise",
                    pattern_subtype="inhibitor_paradoxical_hyperactivation_or_priming",
                    title=f"Paradoxical {s.total_signal_fold_change:.2f}× {blot.target_protein} Surge Under Catalytic Inhibitor ({blot.title})",
                    verdict="unexpected_biology",
                    surprise_score=0.91,
                    affected_blots=[blot.title],
                    affected_lanes=cond_lanes,
                    quantitative_evidence={"fold_change_under_inhibitor": s.total_signal_fold_change},
                    mechanistic_or_technical_interpretation=(
                        f"Catalytic inhibitor {s.condition} paradoxically INCREASES {blot.target_protein} ({s.total_signal_fold_change:.2f}×). "
                        "Classic signature of (1) conformational phosphatase shielding ('inhibitor-hijacked kinase priming' as in ATP-competitive "
                        "AKT inhibitors), (2) allosteric protomer transactivation (BRAF→CRAF dimer paradox), or (3) relief of negative feedback (mTORC1→p-AKT)."
                    ),
                    recommended_verification=(
                        "Compare ATP-competitive vs. allosteric inhibitor, blot downstream substrate phosphorylation, and test gatekeeper mutant."
                    ),
                )
            )

        # Micro-heterogeneity broadening smear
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
                    affected_lanes=cond_lanes,
                    quantitative_evidence={
                        "fwhm_broadening_ratio": s.canonical_fwhm_ratio or 1.0,
                        "smear_index_delta": s.smear_index_delta,
                    },
                    mechanistic_or_technical_interpretation=(
                        "Band widens into a diffuse envelope without detector saturation, consistent with heterogeneous glycosylation, "
                        "hyper-phosphorylation (#5 pRb / #7 Tau), or poly-ubiquitin/ISG15 chains."
                    ),
                    recommended_verification="Digest lysate with PNGase F, λ-phosphatase, or USP2core DUB.",
                )
            )

    return out


# ---------------- SAR Stereoisomer & Genetic KO Specificity Gate (#0 BRD1732 Panel a & c) ----------------
def _scan_sar_and_genetic_ko_specificity(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []
    active_shifts = [s for s in analysis.condition_shifts if s.perturbation_role == "active_perturbation"]
    neg_controls = [
        s
        for s in analysis.condition_shifts
        if s.perturbation_role in ("inactive_analog_or_enantiomer", "genetic_ko_or_rescue_control")
    ]
    if not active_shifts or not neg_controls:
        return out

    act = active_shifts[0]
    act_has_signal = (
        bool(act.newly_induced_or_enriched_bands_kda)
        or act.centroid_shift_symmetry_verdict == "true_centroid_displacement"
        or abs(act.upper_ratio_delta or 0.0) >= 0.08
    )
    if not act_has_signal:
        return out

    abolished_groups: list[str] = []
    act_ratio = abs(act.upper_ratio_delta or 0.0)
    act_mob = act.canonical_mobility_shift_px or 0.0
    for nc in neg_controls:
        nc_ratio = abs(nc.upper_ratio_delta or 0.0)
        nc_mob = nc.canonical_mobility_shift_px or 0.0
        nc_upper_suppressed = (not nc.newly_induced_or_enriched_bands_kda) or (
            act_ratio >= 0.08 and nc_ratio <= 0.48 * act_ratio
        )
        same_dir_mob = nc_mob if (nc_mob * act_mob > 0) else 0.0
        nc_shift_suppressed = abs(same_dir_mob) <= 0.40 * max(1.5, abs(act_mob))
        if nc_upper_suppressed and (nc_shift_suppressed or act.centroid_shift_symmetry_verdict != "true_centroid_displacement"):
            abolished_groups.append(f"{nc.condition} ({nc.perturbation_role.replace('_', ' ')})")

    if abolished_groups:
        is_ko = any("genetic" in g for g in abolished_groups)
        label_kind = "Enzymatic Knockout Specificity" if is_ko else "Stereochemical SAR Specificity"
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{blot.blot_id}_sar_ko_specificity",
                taxonomy_class="cross_blot_stoichiometric_paradox",
                pattern_subtype="sar_or_genetic_specificity_confirmed",
                title=(
                    f"{label_kind} Confirmed on {blot.title}: Active `{act.condition}` Shift Completely Abolished in "
                    f"{', '.join(g.split(' (')[0] for g in abolished_groups)}"
                ),
                verdict="unexpected_biology",
                surprise_score=0.95,
                affected_blots=[blot.title],
                affected_lanes=[ln.label for ln in analysis.lanes],
                quantitative_evidence={
                    "active_condition": act.condition,
                    "active_centroid_shift_px": act.canonical_mobility_shift_px or 0.0,
                    "active_upper_ratio_delta": act.upper_ratio_delta or 0.0,
                    "abolished_in": "; ".join(abolished_groups),
                },
                mechanistic_or_technical_interpretation=(
                    f"Gold-standard chemical-genetic proof: Both the upshifted conjugate and monomer centroid shift observed in "
                    f"`{act.condition}` disappear completely in `{', '.join(abolished_groups)}` on the exact same membrane. "
                    "This rules out nonspecific chemical reactivity or gel distortion and proves enzyme-catalyzed, stereospecific modification."
                ),
                recommended_verification=(
                    "Reconstitute KO cells with WT vs. catalytic-dead point-mutant enzyme (e.g., RING2 Cys→Lys) to lock in catalytic mechanism."
                ),
            )
        )

    return out


# ---------------- Class 2: Non-Linear Dose, Time-Course & Oscillatory Paradoxes (#37–#42) ----------------
def _scan_kinetics_and_dose_paradoxes(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

    # Only treat as a single dose curve when there is 1 active treatment group (multi-group screens handled per-block)
    non_ctrl_conds = {ln.condition for ln in analysis.lanes if not ln.is_control}
    dose_lanes = [ln for ln in analysis.lanes if ln.dose_value is not None]
    if len(dose_lanes) >= 4 and len(non_ctrl_conds) <= 1:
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
                        f"Target depletion peaks at intermediate dose ({ordered[min_idx].label}) and reverses at high dose "
                        f"({ordered[-1].label}) — hallmark 3-body PROTAC / bivalent-ligand Hook Effect."
                    ),
                    recommended_verification=(
                        "Run live-cell NanoBRET ternary-complex titration and verify proteasome/NEDD8 dependence at mid-dose."
                    ),
                )
            )
        elif 0 < max_idx < len(rel) - 1 and rel[max_idx] >= 1.75 and (rel[max_idx] - rel[-1]) >= 0.55:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_bell_shaped_induction",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="hook_effect_bell_curve",
                    title=f"Bell-Shaped Dose Paradox: Mid-Dose Peak at {ordered[max_idx].label} ({rel[max_idx]:.2f}×) with High-Dose Collapse",
                    verdict="unexpected_biology",
                    surprise_score=0.88,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered],
                    quantitative_evidence={
                        "peak_dose": f"{ordered[max_idx].dose_value:g} {ordered[max_idx].dose_unit}",
                        "peak_relative_level": round(rel[max_idx], 3),
                        "high_dose_relative_level": round(rel[-1], 3),
                    },
                    mechanistic_or_technical_interpretation=(
                        "Low/mid-dose activation followed by high-dose shutdown — classic BRAF-inhibitor dimer transactivation paradox "
                        "(#38: single-protomer drug occupancy activates partner CRAF, whereas saturating high dose blocks both protomers!)."
                    ),
                    recommended_verification="Test RAF dimerization by co-IP and compare RAS-mutant vs. BRAF-V600E genetic backgrounds.",
                )
            )

    # Time-course Biphasic Rebound & Multi-Wave Oscillations (#40 NF-κB / IκBα, #41 p53 pulses)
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

        # Count significant direction reversals (>= 0.25 relative swing) for multi-wave oscillation (#40/#41)
        diffs = [rel_t[k + 1] - rel_t[k] for k in range(len(rel_t) - 1) if abs(rel_t[k + 1] - rel_t[k]) >= 0.22]
        sign_flips = sum(1 for k in range(len(diffs) - 1) if diffs[k] * diffs[k + 1] < 0)
        if sign_flips >= 2:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{blot.blot_id}_timecourse_oscillation",
                    taxonomy_class="kinetics_dose_paradox",
                    pattern_subtype="damped_or_digital_timecourse_oscillation",
                    title=f"Multi-Wave Temporal Oscillation Across Time-Course ({sign_flips + 1} Phases on {blot.title})",
                    verdict="unexpected_biology",
                    surprise_score=0.92,
                    affected_blots=[blot.title],
                    affected_lanes=[ln.label for ln in ordered_t],
                    quantitative_evidence={"direction_reversals": sign_flips, "relative_trajectory": str([round(x, 2) for x in rel_t])},
                    mechanistic_or_technical_interpretation=(
                        "Alternating troughs and rebounds across timepoints reveal delayed negative-feedback oscillation "
                        "(like NF-κB/IκBα damped waves or p53–MDM2 digital DNA-damage pulses) rather than noisy blotting."
                    ),
                    recommended_verification="Sample every 15–30 min with live-cell fluorescent reporter imaging to quantify oscillation period.",
                )
            )
        else:
            min_t = int(np.argmin(rel_t))
            max_t = int(np.argmax(rel_t))
            if 0 < min_t < len(rel_t) - 1 and rel_t[min_t] <= 0.60 and (rel_t[-1] - rel_t[min_t]) >= 0.35:
                out.append(
                    UnusualPatternFinding(
                        pattern_id=f"{blot.blot_id}_biphasic_rebound",
                        taxonomy_class="kinetics_dose_paradox",
                        pattern_subtype="biphasic_timecourse_rebound",
                        title=f"Biphasic Time-Course Rebound: Acute Drop ({ordered_t[min_t].time_hours:g}h) → Late Rebound ({ordered_t[-1].time_hours:g}h)",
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
                            "Initial inhibition rebounds at late timepoints — classic negative-feedback relief (#39 mTOR/AKT, MEK/RTK) or transcriptional resynthesis."
                        ),
                        recommended_verification="Refresh compound mid-course and check upstream receptor/feedback phosphorylation.",
                    )
                )

    return out


# ---------------- Class 3: Cross-Blot & Stoichiometric Paradoxes ----------------
def _scan_cross_blot_paradoxes(
    blots: list[BlotInput],
    analyses: list[SingleBlotAnalysis],
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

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
                                f"Loading control ({blot.loading_control_name}) shifts systematically ({ratio:.2f}×) with treatment."
                            ),
                            recommended_verification="Verify total protein with Ponceau S / Stain-Free membrane stain.",
                        )
                    )

    if len(analyses) >= 2:
        by_protein: dict[str, list[tuple[BlotInput, SingleBlotAnalysis]]] = {}
        for b, a in zip(blots, analyses):
            by_protein.setdefault(b.target_protein.lower().strip(), []).append((b, a))

        for _, group in by_protein.items():
            if len(group) < 2:
                continue
            # Only compare gel-% protocol emergence when the two blots actually use DIFFERENT gel percentages/protocols!
            distinct_gels = len({b.protocol.gel_type.lower().strip() for b, _ in group}) >= 2
            if not distinct_gels:
                continue

            subtle_present = []
            subtle_absent = []
            for b, a in group:
                has_sub = any(
                    s.perturbation_role == "active_perturbation"
                    and s.centroid_shift_symmetry_verdict == "true_centroid_displacement"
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
                s_hi = next(s for s in a_hi.condition_shifts if s.centroid_shift_symmetry_verdict == "true_centroid_displacement")
                out.append(
                    UnusualPatternFinding(
                        pattern_id="cross_blot_protocol_conditional_mobility",
                        taxonomy_class="cross_blot_stoichiometric_paradox",
                        pattern_subtype="protocol_conditional_species_emergence",
                        title=(
                            f"Gel-Architecture-Dependent Discovery: True Monomer Centroid Shift Resolved on `{b_hi.protocol.gel_type}` "
                            f"({s_hi.canonical_mobility_shift_kda or 0.0:+.2f} kDa) While Compressed on `{b_lo.protocol.gel_type}`"
                        ),
                        verdict="unexpected_biology",
                        surprise_score=0.87,
                        affected_blots=[b_lo.title, b_hi.title],
                        affected_lanes=[ln.label for ln in a_hi.lanes if not ln.is_control],
                        quantitative_evidence={
                            "resolving_gel": b_hi.protocol.gel_type,
                            "compressed_gel": b_lo.protocol.gel_type,
                            "resolved_delta_kda": s_hi.canonical_mobility_shift_kda or 0.0,
                            "resolved_delta_px": s_hi.canonical_mobility_shift_px or 0.0,
                        },
                        mechanistic_or_technical_interpretation=(
                            f"`{b_lo.protocol.gel_type}` verifies equal loading and upper-band induction, while `{b_hi.protocol.gel_type}` "
                            f"expands the low-MW mesh to separate covalently modified monomeric {b_hi.target_protein} (+{abs(s_hi.canonical_mobility_shift_kda or 0.0):.2f} kDa)."
                        ),
                        recommended_verification="Standardize on >= 12–15% Bis-Tris (MES) or Phos-tag / Tricine gels for sub-kDa adduct assays.",
                    )
                )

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
                        title=f"Stoichiometric Paradox: Modified Form Surges ({ptm_fc:.2f}×) Despite Total Protein Drop ({tot_fc:.2f}×)",
                        verdict="unexpected_biology",
                        surprise_score=0.90,
                        affected_blots=[primary_blots[0].title, ptm_blots[0].title],
                        affected_lanes=[],
                        quantitative_evidence={
                            "modified_fold_change": ptm_fc,
                            "total_protein_fold_change": tot_fc,
                            "per_molecule_stoichiometry_surge": round(stoich_ratio, 2),
                        },
                        mechanistic_or_technical_interpretation=(
                            f"Per-molecule PTM stoichiometry surges {stoich_ratio:.1f}× while total protein drops — diagnostic of PTM-triggered degron turnover."
                        ),
                        recommended_verification="Co-treat with MG132 to trap the hyper-modified species before proteasomal destruction.",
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
    target = analyses[0].target_protein if analyses else "target feature"

    if experiment.expected_textbook_outcome.strip():
        baseline_exp = experiment.expected_textbook_outcome.strip()
    elif mech == "degrader_or_protac_or_molecular_glue":
        baseline_exp = f"Monotonic dose-dependent depletion of {target} without high-dose rebound or insoluble well aggregation."
    elif mech == "enzyme_or_kinase_inhibitor":
        baseline_exp = f"Monotonic reduction of catalytic PTM output without target hyper-accumulation, band loss, or dimerization."
    elif mech == "genetic_knockdown_or_knockout":
        baseline_exp = f"Clean loss of canonical {target} without unexpected gain-of-function neo-peaks or fragments."
    else:
        baseline_exp = f"Canonical {target} behavior with fixed band centroid, monotonic scaling, and no unexpected conjugates or outliers."

    bio_anomalies = [f for f in prior_findings if f.verdict == "unexpected_biology"]
    art_anomalies = [f for f in prior_findings if f.verdict == "technical_artifact"]

    violated = len(bio_anomalies) > 0
    extra_findings: list[UnusualPatternFinding] = []

    if violated:
        top_titles = "; ".join(f.title for f in bio_anomalies[:3])
        observed = f"Detected {len(bio_anomalies)} serendipitous biological signal(s): {top_titles}."
        headline = (
            f"Expectation diverged — {experiment.perturbation_name} triggers unexpected "
            f"{bio_anomalies[0].pattern_subtype.replace('_', ' ')}."
        )
        extra_findings.append(
            UnusualPatternFinding(
                pattern_id="expectation_vs_observation_divergence",
                taxonomy_class="expectation_violation_surprise",
                pattern_subtype="mechanism_expectation_divergence",
                title=f"Serendipity Trigger: Observed {target} Pattern Violates Textbook Baseline Model",
                verdict="unexpected_biology",
                surprise_score=round(min(0.97, max(f.surprise_score for f in bio_anomalies)), 3),
                affected_blots=[a.title for a in analyses] or ["Multi-Assay Dataset"],
                affected_lanes=[],
                quantitative_evidence={
                    "n_serendipity_signals": len(bio_anomalies),
                    "n_artifacts_quarantined": len(art_anomalies),
                },
                mechanistic_or_technical_interpretation=(
                    f"Expected: '{baseline_exp}' — Observed instead: {top_titles}."
                ),
                recommended_verification="Follow matched historical precedents and Hypothesis #1 decisive assay.",
            )
        )
    else:
        observed = "Observed behavior aligns with baseline textbook model."
        headline = "No unexpected biological divergence beyond baseline expectation."

    return (
        ExpectationCheckResult(
            baseline_expectation=baseline_exp,
            observed_reality=observed,
            expectation_violated=violated,
            surprise_headline=headline,
        ),
        extra_findings,
    )


# ---------------- Class 5: Technical Artifact Forensics (2D Morphology) ----------------
def _scan_technical_artifact_anomalies(
    blot: BlotInput,
    analysis: SingleBlotAnalysis,
) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []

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
                title=f"ECL Substrate-Depletion Burnout ('Hollow / Ghost Band') Quarantined ({blot.title})",
                verdict="technical_artifact",
                surprise_score=0.84,
                affected_blots=[blot.title],
                affected_lanes=hollow_hits,
                quantitative_evidence={"min_core_to_rim_ratio": round(min_hollow, 3)},
                mechanistic_or_technical_interpretation=(
                    "2D band core shows symmetric luminol exhaustion surrounded by dark rims — NOT a PTM doublet."
                ),
                recommended_verification="Dilute HRP-secondary antibody 5–10× or switch to fluorescence detection.",
            )
        )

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
                title=f"Localized Transfer Air-Bubble Void Quarantined ({blot.title})",
                verdict="technical_artifact",
                surprise_score=0.80,
                affected_blots=[blot.title],
                affected_lanes=bubble_hits,
                quantitative_evidence={"max_void_puncture_fraction": round(max_void, 3)},
                mechanistic_or_technical_interpretation=(
                    "Asymmetric circular punch-out inside an intact band contour indicates a trapped transfer air bubble."
                ),
                recommended_verification="Check Ponceau S stain and exclude punctured lane from densitometry.",
            )
        )

    if len(analysis.lanes) >= 4:
        canon_pts = [
            (ln.lane_index, ln.canonical_band_y_norm)
            for ln in analysis.lanes
            if ln.canonical_band_y_norm is not None
        ]
        if len(canon_pts) >= 4:
            xs = np.array([p[0] for p in canon_pts], dtype=np.float64)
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
                        title=f"Thermal Gel 'Smiling' Curvature Quarantined ({edge_sag_px:.1f} px outer-lane sag)",
                        verdict="technical_artifact",
                        surprise_score=0.75,
                        affected_blots=[blot.title],
                        affected_lanes=[analysis.lanes[0].label, analysis.lanes[-1].label],
                        quantitative_evidence={
                            "quadratic_curvature_y_norm": round(float(a), 4),
                            "edge_vs_center_offset_px": round(float(edge_sag_px), 1),
                        },
                        mechanistic_or_technical_interpretation=(
                            "Parabolic migration sag across outer vs. inner lanes reflects Joule heating ('gel smiling'), "
                            "not a biological mobility shift."
                        ),
                        recommended_verification="Compare adjacent control/treated lanes locally and reduce electrophoresis voltage.",
                    )
                )

    return out
