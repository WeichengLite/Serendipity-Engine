"""v3.0 End-to-End Orchestration Pipeline for the General Life-Science Serendipity Engine.

Unifies:
- Layer 1A: Western Blot / Gel 1D/2D Forensics (including Centroid-vs-Thickening & SAR/KO Specificity)
- Layer 1A-Multi: General Tabular / Multi-Assay Scanner (LC-MS, Control Violations, Single-Cell Outliers, Curves)
- Layer 1B: 51-Case Historical Serendipity Precedent Matcher (#0–#50)
- Layer 2: Multi-Provider Multimodal Biological Hypothesis Engine (Gemini, OpenAI, Anthropic + Offline Engine)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt

from .anomaly import discover_unusual_patterns
from .bio_context import gather_external_bio_context
from .multi_assay import analyze_multi_assay_dataset
from .precedents import match_historical_precedents
from .qc import evaluate_cross_blot_qc, evaluate_single_blot_qc
from .reasoning import ProviderName, generate_biological_report
from .schemas import (
    AgentAnalysisReport,
    BlotEvidencePayload,
    BlotInput,
    ExperimentContext,
    MultiAssayDataset,
    SingleBlotAnalysis,
    UnusualPatternFinding,
)
from .vision import analyze_single_blot, render_blot_diagnostic_figure


def extract_blot_evidence(
    experiment: ExperimentContext,
    blots: Optional[list[BlotInput]] = None,
    multi_assay_dataset: Optional[MultiAssayDataset] = None,
    enable_network_bio_lookup: bool = False,
    diagnostic_output_dir: Optional[str | Path] = None,
) -> tuple[BlotEvidencePayload, list[plt.Figure]]:
    """Run v3.0 Layer 1 across gel images and/or multi-assay tables and match against the 51-case Precedent Bank."""
    blot_list = blots or []
    analyses: list[SingleBlotAnalysis] = []
    figures: list[plt.Figure] = []
    multi_findings: list[UnusualPatternFinding] = []

    for blot in blot_list:
        single = analyze_single_blot(blot)
        single.qc_flags = evaluate_single_blot_qc(blot, single)
        analyses.append(single)

        out_fig_path = None
        if diagnostic_output_dir is not None:
            out_fig_path = Path(diagnostic_output_dir) / f"{blot.blot_id}_diagnostic.png"
        fig = render_blot_diagnostic_figure(blot, single, output_path=out_fig_path)
        figures.append(fig)

    if multi_assay_dataset is not None:
        ma_fig_path = None
        if diagnostic_output_dir is not None:
            ma_fig_path = Path(diagnostic_output_dir) / f"{multi_assay_dataset.dataset_id}_diagnostic.png"
        m_findings, m_fig = analyze_multi_assay_dataset(multi_assay_dataset, output_fig_path=ma_fig_path)
        multi_findings.extend(m_findings)
        figures.append(m_fig)

    cross_qc = evaluate_cross_blot_qc(blot_list, analyses) if blot_list else []
    unusual_patterns, expectation_check, bio_surprise, artifact_risk = discover_unusual_patterns(
        experiment=experiment,
        blots=blot_list,
        analyses=analyses,
        extra_findings=multi_findings,
    )

    matched_precedents = match_historical_precedents(
        findings=unusual_patterns,
        experiment=experiment,
        top_k=5,
    )

    target_protein = blot_list[0].target_protein if blot_list else experiment.perturbation_name
    bio_notes = gather_external_bio_context(
        target_protein=target_protein,
        experiment=experiment,
        enable_network_lookup=enable_network_bio_lookup,
    )

    if blot_list and multi_assay_dataset is not None:
        mode = "hybrid"
    elif multi_assay_dataset is not None:
        mode = "multi_assay_tabular"
    else:
        mode = "western_blot_or_gel"

    payload = BlotEvidencePayload(
        schema_version="3.0.0",
        modality_mode=mode,
        experiment=experiment,
        blots=analyses,
        multi_assay_dataset=multi_assay_dataset,
        unusual_patterns=unusual_patterns,
        matched_precedents=matched_precedents,
        expectation_check=expectation_check,
        overall_biological_surprise_score=bio_surprise,
        overall_technical_artifact_risk=artifact_risk,
        cross_blot_qc_flags=cross_qc,
        external_bio_context=bio_notes,
    )
    return payload, figures


def run_wb_agent_pipeline(
    experiment: ExperimentContext,
    blots: Optional[list[BlotInput]] = None,
    multi_assay_dataset: Optional[MultiAssayDataset] = None,
    provider: ProviderName = "gemini",
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    enable_network_bio_lookup: bool = False,
    allow_offline_fallback: bool = True,
    diagnostic_output_dir: Optional[str | Path] = None,
) -> tuple[AgentAnalysisReport, list[plt.Figure]]:
    """Execute full v3.0 Serendipity Engine pipeline (Gels and/or Multi-Assay -> 51 Precedents -> AI Hypotheses)."""
    blot_list = blots or []
    evidence, figures = extract_blot_evidence(
        experiment=experiment,
        blots=blot_list,
        multi_assay_dataset=multi_assay_dataset,
        enable_network_bio_lookup=enable_network_bio_lookup,
        diagnostic_output_dir=diagnostic_output_dir,
    )
    report = generate_biological_report(
        blots=blot_list,
        evidence=evidence,
        provider=provider,
        model=model,
        api_key=api_key,
        allow_offline_fallback=allow_offline_fallback,
    )
    return report, figures
