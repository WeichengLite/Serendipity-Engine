"""End-to-End Orchestration Pipeline combining CV Band-Shift Extraction, Technical QC, Bio DB Lookup, and LLM Reasoning."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt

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
    """Run Layer 1 (deterministic CV band-shift detection + technical QC) across all blots."""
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
    target_protein = blots[0].target_protein if blots else "Ubiquitin"
    bio_notes = gather_external_bio_context(
        target_protein=target_protein,
        experiment=experiment,
        enable_network_lookup=enable_network_bio_lookup,
    )

    payload = BlotEvidencePayload(
        experiment=experiment,
        blots=analyses,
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
    """Execute full Layer 1 (CV + QC) -> Layer 2 (Multimodal Biological Hypothesis Agent) pipeline."""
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
