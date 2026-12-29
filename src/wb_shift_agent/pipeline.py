"""v2.0 End-to-End Orchestration Pipeline:
Layer 1A (CV Densitometry & 2D Morphology) -> Layer 1B (5-Class Unusual Pattern & Anomaly Discovery + QC)
-> Layer 2 (Multi-Provider Multimodal Biological Triage & Hypothesis Engine).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt

from .anomaly import discover_unusual_patterns
from .bio_context import gather_external_bio_context
from .qc import evaluate_cross_blot_qc, evaluate_single_blot_qc
from .reasoning import ProviderName, generate_biological_report
from .schemas import (
    AgentAnalysisReport,
    BlotEvidencePayload,
    BlotInput,
    ExperimentContext,
    SingleBlotAnalysis,
)
from .vision import analyze_single_blot, render_blot_diagnostic_figure


def extract_blot_evidence(
    experiment: ExperimentContext,
    blots: list[BlotInput],
    enable_network_bio_lookup: bool = False,
    diagnostic_output_dir: Optional[str | Path] = None,
) -> tuple[BlotEvidencePayload, list[plt.Figure]]:
    """Run Layer 1A (CV densitometry & 2D morphology) + Layer 1B (5-class anomaly scanner & technical QC)."""
    analyses: list[SingleBlotAnalysis] = []
    figures: list[plt.Figure] = []

    for blot in blots:
        single = analyze_single_blot(blot)
        single.qc_flags = evaluate_single_blot_qc(blot, single)
        analyses.append(single)

        out_fig_path = None
        if diagnostic_output_dir is not None:
            out_fig_path = Path(diagnostic_output_dir) / f"{blot.blot_id}_diagnostic.png"
        fig = render_blot_diagnostic_figure(blot, single, output_path=out_fig_path)
        figures.append(fig)

    cross_qc = evaluate_cross_blot_qc(blots, analyses)
    unusual_patterns, expectation_check, bio_surprise, artifact_risk = discover_unusual_patterns(
        experiment=experiment,
        blots=blots,
        analyses=analyses,
    )

    target_protein = blots[0].target_protein if blots else "Ubiquitin"
    bio_notes = gather_external_bio_context(
        target_protein=target_protein,
        experiment=experiment,
        enable_network_lookup=enable_network_bio_lookup,
    )

    payload = BlotEvidencePayload(
        schema_version="2.0.0",
        experiment=experiment,
        blots=analyses,
        unusual_patterns=unusual_patterns,
        expectation_check=expectation_check,
        overall_biological_surprise_score=bio_surprise,
        overall_technical_artifact_risk=artifact_risk,
        cross_blot_qc_flags=cross_qc,
        external_bio_context=bio_notes,
    )
    return payload, figures


def run_wb_agent_pipeline(
    experiment: ExperimentContext,
    blots: list[BlotInput],
    provider: ProviderName = "gemini",
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    enable_network_bio_lookup: bool = False,
    allow_offline_fallback: bool = True,
    diagnostic_output_dir: Optional[str | Path] = None,
) -> tuple[AgentAnalysisReport, list[plt.Figure]]:
    """Execute full v2.0 Layer 1 (CV + 5-Class Anomaly Discovery) -> Layer 2 (Multimodal Bio-Hypothesis Agent)."""
    evidence, figures = extract_blot_evidence(
        experiment=experiment,
        blots=blots,
        enable_network_bio_lookup=enable_network_bio_lookup,
        diagnostic_output_dir=diagnostic_output_dir,
    )
    report = generate_biological_report(
        blots=blots,
        evidence=evidence,
        provider=provider,
        model=model,
        api_key=api_key,
        allow_offline_fallback=allow_offline_fallback,
    )
    return report, figures
