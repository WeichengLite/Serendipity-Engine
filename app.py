"""Interactive Streamlit Web Application for WB-Shift-Agent v2.0:
Full Western Blot Unusual Pattern & Biological Anomaly Discovery Engine.

Features:
- 3 Pre-Loaded Discovery & Triage Demos (Real BRD1732 2-Gel Paper Data, PROTAC Hook Effect + Stacking Aggregate + Ladder,
  and Artifact-vs-Biology Forensics separating True Cleavage from ECL Burnout, Bubble Void & Gel Smiling)
- Custom Multi-Blot Upload with Dose-Response / Time-Course Kinetics & Textbook Expectation Checks
- Multi-Provider Multimodal AI Reasoning: Google Gemini (Interactions API), OpenAI, Anthropic Claude + Zero-Key Fallback
"""

from __future__ import annotations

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
    page_title="WB-Shift-Agent v2.0 | Unusual Pattern & Anomaly Discovery Engine",
    page_icon="🧬",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.35rem; padding-bottom: 2.5rem; }
    .shift-badge {
        display: inline-block; padding: 0.2rem 0.58rem; margin: 0.14rem;
        border-radius: 999px; font-size: 0.77rem; font-weight: 600;
        background-color: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE;
    }
    .anom-bio {
        border-left: 5px solid #2563EB; border-radius: 8px; padding: 0.9rem 1.1rem;
        margin-bottom: 0.85rem; background-color: #F8FAFC; border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0; border-bottom: 1px solid #E2E8F0;
    }
    .anom-art {
        border-left: 5px solid #EA580C; border-radius: 8px; padding: 0.9rem 1.1rem;
        margin-bottom: 0.85rem; background-color: #FFF7ED; border-top: 1px solid #FED7AA;
        border-right: 1px solid #FED7AA; border-bottom: 1px solid #FED7AA;
    }
    .anom-amb {
        border-left: 5px solid #D97706; border-radius: 8px; padding: 0.9rem 1.1rem;
        margin-bottom: 0.85rem; background-color: #FEFCE8; border-top: 1px solid #FDE68A;
        border-right: 1px solid #FDE68A; border-bottom: 1px solid #FDE68A;
    }
    .hypo-card {
        border: 1px solid #E2E8F0; border-radius: 10px; padding: 1.05rem 1.2rem;
        margin-bottom: 1rem; background-color: #F8FAFC;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🧬 WB-Shift-Agent v2.0: Western Blot Unusual Pattern & Anomaly Discovery Engine")
st.caption(
    "Scans across **5 biological & technical anomaly classes** — *(1) Species & Topology Anomalies (stacking aggregates, poly-ladders, MW/mobility shifts, cleavage, smears), "
    "(2) Dose/Time Kinetic Paradoxes (Hook effects, biphasic rebounds), (3) Cross-Blot & Protocol Paradoxes, (4) Textbook Expectation Violations, and "
    "(5) 2D Technical Artifact Forensics (ECL burnout hollow bands, transfer air-bubble voids, gel smiling)* — to separate artifacts from real discovery and generate testable hypotheses."
)

# ---------------- Sidebar: Mode, 3 Demo Cases & Multi-Provider AI Backend ----------------
with st.sidebar:
    st.header("⚙️ v2.0 Discovery Controls")
    workflow_mode = st.radio(
        "Dataset Source",
        options=[
            "🧪 Built-In Discovery & Triage Demos (3 Cases)",
            "📤 Upload Custom Western Blots",
        ],
        index=0,
    )

    selected_preset_id = "brd1732"
    if workflow_mode.startswith("🧪"):
        preset_labels = list(DEMO_PRESET_CATALOG.values())
        preset_keys = list(DEMO_PRESET_CATALOG.keys())
        chosen_lbl = st.selectbox("Select Demo Case", preset_labels, index=0)
        selected_preset_id = preset_keys[preset_labels.index(chosen_lbl)]

    st.divider()
    st.subheader("🤖 Multimodal Reasoning Backend")
    provider_label_map: dict[str, ProviderName] = {
        "Google Gemini (Interactions API)": "gemini",
        "OpenAI (GPT-4o / GPT-4.1)": "openai",
        "Anthropic (Claude Sonnet / Opus)": "anthropic",
        "Offline v2 Anomaly Synthesizer (No Key)": "offline",
    }
    selected_provider_label = st.selectbox("LLM Provider", list(provider_label_map.keys()), index=0)
    provider: ProviderName = provider_label_map[selected_provider_label]

    preset_models = PROVIDER_MODEL_CHOICES[provider]
    selected_model = st.selectbox("Model", preset_models, index=0)
    custom_model = st.text_input("Optional custom model ID override", value="")
    active_model = custom_model.strip() or selected_model

    api_key_input = ""
    if provider != "offline":
        env_key = resolve_api_key(provider)
        api_key_input = st.text_input(
            f"{provider.capitalize()} API Key",
            type="password",
            placeholder="Uses env var if set; auto-falls back if blank",
        )
        if api_key_input.strip() or env_key:
            st.success(f"Live `{provider}` API key ready (`{active_model}`).")
        else:
            st.info(
                f"No `{provider.upper()}` key entered — runs full 5-class CV anomaly scanner + v2 biological synthesizer automatically."
            )

    enable_bio_lookup = st.checkbox("Query live UniProtKB & PubMed APIs", value=False)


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


# ---------------- Input Configuration ----------------
MECH_CLASSES = [
    "unknown_or_novel_small_molecule",
    "degrader_or_protac_or_molecular_glue",
    "enzyme_or_kinase_inhibitor",
    "dub_or_protease_or_phosphatase_inhibitor",
    "genetic_knockdown_or_knockout",
    "activator_or_stressor",
]

if workflow_mode.startswith("🧪"):
    default_exp, default_blots = load_demo_preset_by_id(selected_preset_id)

    with st.expander(f"📋 Experiment Context & Expected Textbook Outcome ({selected_preset_id} — Editable)", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            sci_q = st.text_area("Scientific Question", value=default_exp.scientific_question, height=80, key=f"sq_{selected_preset_id}")
            cell_line = st.text_input("Cell Line / Biological System", value=default_exp.cell_line, key=f"cl_{selected_preset_id}")
            cell_bg = st.text_input("Cell Line Background", value=default_exp.cell_line_background, key=f"cb_{selected_preset_id}")
            exp_out = st.text_input("Expected Textbook Outcome", value=default_exp.expected_textbook_outcome, key=f"eo_{selected_preset_id}")
        with c2:
            pert_name = st.text_input("Perturbation", value=default_exp.perturbation_name, key=f"pn_{selected_preset_id}")
            mech_idx = MECH_CLASSES.index(default_exp.perturbation_mechanism_class) if default_exp.perturbation_mechanism_class in MECH_CLASSES else 0
            mech_cls = st.selectbox("Perturbation Mechanism Class", MECH_CLASSES, index=mech_idx, key=f"mc_{selected_preset_id}")
            pert_det = st.text_input("Perturbation Details (Dose / Time)", value=default_exp.perturbation_details, key=f"pd_{selected_preset_id}")
            disease = st.text_input("Targeted Disease / Pathway", value=default_exp.targeted_disease, key=f"ds_{selected_preset_id}")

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

    if selected_preset_id == "brd1732":
        full_fig_path = get_project_root() / "examples" / "brd1732" / "full_figure_brd1732.png"
        if full_fig_path.exists():
            with st.expander("🖼️ Source Publication Figure (BRD1732 Panel a: 4–12% Bis-Tris vs. 12% Bis-Tris)", expanded=True):
                st.image(str(full_fig_path), caption="Source BRD1732 Ubiquitin Western Blots (○ Control vs. ● BRD1732)", width=740)

    run_clicked = st.button("🚀 Run v2.0 Unusual Pattern & Hypothesis Engine", type="primary", use_container_width=True)
    should_run = (
        run_clicked
        or ("last_report" not in st.session_state)
        or (st.session_state.get("last_preset_key") != f"demo_{selected_preset_id}")
    )

else:
    st.subheader("1. Shared Scientific Question, Expectation & Biological Metadata")
    c1, c2 = st.columns(2)
    with c1:
        sci_q = st.text_area(
            "Scientific Question",
            value="What unusual protein patterns, kinetic paradoxes, or shifts occur across these blots?",
            height=80,
        )
        cell_line = st.text_input("Cell Line / Model", value="HEK293T")
        cell_bg = st.text_input("Cell Line Genetics / Baseline State", value="Wild-type")
        exp_out = st.text_input("Expected Textbook Outcome (optional)", value="Monotonic response of single canonical band")
    with c2:
        pert_name = st.text_input("Perturbation Name", value="Compound-X")
        mech_cls = st.selectbox("Perturbation Mechanism Class", MECH_CLASSES, index=0)
        pert_det = st.text_input("Perturbation Dose / Duration", value="0–10 µM, 6 h")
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

    st.subheader("2. Upload Western Blots & Technical Pre-WB Protocols")
    n_blots = int(st.number_input("Number of Western Blots", min_value=1, max_value=4, value=2))
    blots = []
    tmp_dir = Path(tempfile.gettempdir()) / "wb_shift_agent_uploads"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    cols = st.columns(min(2, n_blots))
    all_uploaded = True
    for idx in range(n_blots):
        with cols[idx % len(cols)]:
            st.markdown(f"#### Blot #{idx + 1}")
            up_file = st.file_uploader(f"Target Blot Image #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"up_{idx}")
            lc_file = st.file_uploader(f"Optional Loading Control Image #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"lc_{idx}")
            b_title = st.text_input("Panel Title", value=f"Blot {idx + 1}", key=f"title_{idx}")
            t_prot = st.text_input("Target Protein", value="Ubiquitin", key=f"prot_{idx}")
            t_role = st.selectbox("Target Role", ["primary_target", "modified_form_or_ptm", "pathway_partner"], index=0, key=f"role_{idx}")
            canon_mw = st.number_input("Expected Canonical MW (kDa)", min_value=1.0, max_value=1000.0, value=8.6, key=f"mw_{idx}")
            gel_t = st.text_input("Gel Percentage & Chemistry", value="4-12% Bis-Tris" if idx == 0 else "12% Bis-Tris", key=f"gel_{idx}")
            red_b = st.text_input("Reducing & Boiling Prep", value="Reducing (50 mM DTT) + 95°C 5 min", key=f"red_{idx}")
            lanes_str = st.text_input("Lanes (comma-separated)", value="Ctrl, Compound-X", key=f"lanes_{idx}")
            doses_str = st.text_input("Optional Doses per Lane (e.g. `0, 0.1, 1, 10`)", value="", key=f"doses_{idx}")
            times_str = st.text_input("Optional Time Hours per Lane (e.g. `0, 1, 4, 24`)", value="", key=f"times_{idx}")
            ladder_str = st.text_input("Ladder Rungs (`kDa:y_norm`, 0=top, 1=bottom)", value="25:0.05, 15:0.42, 10:0.76", key=f"lad_{idx}")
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
                    lc_name_str = "Housekeeping Loading Control"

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

    run_custom = st.button("🚀 Analyze Uploaded Western Blots", type="primary", disabled=not all_uploaded, use_container_width=True)
    if not all_uploaded:
        st.info("Upload image file(s) for each configured blot above, then click **Analyze Uploaded Western Blots**.")
    should_run = run_custom and all_uploaded


# ---------------- Execute v2.0 Pipeline ----------------
if should_run and blots:
    with st.spinner(f"Scanning 5 unusual-pattern classes, 2D morphology forensics, and `{provider}` biological reasoning..."):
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
        st.session_state["last_preset_key"] = f"demo_{selected_preset_id}" if workflow_mode.startswith("🧪") else "custom"

# ---------------- Render v2.0 Results Dashboard ----------------
if "last_report" in st.session_state:
    report = st.session_state["last_report"]
    figs = st.session_state["last_figs"]
    ev = report.evidence

    bio_anoms = [p for p in ev.unusual_patterns if p.verdict == "unexpected_biology"]
    art_anoms = [p for p in ev.unusual_patterns if p.verdict == "technical_artifact"]

    st.success(f"**v2.0 Anomaly & Hypothesis Scan Complete** — Engine: `{report.provider}` | Model: `{report.model}`")

    # Top KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Biological Surprise Score", f"{ev.overall_biological_surprise_score:.2f} / 1.00")
    k2.metric("Unexpected Biology Findings", str(len(bio_anoms)))
    k3.metric("Technical Artifacts Quarantined", str(len(art_anoms)))
    exp_viol = ev.expectation_check.expectation_violated if ev.expectation_check else False
    k4.metric("Textbook Expectation", "Violated ⚡" if exp_viol else "Aligned ✓")

    st.markdown(f"### 📌 Executive Discovery Judgment\n{report.executive_summary}")

    tab_anom, tab_cv, tab_qc, tab_hypo, tab_export = st.tabs(
        [
            f"⚡ 1. Unusual Pattern & Anomaly Triage ({len(ev.unusual_patterns)})",
            "🔬 2. Vision, Profiles & Kinetics",
            "🛡️ 3. Cross-Gel QC & Artifact Forensics",
            "💡 4. Ranked Biological Hypotheses",
            "📦 5. v2.0 BlotEvidence JSON & Export",
        ]
    )

    with tab_anom:
        if ev.expectation_check is not None:
            ec = ev.expectation_check
            if ec.expectation_violated:
                st.warning(
                    f"**Expectation vs. Observation Divergence:** {ec.surprise_headline}\n\n"
                    f"- **Expected Baseline:** {ec.baseline_expectation}\n"
                    f"- **Observed Reality:** {ec.observed_reality}"
                )
            else:
                st.info(f"**Expectation Check:** {ec.surprise_headline}")

        st.subheader("Detected Unusual Patterns Across 5 Taxonomy Classes")
        if not ev.unusual_patterns:
            st.write("No unusual biological or technical anomalies detected.")
        for p in ev.unusual_patterns:
            css_cls = "anom-bio" if p.verdict == "unexpected_biology" else ("anom-art" if p.verdict == "technical_artifact" else "anom-amb")
            badge_txt = (
                "🧬 UNEXPECTED BIOLOGY"
                if p.verdict == "unexpected_biology"
                else ("🛠️ QUARANTINED TECHNICAL ARTIFACT" if p.verdict == "technical_artifact" else "🔍 AMBIGUOUS — CONTROL NEEDED")
            )
            st.markdown(
                f"""<div class="{css_cls}">
                <b>{badge_txt}</b> &nbsp;|&nbsp; <small>Class: <code>{p.taxonomy_class}</code> &bull; Subtype: <code>{p.pattern_subtype}</code> &bull; Score: <b>{p.surprise_score:.2f}</b></small>
                <h4 style="margin-top:0.35rem; margin-bottom:0.4rem;">{p.title}</h4>
                <p style="margin-bottom:0.35rem;"><b>Blots:</b> {', '.join(p.affected_blots) or 'All'} &nbsp;|&nbsp; <b>Affected Lanes:</b> {', '.join(p.affected_lanes) or 'Multi-lane'}</p>
                <p style="margin-bottom:0.35rem;"><b>Quantitative Proof:</b> <code>{p.quantitative_evidence}</code></p>
                <p style="margin-bottom:0.35rem;"><b>Interpretation:</b> {p.mechanistic_or_technical_interpretation}</p>
                <p style="margin-bottom:0;"><b>Recommended Action / Experiment:</b> {p.recommended_verification}</p>
                </div>""",
                unsafe_allow_html=True,
            )

    with tab_cv:
        st.subheader("Annotated Gel Segmentation, Sub-Pixel Migration & Kinetic Response Curves")
        for b_analysis, fig in zip(ev.blots, figs):
            st.markdown(f"#### {b_analysis.title} — `{b_analysis.gel_type}`")
            st.pyplot(fig, use_container_width=True)

            for s in b_analysis.condition_shifts:
                if s.detected_shift_categories:
                    badges_html = "".join(f'<span class="shift-badge">{cat}</span>' for cat in s.detected_shift_categories)
                    st.markdown(f"**Detected Pattern Classes ({s.condition} vs {s.control_condition}):** {badges_html}", unsafe_allow_html=True)

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Signal Fold-Change", f"{s.total_signal_fold_change:.2f}×")
                up_or_clv = (
                    ", ".join(f"↑{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda)
                    or ", ".join(f"↓{k:.1f} kDa" for k in s.cleavage_or_lower_bands_kda)
                    or "None"
                )
                m2.metric("Induced Upper / Lower Species", up_or_clv)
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
                m4.metric("Canonical Monomer Mobility Shift", mob_str)

            rows = []
            for ln in b_analysis.lanes:
                for b in ln.bands:
                    rows.append(
                        {
                            "Lane": ln.label,
                            "Condition": ln.condition,
                            "Band Role": b.band_role,
                            "Est. MW (kDa)": b.estimated_kda,
                            "ΔkDa": b.delta_kda_from_canonical,
                            "y_norm": b.y_norm,
                            "Norm. Intensity": round(b.normalized_intensity, 5),
                            "FWHM": b.fwhm_y_norm,
                            "2D Hollow Core Ratio": b.hollow_center_ratio,
                            "2D Bubble Void %": round(b.void_puncture_fraction * 100.0, 1),
                            "Well Origin %": round(ln.well_origin_signal_fraction * 100.0, 1),
                        }
                    )
            if rows:
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.divider()

    with tab_qc:
        if report.unusual_pattern_triage_summary:
            st.subheader("Triage Overview")
            st.markdown(report.unusual_pattern_triage_summary)
        st.subheader("Cross-Blot & Protocol Synthesis")
        st.write(report.cross_blot_synthesis)
        st.subheader("Artifact Forensics vs. True Biology Judgment")
        st.write(report.artifact_vs_biology_judgment)

        st.subheader("Pre-WB Protocol & Quality-Control Flags")
        for flag in ev.cross_blot_qc_flags:
            icon = "ℹ️" if flag.severity == "info" else ("⚠️" if flag.severity == "warning" else "🚨")
            st.markdown(f"- {icon} **[Cross-Blot | `{flag.category}`]** {flag.message}")
        for b_analysis in ev.blots:
            st.markdown(f"**{b_analysis.title}**")
            for flag in b_analysis.qc_flags:
                icon = "ℹ️" if flag.severity == "info" else ("⚠️" if flag.severity == "warning" else "🚨")
                st.markdown(f"- {icon} **[`{flag.category}`]** {flag.message}")

    with tab_hypo:
        st.subheader("Ranked Biological Hypotheses & Decisive Validation Experiments")
        for h in report.hypotheses:
            conf_icon = "🟢" if h.confidence == "High" else ("🟡" if h.confidence == "Medium" else "🔵")
            st.markdown(
                f"""<div class="hypo-card">
                <h4>#{h.rank}. {h.title} &nbsp; <small>({conf_icon} {h.confidence} Confidence)</small></h4>
                <p><b>Unusual Patterns Explained:</b> {h.unusual_patterns_explained}</p>
                <p><b>Proposed Biological Mechanism:</b> {h.proposed_mechanism}</p>
                <p><b>Technical Confounder Check:</b> {h.technical_confounder_check}</p>
                </div>""",
                unsafe_allow_html=True,
            )
            c_ev, c_ex = st.columns(2)
            with c_ev:
                st.markdown("**Supporting Evidence Across Blots:**")
                for ev_str in h.supporting_evidence_across_blots:
                    st.markdown(f"- {ev_str}")
                if h.literature_and_pathway_anchors:
                    st.markdown("**Pathway & Literature Anchors:**")
                    for anc in h.literature_and_pathway_anchors:
                        st.markdown(f"- *{anc}*")
            with c_ex:
                st.markdown("**Decisive Next Wet-Lab Experiments:**")
                for idx_e, ex in enumerate(h.decisive_next_experiments, 1):
                    st.markdown(f"{idx_e}. {ex}")
            st.divider()

    with tab_export:
        st.subheader("v2.0 `BlotEvidencePayload` JSON & Markdown Lab Report")
        md_report = format_markdown_report(report)
        evidence_json = ev.model_dump_json(indent=2)
        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "⬇️ Download v2.0 Markdown Anomaly & Hypothesis Report (.md)",
            data=md_report,
            file_name="wb_v2_anomaly_hypothesis_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        dl2.download_button(
            "⬇️ Download v2.0 BlotEvidence JSON (.json)",
            data=evidence_json,
            file_name="blot_evidence_v2.json",
            mime="application/json",
            use_container_width=True,
        )
        st.json(ev.model_dump())
