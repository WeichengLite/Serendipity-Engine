"""Command-Line Interface (`wb-agent`) for batch and scripted Western blot protein-shift analysis."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
from pydantic import BaseModel

from .pipeline import run_wb_agent_pipeline
from .presets import load_brd1732_demo_preset
from .reasoning import DEFAULT_MODELS
from .schemas import AgentAnalysisReport, BlotInput, ExperimentContext


class JobConfigFile(BaseModel):
    """JSON configuration file schema for `wb-agent analyze --config ...`."""

    experiment: ExperimentContext
    blots: list[BlotInput]


def format_markdown_report(report: AgentAnalysisReport) -> str:
    """Render a clean Markdown lab-notebook report from an AgentAnalysisReport."""
    exp = report.evidence.experiment
    lines: list[str] = [
        f"# Western Blot Shift & Hypothesis Report: {exp.perturbation_name}",
        "",
        f"**Provider / Model:** `{report.provider}` (`{report.model}`)",
        f"**Scientific Question:** {exp.scientific_question}",
        f"**Cell Line:** {exp.cell_line} | **Perturbation:** {exp.perturbation_name} | **Disease Context:** {exp.targeted_disease}",
        "",
        "## 1. Executive Summary",
        report.executive_summary,
        "",
        "## 2. Quantitative Band-Shift Summary Across Blots",
    ]

    for b in report.evidence.blots:
        lines.append(f"### {b.title} (`{b.gel_type}`)")
        for s in b.condition_shifts:
            cats = ", ".join(s.detected_shift_categories) if s.detected_shift_categories else "Baseline / subtle"
            lines.append(f"- **{s.condition} vs {s.control_condition}** — Shift classes: *{cats}*")
            lines.append(
                f"  - Total signal fold-change: `{s.total_signal_fold_change:.2f}x` | "
                f"Upper/Canonical ratio: `{s.upper_to_canonical_ratio_control}` → `{s.upper_to_canonical_ratio_treated}` "
                f"(`Δ={s.upper_ratio_delta:+.3f}`)"
            )
            if s.newly_induced_or_enriched_bands_kda:
                k_str = ", ".join(f"~{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
                lines.append(f"  - Newly induced / enriched upshifted bands: `{k_str}`")
            if s.canonical_mobility_shift_px is not None:
                lines.append(
                    f"  - Canonical monomer mobility shift: `{s.canonical_mobility_shift_kda or 0.0:+.2f} kDa` "
                    f"(`{s.canonical_mobility_shift_px:+.2f} px`)"
                )
            lines.append(f"  - Replicate consistency: {s.replicate_consistency_note}")
        lines.append("")

    lines.extend(
        [
            "## 3. Cross-Blot Comparison & Artifact vs. Biology Judgment",
            f"**Cross-Blot Synthesis:** {report.cross_blot_synthesis}",
            "",
            f"**Artifact vs. Biology:** {report.artifact_vs_biology_judgment}",
            "",
            "## 4. Ranked Biological Hypotheses & Validation Plan",
        ]
    )

    for h in report.hypotheses:
        lines.extend(
            [
                f"### Hypothesis #{h.rank}: {h.title} *(Confidence: {h.confidence})*",
                f"- **Shift Pattern Explained:** {h.shift_pattern_explained}",
                f"- **Proposed Mechanism:** {h.proposed_mechanism}",
                f"- **Technical Confounder Check:** {h.technical_confounder_check}",
                "- **Supporting Evidence:**",
                *[f"  - {ev}" for ev in h.supporting_evidence_across_blots],
                "- **Decisive Next Wet-Lab Experiments:**",
                *[f"  1. {ex}" for ex in h.decisive_next_experiments],
                "",
            ]
        )

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wb-agent",
        description="Multimodal Western Blot Protein-Shift Quantifier & Biological Hypothesis Agent",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # `wb-agent demo`
    demo_p = sub.add_parser("demo", help="Run the pre-loaded BRD1732 two-gel Ubiquitin analysis demo")
    _add_common_args(demo_p, default_out="outputs/brd1732_demo")

    # `wb-agent analyze --config path.json`
    ana_p = sub.add_parser("analyze", help="Analyze custom Western blots defined in a JSON config file")
    ana_p.add_argument("--config", required=True, help="Path to JSON file containing `experiment` and `blots`")
    _add_common_args(ana_p, default_out="outputs/custom_run")

    # `wb-agent export-demo-config`
    exp_p = sub.add_parser("export-demo-config", help="Write the BRD1732 preset JSON config as a template")
    exp_p.add_argument(
        "--out",
        default="examples/brd1732/brd1732_config.json",
        help="Destination path for template JSON config",
    )
    return parser


def _add_common_args(p: argparse.ArgumentParser, default_out: str) -> None:
    p.add_argument(
        "--provider",
        choices=["gemini", "openai", "anthropic", "offline"],
        default="gemini",
        help="Reasoning provider (auto-falls back to deterministic offline synthesizer if no API key is set unless --strict-api is passed)",
    )
    p.add_argument("--model", default=None, help="Optional model override (e.g., gemini-helium, gpt-4o, claude-sonnet-4-5)")
    p.add_argument("--api-key", default=None, help="Optional explicit API key (otherwise reads env var)")
    p.add_argument("--bio-lookup", action="store_true", help="Query live UniProtKB and PubMed APIs")
    p.add_argument("--strict-api", action="store_true", help="Fail instead of falling back if API key is missing")
    p.add_argument("--out-dir", default=default_out, help="Directory to save diagnostic PNGs, BlotEvidence JSON, and Markdown report")


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "export-demo-config":
        experiment, blots = load_brd1732_demo_preset()
        cfg = JobConfigFile(experiment=experiment, blots=blots)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        print(f"Wrote BRD1732 config template to {out_path}")
        return 0

    if args.command == "demo":
        experiment, blots = load_brd1732_demo_preset()
    elif args.command == "analyze":
        raw = Path(args.config).read_text(encoding="utf-8")
        cfg = JobConfigFile.model_validate_json(raw)
        experiment, blots = cfg.experiment, cfg.blots
    else:
        parser.print_help()
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    chosen_model = args.model or DEFAULT_MODELS.get(args.provider, "gemini-helium")
    report, figs = run_wb_agent_pipeline(
        experiment=experiment,
        blots=blots,
        provider=args.provider,
        model=chosen_model,
        api_key=args.api_key,
        enable_network_bio_lookup=args.bio_lookup,
        allow_offline_fallback=not args.strict_api,
        diagnostic_output_dir=out_dir,
    )
    for fig in figs:
        plt.close(fig)

    evidence_path = out_dir / "blot_evidence.json"
    report_json_path = out_dir / "full_agent_report.json"
    md_path = out_dir / "hypothesis_report.md"

    evidence_path.write_text(report.evidence.model_dump_json(indent=2), encoding="utf-8")
    report_json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md_text = format_markdown_report(report)
    md_path.write_text(md_text, encoding="utf-8")

    print(md_text)
    print("\n" + "=" * 72)
    print(f"Saved diagnostic gel plots & reports to: {out_dir.resolve()}")
    print(f"  - BlotEvidence JSON (Phase 2 input): {evidence_path}")
    print(f"  - Full Agent Report JSON:            {report_json_path}")
    print(f"  - Markdown Hypothesis Report:        {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
