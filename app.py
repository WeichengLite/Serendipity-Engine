"""Google-Cloud / Vertex-AI Styled Web Console for Serendipity Engine (`wb-shift-agent` v2.1).

Designed for effortless visual scanning & instant keyword recognition:
- Material 3 / Google Cloud Console palette (#F8F9FA canvas, #FFFFFF elevated cards, #DADCE0 hairlines, #1A73E8 accents)
- Auto-extracted Keyword Chips, Metric Pills, and bolded scientific entities (kDa, fold-changes, mechanisms, assays)
- 3 Built-In Live Serendipity Benchmarks + Custom Multi-Blot Upload
- Multi-Provider Multimodal AI Backend: Google Gemini (Interactions API), OpenAI, Anthropic Claude + Offline Engine
"""

from __future__ import annotations

import html
import re
import tempfile
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

from wb_shift_agent.cli import format_markdown_report
from wb_shift_agent.pipeline import run_wb_agent_pipeline
from wb_shift_agent.presets import (
    DEMO_PRESET_CATALOG,
    get_project_root,
    load_demo_preset_by_id,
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
    TechnicalProtocol,
)

st.set_page_config(
    page_title="Serendipity Engine | Biological Anomaly & Discovery Console",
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
        padding-top: 1.1rem;
        padding-bottom: 2.8rem;
        max-width: 1360px;
    }
    /* Sidebar refinement */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #DADCE0;
    }
    /* GCP Top Console Banner */
    .gcp-hero {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 12px;
        padding: 1.15rem 1.45rem 1.1rem 1.45rem;
        margin-bottom: 1.05rem;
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
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #5F6368;
        margin-bottom: 0.28rem;
    }
    .gcp-title-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.6rem;
    }
    .gcp-title {
        font-size: 1.52rem;
        font-weight: 700;
        color: #202124;
        margin: 0;
        letter-spacing: -0.015em;
    }
    .gcp-subtitle {
        font-size: 0.91rem;
        color: #5F6368;
        margin-top: 0.25rem;
        margin-bottom: 0;
    }
    /* Pills & Keyword Chips */
    .gcp-pill {
        display: inline-flex;
        align-items: center;
        padding: 0.22rem 0.68rem;
        border-radius: 999px;
        font-size: 0.74rem;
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
        padding: 0.06rem 0.36rem;
        border-radius: 5px;
        font-size: 0.92em;
    }
    .kw-num {
        font-family: 'Roboto Mono', monospace;
        background: #F1F3F4;
        color: #202124;
        font-weight: 600;
        padding: 0.05rem 0.34rem;
        border-radius: 5px;
        font-size: 0.88em;
        border: 1px solid #E0E2E5;
    }
    .kw-warn {
        background: #FCE8E6;
        color: #B31412;
        font-weight: 600;
        padding: 0.06rem 0.36rem;
        border-radius: 5px;
        font-size: 0.92em;
    }

    /* 4 GCP KPI Scorecards */
    .gcp-kpi {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 10px;
        padding: 0.92rem 1.08rem;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.06);
        height: 100%;
    }
    .gcp-kpi-label {
        font-size: 0.71rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #5F6368;
        margin-bottom: 0.3rem;
    }
    .gcp-kpi-val {
        font-size: 1.65rem;
        font-weight: 700;
        color: #202124;
        line-height: 1.2;
        margin-bottom: 0.38rem;
    }

    /* Scannable Summary & Cards */
    .gcp-card {
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-radius: 10px;
        padding: 1.05rem 1.25rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.05);
    }
    .gcp-card-bio {
        border-left: 4px solid #1A73E8;
    }
    .gcp-card-art {
        border-left: 4px solid #D93025;
        background: #FFFDFD;
    }
    .gcp-card-amb {
        border-left: 4px solid #F9AB00;
    }
    .gcp-card-hypo {
        border-top: 3px solid #1A73E8;
    }
    .gcp-section-tag {
        font-size: 0.70rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #5F6368;
        margin-right: 0.45rem;
    }
    .gcp-row-line {
        font-size: 0.92rem;
        line-height: 1.58;
        color: #3C4043;
        margin: 0.38rem 0;
    }
    .metric-chip {
        display: inline-block;
        font-family: 'Roboto Mono', monospace;
        font-size: 0.76rem;
        background: #F8F9FA;
        color: #3C4043;
        border: 1px solid #DADCE0;
        border-radius: 6px;
        padding: 0.16rem 0.5rem;
        margin: 0.15rem 0.25rem 0.15rem 0;
    }
    .score-track {
        display: inline-block;
        width: 72px;
        height: 7px;
        background: #E8EAED;
        border-radius: 99px;
        overflow: hidden;
        vertical-align: middle;
        margin-left: 0.35rem;
    }
    .score-fill-blue { height: 100%; background: #1A73E8; border-radius: 99px; }
    .score-fill-red  { height: 100%; background: #D93025; border-radius: 99px; }

    .exp-step {
        background: #F8F9FA;
        border: 1px solid #E8EAED;
        border-radius: 8px;
        padding: 0.52rem 0.78rem;
        margin-bottom: 0.42rem;
        font-size: 0.88rem;
        line-height: 1.48;
        color: #202124;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------- Smart Keyword & Metric Highlighter ----------------
_BIO_KEYWORDS = (
    "Hook Effect",
    "hook effect",
    "covalent",
    "dimerization",
    "dimer",
    "di-Ubiquitin",
    "Ubiquitin",
    "monomer",
    "adduct",
    "mobility shift",
    "stacking",
    "aggregate",
    "insoluble",
    "poly-ubiquitin",
    "poly-conjugate",
    "ladder",
    "cleavage",
    "proteolytic",
    "proteasome",
    "DUB",
    "USP2core",
    "LC-MS",
    "Phos-tag",
    "NanoBRET",
    "PROTAC",
    "ternary",
    "biphasic",
    "rebound",
    "GAPDH",
    "Beta-Actin",
    "reducing",
    "isopeptide",
)

_ARTIFACT_KEYWORDS = (
    "ECL",
    "burnout",
    "hollow",
    "ghost band",
    "air bubble",
    "air-bubble",
    "transfer void",
    "gel smiling",
    "smiling",
    "artifact",
)


def _highlight_text(raw: str, extra_terms: Optional[list[str]] = None) -> str:
    """Safely HTML-escape text and highlight measurements, biological mechanisms, and artifact keywords."""
    if not raw:
        return ""
    # Strip markdown bold asterisks first so we render clean chips instead of raw **
    cleaned = raw.replace("**", "").replace("`", "")
    escaped = html.escape(cleaned)

    # 1. Highlight quantitative values (~17.5 kDa, +0.29 kDa, -23.3 px, 1.62x, 0.5 µM, 95°C)
    escaped = re.sub(
        r"([~+\-±]?\d+(?:\.\d+)?\s*(?:kDa|Da|px|µM|nM|mM|×|x|%|°C|h\b))",
        r'<span class="kw-num">\1</span>',
        escaped,
    )

    # 2. Highlight artifact warning keywords
    for term in _ARTIFACT_KEYWORDS:
        escaped = re.sub(
            rf"(?<![>\w])({re.escape(html.escape(term))})(?![<\w])",
            r'<span class="kw-warn">\1</span>',
            escaped,
            flags=re.IGNORECASE,
        )

    # 3. Highlight biological & assay keywords
    terms = list(_BIO_KEYWORDS) + [t for t in (extra_terms or []) if t and len(t) >= 3]
    # Sort longest first to avoid nested partial replacements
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
    st.markdown(
        '<div class="gcp-breadcrumb" style="margin-top:0.2rem;">SERENDIPITY CONSOLE</div>',
        unsafe_allow_html=True,
    )
    st.subheader("Workspace & Input")
    workflow_mode = st.radio(
        "Dataset Source",
        options=[
            "✨ Serendipity Benchmarks (3 Cases)",
            "📤 Upload Custom Western Blots",
        ],
        index=0,
    )

    selected_preset_id = "brd1732"
    if workflow_mode.startswith("✨"):
        preset_labels = list(DEMO_PRESET_CATALOG.values())
        preset_keys = list(DEMO_PRESET_CATALOG.keys())
        chosen_lbl = st.selectbox("Select Benchmark Case", preset_labels, index=0)
        selected_preset_id = preset_keys[preset_labels.index(chosen_lbl)]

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
            st.caption("ℹ️ No API key entered — running **instant local CV + Serendipity Synthesizer**.")

    enable_bio_lookup = st.checkbox("Enrich with live UniProtKB & PubMed", value=False)


# ---------------- Top Google Cloud Console Hero Banner ----------------
st.markdown(
    f"""
    <div class="gcp-hero">
        <div class="gcp-breadcrumb">WET-LAB DISCOVERY CLOUD &nbsp;/&nbsp; WESTERN BLOT FORENSICS &nbsp;/&nbsp; SERENDIPITY ENGINE v2.1</div>
        <div class="gcp-title-row">
            <div>
                <h1 class="gcp-title">✨ Serendipity Engine</h1>
                <p class="gcp-subtitle">Catch <b>unexpected biological anomalies</b>, quarantine <b>2D gel artifacts</b>, and turn <b>expectation violations</b> into testable hypotheses.</p>
            </div>
            <div>
                <span class="gcp-pill pill-blue">5-Class CV Scanner</span>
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


def _parse_lanes_csv(
    lanes_text: str,
    doses_text: str = "",
    times_text: str = "",
    dose_unit: str = "µM",
) -> list[LaneSpec]:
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
        rep = f"rep{(idx // 2) + 1}"
        specs.append(
            LaneSpec(
                index=idx,
                label=item,
                condition=cond,
                is_control=is_ctrl,
                replicate_id=rep,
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

# ---------------- Input Configuration ----------------
if workflow_mode.startswith("✨"):
    default_exp, default_blots = load_demo_preset_by_id(selected_preset_id)

    c_cfg, c_btn = st.columns([3.4, 1.2])
    with c_cfg:
        exp_open = False
        with st.expander(f"📋 Experiment Context & Expected Baseline ({default_exp.perturbation_name} • {default_exp.cell_line})", expanded=exp_open):
            c1, c2 = st.columns(2)
            with c1:
                sci_q = st.text_area("Scientific Question", value=default_exp.scientific_question, height=75, key=f"sq_{selected_preset_id}")
                cell_line = st.text_input("Cell Line", value=default_exp.cell_line, key=f"cl_{selected_preset_id}")
                cell_bg = st.text_input("Genetic / Pathway State", value=default_exp.cell_line_background, key=f"cb_{selected_preset_id}")
                exp_out = st.text_input("Textbook Expectation", value=default_exp.expected_textbook_outcome, key=f"eo_{selected_preset_id}")
            with c2:
                pert_name = st.text_input("Perturbation", value=default_exp.perturbation_name, key=f"pn_{selected_preset_id}")
                mech_idx = MECH_CLASSES.index(default_exp.perturbation_mechanism_class) if default_exp.perturbation_mechanism_class in MECH_CLASSES else 0
                mech_cls = st.selectbox("Mechanism Class", MECH_CLASSES, index=mech_idx, key=f"mc_{selected_preset_id}")
                pert_det = st.text_input("Dose / Time / Prep", value=default_exp.perturbation_details, key=f"pd_{selected_preset_id}")
                disease = st.text_input("Target Disease", value=default_exp.targeted_disease, key=f"ds_{selected_preset_id}")

            experiment = ExperimentContext(
                scientific_question=sci_q,
                cell_line=cell_line,
                cell_line_background=cell_bg,
                perturbation_name=pert_name,
                perturbation_mechanism_class=mech_cls,
                perturbation_details=pert_det,
                expected_textbook_outcome=exp_out,
                targeted_disease=disease,
                additional_notes=default_exp.additional_notes,
            )
            blots = default_blots
    with c_btn:
        run_clicked = st.button("✨ Discover Serendipity", type="primary", use_container_width=True)

    should_run = (
        run_clicked
        or ("last_report" not in st.session_state)
        or (st.session_state.get("last_preset_key") != f"demo_{selected_preset_id}")
    )

else:
    with st.container():
        st.markdown("##### 1. Biological Context & Baseline Expectation")
        c1, c2 = st.columns(2)
        with c1:
            sci_q = st.text_area(
                "Scientific Question",
                value="What unexpected protein patterns, kinetic paradoxes, or shifts emerge across these gels?",
                height=72,
            )
            cell_line = st.text_input("Cell Line / Model", value="HEK293T")
            cell_bg = st.text_input("Cell Line Genetics / Baseline State", value="Wild-type")
            exp_out = st.text_input("Textbook Expectation", value="Monotonic response of single canonical band")
        with c2:
            pert_name = st.text_input("Perturbation Name", value="Compound-X")
            mech_cls = st.selectbox("Perturbation Mechanism Class", MECH_CLASSES, index=0)
            pert_det = st.text_input("Dose / Duration", value="0–10 µM, 6 h")
            disease = st.text_input("Targeted Disease / Pathway", value="Oncology / Proteostasis")

    experiment = ExperimentContext(
        scientific_question=sci_q,
        cell_line=cell_line,
        cell_line_background=cell_bg,
        perturbation_name=pert_name,
        perturbation_mechanism_class=mech_cls,
        perturbation_details=pert_det,
        expected_textbook_outcome=exp_out,
        targeted_disease=disease,
    )

    st.markdown("##### 2. Western Blot Images & Pre-WB Protocol")
    n_blots = int(st.number_input("Number of Western Blots", min_value=1, max_value=4, value=2))
    blots = []
    tmp_dir = Path(tempfile.gettempdir()) / "wb_shift_agent_uploads"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    cols = st.columns(min(2, n_blots))
    all_uploaded = True
    for idx in range(n_blots):
        with cols[idx % len(cols)]:
            st.markdown(f"**Blot #{idx + 1}**")
            up_file = st.file_uploader(f"Target Blot Image #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"up_{idx}")
            lc_file = st.file_uploader(f"Optional Loading Control #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"lc_{idx}")
            b_title = st.text_input("Panel Title", value=f"Blot {idx + 1}", key=f"title_{idx}")
            t_prot = st.text_input("Target Protein", value="Ubiquitin", key=f"prot_{idx}")
            t_role = st.selectbox("Target Role", ["primary_target", "modified_form_or_ptm", "pathway_partner"], index=0, key=f"role_{idx}")
            canon_mw = st.number_input("Canonical MW (kDa)", min_value=1.0, max_value=1000.0, value=8.6, key=f"mw_{idx}")
            gel_t = st.text_input("Gel % & Buffer", value="4-12% Bis-Tris" if idx == 0 else "12% Bis-Tris", key=f"gel_{idx}")
            red_b = st.text_input("Reducing & Boiling", value="Reducing (50 mM DTT) + 95°C 5 min", key=f"red_{idx}")
            lanes_str = st.text_input("Lanes (comma-separated)", value="Ctrl, Compound-X", key=f"lanes_{idx}")
            doses_str = st.text_input("Optional Doses (`0, 0.1, 1, 10`)", value="", key=f"doses_{idx}")
            times_str = st.text_input("Optional Hours (`0, 1, 4, 24`)", value="", key=f"times_{idx}")
            ladder_str = st.text_input("Ladder (`kDa:y_norm`)", value="25:0.05, 15:0.42, 10:0.76", key=f"lad_{idx}")
            c_inh1, c_inh2, c_inh3 = st.columns(3)
            p_inh = c_inh1.checkbox("Protease Inh.", value=True, key=f"pi_{idx}")
            ph_inh = c_inh2.checkbox("Phosphatase Inh.", value=True, key=f"phi_{idx}")
            dub_inh = c_inh3.checkbox("DUB/NEM Inh.", value=False, key=f"dub_{idx}")

            if up_file is None:
                all_uploaded = False
            else:
                img_dest = tmp_dir / f"custom_blot_{idx}_{up_file.name}"
                img_dest.write_bytes(up_file.getvalue())
                lc_dest_str = None
                lc_name_str = None
                if lc_file is not None:
                    lc_dest = tmp_dir / f"custom_lc_{idx}_{lc_file.name}"
                    lc_dest.write_bytes(lc_file.getvalue())
                    lc_dest_str = str(lc_dest)
                    lc_name_str = "Housekeeping Control"

                blots.append(
                    BlotInput(
                        blot_id=f"custom_blot_{idx + 1}",
                        title=b_title,
                        image_path=str(img_dest),
                        loading_control_name=lc_name_str,
                        loading_control_image_path=lc_dest_str,
                        target_protein=t_prot,
                        target_role=t_role,
                        expected_canonical_kda=float(canon_mw),
                        lanes=_parse_lanes_csv(lanes_str, doses_str, times_str),
                        ladder_markers=_parse_ladder_text(ladder_str),
                        protocol=TechnicalProtocol(
                            gel_type=gel_t,
                            reducing_and_boiling=red_b,
                            protease_inhibitors=p_inh,
                            phosphatase_inhibitors=ph_inh,
                            dub_or_cysteine_alkylator=dub_inh,
                            primary_antibody=f"Anti-{t_prot}",
                        ),
                    )
                )

    run_custom = st.button("✨ Run Serendipity Discovery on Uploaded Blots", type="primary", disabled=not all_uploaded, use_container_width=True)
    if not all_uploaded:
        st.info("Upload image file(s) for each configured blot above to run discovery.")
    should_run = run_custom and all_uploaded


# ---------------- Execute Pipeline ----------------
if should_run and blots:
    with st.spinner("Scanning 5 anomaly classes, 2D pixel forensics, and synthesizing serendipity hypotheses..."):
        report, figs = run_wb_agent_pipeline(
            experiment=experiment,
            blots=blots,
            provider=provider,
            model=active_model,
            api_key=api_key_input or None,
            enable_network_bio_lookup=enable_bio_lookup,
            allow_offline_fallback=True,
        )
        st.session_state["last_report"] = report
        st.session_state["last_figs"] = figs
        st.session_state["last_preset_key"] = f"demo_{selected_preset_id}" if workflow_mode.startswith("✨") else "custom"


# ---------------- Render Google-Cloud Styled Results ----------------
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
    s_pill = "pill-blue" if s_score >= 0.7 else "pill-gray"
    s_lbl = "HIGH SERENDIPITY" if s_score >= 0.7 else ("MODERATE SIGNAL" if s_score >= 0.35 else "BASELINE")
    k1.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Serendipity Index</div>
        <div class="gcp-kpi-val">{s_score:.2f} <span style="font-size:0.95rem;color:#5F6368;font-weight:500;">/ 1.00</span></div>
        <span class="gcp-pill {s_pill}">{s_lbl}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    k2.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Biological Discoveries</div>
        <div class="gcp-kpi-val">{len(bio_anoms)}</div>
        <span class="gcp-pill pill-purple">UNEXPECTED SIGNALS</span>
        </div>""",
        unsafe_allow_html=True,
    )
    art_pill = "pill-green" if len(art_anoms) == 0 else "pill-red"
    art_txt = "CLEAN GELS" if len(art_anoms) == 0 else "ARTIFACTS ISOLATED"
    k3.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Quarantined Noise</div>
        <div class="gcp-kpi-val">{len(art_anoms)}</div>
        <span class="gcp-pill {art_pill}">{art_txt}</span>
        </div>""",
        unsafe_allow_html=True,
    )
    exp_pill = "pill-amber" if exp_viol else "pill-green"
    exp_val = "⚡ Diverged" if exp_viol else "✓ Aligned"
    exp_sub = "NEW MECHANISM CLUE" if exp_viol else "FITS TEXTBOOK"
    k4.markdown(
        f"""<div class="gcp-kpi">
        <div class="gcp-kpi-label">Textbook Model Check</div>
        <div class="gcp-kpi-val">{exp_val}</div>
        <span class="gcp-pill {exp_pill}">{exp_sub}</span>
        </div>""",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    # 2. Instant Keyword Chips + Highlighted Key Takeaway Banner
    subtype_chips = []
    for p in ev.unusual_patterns[:6]:
        short_lbl = p.pattern_subtype.replace("_", " ").title()
        cls_p = "pill-blue" if p.verdict == "unexpected_biology" else ("pill-red" if p.verdict == "technical_artifact" else "pill-amber")
        icon_p = "✦" if p.verdict == "unexpected_biology" else ("⚠" if p.verdict == "technical_artifact" else "?")
        subtype_chips.append(f'<span class="gcp-pill {cls_p}" style="margin-right:0.35rem;margin-bottom:0.3rem;">{icon_p} {html.escape(short_lbl)}</span>')

    chips_row_html = "".join(subtype_chips)
    exec_highlighted = _highlight_text(report.executive_summary, dyn_terms)

    st.markdown(
        f"""<div class="gcp-card" style="background:#FFFFFF;">
        <div style="margin-bottom:0.5rem;">
            <span class="gcp-section-tag">KEY CATCHWORDS</span> {chips_row_html}
        </div>
        <div class="gcp-row-line" style="font-size:0.96rem;">
            <span class="gcp-section-tag">TL;DR</span> {exec_highlighted}
        </div>
        </div>""",
        unsafe_allow_html=True,
    )

    # 3. Clean Scannable Workspace Tabs (Serendipity Signals & Hypotheses First!)
    tab_anom, tab_hypo, tab_cv, tab_qc, tab_export = st.tabs(
        [
            f"✨ 1. Serendipity Signals ({len(ev.unusual_patterns)})",
            f"💡 2. Hypotheses & Wet-Lab Tests ({len(report.hypotheses)})",
            "🔬 3. Gel Vision & Kinetic Plots",
            "🛡️ 4. Artifact Forensics & Protocol QC",
            "📦 5. JSON & Report Export",
        ]
    )

    # ---- TAB 1: Serendipity Signals & Anomaly Triage ----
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
                <div class="gcp-section-tag">⚡ OBSERVED GEL REALITY</div>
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
            lanes_txt = html.escape(", ".join(p.affected_lanes) if p.affected_lanes else "Cross-lane")
            blots_txt = html.escape(", ".join(p.affected_blots) if p.affected_blots else "All blots")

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
                <h4 style="margin:0.55rem 0 0.35rem 0;font-size:1.05rem;color:#202124;">{html.escape(p.title)}</h4>
                <div style="margin-bottom:0.45rem;">
                    <span class="metric-chip"><b>Gel:</b> {blots_txt}</span>
                    <span class="metric-chip"><b>Lanes:</b> {lanes_txt}</span>
                    {q_chips}
                </div>
                <div class="gcp-row-line"><span class="gcp-section-tag">WHY IT MATTERS</span> {_highlight_text(p.mechanistic_or_technical_interpretation, dyn_terms)}</div>
                <div class="gcp-row-line" style="margin-bottom:0;"><span class="gcp-section-tag" style="color:#1967D2;">FASTEST CHECK</span> {_highlight_text(p.recommended_verification, dyn_terms)}</div>
                </div>""",
                unsafe_allow_html=True,
            )

    # ---- TAB 2: Ranked Hypotheses & Wet-Lab Action Plan ----
    with tab_hypo:
        for h in report.hypotheses:
            c_pill = "pill-green" if h.confidence == "High" else ("pill-amber" if h.confidence == "Medium" else "pill-blue")
            st.markdown(
                f"""<div class="gcp-card gcp-card-hypo">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                    <span class="gcp-pill pill-blue">HYPOTHESIS #{h.rank}</span>
                    <span class="gcp-pill {c_pill}">{html.escape(h.confidence.upper())} CONFIDENCE</span>
                </div>
                <h4 style="margin:0.5rem 0 0.45rem 0;font-size:1.1rem;color:#202124;">{html.escape(h.title)}</h4>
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
                st.markdown(
                    f'<div class="gcp-section-tag" style="margin-bottom:0.35rem;display:block;">SUPPORTING GEL PROOF</div>{ev_items_html}',
                    unsafe_allow_html=True,
                )
            with col_t:
                steps_html = "".join(
                    f'<div class="exp-step"><span class="gcp-pill pill-blue" style="padding:0.08rem 0.45rem;margin-right:0.4rem;">TEST {i_ex}</span> {_highlight_text(ex, dyn_terms)}</div>'
                    for i_ex, ex in enumerate(h.decisive_next_experiments, 1)
                )
                st.markdown(
                    f'<div class="gcp-section-tag" style="margin-bottom:0.35rem;display:block;color:#1967D2;">DECISIVE WET-LAB EXPERIMENTS</div>{steps_html}',
                    unsafe_allow_html=True,
                )
            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    # ---- TAB 3: Gel Vision & Kinetic Plots ----
    with tab_cv:
        if workflow_mode.startswith("✨") and selected_preset_id == "brd1732":
            full_fig_path = get_project_root() / "examples" / "brd1732" / "full_figure_brd1732.png"
            if full_fig_path.exists():
                with st.expander("🖼️ View Original Publication Figure (BRD1732 Panel a)", expanded=False):
                    st.image(str(full_fig_path), width=700)

        for b_analysis, fig in zip(ev.blots, figs):
            st.markdown(
                f"""<div class="gcp-card" style="padding-bottom:0.6rem;">
                <span class="gcp-pill pill-blue">{html.escape(b_analysis.gel_type)}</span>
                <h4 style="margin:0.4rem 0 0.2rem 0;">{html.escape(b_analysis.title)}</h4>
                </div>""",
                unsafe_allow_html=True,
            )
            st.pyplot(fig, use_container_width=True)

            for s in b_analysis.condition_shifts:
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Abundance Fold-Change", f"{s.total_signal_fold_change:.2f}×")
                up_or_clv = (
                    ", ".join(f"↑{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
                    or ", ".join(f"↓{k:.1f} kDa" for k in s.cleavage_or_lower_bands_kda)
                    or "None"
                )
                m2.metric("New / Enriched Species", up_or_clv)
                m3.metric(
                    "Upper / Canonical Ratio",
                    f"{s.upper_to_canonical_ratio_treated:.3f}" if s.upper_to_canonical_ratio_treated is not None else "N/A",
                    delta=f"{s.upper_ratio_delta:+.3f} vs Ctrl" if s.upper_ratio_delta is not None else None,
                )
                mob_str = (
                    f"{s.canonical_mobility_shift_kda:+.2f} kDa ({s.canonical_mobility_shift_px:+.1f} px)"
                    if s.canonical_mobility_shift_kda is not None and s.canonical_mobility_shift_px is not None
                    else "0.00 kDa"
                )
                m4.metric("Monomer Mobility Shift", mob_str)

            with st.expander(f"📊 View Detailed Band & 2D Forensics Table — {b_analysis.title}", expanded=False):
                rows = []
                for ln in b_analysis.lanes:
                    for b in ln.bands:
                        rows.append(
                            {
                                "Lane": ln.label,
                                "Condition": ln.condition,
                                "Role": b.band_role,
                                "MW (kDa)": b.estimated_kda,
                                "ΔkDa": b.delta_kda_from_canonical,
                                "y_norm": b.y_norm,
                                "Norm. Signal": round(b.normalized_intensity, 5),
                                "2D Core/Rim": b.hollow_center_ratio,
                                "Bubble Void %": round(b.void_puncture_fraction * 100.0, 1),
                                "Well Origin %": round(ln.well_origin_signal_fraction * 100.0, 1),
                            }
                        )
                if rows:
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.divider()

    # ---- TAB 4: Artifact Forensics & Protocol QC ----
    with tab_qc:
        c_q1, c_q2 = st.columns(2)
        c_q1.markdown(
            f"""<div class="gcp-card" style="height:100%;">
            <div class="gcp-section-tag">🔗 CROSS-GEL & PROTOCOL SYNTHESIS</div>
            <div class="gcp-row-line">{_highlight_text(report.cross_blot_synthesis, dyn_terms)}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        c_q2.markdown(
            f"""<div class="gcp-card" style="height:100%;">
            <div class="gcp-section-tag">🛡️ 2D ARTIFACT FORENSICS VERDICT</div>
            <div class="gcp-row-line">{_highlight_text(report.artifact_vs_biology_judgment, dyn_terms)}</div>
            </div>""",
            unsafe_allow_html=True,
        )

        st.markdown("##### Automated Pre-WB Protocol Checks")
        all_flags = [("Cross-Blot", f) for f in ev.cross_blot_qc_flags] + [
            (b.title, f) for b in ev.blots for f in b.qc_flags
        ]
        for scope_lbl, flag in all_flags:
            p_c = "pill-green" if flag.severity == "info" else ("pill-amber" if flag.severity == "warning" else "pill-red")
            st.markdown(
                f"""<div class="exp-step">
                <span class="gcp-pill {p_c}" style="margin-right:0.45rem;">{html.escape(scope_lbl)} &bull; {html.escape(_humanize_key(flag.category))}</span>
                {_highlight_text(flag.message, dyn_terms)}
                </div>""",
                unsafe_allow_html=True,
            )

    # ---- TAB 5: JSON API & Report Export ----
    with tab_export:
        md_report = format_markdown_report(report)
        evidence_json = ev.model_dump_json(indent=2)
        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "⬇️ Download Serendipity Lab Report (.md)",
            data=md_report,
            file_name="serendipity_hypothesis_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        dl2.download_button(
            "⬇️ Download Structured BlotEvidence JSON (.json)",
            data=evidence_json,
            file_name="serendipity_blot_evidence.json",
            mime="application/json",
            use_container_width=True,
        )
        with st.expander("Inspect Raw `BlotEvidencePayload` JSON Schema", expanded=False):
            st.json(ev.model_dump())
