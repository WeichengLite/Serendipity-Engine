"""Command-Line Interface (`wb-agent` v2.0) for Unusual Pattern, Shift & Biological Anomaly Discovery."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
from pydantic import BaseModel

from .pipeline import run_wb_agent_pipeline
from .presets import DEMO_PRESET_CATALOG, load_demo_preset_by_id
from .reasoning import DEFAULT_MODELS
from .schemas import AgentAnalysisReport, BlotInput, ExperimentContext


class JobConfigFile(BaseModel):
    """JSON configuration file schema for `wb-agent analyze --config ...`."""

    experiment: ExperimentContext
    blots: list[BlotInput]


def format_markdown_report(report: AgentAnalysisReport) -> str:
    """Render a comprehensive v2.0 Markdown report including 5-Class Anomaly Triage & Hypotheses."""
    ev = report.evidence
    exp = ev.experiment
    bio_cnt = sum(1 for p in ev.unusual_patterns if p.verdict == "unexpected_biology")
    art_cnt = sum(1 for p in ev.unusual_patterns if p.verdict == "technical_artifact")

    lines: list[str] = [
        f"# WB Unusual Pattern & Biological Anomaly Report (v2.0): {exp.perturbation_name}",
        "",
        f"**Provider / Model:** `{report.provider}` (`{report.model}`)",
        f"**Biological Surprise Score:** `{ev.overall_biological_surprise_score:.2f}` | "
        f"**Technical Artifact Risk:** `{ev.overall_technical_artifact_risk:.2f}` | "
        f"**Unexpected Biology Findings:** `{bio_cnt}` | **Quarantined Technical Artifacts:** `{art_cnt}`",
        f"**Scientific Question:** {exp.scientific_question}",
        f"**Cell Line:** {exp.cell_line} | **Perturbation:** {exp.perturbation_name} | **Disease Context:** {exp.targeted_disease}",
        "",
        "## 1. Executive Discovery Summary",
        report.executive_summary,
        "",
    ]

    if ev.expectation_check is not None:
        ec = ev.expectation_check
        status_str = "⚡ VIOLATED (Unexpected Biology Detected)" if ec.expectation_violated else "✓ ALIGNED"
        lines.extend(
            [
                "## 2. Expectation vs. Observation Check",
                f"- **Status:** {status_str}",
                f"- **Baseline Textbook Expectation:** {ec.baseline_expectation}",
                f"- **Observed Reality:** {ec.observed_reality}",
                f"- **Headline:** *{ec.surprise_headline}*",
                "",
            ]
        )

    lines.append("## 3. Unusual Pattern & Anomaly Triage (5-Class Scanner)")
    if not ev.unusual_patterns:
        lines.append("- No unusual topology, kinetic paradox, or 2D artifact detected.")
    else:
        for p in ev.unusual_patterns:
            badge = (
                "🧬 UNEXPECTED BIOLOGY"
                if p.verdict == "unexpected_biology"
                else ("🛠️ TECHNICAL ARTIFACT" if p.verdict == "technical_artifact" else "🔍 AMBIGUOUS / NEEDS CONTROL")
            )
            lines.extend(
                [
                    f"### [{badge}] {p.title} *(Surprise/Severity: `{p.surprise_score:.2f}` | Class: `{p.taxonomy_class}`)*",
                    f"- **Subtype:** `{p.pattern_subtype}` | **Blots:** {', '.join(p.affected_blots) or 'All'} | "
                    f"**Lanes:** {', '.join(p.affected_lanes) or 'Multi-lane'}",
                    f"- **Quantitative Evidence:** `{p.quantitative_evidence}`",
                    f"- **Interpretation:** {p.mechanistic_or_technical_interpretation}",
                    f"- **Recommended Verification:** {p.recommended_verification}",
                    "",
                ]
            )

    lines.append("## 4. Quantitative Band-Shift & Densitometry Summary")
    for b in ev.blots:
        lines.append(f"### {b.title} (`{b.gel_type}`)")
        for s in b.condition_shifts:
            cats = ", ".join(s.detected_shift_categories) if s.detected_shift_categories else "Baseline / subtle"
            lines.append(f"- **{s.condition} vs {s.control_condition}** — Detected classes: *{cats}*")
            lines.append(
                f"  - Total signal fold-change: `{s.total_signal_fold_change:.2f}x` | "
                f"Upper/Canonical ratio: `{s.upper_to_canonical_ratio_control}` → `{s.upper_to_canonical_ratio_treated}` "
                f"(`Δ={s.upper_ratio_delta:+.3f}`)"
            )
            if s.newly_induced_or_enriched_bands_kda:
                k_str = ", ".join(f"~{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
                lines.append(f"  - Induced / enriched upper bands: `{k_str}`")
            if s.cleavage_or_lower_bands_kda:
                c_str = ", ".join(f"~{k:.1f} kDa" for k in s.cleavage_or_lower_bands_kda)
                lines.append(f"  - Lower-MW cleavage bands: `{c_str}`")
            if s.canonical_mobility_shift_px is not None:
                lines.append(
                    f"  - Canonical monomer mobility shift: `{s.canonical_mobility_shift_kda or 0.0:+.2f} kDa` "
                    f"(`{s.canonical_mobility_shift_px:+.2f} px`)"
                )
        lines.append("")

    lines.extend(
        [
            "## 5. Cross-Blot Synthesis & Artifact Forensics",
            f"**Cross-Blot Synthesis:** {report.cross_blot_synthesis}",
            "",
            f"**Artifact vs. Biology Forensics:** {report.artifact_vs_biology_judgment}",
            "",
            "## 6. Ranked Biological Hypotheses & Decisive Validation Plan",
        ]
    )

    for h in report.hypotheses:
        lines.extend(
            [
                f"### Hypothesis #{h.rank}: {h.title} *(Confidence: {h.confidence})*",
                f"- **Unusual Patterns Explained:** {h.unusual_patterns_explained}",
                f"- **Proposed Mechanism:** {h.proposed_mechanism}",
                f"- **Technical Confounder Check:** {h.technical_confounder_check}",
                "- **Supporting Evidence:**",
                *[f"  - {ev_item}" for ev_item in h.supporting_evidence_across_blots],
                "- **Decisive Next Wet-Lab Experiments:**",
                *[f"  {idx}. {ex}" for idx, ex in enumerate(h.decisive_next_experiments, 1)],
                "",
            ]
        )

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wb-agent",
        description="WB-Shift-Agent v2.0: Western Blot Unusual Pattern & Biological Anomaly Discovery Engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo_p = sub.add_parser("demo", help="Run one of the 3 built-in v2.0 unusual-pattern & anomaly discovery demos")
    demo_p.add_argument(
        "--case",
        choices=list(DEMO_PRESET_CATALOG.keys()),
        default="brd1732",
        help="Built-in demo case: 'brd1732' (real 2-gel Ubiquitin paper data), 'protac_hook' (Hook effect + well aggregate + ladder), or 'artifact_triage' (ECL burnout + bubble void + cleavage)",
    )
    _add_common_args(demo_p, default_out=None)

    ana_p = sub.add_parser("analyze", help="Analyze custom Western blots defined in a JSON config file")
    ana_p.add_argument("--config", required=True, help="Path to JSON file containing `experiment` and `blots`")
    _add_common_args(ana_p, default_out="outputs/custom_run")

    exp_p = sub.add_parser("export-demo-config", help="Write a built-in demo JSON config as a template")
    exp_p.add_argument("--case", choices=list(DEMO_PRESET_CATALOG.keys()), default="brd1732")
    exp_p.add_argument("--out", default="examples/brd1732/brd1732_config.json")
    return parser


def _add_common_args(p: argparse.ArgumentParser, default_out: Optional[str]) -> None:
    p.add_argument(
        "--provider",
        choices=["gemini", "openai", "anthropic", "offline"],
        default="gemini",
        help="Reasoning provider (auto-falls back to deterministic v2 synthesizer if no API key is set unless --strict-api)",
    )
    p.add_argument("--model", default=None, help="Optional model override (e.g., gemini-helium, gpt-4o, claude-sonnet-4-5)")
    p.add_argument("--api-key", default=None, help="Optional explicit API key")
    p.add_argument("--bio-lookup", action="store_true", help="Query live UniProtKB and PubMed APIs")
    p.add_argument("--strict-api", action="store_true", help="Fail instead of falling back if API key is missing")
    p.add_argument("--out-dir", default=default_out, help="Output directory for diagnostic PNGs, v2 BlotEvidence JSON, and report")


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "export-demo-config":
        experiment, blots = load_demo_preset_by_id(args.case)
        cfg = JobConfigFile(experiment=experiment, blots=blots)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        print(f"Wrote {args.case} v2.0 config template to {out_path}")
        return 0

    if args.command == "demo":
        experiment, blots = load_demo_preset_by_id(args.case)
        out_dir = Path(args.out_dir or f"outputs/{args.case}_demo")
    elif args.command == "analyze":
        raw = Path(args.config).read_text(encoding="utf-8")
        cfg = JobConfigFile.model_validate_json(raw)
        experiment, blots = cfg.experiment, cfg.blots
        out_dir = Path(args.out_dir or "outputs/custom_run")
    else:
        parser.print_help()
        return 1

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
    print(f"Saved v2.0 diagnostic plots & anomaly reports to: {out_dir.resolve()}")
    print(f"  - v2.0 BlotEvidence JSON:      {evidence_path}")
    print(f"  - Full Agent Report JSON:      {report_json_path}")
    print(f"  - Markdown Anomaly & Report:   {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
