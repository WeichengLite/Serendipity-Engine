"""Google-Cloud / Vertex-AI Styled Web Console for Serendipity Engine v3.0 (`wb-shift-agent`).

Capabilities:
1. Deep Gel & Western Blot Forensics (#0–#42):
   - Mathematical Centroid-vs-Thickening Symmetry Test (Li et al., Nature Chemical Biology BRD1732 paradigm)
   - 24-Lane Stereoisomer SAR (BRD vs BRD-E/D) & Genetic Knockout (UBE2L3 E2-KO) Specificity Filters
   - Reverse Lipidation Shifts (LC3-II), PROTAC Hook Curves, Poly-Ladders, Stacking Aggregates & 2D Artifact Forensics
2. General Multi-Assay Serendipity Discovery (#37–#50):
   - Untargeted LC-MS Metabolomics/Proteomics Outliers, Active 'Negative-Control' Ribozyme/RNAi Assays,
     and Rare High-Effect Single-Cell Micro-Clusters (+ Custom CSV Upload!)
3. 51-Case Historical Serendipity Memory Bank (#0–#50):
   - Automated Precedent Matching + Interactive Searchable 51-Landmark Atlas
"""

from __future__ import annotations

import html
import io
import re
import tempfile
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

from wb_shift_agent.cli import format_markdown_report
from wb_shift_agent.pipeline import run_wb_agent_pipeline
from wb_shift_agent.precedents import HISTORICAL_SERENDIPITY_BANK, search_precedents
from wb_shift_agent.presets import (
    DEMO_PRESET_CATALOG,
    MULTI_ASSAY_PRESET_CATALOG,
    get_project_root,
    load_demo_preset_by_id,
    load_multi_assay_preset_by_id,
)
from wb_shift_agent.reasoning import (
    PROVIDER_MODEL_CHOICES,
    ProviderName,
    resolve_api_key,
)
from wb_shift_agent.schemas import (
    BlotInput,
    ExperimentContext,
    LadderMarker,
    LaneSpec,
    MultiAssayDataset,
    MultiAssayRecord,
    TechnicalProtocol,
)

st.set_page_config(
    page_title="Serendipity Engine v3.0 | General Life-Science Discovery Console",
    page_icon="✨",
    layout="wide",
)

# ---------------- Google Cloud / Vertex AI Console Styles ----------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Roboto+Mono:wght@500&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        color: #202124;
    }
    .block-container {
        padding-top: 1.05rem;
        padding-bottom: 2.8rem;
        max-width: 1380px;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #DADCE0;
    }
    .gcp-hero {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 12px;
        padding: 1.12rem 1.45rem 1.05rem 1.45rem;
        margin-bottom: 1.0rem;
        box-shadow: 0 1px 3px rgba(60, 64, 67, 0.08);
        position: relative;
        overflow: hidden;
    }
    .gcp-hero::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 4px;
        background: linear-gradient(90deg, #4285F4 0%, #4285F4 35%, #EA4335 35%, #EA4335 58%, #FBBC05 58%, #FBBC05 78%, #34A853 78%, #34A853 100%);
    }
    .gcp-breadcrumb {
        font-size: 0.71rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #5F6368;
        margin-bottom: 0.26rem;
    }
    .gcp-title-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.6rem;
    }
    .gcp-title {
        font-size: 1.50rem;
        font-weight: 700;
        color: #202124;
        margin: 0;
        letter-spacing: -0.015em;
    }
    .gcp-subtitle {
        font-size: 0.90rem;
        color: #5F6368;
        margin-top: 0.22rem;
        margin-bottom: 0;
    }
    .gcp-pill {
        display: inline-flex;
        align-items: center;
        padding: 0.20rem 0.65rem;
        border-radius: 999px;
        font-size: 0.73rem;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .pill-blue   { background: #E8F0FE; color: #1967D2; border: 1px solid #D2E3FC; }
    .pill-purple { background: #F3E8FD; color: #8430CE; border: 1px solid #E9D2FD; }
    .pill-green  { background: #E6F4EA; color: #137333; border: 1px solid #CEEAD6; }
    .pill-amber  { background: #FEF7E0; color: #B06000; border: 1px solid #FEEFC3; }
    .pill-red    { background: #FCE8E6; color: #C5221F; border: 1px solid #FAD2CF; }
    .pill-gray   { background: #F1F3F4; color: #3C4043; border: 1px solid #DADCE0; }

    .kw-mark {
        background: #E8F0FE;
        color: #174EA6;
        font-weight: 600;
        padding: 0.05rem 0.34rem;
        border-radius: 5px;
        font-size: 0.92em;
    }
    .kw-num {
        font-family: 'Roboto Mono', monospace;
        background: #F1F3F4;
        color: #202124;
        font-weight: 600;
        padding: 0.04rem 0.32rem;
        border-radius: 5px;
        font-size: 0.88em;
        border: 1px solid #E0E2E5;
    }
    .kw-warn {
        background: #FCE8E6;
        color: #B31412;
        font-weight: 600;
        padding: 0.05rem 0.34rem;
        border-radius: 5px;
        font-size: 0.92em;
    }
    .gcp-kpi {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 10px;
        padding: 0.88rem 1.05rem;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.06);
        height: 100%;
    }
    .gcp-kpi-label {
        font-size: 0.70rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #5F6368;
        margin-bottom: 0.28rem;
    }
    .gcp-kpi-val {
        font-size: 1.62rem;
        font-weight: 700;
        color: #202124;
        line-height: 1.2;
        margin-bottom: 0.35rem;
    }
    .gcp-card {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 10px;
        padding: 1.0rem 1.2rem;
        margin-bottom: 0.82rem;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.05);
    }
    .gcp-card-bio  { border-left: 4px solid #1A73E8; }
    .gcp-card-art  { border-left: 4px solid #D93025; background: #FFFDFD; }
    .gcp-card-amb  { border-left: 4px solid #F9AB00; }
    .gcp-card-prec { border-left: 4px solid #9334E6; }
    .gcp-card-hypo { border-top: 3px solid #1A73E8; }
    .gcp-section-tag {
        font-size: 0.69rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #5F6368;
        margin-right: 0.42rem;
    }
    .gcp-row-line {
        font-size: 0.91rem;
        line-height: 1.56;
        color: #3C4043;
        margin: 0.35rem 0;
    }
    .metric-chip {
        display: inline-block;
        font-family: 'Roboto Mono', monospace;
        font-size: 0.75rem;
        background: #F8F9FA;
        color: #3C4043;
        border: 1px solid #DADCE0;
        border-radius: 6px;
        padding: 0.15rem 0.48rem;
        margin: 0.13rem 0.24rem 0.13rem 0;
    }
    .score-track {
        display: inline-block;
        width: 68px;
        height: 7px;
        background: #E8EAED;
        border-radius: 99px;
        overflow: hidden;
        vertical-align: middle;
        margin-left: 0.32rem;
    }
    .score-fill-blue   { height: 100%; background: #1A73E8; border-radius: 99px; }
    .score-fill-purple { height: 100%; background: #9334E6; border-radius: 99px; }
    .score-fill-red    { height: 100%; background: #D93025; border-radius: 99px; }
    .exp-step {
        background: #F8F9FA;
        border: 1px solid #E8EAED;
        border-radius: 8px;
        padding: 0.50rem 0.76rem;
        margin-bottom: 0.40rem;
        font-size: 0.87rem;
        line-height: 1.46;
        color: #202124;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

_BIO_KEYWORDS = (
    "Centroid-vs-Thickening",
    "centroid",
    "stereospecific",
    "Hook Effect",
    "covalent",
    "dimerization",
    "dimer",
    "di-Ubiquitin",
    "Ubiquitin",
    "UBE2L3",
    "RNF19A",
    "RNF19B",
    "monomer",
    "adduct",
    "mobility shift",
    "lipidation",
    "LC3-II",
    "stacking",
    "aggregate",
    "poly-conjugate",
    "ladder",
    "cleavage",
    "proteolytic",
    "proteasome",
    "molecular glue",
    "neomorphic",
    "R-2-Hydroxyglutarate",
    "ribozyme",
    "Ionocytes",
    "CFTR",
    "DUB",
    "USP2core",
    "LC-MS",
    "Phos-tag",
    "NanoBRET",
    "PROTAC",
    "GAPDH",
    "Beta-Actin",
)

_ARTIFACT_KEYWORDS = (
    "ECL",
    "burnout",
    "hollow",
    "ghost band",
    "air bubble",
    "air-bubble",
    "gel smiling",
    "smiling",
    "overloading",
    "artifact",
)


def _highlight_text(raw: str, extra_terms: Optional[list[str]] = None) -> str:
    if not raw:
        return ""
    cleaned = raw.replace("**", "").replace("`", "")
    escaped = html.escape(cleaned)

    escaped = re.sub(
        r"([~+\-±]?\d+(?:\.\d+)?\s*(?:kDa|Da|px|µM|nM|mM|×|x|%|°C|h\b))",
        r'<span class="kw-num">\1</span>',
        escaped,
    )
    for term in _ARTIFACT_KEYWORDS:
        escaped = re.sub(
            rf"(?<![>\w])({re.escape(html.escape(term))})(?![<\w])",
            r'<span class="kw-warn">\1</span>',
            escaped,
            flags=re.IGNORECASE,
        )

    terms = list(_BIO_KEYWORDS) + [t for t in (extra_terms or []) if t and len(t) >= 3]
    seen_lower: set[str] = set()
    unique_terms: list[str] = []
    for t in sorted(terms, key=len, reverse=True):
        if t.lower() not in seen_lower:
            seen_lower.add(t.lower())
            unique_terms.append(t)

    for term in unique_terms:
        esc_t = re.escape(html.escape(term))
        escaped = re.sub(
            rf"(?<![>\w/])({esc_t})(?![<\w\-])",
            r'<span class="kw-mark">\1</span>',
            escaped,
        )
    return escaped


def _humanize_key(k: str) -> str:
    return k.replace("_", " ").strip().title()


# ---------------- Sidebar: Google Cloud Navigation Drawer ----------------
with st.sidebar:
    st.markdown('<div class="gcp-breadcrumb" style="margin-top:0.15rem;">SERENDIPITY CONSOLE v3.0</div>', unsafe_allow_html=True)
    workflow_mode = st.radio(
        "Discovery Modality",
        options=[
            "✨ 1. Gel & Blot Benchmarks (4 Cases)",
            "🌐 2. Multi-Assay Benchmarks (LC-MS / RNA / scRNA)",
            "📤 3. Upload Custom Western Blots",
            "📊 4. Upload Custom Multi-Assay CSV",
        ],
        index=0,
    )

    selected_preset_id = "brd1732"
    if workflow_mode.startswith("✨"):
        preset_labels = list(DEMO_PRESET_CATALOG.values())
        preset_keys = list(DEMO_PRESET_CATALOG.keys())
        chosen_lbl = st.selectbox("Select Gel/Blot Benchmark", preset_labels, index=0)
        selected_preset_id = preset_keys[preset_labels.index(chosen_lbl)]
    elif workflow_mode.startswith("🌐"):
        ma_labels = list(MULTI_ASSAY_PRESET_CATALOG.values())
        ma_keys = list(MULTI_ASSAY_PRESET_CATALOG.keys())
        chosen_ma = st.selectbox("Select Multi-Assay Benchmark", ma_labels, index=0)
        selected_preset_id = ma_keys[ma_labels.index(chosen_ma)]

    st.divider()
    st.markdown('<div class="gcp-breadcrumb">VERTEX / MULTIMODAL AI</div>', unsafe_allow_html=True)
    provider_label_map: dict[str, ProviderName] = {
        "Google Gemini (Interactions API)": "gemini",
        "OpenAI (GPT-4o / GPT-4.1)": "openai",
        "Anthropic (Claude Sonnet / Opus)": "anthropic",
        "Built-In Deterministic Engine (No Key)": "offline",
    }
    selected_provider_label = st.selectbox("Reasoning Provider", list(provider_label_map.keys()), index=0)
    provider: ProviderName = provider_label_map[selected_provider_label]

    preset_models = PROVIDER_MODEL_CHOICES[provider]
    selected_model = st.selectbox("Model ID", preset_models, index=0)
    custom_model = st.text_input("Custom Model Override (optional)", value="")
    active_model = custom_model.strip() or selected_model

    api_key_input = ""
    if provider != "offline":
        env_key = resolve_api_key(provider)
        api_key_input = st.text_input(
            f"{provider.capitalize()} API Key",
            type="password",
            placeholder="Auto-falls back offline if blank",
        )
        if api_key_input.strip() or env_key:
            st.success(f"Connected: `{provider}` • `{active_model}`")
        else:
            st.caption("ℹ️ Running **instant local CV + 51-Precedent Serendipity Engine**.")

    enable_bio_lookup = st.checkbox("Enrich with live UniProtKB & PubMed", value=False)


# ---------------- Top Google Cloud Console Hero Banner ----------------
st.markdown(
    f"""
    <div class="gcp-hero">
        <div class="gcp-breadcrumb">LIFE-SCIENCE DISCOVERY CLOUD &nbsp;/&nbsp; GEL &amp; MULTI-ASSAY FORENSICS &nbsp;/&nbsp; SERENDIPITY ENGINE v3.0</div>
        <div class="gcp-title-row">
            <div>
                <h1 class="gcp-title">✨ General Life-Science Serendipity Engine</h1>
                <p class="gcp-subtitle">Prove <b>true centroid shifts vs. thickening</b>, quarantine <b>artifacts</b>, match against <b>51 landmark discoveries</b>, and generate <b>testable hypotheses</b>.</p>
            </div>
            <div>
                <span class="gcp-pill pill-blue">51-Case Precedent Bank</span>
                <span class="gcp-pill pill-purple">{html.escape(provider.upper())} &bull; {html.escape(active_model)}</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def _parse_optional_floats(csv_str: str) -> list[Optional[float]]:
    if not csv_str.strip():
        return []
    vals: list[Optional[float]] = []
    for tok in csv_str.split(","):
        tok = tok.strip()
        if not tok or tok.lower() in ("none", "na", "-"):
            vals.append(None)
        else:
            try:
                vals.append(float(tok))
            except ValueError:
                vals.append(None)
    return vals


def _parse_lanes_csv(lanes_text: str, doses_text: str = "", times_text: str = "", dose_unit: str = "µM") -> list[LaneSpec]:
    raw_items = [tok.strip() for tok in lanes_text.split(",") if tok.strip()]
    doses = _parse_optional_floats(doses_text)
    times = _parse_optional_floats(times_text)
    specs: list[LaneSpec] = []
    for idx, item in enumerate(raw_items):
        lower = item.lower()
        d_val = doses[idx] if idx < len(doses) else None
        t_val = times[idx] if idx < len(times) else None
        is_ctrl = any(k in lower for k in ("ctrl", "control", "dmso", "untreated", "veh", "○", "0 µm", "0h")) or (
            d_val == 0.0
        )
        cond = "Control" if is_ctrl else item.split("-")[0].split("(")[0].strip()
        specs.append(
            LaneSpec(
                index=idx,
                label=item,
                condition=cond,
                is_control=is_ctrl,
                perturbation_role="vehicle_control" if is_ctrl else "active_perturbation",
                replicate_id=f"rep{(idx // 2) + 1}",
                dose_value=d_val,
                dose_unit=dose_unit,
                time_hours=t_val,
            )
        )
    return specs


def _parse_ladder_text(ladder_text: str) -> list[LadderMarker]:
    markers: list[LadderMarker] = []
    for part in ladder_text.split(","):
        part = part.strip()
        if ":" in part:
            k_str, y_str = part.split(":", 1)
            try:
                markers.append(LadderMarker(kda=float(k_str.strip()), y_norm=float(y_str.strip())))
            except ValueError:
                continue
    return markers


MECH_CLASSES = [
    "unknown_or_novel_small_molecule",
    "degrader_or_protac_or_molecular_glue",
    "enzyme_or_kinase_inhibitor",
    "dub_or_protease_or_phosphatase_inhibitor",
    "genetic_knockdown_or_knockout",
    "activator_or_stressor",
]

blots: list[BlotInput] = []
multi_assay_ds: Optional[MultiAssayDataset] = None
should_run = False

# ---------------- Input Configuration Across All 4 Modes ----------------
if workflow_mode.startswith("✨") or workflow_mode.startswith("🌐"):
    if workflow_mode.startswith("✨"):
        default_exp, blots = load_demo_preset_by_id(selected_preset_id)
    else:
        default_exp, multi_assay_ds = load_multi_assay_preset_by_id(selected_preset_id)

    c_cfg, c_btn = st.columns([3.4, 1.2])
    with c_cfg:
        with st.expander(f"📋 Experiment Context & Expected Baseline ({default_exp.perturbation_name} • {default_exp.cell_line})", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                sci_q = st.text_area("Scientific Question", value=default_exp.scientific_question, height=72, key=f"sq_{selected_preset_id}")
                cell_line = st.text_input("Biological System", value=default_exp.cell_line, key=f"cl_{selected_preset_id}")
                exp_out = st.text_input("Textbook Expectation", value=default_exp.expected_textbook_outcome, key=f"eo_{selected_preset_id}")
            with c2:
                pert_name = st.text_input("Perturbation", value=default_exp.perturbation_name, key=f"pn_{selected_preset_id}")
                mech_idx = MECH_CLASSES.index(default_exp.perturbation_mechanism_class) if default_exp.perturbation_mechanism_class in MECH_CLASSES else 0
                mech_cls = st.selectbox("Mechanism Class", MECH_CLASSES, index=mech_idx, key=f"mc_{selected_preset_id}")
                disease = st.text_input("Target Disease", value=default_exp.targeted_disease, key=f"ds_{selected_preset_id}")

            experiment = ExperimentContext(
                scientific_question=sci_q,
                cell_line=cell_line,
                cell_line_background=default_exp.cell_line_background,
                perturbation_name=pert_name,
                perturbation_mechanism_class=mech_cls,
                perturbation_details=default_exp.perturbation_details,
                expected_textbook_outcome=exp_out,
                targeted_disease=disease,
                additional_notes=default_exp.additional_notes,
            )
    with c_btn:
        run_clicked = st.button("✨ Discover Serendipity", type="primary", use_container_width=True)

    run_key = f"preset_{selected_preset_id}"
    should_run = run_clicked or ("last_report" not in st.session_state) or (st.session_state.get("last_preset_key") != run_key)

elif workflow_mode.startswith("📤"):
    st.markdown("##### 1. Biological Context & Baseline Expectation")
    c1, c2 = st.columns(2)
    with c1:
        sci_q = st.text_area("Scientific Question", value="What unexpected protein patterns, true centroid shifts, or paradoxes emerge?", height=70)
        cell_line = st.text_input("Cell Line / Model", value="HEK293T")
        exp_out = st.text_input("Textbook Expectation", value="Fixed band centroid with monotonic abundance scaling")
    with c2:
        pert_name = st.text_input("Perturbation Name", value="Compound-X")
        mech_cls = st.selectbox("Perturbation Mechanism Class", MECH_CLASSES, index=0)
        disease = st.text_input("Targeted Disease / Pathway", value="Oncology / Proteostasis")

    experiment = ExperimentContext(
        scientific_question=sci_q,
        cell_line=cell_line,
        perturbation_name=pert_name,
        perturbation_mechanism_class=mech_cls,
        expected_textbook_outcome=exp_out,
        targeted_disease=disease,
    )

    n_blots = int(st.number_input("Number of Western Blots", min_value=1, max_value=4, value=2))
    tmp_dir = Path(tempfile.gettempdir()) / "wb_shift_agent_uploads"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    cols = st.columns(min(2, n_blots))
    all_uploaded = True
    for idx in range(n_blots):
        with cols[idx % len(cols)]:
            st.markdown(f"**Blot #{idx + 1}**")
            up_file = st.file_uploader(f"Blot Image #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"up_{idx}")
            lc_file = st.file_uploader(f"Optional Loading Control #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"lc_{idx}")
            b_title = st.text_input("Panel Title", value=f"Blot {idx + 1}", key=f"title_{idx}")
            t_prot = st.text_input("Target Protein", value="Ubiquitin", key=f"prot_{idx}")
            canon_mw = st.number_input("Canonical MW (kDa)", min_value=1.0, max_value=1000.0, value=8.6, key=f"mw_{idx}")
            gel_t = st.text_input("Gel % & Buffer", value="12% Bis-Tris", key=f"gel_{idx}")
            lanes_str = st.text_input("Lanes (comma-separated)", value="Ctrl, Compound-X", key=f"lanes_{idx}")
            doses_str = st.text_input("Optional Doses (`0, 0.1, 1, 10`)", value="", key=f"doses_{idx}")
            ladder_str = st.text_input("Ladder (`kDa:y_norm`)", value="25:0.05, 15:0.42, 10:0.76", key=f"lad_{idx}")
            if up_file is None:
                all_uploaded = False
            else:
                img_dest = tmp_dir / f"custom_blot_{idx}_{up_file.name}"
                img_dest.write_bytes(up_file.getvalue())
                lc_dest_str = None
                if lc_file is not None:
                    lc_dest = tmp_dir / f"custom_lc_{idx}_{lc_file.name}"
                    lc_dest.write_bytes(lc_file.getvalue())
                    lc_dest_str = str(lc_dest)
                blots.append(
                    BlotInput(
                        blot_id=f"custom_blot_{idx + 1}",
                        title=b_title,
                        image_path=str(img_dest),
                        loading_control_name="Loading Control" if lc_dest_str else None,
                        loading_control_image_path=lc_dest_str,
                        target_protein=t_prot,
                        expected_canonical_kda=float(canon_mw),
                        lanes=_parse_lanes_csv(lanes_str, doses_str),
                        ladder_markers=_parse_ladder_text(ladder_str),
                        protocol=TechnicalProtocol(gel_type=gel_t, primary_antibody=f"Anti-{t_prot}"),
                    )
                )
    run_key = "custom_blot"
    should_run = st.button("✨ Run Serendipity Discovery", type="primary", disabled=not all_uploaded, use_container_width=True) and all_uploaded

else:
    st.markdown("##### Upload or Edit Multi-Assay CSV (`feature_or_sample_id, value, fold_change, group_or_role, cell_fraction, pathway_signal_share, x_numeric`)")
    c1, c2 = st.columns(2)
    with c1:
        ma_mod = st.selectbox(
            "Assay Modality",
            [
                "lcms_metabolomics_or_proteomics",
                "negative_control_or_ribozyme_rnai_assay",
                "single_cell_subpopulation_atlas",
                "dose_or_time_signaling_curve",
            ],
        )
        pert_name = st.text_input("Perturbation / Genotype", value="Custom Perturbation")
    with c2:
        ds_title = st.text_input("Dataset Title", value="Custom Multi-Assay Screen")
        cell_line = st.text_input("Biological System", value="Primary Cells / Cancer Line")

    sample_csv = "feature_or_sample_id,value,fold_change,group_or_role\nCitrate,1.0,1.0,perturbed\nMystery_Adduct_Peak,94.5,94.5,perturbed\nSuccinate,0.96,0.96,perturbed"
    csv_file = st.file_uploader("Optional CSV File", type=["csv"])
    csv_text = csv_file.getvalue().decode("utf-8") if csv_file is not None else st.text_area("CSV Data", value=sample_csv, height=130)
    df_ma = pd.read_csv(io.StringIO(csv_text))
    recs = []
    for _, row in df_ma.iterrows():
        recs.append(
            MultiAssayRecord(
                feature_or_sample_id=str(row.get("feature_or_sample_id", "Item")),
                value=float(row.get("value", 1.0)),
                fold_change=float(row["fold_change"]) if "fold_change" in row and pd.notna(row["fold_change"]) else None,
                group_or_role=str(row.get("group_or_role", "perturbed")),
                cell_fraction=float(row["cell_fraction"]) if "cell_fraction" in row and pd.notna(row["cell_fraction"]) else None,
                pathway_signal_share=float(row["pathway_signal_share"]) if "pathway_signal_share" in row and pd.notna(row["pathway_signal_share"]) else None,
                x_numeric=float(row["x_numeric"]) if "x_numeric" in row and pd.notna(row["x_numeric"]) else None,
            )
        )
    experiment = ExperimentContext(
        scientific_question=f"What serendipitous outliers appear in {ds_title}?",
        cell_line=cell_line,
        perturbation_name=pert_name,
    )
    multi_assay_ds = MultiAssayDataset(dataset_id="custom_ma", title=ds_title, assay_modality=ma_mod, records=recs)
    run_key = "custom_ma"
    should_run = st.button("✨ Discover Multi-Assay Serendipity", type="primary", use_container_width=True)


# ---------------- Execute v3.0 Pipeline ----------------
if should_run and (blots or multi_assay_ds is not None):
    with st.spinner("Running v3.0 Centroid-vs-Thickening forensics, 51-Precedent matching, and hypothesis synthesis..."):
        report, figs = run_wb_agent_pipeline(
            experiment=experiment,
            blots=blots,
            multi_assay_dataset=multi_assay_ds,
            provider=provider,
            model=active_model,
            api_key=api_key_input or None,
            enable_network_bio_lookup=enable_bio_lookup,
            allow_offline_fallback=True,
        )
        st.session_state["last_report"] = report
        st.session_state["last_figs"] = figs
        st.session_state["last_preset_key"] = run_key


# ---------------- Render Google-Cloud Styled v3.0 Console ----------------
if "last_report" in st.session_state:
    report = st.session_state["last_report"]
    figs = st.session_state["last_figs"]
    ev = report.evidence
    exp_ctx = ev.experiment
    dyn_terms = [exp_ctx.perturbation_name] + [b.target_protein for b in ev.blots]

    bio_anoms = [p for p in ev.unusual_patterns if p.verdict == "unexpected_biology"]
    art_anoms = [p for p in ev.unusual_patterns if p.verdict == "technical_artifact"]
    exp_viol = ev.expectation_check.expectation_violated if ev.expectation_check else False

    # 1. Four Google Cloud Metric Scorecards
    k1, k2, k3, k4 = st.columns(4)
    s_score = ev.overall_biological_surprise_score
    k1.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Serendipity Index</div>
        <div class="gcp-kpi-val">{s_score:.2f} <span style="font-size:0.95rem;color:#5F6368;font-weight:500;">/ 1.00</span></div>
        <span class="gcp-pill {'pill-blue' if s_score >= 0.7 else 'pill-gray'}">{'HIGH SERENDIPITY' if s_score >= 0.7 else 'MODERATE'}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    k2.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Biological Discoveries</div>
        <div class="gcp-kpi-val">{len(bio_anoms)}</div>
        <span class="gcp-pill pill-purple">{len(ev.matched_precedents)} HISTORICAL MATCHES</span>
        </div>""",
        unsafe_allow_html=True,
    )
    k3.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Quarantined Noise</div>
        <div class="gcp-kpi-val">{len(art_anoms)}</div>
        <span class="gcp-pill {'pill-green' if len(art_anoms) == 0 else 'pill-red'}">{'CLEAN SIGNAL' if len(art_anoms) == 0 else 'ARTIFACTS ISOLATED'}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    k4.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Textbook Model Check</div>
        <div class="gcp-kpi-val">{'⚡ Diverged' if exp_viol else '✓ Aligned'}</div>
        <span class="gcp-pill {'pill-amber' if exp_viol else 'pill-green'}">{'NEW MECHANISM CLUE' if exp_viol else 'FITS TEXTBOOK'}</span>
        </div>""",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.70rem;'></div>", unsafe_allow_html=True)

    # 2. Catchwords + TL;DR Banner
    subtype_chips = []
    for p in ev.unusual_patterns[:6]:
        short_lbl = p.pattern_subtype.replace("_", " ").title()
        cls_p = "pill-blue" if p.verdict == "unexpected_biology" else ("pill-red" if p.verdict == "technical_artifact" else "pill-amber")
        icon_p = "✦" if p.verdict == "unexpected_biology" else ("⚠" if p.verdict == "technical_artifact" else "?")
        subtype_chips.append(f'<span class="gcp-pill {cls_p}" style="margin-right:0.35rem;margin-bottom:0.3rem;">{icon_p} {html.escape(short_lbl)}</span>')

    st.markdown(
        f"""<div class="gcp-card">
        <div style="margin-bottom:0.45rem;"><span class="gcp-section-tag">KEY CATCHWORDS</span> {"".join(subtype_chips)}</div>
        <div class="gcp-row-line" style="font-size:0.95rem;"><span class="gcp-section-tag">TL;DR</span> {_highlight_text(report.executive_summary, dyn_terms)}</div>
        </div>""",
        unsafe_allow_html=True,
    )

    # 3. Six Google-Cloud Tabs
    tab_anom, tab_hypo, tab_prec, tab_cv, tab_qc, tab_export = st.tabs(
        [
            f"✨ 1. Serendipity Signals ({len(ev.unusual_patterns)})",
            f"💡 2. Hypotheses & Wet-Lab Tests ({len(report.hypotheses)})",
            f"📚 3. Precedents & 51-Case Atlas ({len(ev.matched_precedents)} Matched)",
            "🔬 4. Vision, Centroids & Plots",
            "🛡️ 5. Artifact Forensics & QC",
            "📦 6. JSON & Report Export",
        ]
    )

    # ---- TAB 1: Serendipity Signals ----
    with tab_anom:
        if ev.expectation_check is not None:
            ec = ev.expectation_check
            c_ex1, c_ex2 = st.columns(2)
            c_ex1.markdown(
                f"""<div class="gcp-card" style="height:100%;">
                <div class="gcp-section-tag">📖 EXPECTED TEXTBOOK OUTCOME</div>
                <div class="gcp-row-line">{_highlight_text(ec.baseline_expectation, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            c_ex2.markdown(
                f"""<div class="gcp-card" style="border-left:4px solid {'#F9AB00' if ec.expectation_violated else '#1E8E3E'};height:100%;">
                <div class="gcp-section-tag">⚡ OBSERVED EXPERIMENTAL REALITY</div>
                <div class="gcp-row-line">{_highlight_text(ec.surprise_headline, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )

        for p in ev.unusual_patterns:
            is_bio = p.verdict == "unexpected_biology"
            is_art = p.verdict == "technical_artifact"
            card_mod = "gcp-card-bio" if is_bio else ("gcp-card-art" if is_art else "gcp-card-amb")
            pill_cls = "pill-blue" if is_bio else ("pill-red" if is_art else "pill-amber")
            pill_txt = "✨ SERENDIPITY SIGNAL" if is_bio else ("🛠️ QUARANTINED ARTIFACT" if is_art else "🔍 NEEDS CONTROL")
            bar_cls = "score-fill-blue" if not is_art else "score-fill-red"
            pct = int(round(p.surprise_score * 100))

            q_chips = "".join(
                f'<span class="metric-chip"><b>{html.escape(_humanize_key(str(mk)))}:</b> {html.escape(str(mv))}</span>'
                for mk, mv in p.quantitative_evidence.items()
            )
            lanes_txt = html.escape(", ".join(p.affected_lanes[:8]) + ("…" if len(p.affected_lanes) > 8 else "") if p.affected_lanes else "Cross-sample")
            blots_txt = html.escape(", ".join(p.affected_blots) if p.affected_blots else "Dataset")

            st.markdown(
                f"""<div class="gcp-card {card_mod}">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.4rem;">
                    <div>
                        <span class="gcp-pill {pill_cls}">{pill_txt}</span>
                        <span class="gcp-pill pill-gray" style="margin-left:0.3rem;">{html.escape(_humanize_key(p.taxonomy_class))}</span>
                    </div>
                    <div style="font-size:0.78rem;font-weight:600;color:#5F6368;">
                        SIGNAL STRENGTH <b>{pct}%</b>
                        <span class="score-track"><span class="{bar_cls}" style="width:{pct}%;display:block;"></span></span>
                    </div>
                </div>
                <h4 style="margin:0.52rem 0 0.35rem 0;font-size:1.04rem;color:#202124;">{html.escape(p.title)}</h4>
                <div style="margin-bottom:0.42rem;">
                    <span class="metric-chip"><b>Source:</b> {blots_txt}</span>
                    <span class="metric-chip"><b>Samples/Lanes:</b> {lanes_txt}</span>
                    {q_chips}
                </div>
                <div class="gcp-row-line"><span class="gcp-section-tag">WHY IT MATTERS</span> {_highlight_text(p.mechanistic_or_technical_interpretation, dyn_terms)}</div>
                <div class="gcp-row-line" style="margin-bottom:0;"><span class="gcp-section-tag" style="color:#1967D2;">FASTEST CHECK</span> {_highlight_text(p.recommended_verification, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )

    # ---- TAB 2: Hypotheses & Wet-Lab Tests ----
    with tab_hypo:
        for h in report.hypotheses:
            c_pill = "pill-green" if h.confidence == "High" else ("pill-amber" if h.confidence == "Medium" else "pill-blue")
            prec_badge = (
                f'<span class="gcp-pill pill-purple" style="margin-left:0.35rem;">📚 {html.escape(h.historical_precedent_anchor)}</span>'
                if h.historical_precedent_anchor
                else ""
            )
            st.markdown(
                f"""<div class="gcp-card gcp-card-hypo">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.35rem;">
                    <div><span class="gcp-pill pill-blue">HYPOTHESIS #{h.rank}</span>{prec_badge}</div>
                    <span class="gcp-pill {c_pill}">{html.escape(h.confidence.upper())} CONFIDENCE</span>
                </div>
                <h4 style="margin:0.5rem 0 0.42rem 0;font-size:1.08rem;color:#202124;">{html.escape(h.title)}</h4>
                <div class="gcp-row-line"><span class="gcp-section-tag">PATTERN EXPLAINED</span> {_highlight_text(h.unusual_patterns_explained, dyn_terms)}</div>
                <div class="gcp-row-line"><span class="gcp-section-tag">MECHANISM</span> {_highlight_text(h.proposed_mechanism, dyn_terms)}</div>
                <div class="gcp-row-line"><span class="gcp-section-tag">ARTIFACT GUARD</span> {_highlight_text(h.technical_confounder_check, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            col_e, col_t = st.columns([1.0, 1.15])
            with col_e:
                ev_items_html = "".join(
                    f'<div class="exp-step">✓ {_highlight_text(ev_s, dyn_terms)}</div>'
                    for ev_s in h.supporting_evidence_across_blots
                )
                st.markdown(f'<div class="gcp-section-tag" style="margin-bottom:0.32rem;display:block;">SUPPORTING PROOF</div>{ev_items_html}', unsafe_allow_html=True)
            with col_t:
                steps_html = "".join(
                    f'<div class="exp-step"><span class="gcp-pill pill-blue" style="padding:0.08rem 0.45rem;margin-right:0.4rem;">TEST {i_ex}</span> {_highlight_text(ex, dyn_terms)}</div>'
                    for i_ex, ex in enumerate(h.decisive_next_experiments, 1)
                )
                st.markdown(f'<div class="gcp-section-tag" style="margin-bottom:0.32rem;display:block;color:#1967D2;">DECISIVE WET-LAB EXPERIMENTS</div>{steps_html}', unsafe_allow_html=True)

    # ---- TAB 3: Matched Historical Precedents & Searchable 51-Case Atlas ----
    with tab_prec:
        st.markdown("##### 🎯 Top Historical Serendipity Precedents Matched to Your Experiment")
        for prec in ev.matched_precedents:
            sim_pct = int(round(prec.similarity_score * 100))
            st.markdown(
                f"""<div class="gcp-card gcp-card-prec">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                    <div>
                        <span class="gcp-pill pill-purple">PRECEDENT #{prec.number}</span>
                        <span class="gcp-pill pill-gray" style="margin-left:0.3rem;">{html.escape(prec.modality)}</span>
                        <span class="gcp-pill pill-blue" style="margin-left:0.3rem;">{html.escape(prec.citation)}</span>
                    </div>
                    <div style="font-size:0.78rem;font-weight:600;color:#5F6368;">
                        ANALOGY MATCH <b>{sim_pct}%</b>
                        <span class="score-track"><span class="score-fill-purple" style="width:{sim_pct}%;display:block;"></span></span>
                    </div>
                </div>
                <h4 style="margin:0.48rem 0 0.32rem 0;font-size:1.03rem;">{html.escape(prec.title)}</h4>
                <div class="gcp-row-line"><span class="gcp-section-tag">WEIRD PATTERN</span> {_highlight_text(prec.weird_pattern_observed, dyn_terms)}</div>
                <div class="gcp-row-line"><span class="gcp-section-tag">WHY NOT NOISE</span> {_highlight_text(prec.why_not_noise, dyn_terms)}</div>
                <div class="gcp-row-line"><span class="gcp-section-tag">PARADIGM DISCOVERED</span> {_highlight_text(prec.breakthrough_paradigm, dyn_terms)}</div>
                <div class="gcp-row-line" style="margin-bottom:0;"><span class="gcp-section-tag" style="color:#8430CE;">HISTORICAL ASSAY</span> {_highlight_text(prec.decisive_historical_assay, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("##### 📖 Explore All 51 Published Life-Science Serendipity Landmarks (`#0–#50`)")
        f_col1, f_col2 = st.columns([1.6, 1.4])
        q_str = f_col1.text_input("Search by keyword (e.g., `ubiquitin`, `hook`, `covalent`, `ribozyme`, `cleavage`)", value="")
        fam_choices = ["All"] + sorted({p.family for p in HISTORICAL_SERENDIPITY_BANK})
        fam_sel = f_col2.selectbox("Filter by Anomaly Family", fam_choices, index=0)
        atlas_hits = search_precedents(query=q_str, family=fam_sel)
        atlas_df = pd.DataFrame(
            [
                {
                    "#": p.number,
                    "Discovery": p.title,
                    "Landmark Paper": p.citation,
                    "Family": p.family,
                    "Modality": p.modality,
                    "Weird Pattern Observed": p.weird_pattern_observed,
                    "Decisive Validation Assay": p.decisive_historical_assay,
                }
                for p in atlas_hits
            ]
        )
        st.dataframe(atlas_df, use_container_width=True, hide_index=True)

    # ---- TAB 4: Gel Vision, Centroid Symmetry & Multi-Assay Plots ----
    with tab_cv:
        if workflow_mode.startswith("✨") and selected_preset_id == "brd1732_natchembio_sar_ko":
            nc_fig = get_project_root() / "examples" / "brd1732_natchembio" / "full_figure_natchembio.jpg"
            if nc_fig.exists():
                with st.expander("🖼️ View Full Nature Chemical Biology Multi-Panel Figure (Li et al., Panels a–f)", expanded=True):
                    st.image(str(nc_fig), caption="Li et al., Nature Chemical Biology: Stereospecific & RNF19A/B–UBE2L3-dependent monoubiquitin centroid shift", width=860)

        if ev.blots:
            for b_analysis, fig in zip(ev.blots, figs[: len(ev.blots)]):
                st.markdown(
                    f"""<div class="gcp-card" style="padding-bottom:0.55rem;">
                    <span class="gcp-pill pill-blue">{html.escape(b_analysis.gel_type)}</span>
                    <h4 style="margin:0.38rem 0 0.2rem 0;">{html.escape(b_analysis.title)}</h4>
                    </div>""",
                    unsafe_allow_html=True,
                )
                st.pyplot(fig, use_container_width=True)

                shift_rows = []
                for s in b_analysis.condition_shifts:
                    shift_rows.append(
                        {
                            "Condition": s.condition,
                            "Role": s.perturbation_role,
                            "Fold-Change": f"{s.total_signal_fold_change:.2f}×",
                            "Upper/Canon Δ": f"{s.upper_ratio_delta:+.3f}" if s.upper_ratio_delta is not None else "0.000",
                            "Centroid Δpx": s.canonical_mobility_shift_px,
                            "Top Edge Δpx": s.top_edge_shift_px,
                            "Bottom Edge Δpx": s.bottom_edge_shift_px,
                            "Symmetry Ratio": s.centroid_vs_thickening_ratio,
                            "Centroid vs. Thickening Verdict": s.centroid_shift_symmetry_verdict,
                        }
                    )
                if shift_rows:
                    st.caption("**Centroid-vs-Thickening Symmetry & SAR/KO Summary Table:**")
                    st.dataframe(pd.DataFrame(shift_rows), use_container_width=True, hide_index=True)
                st.divider()

        if ev.multi_assay_dataset is not None and figs:
            st.pyplot(figs[-1], use_container_width=True)
            st.dataframe(pd.DataFrame([r.model_dump() for r in ev.multi_assay_dataset.records]), use_container_width=True, hide_index=True)

    # ---- TAB 5: Artifact Forensics & Protocol QC ----
    with tab_qc:
        c_q1, c_q2 = st.columns(2)
        c_q1.markdown(
            f"""<div class="gcp-card" style="height:100%;">
            <div class="gcp-section-tag">🔗 CROSS-CONDITION SYNTHESIS</div>
            <div class="gcp-row-line">{_highlight_text(report.cross_blot_synthesis, dyn_terms)}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        c_q2.markdown(
            f"""<div class="gcp-card" style="height:100%;">
            <div class="gcp-section-tag">🛡️ ARTIFACT & OVERLOADING VERDICT</div>
            <div class="gcp-row-line">{_highlight_text(report.artifact_vs_biology_judgment, dyn_terms)}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        all_flags = [("Cross-Blot", f) for f in ev.cross_blot_qc_flags] + [(b.title, f) for b in ev.blots for f in b.qc_flags]
        for scope_lbl, flag in all_flags:
            p_c = "pill-green" if flag.severity == "info" else ("pill-amber" if flag.severity == "warning" else "pill-red")
            st.markdown(
                f"""<div class="exp-step">
                <span class="gcp-pill {p_c}" style="margin-right:0.45rem;">{html.escape(scope_lbl)} &bull; {html.escape(_humanize_key(flag.category))}</span>
                {_highlight_text(flag.message, dyn_terms)}
                </div>""",
                unsafe_allow_html=True,
            )

    # ---- TAB 6: Export ----
    with tab_export:
        md_report = format_markdown_report(report)
        evidence_json = ev.model_dump_json(indent=2)
        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "⬇️ Download v3.0 Serendipity Lab Report (.md)",
            data=md_report,
            file_name="serendipity_v3_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        dl2.download_button(
            "⬇️ Download v3.0 BlotEvidence + Precedents JSON (.json)",
            data=evidence_json,
            file_name="serendipity_v3_evidence.json",
            mime="application/json",
            use_container_width=True,
        )
        with st.expander("Inspect Raw v3.0 `BlotEvidencePayload` JSON", expanded=False):
            st.json(ev.model_dump())
