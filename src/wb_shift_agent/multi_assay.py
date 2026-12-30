"""General Multi-Assay Life-Science Serendipity Scanner (Families V–VI, #37–#50).

Extends the Serendipity Engine beyond gel images to structured tabular/curve datasets:
1. `lcms_metabolomics_or_proteomics`: Neomorphic off-scale peaks (#49 IDH1 R-2-HG) & cryptic molecular-glue erasures (#21/#22)
2. `negative_control_or_ribozyme_rnai_assay`: Active 'negative/zero-enzyme control' anomalies (#43 RNAi, #44 Cech Ribozyme, #47/48)
3. `single_cell_subpopulation_atlas`: Rare <3% micro-clusters carrying >35% of pathway signal (#50 CFTR+ Pulmonary Ionocytes)
4. `dose_or_time_signaling_curve`: Hook bell curves (#37), paradoxical mid-dose transactivation (#38), and oscillations (#40/#41)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .schemas import MultiAssayDataset, UnusualPatternFinding


def analyze_multi_assay_dataset(
    dataset: MultiAssayDataset,
    output_fig_path: Optional[str | Path] = None,
) -> tuple[list[UnusualPatternFinding], plt.Figure]:
    """Scan a non-blot life-science dataset for serendipitous outlier patterns and render a GCP diagnostic chart."""
    findings: list[UnusualPatternFinding] = []
    mod = dataset.assay_modality

    if mod == "lcms_metabolomics_or_proteomics":
        findings.extend(_scan_lcms_omics(dataset))
        fig = _plot_lcms_omics(dataset)
    elif mod == "negative_control_or_ribozyme_rnai_assay":
        findings.extend(_scan_control_violating_assay(dataset))
        fig = _plot_control_assay(dataset)
    elif mod == "single_cell_subpopulation_atlas":
        findings.extend(_scan_single_cell_microclusters(dataset))
        fig = _plot_single_cell_clusters(dataset)
    else:
        findings.extend(_scan_tabular_curve(dataset))
        fig = _plot_tabular_curve(dataset)

    if output_fig_path is not None:
        Path(output_fig_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_fig_path, dpi=160, bbox_inches="tight")

    return findings, fig


def _resolved_fc(rec) -> float:
    if rec.fold_change is not None:
        return float(rec.fold_change)
    if rec.reference_value is not None and rec.reference_value > 1e-9:
        return float(rec.value / rec.reference_value)
    return 1.0


def _scan_lcms_omics(dataset: MultiAssayDataset) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []
    recs = dataset.records
    if not recs:
        return out

    fcs = [_resolved_fc(r) for r in recs]
    median_fc = float(np.median(fcs))

    # 1. Neomorphic off-scale gain-of-function peak (#49 IDH1 R-2-HG >25x while background median ~1x)
    neo_hits = [r for r, fc in zip(recs, fcs) if fc >= 25.0 and median_fc <= 2.2]
    for r in neo_hits:
        fc = _resolved_fc(r)
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{dataset.dataset_id}_neomorphic_{r.feature_or_sample_id}",
                taxonomy_class="multi_assay_outlier_or_control_anomaly",
                pattern_subtype="neomorphic_off_scale_omics_peak",
                title=f"Extreme Off-Scale Feature `{r.feature_or_sample_id}` ({fc:.1f}× Surge Amid Flat Background)",
                verdict="unexpected_biology",
                surprise_score=0.96,
                affected_blots=[dataset.title],
                affected_lanes=[r.feature_or_sample_id],
                quantitative_evidence={
                    "feature": r.feature_or_sample_id,
                    "fold_change": round(fc, 2),
                    "dataset_median_fold_change": round(median_fc, 2),
                    "p_or_fdr": r.p_value_or_fdr if r.p_value_or_fdr is not None else "N/A",
                },
                mechanistic_or_technical_interpretation=(
                    f"`{r.feature_or_sample_id}` surges {fc:.1f}× while background analytes stay near {median_fc:.2f}×. "
                    "Hallmark of a **neomorphic gain-of-function catalytic product** (like R-2-hydroxyglutarate in IDH1-R132H "
                    "tumors, Dang et al., Nature 2009) or covalent drug-metabolite adduct rather than generic pathway drift."
                ),
                recommended_verification=(
                    "Confirm structure & chirality by MS/MS fragmentation + authentic chemical standard, and test purified mutant/perturbed enzyme kinetics."
                ),
            )
        )

    # 2. Selective cryptic molecular-glue erasure outlier (#21 IMiDs IKZF1/3, #22 CR8 Cyclin K)
    erased_hits = [r for r, fc in zip(recs, fcs) if fc <= 0.18 and 0.75 <= median_fc <= 1.30]
    if erased_hits and len(erased_hits) <= max(2, int(0.25 * len(recs))):
        names = ", ".join(r.feature_or_sample_id for r in erased_hits)
        min_fc = min(_resolved_fc(r) for r in erased_hits)
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{dataset.dataset_id}_selective_omics_erasure",
                taxonomy_class="multi_assay_outlier_or_control_anomaly",
                pattern_subtype="lcms_selective_erasure",
                title=f"Selective Proteomic Erasure Outlier: `{names}` Drops to {min_fc:.2f}× Amid Stable Proteome",
                verdict="unexpected_biology",
                surprise_score=0.94,
                affected_blots=[dataset.title],
                affected_lanes=[r.feature_or_sample_id for r in erased_hits],
                quantitative_evidence={
                    "depleted_targets": names,
                    "min_fold_change": round(min_fc, 3),
                    "background_median_fc": round(median_fc, 3),
                },
                mechanistic_or_technical_interpretation=(
                    f"Sharp selective loss of `{names}` ({min_fc:.2f}×) against an unperturbed background ({median_fc:.2f}×) "
                    "is the classic quantitative-proteomics fingerprint of **monovalent molecular glue degradation** "
                    "(e.g., CR8→DDB1→Cyclin K or Lenalidomide→CRBN→IKZF1/3)."
                ),
                recommended_verification=(
                    "Run Western blot time-course +/- MG132 (proteasome) and MLN4924 (NEDD8) + CRISPR E3-ligase screen."
                ),
            )
        )

    return out


def _scan_control_violating_assay(dataset: MultiAssayDataset) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []
    pos_vals = [r.value for r in dataset.records if r.group_or_role in ("positive_control", "perturbed")]
    neg_ctrls = [r for r in dataset.records if r.group_or_role == "negative_or_no_enzyme_control"]
    baselines = [r.value for r in dataset.records if r.group_or_role == "baseline_or_wt"]

    ref_high = max(pos_vals, default=1.0)
    ref_low = min(baselines, default=0.0)
    span = max(1e-6, ref_high - ref_low)

    for nc in neg_ctrls:
        rel_act = (nc.value - ref_low) / span
        if rel_act >= 0.45:
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{dataset.dataset_id}_active_neg_ctrl_{nc.feature_or_sample_id}",
                    taxonomy_class="multi_assay_outlier_or_control_anomaly",
                    pattern_subtype="active_negative_or_no_enzyme_control",
                    title=f"Control-Violating Serendipity: 'Negative / Zero-Enzyme Control' `{nc.feature_or_sample_id}` Shows {rel_act*100:.0f}% Full Activity!",
                    verdict="unexpected_biology",
                    surprise_score=0.95,
                    affected_blots=[dataset.title],
                    affected_lanes=[nc.feature_or_sample_id],
                    quantitative_evidence={
                        "control_condition": nc.feature_or_sample_id,
                        "measured_value": round(nc.value, 3),
                        "fraction_of_positive_activity": round(rel_act, 3),
                    },
                    mechanistic_or_technical_interpretation=(
                        f"Control `{nc.feature_or_sample_id}` was expected to remain inert near baseline ({ref_low:.2f}), "
                        f"yet achieved {nc.value:.2f} ({rel_act*100:.0f}% of full reaction). Historically, 'failed negative controls' "
                        "that stubbornly reproduce uncovered **self-splicing catalytic RNA ribozymes** (Cech, Cell 1982), "
                        "**dsRNA interference** (Fire & Mello, Nature 1998), and **platinum-electrode cisplatin** (Rosenberg, Nature 1965)."
                    ),
                    recommended_verification=(
                        "First rule out reagent cross-contamination with fresh synthetic substrate; if activity persists, "
                        "test intrinsic substrate catalysis (ribozyme/autocleavage) or trace bioactive co-species (dsRNA / metal ions)."
                    ),
                )
            )
    return out


def _scan_single_cell_microclusters(dataset: MultiAssayDataset) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []
    for r in dataset.records:
        cf = r.cell_fraction
        ps = r.pathway_signal_share
        if cf is not None and ps is not None and 0.0 < cf <= 0.03 and ps >= 0.35:
            enrichment = round(ps / max(1e-6, cf), 1)
            out.append(
                UnusualPatternFinding(
                    pattern_id=f"{dataset.dataset_id}_microcluster_{r.feature_or_sample_id}",
                    taxonomy_class="multi_assay_outlier_or_control_anomaly",
                    pattern_subtype="rare_high_effect_micro_cluster",
                    title=(
                        f"Rare High-Effect Micro-Cluster `{r.feature_or_sample_id}`: Only {cf*100:.2f}% of Cells Carry "
                        f"{ps*100:.1f}% of Pathway Signal ({enrichment}× Enrichment)"
                    ),
                    verdict="unexpected_biology",
                    surprise_score=0.94,
                    affected_blots=[dataset.title],
                    affected_lanes=[r.feature_or_sample_id],
                    quantitative_evidence={
                        "cell_population_percent": round(cf * 100.0, 3),
                        "pathway_signal_percent": round(ps * 100.0, 2),
                        "enrichment_factor": enrichment,
                    },
                    mechanistic_or_technical_interpretation=(
                        f"Do NOT filter `{r.feature_or_sample_id}` out as ambient RNA or doublet noise! A tiny {cf*100:.2f}% "
                        f"subpopulation accounts for {ps*100:.1f}% of total signal — mirroring the discovery of **CFTR-rich "
                        "pulmonary ionocytes** (<1% of airway cells carrying >50% of CFTR; Montoro & Plasschaert, Nature 2018)."
                    ),
                    recommended_verification=(
                        "Check doublet scores (Scrublet/DoubletFinder), identify cluster-defining master transcription factor, "
                        "and validate in intact tissue via multiplex RNA-FISH / immunofluorescence."
                    ),
                )
            )
    return out


def _scan_tabular_curve(dataset: MultiAssayDataset) -> list[UnusualPatternFinding]:
    out: list[UnusualPatternFinding] = []
    pts = sorted([r for r in dataset.records if r.x_numeric is not None], key=lambda r: float(r.x_numeric or 0.0))
    if len(pts) < 4:
        return out

    vals = [r.value for r in pts]
    base = max(1e-6, vals[0])
    rel = [v / base for v in vals]
    min_i = int(np.argmin(rel))
    max_i = int(np.argmax(rel))

    if 0 < min_i < len(rel) - 1 and rel[min_i] <= 0.55 and (rel[-1] - rel[min_i]) >= 0.28:
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{dataset.dataset_id}_curve_hook",
                taxonomy_class="kinetics_dose_paradox",
                pattern_subtype="hook_effect_bell_curve",
                title=f"Non-Monotonic U-Curve / Hook Rebound on `{dataset.title}`",
                verdict="unexpected_biology",
                surprise_score=0.91,
                affected_blots=[dataset.title],
                affected_lanes=[r.feature_or_sample_id for r in pts],
                quantitative_evidence={"nadir_rel": round(rel[min_i], 3), "end_rebound_rel": round(rel[-1], 3)},
                mechanistic_or_technical_interpretation="Mid-range suppression reverses at upper range (PROTAC Hook or feedback rebound).",
                recommended_verification="Measure 3-body ternary occupancy or negative-feedback loop reactivation.",
            )
        )
    elif 0 < max_i < len(rel) - 1 and rel[max_i] >= 1.75 and (rel[max_i] - rel[-1]) >= 0.55:
        out.append(
            UnusualPatternFinding(
                pattern_id=f"{dataset.dataset_id}_curve_bell_paradox",
                taxonomy_class="kinetics_dose_paradox",
                pattern_subtype="inhibitor_paradoxical_hyperactivation_or_priming",
                title=f"Paradoxical Mid-Range Surge ({rel[max_i]:.2f}×) Followed by High-Dose Shutdown (`{dataset.title}`)",
                verdict="unexpected_biology",
                surprise_score=0.90,
                affected_blots=[dataset.title],
                affected_lanes=[r.feature_or_sample_id for r in pts],
                quantitative_evidence={"peak_rel": round(rel[max_i], 3), "high_dose_rel": round(rel[-1], 3)},
                mechanistic_or_technical_interpretation="Classic RAF-dimer transactivation bell curve (#38): half-occupied dimers hyper-activate signaling.",
                recommended_verification="Test dimer-interface mutation or downstream MEK co-inhibition.",
            )
        )
    return out


# ---------------- Google-Cloud Styled Diagnostic Charts for Multi-Assay Modes ----------------
def _plot_lcms_omics(dataset: MultiAssayDataset) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    fig.patch.set_facecolor("#FFFFFF")
    names = [r.feature_or_sample_id for r in dataset.records]
    log2_fcs = [float(np.log2(max(1e-4, _resolved_fc(r)))) for r in dataset.records]
    colors = [
        "#1A73E8" if lfc >= 4.0 else ("#D93025" if lfc <= -2.4 else "#BDC1C6")
        for lfc in log2_fcs
    ]
    x = np.arange(len(names))
    ax.bar(x, log2_fcs, color=colors, edgecolor="#FFFFFF", width=0.62)
    ax.axhline(0.0, color="#5F6368", linewidth=1.0)
    ax.axhline(np.log2(25.0), color="#1A73E8", linestyle="--", linewidth=0.9, alpha=0.65, label="Neomorphic Surge (+25×)")
    ax.axhline(np.log2(0.18), color="#D93025", linestyle="--", linewidth=0.9, alpha=0.65, label="Selective Glue Erasure (0.18×)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=28, ha="right", fontsize=8.3)
    ax.set_ylabel(f"log2 Fold-Change ({dataset.measurement_unit})", fontsize=8.8)
    ax.set_title(f"{dataset.title} — Outlier Discovery Profile", fontsize=10.0, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.22)
    ax.legend(loc="best", fontsize=7.8)
    fig.tight_layout()
    return fig


def _plot_control_assay(dataset: MultiAssayDataset) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8.8, 4.1))
    fig.patch.set_facecolor("#FFFFFF")
    names = [r.feature_or_sample_id for r in dataset.records]
    vals = [r.value for r in dataset.records]
    role_col = {
        "baseline_or_wt": "#9AA0A6",
        "positive_control": "#1E8E3E",
        "perturbed": "#1A73E8",
        "negative_or_no_enzyme_control": "#F9AB00",
    }
    cols = [role_col.get(r.group_or_role, "#1A73E8") for r in dataset.records]
    x = np.arange(len(names))
    ax.bar(x, vals, color=cols, width=0.55)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=18, ha="right", fontsize=8.5)
    ax.set_ylabel(dataset.measurement_unit, fontsize=8.8)
    ax.set_title(f"{dataset.title} — Control-Violation Forensics", fontsize=10.0, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.22)
    fig.tight_layout()
    return fig


def _plot_single_cell_clusters(dataset: MultiAssayDataset) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8.8, 4.3))
    fig.patch.set_facecolor("#FFFFFF")
    for r in dataset.records:
        cf = (r.cell_fraction or 0.0) * 100.0
        ps = (r.pathway_signal_share or 0.0) * 100.0
        is_ionocyte_like = cf <= 3.0 and ps >= 35.0
        col = "#9334E6" if is_ionocyte_like else "#9AA0A6"
        sz = 170 if is_ionocyte_like else 75
        ax.scatter([cf], [ps], color=col, s=sz, alpha=0.9, edgecolors="#202124", linewidths=0.8)
        ax.annotate(
            r.feature_or_sample_id,
            (cf, ps),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8.2,
            fontweight="bold" if is_ionocyte_like else "normal",
            color=col if is_ionocyte_like else "#3C4043",
        )
    ax.plot([0, 100], [0, 100], linestyle=":", color="#DADCE0", label="1:1 Proportional Diagonal")
    ax.set_xlabel("% of Total Cells in Tissue / Sample", fontsize=8.8)
    ax.set_ylabel("% Share of Total Target Pathway Signal", fontsize=8.8)
    ax.set_title(f"{dataset.title} — Rare High-Effect Micro-Cluster Map", fontsize=10.0, fontweight="bold")
    ax.grid(True, alpha=0.22)
    ax.legend(loc="lower right", fontsize=7.8)
    fig.tight_layout()
    return fig


def _plot_tabular_curve(dataset: MultiAssayDataset) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8.6, 4.1))
    fig.patch.set_facecolor("#FFFFFF")
    pts = sorted([r for r in dataset.records if r.x_numeric is not None], key=lambda r: float(r.x_numeric or 0.0))
    xs = np.arange(len(pts))
    ys = [r.value for r in pts]
    ax.plot(xs, ys, marker="o", color="#1A73E8", linewidth=2.3)
    ax.set_xticks(xs)
    ax.set_xticklabels([r.feature_or_sample_id for r in pts], fontsize=8.3)
    ax.set_ylabel(dataset.measurement_unit, fontsize=8.8)
    ax.set_title(dataset.title, fontsize=10.0, fontweight="bold")
    ax.grid(True, alpha=0.22)
    fig.tight_layout()
    return fig
