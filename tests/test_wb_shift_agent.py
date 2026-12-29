"""Comprehensive v2.0 End-to-End Test Suite for WB-Shift-Agent:
1. Case 1 (Real BRD1732 2-Gel Paper Data): major ~17 kDa upshift + subtle monomer shift + protocol-conditional emergence + expectation violation
2. Case 2 (PROTAC Dose Titration): non-monotonic Hook-effect U-curve + periodic poly-conjugate ladder + high-dose stacking-gel aggregate
3. Case 3 (Artifact vs. Biology Forensics): 2D ECL hollow-band burnout + 2D transfer air-bubble void + gel smiling quarantined while rescuing true cleavage
4. Multi-provider multimodal LLM adapters (Gemini Interactions API, OpenAI, Anthropic) + v2 offline synthesizer
5. CLI across all 3 cases & headless Streamlit v2 UI (`AppTest`) across case switching
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from wb_shift_agent.cli import main as cli_main
from wb_shift_agent.pipeline import extract_blot_evidence
from wb_shift_agent.presets import (
    get_project_root,
    load_artifact_triage_demo_preset,
    load_brd1732_demo_preset,
    load_protac_hook_demo_preset,
)
from wb_shift_agent.reasoning import generate_biological_report

MOCK_V2_LLM_JSON = json.dumps(
    {
        "executive_summary": "BRD1732 induces a covalent ~17 kDa ubiquitin species and gel-conditional monomer adduct shift.",
        "unusual_pattern_triage_summary": "3 unexpected biological anomalies confirmed; 0 technical artifacts.",
        "cross_blot_synthesis": "4-12% gel confirms equal GAPDH loading; 12% gel resolves monomer mobility shift across 2 replicates.",
        "artifact_vs_biology_judgment": "2D band cores show normal Gaussian peaks without ECL burnout or bubble voids; survives reducing SDS-PAGE.",
        "hypotheses": [
            {
                "rank": 1,
                "title": "Covalent Ubiquitin Adduct & Dimerization",
                "unusual_patterns_explained": "+8.5 kDa dimer + 12%-gel-resolved monomer upshift",
                "proposed_mechanism": "BRD1732 modifies ubiquitin and promotes DUB-resistant di-Ub accumulation.",
                "supporting_evidence_across_blots": ["Induced ~17 kDa species on both 4-12% and 12% Bis-Tris gels"],
                "technical_confounder_check": "GAPDH equal across lanes; reducing SDS-PAGE excludes disulfide.",
                "confidence": "High",
                "decisive_next_experiments": ["Intact-protein LC-MS on ~8.6 and ~17 kDa bands"],
                "literature_and_pathway_anchors": ["UPS proteostasis"],
            }
        ],
    }
)


def test_case1_brd1732_real_blots_v2_anomalies() -> None:
    """Verify real BRD1732 two-gel CV shift extraction + v2 protocol-conditional & expectation-violation discovery."""
    exp, blots = load_brd1732_demo_preset()
    evidence, figs = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)
    assert evidence.schema_version == "2.0.0"
    assert len(evidence.blots) == 2
    assert len(figs) == 2

    subtypes = {p.pattern_subtype for p in evidence.unusual_patterns}
    assert "major_covalent_or_ptm_upshift" in subtypes
    assert "subtle_electrophoretic_mobility_shift" in subtypes
    assert "protocol_conditional_species_emergence" in subtypes
    assert "mechanism_expectation_divergence" in subtypes
    assert evidence.expectation_check is not None and evidence.expectation_check.expectation_violated is True
    assert evidence.overall_biological_surprise_score >= 0.80


def test_case2_protac_hook_ladder_and_well_aggregate() -> None:
    """Verify v2 scanner detects non-monotonic Hook effect, periodic ladder, and stacking-gel aggregate."""
    exp, blots = load_protac_hook_demo_preset()
    evidence, figs = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)
    assert len(figs) == 1

    subtypes = {p.pattern_subtype for p in evidence.unusual_patterns}
    assert "hook_effect_bell_curve" in subtypes, f"Missing Hook effect in {subtypes}"
    assert "stacking_gel_insoluble_aggregate" in subtypes, f"Missing well aggregate in {subtypes}"
    assert "periodic_poly_conjugate_ladder" in subtypes, f"Missing periodic ladder in {subtypes}"

    rep = generate_biological_report(blots, evidence, provider="offline")
    assert any("Hook" in h.title for h in rep.hypotheses)


def test_case3_technical_artifact_vs_biology_triage() -> None:
    """Verify v2 2D morphology scanner quarantines ECL burnout, bubble void & smiling while rescuing true cleavage."""
    exp, blots = load_artifact_triage_demo_preset()
    evidence, _ = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)

    by_sub = {p.pattern_subtype: p for p in evidence.unusual_patterns}
    assert "ecl_burnout_hollow_band_artifact" in by_sub
    assert by_sub["ecl_burnout_hollow_band_artifact"].verdict == "technical_artifact"

    assert "transfer_air_bubble_void_artifact" in by_sub
    assert by_sub["transfer_air_bubble_void_artifact"].verdict == "technical_artifact"

    assert "lane_smiling_or_tilt_distortion" in by_sub
    assert by_sub["lane_smiling_or_tilt_distortion"].verdict == "technical_artifact"

    assert "discrete_proteolytic_cleavage_fragment" in by_sub
    assert by_sub["discrete_proteolytic_cleavage_fragment"].verdict == "unexpected_biology"


def test_all_three_llm_providers_v2() -> None:
    """Verify Gemini Interactions API, OpenAI, and Anthropic v2 schema adapters."""
    exp, blots = load_brd1732_demo_preset()
    evidence, _ = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)

    mock_genai_client = MagicMock()
    mock_genai_client.interactions.create.return_value = SimpleNamespace(output_text=MOCK_V2_LLM_JSON)
    with patch("google.genai.Client", return_value=mock_genai_client):
        rep_gem = generate_biological_report(
            blots, evidence, provider="gemini", model="gemini-helium", api_key="test-gem", allow_offline_fallback=False
        )
        assert rep_gem.provider == "gemini"
        assert "3 unexpected" in rep_gem.unusual_pattern_triage_summary

    mock_oa_client = MagicMock()
    mock_oa_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=MOCK_V2_LLM_JSON))]
    )
    with patch("openai.OpenAI", return_value=mock_oa_client):
        rep_oa = generate_biological_report(
            blots, evidence, provider="openai", model="gpt-4o", api_key="test-oa", allow_offline_fallback=False
        )
        assert rep_oa.provider == "openai"

    mock_ant_client = MagicMock()
    mock_ant_client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=MOCK_V2_LLM_JSON)]
    )
    with patch("anthropic.Anthropic", return_value=mock_ant_client):
        rep_ant = generate_biological_report(
            blots, evidence, provider="anthropic", model="claude-sonnet-4-5", api_key="test-ant", allow_offline_fallback=False
        )
        assert rep_ant.provider == "anthropic"


def test_cli_v2_cases_and_streamlit_app(tmp_path: Path) -> None:
    """Verify CLI across cases and headless Streamlit v2 UI across case switching."""
    for case_id in ("brd1732", "protac_hook", "artifact_triage"):
        out_dir = tmp_path / f"{case_id}_out"
        rc = cli_main(["demo", "--case", case_id, "--provider", "offline", "--out-dir", str(out_dir)])
        assert rc == 0
        assert (out_dir / "blot_evidence.json").exists()
        assert (out_dir / "hypothesis_report.md").exists()

    app_path = get_project_root() / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()
    assert not at.exception, f"Streamlit v2 app raised exception on default load: {at.exception}"
    assert len(at.session_state["last_report"].evidence.unusual_patterns) >= 3

    # Switch Demo Case selectbox to Case 2 (PROTAC Hook) and re-run
    at.sidebar.selectbox[0].set_value(at.sidebar.selectbox[0].options[1]).run()
    assert not at.exception, f"Streamlit v2 app raised exception on Case 2 switch: {at.exception}"
    sub2 = {p.pattern_subtype for p in at.session_state["last_report"].evidence.unusual_patterns}
    assert "hook_effect_bell_curve" in sub2
