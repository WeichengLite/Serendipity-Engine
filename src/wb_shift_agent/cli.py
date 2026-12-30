"""Command-Line Interface (`wb-agent` v3.0) for the General Life-Science Serendipity Engine."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
from pydantic import BaseModel, Field

from .pipeline import run_wb_agent_pipeline
from .precedents import search_precedents
from .presets import (
    DEMO_PRESET_CATALOG,
    MULTI_ASSAY_PRESET_CATALOG,
    load_demo_preset_by_id,
    load_multi_assay_preset_by_id,
)
from .reasoning import DEFAULT_MODELS
from .schemas import AgentAnalysisReport, BlotInput, ExperimentContext, MultiAssayDataset


class JobConfigFile(BaseModel):
    """JSON configuration file schema for `wb-agent analyze --config ...` (supports gels, multi-assay, or both)."""

    experiment: ExperimentContext
    blots: list[BlotInput] = Field(default_factory=list)
    multi_assay_dataset: Optional[MultiAssayDataset] = None


def format_markdown_report(report: AgentAnalysisReport) -> str:
    """Render a scannable v3.0 Markdown Serendipity Report including Matched Historical Precedents (#0–#50)."""
    ev = report.evidence
    exp = ev.experiment
    bio_cnt = sum(1 for p in ev.unusual_patterns if p.verdict == "unexpected_biology")
    art_cnt = sum(1 for p in ev.unusual_patterns if p.verdict == "technical_artifact")

    lines: list[str] = [
        f"# Serendipity Engine Report (v3.0): {exp.perturbation_name}",
        "",
        f"**Provider / Model:** `{report.provider}` (`{report.model}`) | **Mode:** `{ev.modality_mode}`",
        f"**Serendipity Index:** `{ev.overall_biological_surprise_score:.2f}` | "
        f"**Artifact Risk:** `{ev.overall_technical_artifact_risk:.2f}` | "
        f"**Biological Discoveries:** `{bio_cnt}` | **Quarantined Artifacts:** `{art_cnt}`",
        f"**Scientific Question:** {exp.scientific_question}",
        f"**System:** {exp.cell_line} | **Perturbation:** {exp.perturbation_name} | **Disease:** {exp.targeted_disease}",
        "",
        "## 1. Executive Serendipity Summary",
        report.executive_summary,
        "",
    ]

    if ev.expectation_check is not None:
        ec = ev.expectation_check
        status_str = "⚡ DIVERGED (New Mechanism Trigger)" if ec.expectation_violated else "✓ ALIGNED"
        lines.extend(
            [
                "## 2. Textbook Expectation vs. Observed Reality",
                f"- **Status:** {status_str}",
                f"- **Expected Baseline:** {ec.baseline_expectation}",
                f"- **Observed Reality:** {ec.observed_reality}",
                "",
            ]
        )

    lines.append("## 3. Serendipity Signals & Quarantined Noise")
    for p in ev.unusual_patterns:
        badge = (
            "✨ SERENDIPITY SIGNAL"
            if p.verdict == "unexpected_biology"
            else ("🛠️ QUARANTINED ARTIFACT" if p.verdict == "technical_artifact" else "🔍 NEEDS CONTROL")
        )
        lines.extend(
            [
                f"### [{badge}] {p.title} *(Score: `{p.surprise_score:.2f}` | `{p.taxonomy_class}`)*",
                f"- **Quantitative Proof:** `{p.quantitative_evidence}`",
                f"- **Why It Matters:** {p.mechanistic_or_technical_interpretation}",
                f"- **Fastest Check:** {p.recommended_verification}",
                "",
            ]
        )

    if ev.matched_precedents:
        lines.append("## 4. Closest Published Precedents (51-Case Historical Serendipity Bank)")
        for prec in ev.matched_precedents:
            lines.extend(
                [
                    f"- **#{prec.number} {prec.title}** (*{prec.citation}*, Match `{prec.similarity_score:.2f}`): "
                    f"{prec.breakthrough_paradigm} — *Decisive Assay:* {prec.decisive_historical_assay}",
                ]
            )
        lines.append("")

    if ev.blots:
        lines.append("## 5. Gel Centroid-vs-Thickening & Shift Summary")
        for b in ev.blots:
            lines.append(f"### {b.title} (`{b.gel_type}`)")
            for s in b.condition_shifts:
                cats = ", ".join(s.detected_shift_categories) if s.detected_shift_categories else "Baseline"
                lines.append(f"- **{s.condition} vs {s.control_condition}** (`{s.perturbation_role}`) — *{cats}*")
                lines.append(
                    f"  - Fold-change: `{s.total_signal_fold_change:.2f}×` | "
                    f"Upper/Canonical ratio: `{s.upper_to_canonical_ratio_control}` → `{s.upper_to_canonical_ratio_treated}` "
                    f"(`Δ={s.upper_ratio_delta:+.3f}`)"
                )
                if s.canonical_mobility_shift_px is not None:
                    lines.append(
                        f"  - Centroid Symmetry: `Δy_centroid={s.canonical_mobility_shift_px:+.2f} px` "
                        f"(`{s.canonical_mobility_shift_kda or 0.0:+.2f} kDa`), "
                        f"`top_edge={s.top_edge_shift_px or 0.0:+.2f} px`, `bot_edge={s.bottom_edge_shift_px or 0.0:+.2f} px`, "
                        f"verdict=`{s.centroid_shift_symmetry_verdict}`"
                    )
            lines.append("")

    lines.append("## 6. Ranked Biological Hypotheses & Decisive Wet-Lab Tests")
    for h in report.hypotheses:
        lines.extend(
            [
                f"### Hypothesis #{h.rank}: {h.title} *(Confidence: {h.confidence})*",
                f"- **Pattern Explained:** {h.unusual_patterns_explained}",
                f"- **Historical Precedent Anchor:** {h.historical_precedent_anchor or '51-Case Bank'}",
                f"- **Proposed Mechanism:** {h.proposed_mechanism}",
                f"- **Artifact Guard:** {h.technical_confounder_check}",
                "- **Decisive Wet-Lab Experiments:**",
                *[f"  {idx}. {ex}" for idx, ex in enumerate(h.decisive_next_experiments, 1)],
                "",
            ]
        )

    return "\n".join(lines)


ALL_DEMO_KEYS = list(DEMO_PRESET_CATALOG.keys()) + list(MULTI_ASSAY_PRESET_CATALOG.keys())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wb-agent",
        description="Serendipity Engine v3.0: General Life-Science Anomaly Forensics & 51-Case Precedent Discovery",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo_p = sub.add_parser("demo", help="Run any of the 7 built-in v3.0 Gel/Blot or Multi-Assay Serendipity benchmarks")
    demo_p.add_argument("--case", choices=ALL_DEMO_KEYS, default="brd1732", help="Benchmark case ID")
    _add_common_args(demo_p, default_out=None)

    ana_p = sub.add_parser("analyze", help="Analyze custom Western blots or multi-assay JSON config")
    ana_p.add_argument("--config", required=True, help="Path to JSON config file")
    _add_common_args(ana_p, default_out="outputs/custom_run")

    exp_p = sub.add_parser("export-demo-config", help="Write a built-in benchmark JSON config as a template")
    exp_p.add_argument("--case", choices=ALL_DEMO_KEYS, default="brd1732")
    exp_p.add_argument("--out", default="examples/brd1732/brd1732_config.json")

    prec_p = sub.add_parser("precedents", help="Search the 51-Case Published Life-Science Serendipity Bank (#0–#50)")
    prec_p.add_argument("--query", default="", help="Keyword filter (e.g., ubiquitin, hook, ribozyme, covalent)")
    return parser


def _add_common_args(p: argparse.ArgumentParser, default_out: Optional[str]) -> None:
    p.add_argument("--provider", choices=["gemini", "openai", "anthropic", "offline"], default="gemini")
    p.add_argument("--model", default=None)
    p.add_argument("--api-key", default=None)
    p.add_argument("--bio-lookup", action="store_true")
    p.add_argument("--strict-api", action="store_true")
    p.add_argument("--out-dir", default=default_out)


def _resolve_case(case_id: str) -> tuple[ExperimentContext, list[BlotInput], Optional[MultiAssayDataset]]:
    if case_id in DEMO_PRESET_CATALOG:
        exp, blots = load_demo_preset_by_id(case_id)
        return exp, blots, None
    exp, ma_ds = load_multi_assay_preset_by_id(case_id)
    return exp, [], ma_ds


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "precedents":
        hits = search_precedents(query=args.query)
        print(f"Matched {len(hits)} / 51 Published Life-Science Serendipity Landmarks:")
        for h in hits:
            print(f"  [#{h.number:02d}] {h.title} — {h.citation} ({h.modality})")
            print(f"        Pattern: {h.weird_pattern_observed}")
        return 0

    if args.command == "export-demo-config":
        exp, blots, ma_ds = _resolve_case(args.case)
        cfg = JobConfigFile(experiment=exp, blots=blots, multi_assay_dataset=ma_ds)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        print(f"Wrote {args.case} v3.0 config template to {out_path}")
        return 0

    if args.command == "demo":
        experiment, blots, ma_ds = _resolve_case(args.case)
        out_dir = Path(args.out_dir or f"outputs/{args.case}_demo")
    elif args.command == "analyze":
        raw = Path(args.config).read_text(encoding="utf-8")
        cfg = JobConfigFile.model_validate_json(raw)
        experiment, blots, ma_ds = cfg.experiment, cfg.blots, cfg.multi_assay_dataset
        out_dir = Path(args.out_dir or "outputs/custom_run")
    else:
        parser.print_help()
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)

    chosen_model = args.model or DEFAULT_MODELS.get(args.provider, "gemini-helium")
    report, figs = run_wb_agent_pipeline(
        experiment=experiment,
        blots=blots,
        multi_assay_dataset=ma_ds,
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
    print(f"Saved v3.0 outputs to: {out_dir.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
