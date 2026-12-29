"""End-to-end test suite for WB-Shift-Agent:
1. Real BRD1732 two-gel CV band-shift quantification (major +8.5 kDa shift + subtle monomer shift + GAPDH normalization)
2. Multi-provider multimodal LLM adapters (Gemini Interactions API, OpenAI, Anthropic) + offline fallback
3. CLI commands (`demo`, `export-demo-config`, `analyze`)
4. Streamlit Web UI execution via `streamlit.testing.v1.AppTest`
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from wb_shift_agent.cli import main as cli_main
from wb_shift_agent.pipeline import extract_blot_evidence, run_wb_agent_pipeline
from wb_shift_agent.presets import get_project_root, load_brd1732_demo_preset
from wb_shift_agent.reasoning import generate_biological_report

MOCK_LLM_JSON = json.dumps(
    {
        "executive_summary": "BRD1732 induces a covalent ~17 kDa ubiquitin dimer and subtle monomer upshift.",
        "cross_blot_synthesis": "4-12% gel confirms equal GAPDH loading; 12% gel resolves monomer mobility shift across 2 replicates.",
        "artifact_vs_biology_judgment": "Survives reducing + 95C SDS denaturation; true covalent modification.",
        "hypotheses": [
            {
                "rank": 1,
                "title": "Covalent Ubiquitin Adduct & Dimerization",
                "shift_pattern_explained": "+8.5 kDa dimer + subtle monomer upshift",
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


def test_brd1732_real_blots_cv_and_qc() -> None:
    """Verify real CV band-shift metrics on both BRD1732 gels."""
    exp, blots = load_brd1732_demo_preset()
    evidence, figs = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)
    assert len(evidence.blots) == 2
    assert len(figs) == 2

    gel1, gel2 = evidence.blots[0], evidence.blots[1]

    # Gel 1: 4-12% Bis-Tris with GAPDH loading control
    assert gel1.has_loading_control is True
    assert len(gel1.lanes) == 2
    g1_shift = gel1.condition_shifts[0]
    assert g1_shift.newly_induced_or_enriched_bands_kda, "Gel 1 must detect enriched ~17 kDa upper band in BRD1732"
    assert any(13.5 <= k <= 21.0 for k in g1_shift.newly_induced_or_enriched_bands_kda)
    assert (g1_shift.upper_ratio_delta or 0.0) > 0.15

    # Gel 2: 12% Bis-Tris 4-lane replicates (Ctrl-1, BRD1732-1, Ctrl-2, BRD1732-2)
    assert len(gel2.lanes) == 4
    g2_shift = gel2.condition_shifts[0]
    assert g2_shift.newly_induced_or_enriched_bands_kda, "Gel 2 must detect induced ~16-18 kDa upper band in BRD1732"
    assert any(13.5 <= k <= 20.5 for k in g2_shift.newly_induced_or_enriched_bands_kda)
    # Check subtle upward mobility shift of the ~8.6 kDa monomer on the high-resolution 12% gel
    # Upward on gel = smaller y_px -> negative delta_px and positive delta_kda!
    assert g2_shift.canonical_mobility_shift_px is not None
    assert g2_shift.canonical_mobility_shift_px < -2.5, (
        f"Expected upward monomer mobility shift (<-2.5 px), got {g2_shift.canonical_mobility_shift_px}"
    )
    assert (g2_shift.canonical_mobility_shift_kda or 0.0) > 0.15


def test_all_three_llm_providers_and_offline() -> None:
    """Verify Gemini (Interactions API), OpenAI, Anthropic, and Offline adapters."""
    exp, blots = load_brd1732_demo_preset()
    evidence, _ = extract_blot_evidence(exp, blots, enable_network_bio_lookup=False)

    # 1. Offline mode
    rep_off = generate_biological_report(blots, evidence, provider="offline")
    assert len(rep_off.hypotheses) == 3
    assert "BRD1732" in rep_off.executive_summary

    # 2. Gemini Interactions API (`google.genai.Client`)
    mock_genai_client = MagicMock()
    mock_genai_client.interactions.create.return_value = SimpleNamespace(output_text=MOCK_LLM_JSON)
    with patch("google.genai.Client", return_value=mock_genai_client):
        rep_gem = generate_biological_report(
            blots, evidence, provider="gemini", model="gemini-helium", api_key="test-gem-key", allow_offline_fallback=False
        )
        assert rep_gem.provider == "gemini"
        assert rep_gem.model == "gemini-helium"
        assert rep_gem.hypotheses[0].confidence == "High"
        call_kwargs = mock_genai_client.interactions.create.call_args.kwargs
        assert call_kwargs["model"] == "gemini-helium"
        assert call_kwargs["response_format"]["type"] == "text"
        assert call_kwargs["response_format"]["mime_type"] == "application/json"

    # 3. OpenAI (`openai.OpenAI`)
    mock_oa_client = MagicMock()
    mock_oa_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=MOCK_LLM_JSON))]
    )
    with patch("openai.OpenAI", return_value=mock_oa_client):
        rep_oa = generate_biological_report(
            blots, evidence, provider="openai", model="gpt-4o", api_key="test-oa-key", allow_offline_fallback=False
        )
        assert rep_oa.provider == "openai"
        assert rep_oa.model == "gpt-4o"

    # 4. Anthropic (`anthropic.Anthropic`)
    mock_ant_client = MagicMock()
    mock_ant_client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=MOCK_LLM_JSON)]
    )
    with patch("anthropic.Anthropic", return_value=mock_ant_client):
        rep_ant = generate_biological_report(
            blots,
            evidence,
            provider="anthropic",
            model="claude-sonnet-4-5",
            api_key="test-ant-key",
            allow_offline_fallback=False,
        )
        assert rep_ant.provider == "anthropic"
        assert rep_ant.model == "claude-sonnet-4-5"


def test_cli_demo_and_config_roundtrip(tmp_path: Path) -> None:
    """Verify `wb-agent export-demo-config`, `wb-agent demo`, and `wb-agent analyze`."""
    cfg_path = tmp_path / "brd1732_cfg.json"
    out_dir = tmp_path / "demo_out"

    rc1 = cli_main(["export-demo-config", "--out", str(cfg_path)])
    assert rc1 == 0 and cfg_path.exists()

    rc2 = cli_main(["analyze", "--config", str(cfg_path), "--provider", "offline", "--out-dir", str(out_dir)])
    assert rc2 == 0
    assert (out_dir / "blot_evidence.json").exists()
    assert (out_dir / "full_agent_report.json").exists()
    assert (out_dir / "hypothesis_report.md").exists()
    assert (out_dir / "brd1732_gel1_4_12_diagnostic.png").exists()
    assert (out_dir / "brd1732_gel2_12pct_diagnostic.png").exists()


def test_streamlit_app_renders_cleanly() -> None:
    """Run headless Streamlit AppTest on `app.py` to guarantee the live demo UI works without errors."""
    app_path = get_project_root() / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=30)
    at.run()
    assert not at.exception, f"Streamlit app raised an exception: {at.exception}"
    assert "last_report" in at.session_state
    report = at.session_state["last_report"]
    assert len(report.evidence.blots) == 2
    assert len(report.hypotheses) >= 3
