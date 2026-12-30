"""Comprehensive v3.0 End-to-End Test Suite for Serendipity Engine:
1. Centroid-vs-Thickening Symmetry Math (`true_centroid_displacement` vs `symmetrical_band_thickening`) + Precedent #0 match
2. 24-Lane Nature Chemical Biology SAR (`BRD` vs `BRD-E`/`BRD-D`) & Genetic `UBE2L3 E2-KO` Specificity Gate
3. PROTAC Hook Effect (#37), Periodic Ladder (#11), Stacking Aggregate (#16), and 2D Artifact Forensics vs. Cleavage (#29/#30)
4. 51-Case Historical Serendipity Bank (#0–#50) & All 3 General Multi-Assay Benchmarks (#49 LC-MS, #44 Ribozyme, #50 Ionocytes)
5. Multi-provider multimodal LLM adapters (Gemini Interactions API, OpenAI, Anthropic)
6. CLI (`demo`, `precedents`) & Google-Cloud Streamlit v3.0 Console (`AppTest` across Gel & Multi-Assay modes)
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from wb_shift_agent.cli import main as cli_main
from wb_shift_agent.pipeline import extract_blot_evidence, run_wb_agent_pipeline
from wb_shift_agent.precedents import HISTORICAL_SERENDIPITY_BANK, search_precedents
from wb_shift_agent.presets import (
    get_project_root,
    load_artifact_triage_demo_preset,
    load_brd1732_demo_preset,
    load_brd1732_natchembio_sar_ko_preset,
    load_multi_assay_preset_by_id,
    load_protac_hook_demo_preset,
)
from wb_shift_agent.reasoning import generate_biological_report

MOCK_V3_LLM_JSON = json.dumps(
    {
        "executive_summary": "BRD1732 causes a true upward monoubiquitin centroid shift (+0.29 kDa) distinct from band thickening.",
        "unusual_pattern_triage_summary": "True centroid displacement + stereospecific SAR confirmed.",
        "cross_blot_synthesis": "12% Bis-Tris resolves Ub-BRD1732 adduct centroid shift; abolished in UBE2L3-KO.",
        "artifact_vs_biology_judgment": "Both top and bottom half-max edges shift upward together, ruling out symmetrical overloading.",
        "hypotheses": [
            {
                "rank": 1,
                "title": "UBE2L3/RNF19A-B Catalyzed Intracellular Ubiquitination of BRD1732",
                "unusual_patterns_explained": "True monoubiquitin upward centroid shift + ~17 kDa di-Ub",
                "proposed_mechanism": "C-terminus of Ubiquitin covalently modifies BRD1732 in trans.",
                "historical_precedent_anchor": "#0 Li et al., Nature Chemical Biology",
                "supporting_evidence_across_blots": ["Centroid symmetry ratio confirms physical shift"],
                "technical_confounder_check": "Flat in BRD-E/BRD-D and UBE2L3-KO.",
                "confidence": "High",
                "decisive_next_experiments": ["Intact-protein LC-MS for Ub-BRD1732 mass adduct"],
                "literature_and_pathway_anchors": ["In trans small-molecule PTM"],
            }
        ],
    }
)


def test_case1_brd1732_centroid_vs_thickening_and_precedent_0() -> None:
    """Verify mathematical Centroid-vs-Thickening test proves true centroid shift on 12% gel and matches Precedent #0."""
    exp, blots = load_brd1732_demo_preset()
    evidence, figs = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)
    assert evidence.schema_version == "3.0.0"
    assert len(figs) == 2

    gel2_shift = evidence.blots[1].condition_shifts[0]
    assert gel2_shift.centroid_shift_symmetry_verdict == "true_centroid_displacement"
    assert (gel2_shift.canonical_mobility_shift_px or 0.0) < -15.0
    assert (gel2_shift.centroid_vs_thickening_ratio or 0.0) >= 0.55

    matched_nums = [p.number for p in evidence.matched_precedents]
    assert 0 in matched_nums, f"Expected Precedent #0 (BRD1732) in matched precedents, got {matched_nums}"


def test_case2_natchembio_24_lane_sar_and_e2ko_specificity() -> None:
    """Verify Nature Chem Bio 12-lane KP4 SAR (BRD vs BRD-E/D) and 12-lane HAP1 UBE2L3-KO specificity gates."""
    exp, blots = load_brd1732_natchembio_sar_ko_preset()
    evidence, figs = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)
    assert len(evidence.blots) == 2
    assert len(figs) == 2

    sar_findings = [p for p in evidence.unusual_patterns if p.pattern_subtype == "sar_or_genetic_specificity_confirmed"]
    assert len(sar_findings) >= 2, f"Expected both SAR (Panel a) and E2-KO (Panel c) specificity confirmations, got {sar_findings}"


def test_case3_protac_hook_and_case4_artifact_triage() -> None:
    """Verify PROTAC Hook (#37) and 2D Artifact Triage (#29/#30 cleavage rescued from burnout/bubble/smiling)."""
    exp_h, blots_h = load_protac_hook_demo_preset()
    ev_h, _ = extract_blot_evidence(exp_h, blots_h)
    subs_h = {p.pattern_subtype for p in ev_h.unusual_patterns}
    assert {"hook_effect_bell_curve", "stacking_gel_insoluble_aggregate", "periodic_poly_conjugate_ladder"} <= subs_h
    assert 37 in [p.number for p in ev_h.matched_precedents]

    exp_t, blots_t = load_artifact_triage_demo_preset()
    ev_t, _ = extract_blot_evidence(exp_t, blots_t)
    by_sub = {p.pattern_subtype: p.verdict for p in ev_t.unusual_patterns}
    assert by_sub["ecl_burnout_hollow_band_artifact"] == "technical_artifact"
    assert by_sub["transfer_air_bubble_void_artifact"] == "technical_artifact"
    assert by_sub["lane_smiling_or_tilt_distortion"] == "technical_artifact"
    assert by_sub["discrete_proteolytic_cleavage_fragment"] == "unexpected_biology"


def test_51_precedent_bank_and_general_multi_assay_modes() -> None:
    """Verify all 51 published precedents (#0–#50) and all 3 General Multi-Assay discovery modes."""
    assert len(HISTORICAL_SERENDIPITY_BANK) == 51
    assert [p.number for p in HISTORICAL_SERENDIPITY_BANK] == list(range(51))
    assert len(search_precedents("ubiquitin")) >= 4

    # 1. LC-MS Neomorphic Peak (#49 IDH1 R-2-HG)
    exp1, ds1 = load_multi_assay_preset_by_id("idh1_2hg_lcms")
    rep1, figs1 = run_wb_agent_pipeline(exp1, blots=[], multi_assay_dataset=ds1, provider="offline")
    assert len(figs1) == 1
    assert any(p.pattern_subtype == "neomorphic_off_scale_omics_peak" for p in rep1.evidence.unusual_patterns)
    assert 49 in [p.number for p in rep1.evidence.matched_precedents]

    # 2. Control-Violating Self-Splicing RNA (#44 Cech Ribozyme)
    exp2, ds2 = load_multi_assay_preset_by_id("cech_ribozyme_control")
    rep2, _ = run_wb_agent_pipeline(exp2, blots=[], multi_assay_dataset=ds2, provider="offline")
    assert any(p.pattern_subtype == "active_negative_or_no_enzyme_control" for p in rep2.evidence.unusual_patterns)
    assert 44 in [p.number for p in rep2.evidence.matched_precedents]

    # 3. Single-Cell Rare High-Effect Micro-Cluster (#50 CFTR+ Ionocytes)
    exp3, ds3 = load_multi_assay_preset_by_id("ionocyte_rare_cluster")
    rep3, _ = run_wb_agent_pipeline(exp3, blots=[], multi_assay_dataset=ds3, provider="offline")
    assert any(p.pattern_subtype == "rare_high_effect_micro_cluster" for p in rep3.evidence.unusual_patterns)
    assert 50 in [p.number for p in rep3.evidence.matched_precedents]


def test_all_three_llm_providers_v3() -> None:
    exp, blots = load_brd1732_demo_preset()
    evidence, _ = extract_blot_evidence(exp, blots)

    mock_gem = MagicMock()
    mock_gem.interactions.create.return_value = SimpleNamespace(output_text=MOCK_V3_LLM_JSON)
    with patch("google.genai.Client", return_value=mock_gem):
        r = generate_biological_report(blots, evidence, provider="gemini", api_key="k", allow_offline_fallback=False)
        assert r.provider == "gemini" and "#0" in r.hypotheses[0].historical_precedent_anchor

    mock_oa = MagicMock()
    mock_oa.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=MOCK_V3_LLM_JSON))]
    )
    with patch("openai.OpenAI", return_value=mock_oa):
        r = generate_biological_report(blots, evidence, provider="openai", api_key="k", allow_offline_fallback=False)
        assert r.provider == "openai"

    mock_ant = MagicMock()
    mock_ant.messages.create.return_value = SimpleNamespace(content=[SimpleNamespace(type="text", text=MOCK_V3_LLM_JSON)])
    with patch("anthropic.Anthropic", return_value=mock_ant):
        r = generate_biological_report(blots, evidence, provider="anthropic", api_key="k", allow_offline_fallback=False)
        assert r.provider == "anthropic"


def test_cli_v3_and_google_cloud_streamlit_ui(tmp_path: Path) -> None:
    assert cli_main(["precedents", "--query", "ribozyme"]) == 0

    for cid in ("brd1732_natchembio_sar_ko", "idh1_2hg_lcms"):
        out_d = tmp_path / cid
        assert cli_main(["demo", "--case", cid, "--provider", "offline", "--out-dir", str(out_d)]) == 0
        assert (out_d / "hypothesis_report.md").exists()

    app_path = get_project_root() / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=35)
    at.run()
    assert not at.exception, f"Streamlit v3 app failed on startup: {at.exception}"

    # Switch to Case 2 (Nature Chem Bio 24-lane SAR & E2-KO)
    at.sidebar.selectbox[0].set_value(at.sidebar.selectbox[0].options[1]).run()
    assert not at.exception, f"Streamlit v3 failed on NatChemBio case: {at.exception}"
    subs_nc = {p.pattern_subtype for p in at.session_state["last_report"].evidence.unusual_patterns}
    assert "sar_or_genetic_specificity_confirmed" in subs_nc

    # Switch radio to Mode 2 (General Multi-Assay Benchmarks)
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[1]).run()
    assert not at.exception, f"Streamlit v3 failed on Multi-Assay mode: {at.exception}"
    subs_ma = {p.pattern_subtype for p in at.session_state["last_report"].evidence.unusual_patterns}
    assert "neomorphic_off_scale_omics_peak" in subs_ma
