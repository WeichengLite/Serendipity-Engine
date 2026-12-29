"""Interactive Streamlit Web Application for WB-Shift-Agent.

Designed for both:
1. Live job-interview & portfolio demonstrations (pre-loaded BRD1732 two-gel Ubiquitin shift case)
2. Daily wet-lab research use (upload 1-4 custom Western blots + loading controls + protocol metadata)
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from wb_shift_agent.cli import format_markdown_report
from wb_shift_agent.pipeline import run_wb_agent_pipeline
from wb_shift_agent.presets import get_project_root, load_brd1732_demo_preset
from wb_shift_agent.reasoning import (
    DEFAULT_MODELS,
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
    page_title="WB-Shift-Agent | Multimodal Western Blot Co-Scientist",
    page_icon="🧬",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; }
    .shift-badge {
        display: inline-block; padding: 0.2rem 0.55rem; margin: 0.15rem;
        border-radius: 999px; font-size: 0.78rem; font-weight: 600;
        background-color: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE;
    }
    .hypo-card {
        border: 1px solid #E2E8F0; border-radius: 10px; padding: 1.05rem 1.2rem;
        margin-bottom: 1rem; background-color: #F8FAFC;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🧬 WB-Shift-Agent: Western Blot Shift & Hypothesis Co-Scientist")
st.caption(
    "Quantifies **MW / PTM upshifts, subtle monomer mobility shifts, doublet ratios, cleavage products, smearing, and expression changes** "
    "across multiple blots, checks pre-WB technical confounders, and generates testable biological hypotheses."
)

# ---------------- Sidebar: Mode & Multi-Provider AI Backend ----------------
with st.sidebar:
    st.header("⚙️ Workflow & AI Engine")
    workflow_mode = st.radio(
        "Dataset Source",
        options=[
            "🧪 BRD1732 Ubiquitin Demo (2 Gels)",
            "📤 Upload Custom Western Blots",
        ],
        index=0,
    )

    st.divider()
    st.subheader("🤖 Reasoning Provider")
    provider_label_map: dict[str, ProviderName] = {
        "Google Gemini (Interactions API)": "gemini",
        "OpenAI (GPT-4o / GPT-4.1)": "openai",
        "Anthropic (Claude Sonnet / Opus)": "anthropic",
        "Offline CV + Bio Synthesizer (No Key)": "offline",
    }
    selected_provider_label = st.selectbox("LLM Backend", list(provider_label_map.keys()), index=0)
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
                f"No `{provider.upper()}` key entered — will run full CV shift detection + deterministic biological synthesizer so demo always works."
            )

    enable_bio_lookup = st.checkbox("Query live UniProtKB & PubMed APIs", value=False)


def _parse_lanes_csv(lanes_text: str, ctrl_keyword: str = "ctrl") -> list[LaneSpec]:
    """Parse comma-separated lane labels like 'Ctrl-1, BRD1732-1, Ctrl-2, BRD1732-2'."""
    raw_items = [tok.strip() for tok in lanes_text.split(",") if tok.strip()]
    specs: list[LaneSpec] = []
    for idx, item in enumerate(raw_items):
        lower = item.lower()
        is_ctrl = any(k in lower for k in (ctrl_keyword, "control", "dmso", "untreated", "veh", "○"))
        cond = "Control" if is_ctrl else item.split("-")[0].split("(")[0].strip()
        rep = f"rep{(idx // 2) + 1}"
        specs.append(LaneSpec(index=idx, label=item, condition=cond, is_control=is_ctrl, replicate_id=rep))
    return specs


def _parse_ladder_text(ladder_text: str) -> list[LadderMarker]:
    """Parse '25:0.02, 15:0.42, 10:0.76' into LadderMarkers."""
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
if workflow_mode.startswith("🧪"):
    default_exp, default_blots = load_brd1732_demo_preset()

    with st.expander("📋 Experiment & Biological Context (BRD1732 Study — Editable)", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            sci_q = st.text_area("Scientific Question", value=default_exp.scientific_question, height=85)
            cell_line = st.text_input("Cell Line / Biological System", value=default_exp.cell_line)
            cell_bg = st.text_input("Cell Line Genetic / Pathway Background", value=default_exp.cell_line_background)
        with c2:
            pert_name = st.text_input("Perturbation", value=default_exp.perturbation_name)
            pert_det = st.text_input("Perturbation Details (Dose / Time / Prep)", value=default_exp.perturbation_details)
            disease = st.text_input("Targeted Disease / Pathway", value=default_exp.targeted_disease)

        experiment = ExperimentContext(
            scientific_question=sci_q,
            cell_line=cell_line,
            cell_line_background=cell_bg,
            perturbation_name=pert_name,
            perturbation_details=pert_det,
            targeted_disease=disease,
            additional_notes=default_exp.additional_notes,
        )
        blots = default_blots

    full_fig_path = get_project_root() / "examples" / "brd1732" / "full_figure_brd1732.png"
    if full_fig_path.exists():
        with st.expander("🖼️ Original Multi-Gel Figure (Panel a: 4–12% Bis-Tris vs. 12% Bis-Tris)", expanded=True):
            st.image(str(full_fig_path), caption="Source BRD1732 Ubiquitin Western Blots (○ Control vs. ● BRD1732)", width=760)

    run_clicked = st.button("🚀 Run Multi-Blot Shift & Hypothesis Analysis", type="primary", use_container_width=True)
    should_run = run_clicked or ("last_report" not in st.session_state) or (st.session_state.get("last_mode") != "demo")

else:
    st.subheader("1. Shared Scientific Question & Biological Metadata")
    c1, c2 = st.columns(2)
    with c1:
        sci_q = st.text_area(
            "Scientific Question",
            value="How does our perturbation alter target protein PTM/cleavage/dimerization shifts?",
            height=80,
        )
        cell_line = st.text_input("Cell Line / Model", value="HEK293T")
        cell_bg = st.text_input("Cell Line Genetics / Baseline State", value="Wild-type")
    with c2:
        pert_name = st.text_input("Perturbation Name", value="Compound-X")
        pert_det = st.text_input("Perturbation Dose / Duration", value="10 µM, 6 h")
        disease = st.text_input("Targeted Disease / Pathway", value="Oncology / Proteostasis")

    experiment = ExperimentContext(
        scientific_question=sci_q,
        cell_line=cell_line,
        cell_line_background=cell_bg,
        perturbation_name=pert_name,
        perturbation_details=pert_det,
        targeted_disease=disease,
    )

    st.subheader("2. Upload Western Blots & Technical Pre-WB Protocols")
    n_blots = int(st.number_input("Number of Western Blots Comparing This Question", min_value=1, max_value=4, value=2))
    blots = []
    tmp_dir = Path(tempfile.gettempdir()) / "wb_shift_agent_uploads"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    cols = st.columns(min(2, n_blots))
    all_uploaded = True
    for idx in range(n_blots):
        with cols[idx % len(cols)]:
            st.markdown(f"#### Blot #{idx + 1}")
            up_file = st.file_uploader(f"Target Blot Image #{idx + 1} (PNG/JPG/TIFF)", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"up_{idx}")
            lc_file = st.file_uploader(f"Optional Loading Control Image #{idx + 1}", type=["png", "jpg", "jpeg", "tif", "tiff"], key=f"lc_{idx}")
            b_title = st.text_input("Panel Title", value=f"Blot {idx + 1}", key=f"title_{idx}")
            t_prot = st.text_input("Target Protein", value="Ubiquitin", key=f"prot_{idx}")
            canon_mw = st.number_input("Expected Canonical MW (kDa)", min_value=1.0, max_value=1000.0, value=8.6, key=f"mw_{idx}")
            gel_t = st.text_input("Gel Percentage & Chemistry", value="4-12% Bis-Tris" if idx == 0 else "12% Bis-Tris", key=f"gel_{idx}")
            red_b = st.text_input("Reducing & Boiling Prep", value="Reducing (50 mM DTT) + 95°C 5 min", key=f"red_{idx}")
            lanes_str = st.text_input("Lanes (left → right, comma-separated)", value="Ctrl, Compound-X", key=f"lanes_{idx}")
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
                        expected_canonical_kda=float(canon_mw),
                        lanes=_parse_lanes_csv(lanes_str),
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


# ---------------- Execute Pipeline ----------------
if should_run and blots:
    with st.spinner(f"Running CV band-shift extraction, technical QC, and `{provider}` biological hypothesis reasoning..."):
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
        st.session_state["last_mode"] = "demo" if workflow_mode.startswith("🧪") else "custom"

# ---------------- Render Results Dashboard ----------------
if "last_report" in st.session_state:
    report = st.session_state["last_report"]
    figs = st.session_state["last_figs"]

    st.success(f"**Analysis Complete** — Reasoning Engine: `{report.provider}` | Model: `{report.model}`")
    st.markdown(f"### 📌 Executive Biological Judgment\n{report.executive_summary}")

    tab_cv, tab_qc, tab_hypo, tab_export = st.tabs(
        [
            "🔬 1. Vision & Band-Shift Profiles",
            "🛡️ 2. Cross-Gel QC & Artifact Check",
            "💡 3. Ranked Biological Hypotheses",
            "📦 4. BlotEvidence JSON & Export",
        ]
    )

    with tab_cv:
        st.subheader("Annotated Gel Segmentation & Sub-Pixel Migration Curves")
        for idx, (b_analysis, fig) in enumerate(zip(report.evidence.blots, figs)):
            st.markdown(f"#### {b_analysis.title} — `{b_analysis.gel_type}`")
            st.pyplot(fig, use_container_width=True)

            # Shift metrics summary badges & table
            for s in b_analysis.condition_shifts:
                if s.detected_shift_categories:
                    badges_html = "".join(f'<span class="shift-badge">{cat}</span>' for cat in s.detected_shift_categories)
                    st.markdown(f"**Detected Shift Classes ({s.condition} vs {s.control_condition}):** {badges_html}", unsafe_allow_html=True)

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Signal Fold-Change", f"{s.total_signal_fold_change:.2f}×")
                up_str = ", ".join(f"{k:.1f} kDa" for k in s.newly_induced_or_enriched_bands_kda) or "None"
                m2.metric("Induced / Enriched Upper Band", up_str)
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
                st.caption(f"*{s.replicate_consistency_note}*")

            # Per-band table
            rows = []
            for ln in b_analysis.lanes:
                for b in ln.bands:
                    rows.append(
                        {
                            "Lane": ln.label,
                            "Condition": ln.condition,
                            "Band Role": b.band_role,
                            "Est. MW (kDa)": b.estimated_kda,
                            "ΔkDa vs Canonical": b.delta_kda_from_canonical,
                            "Migration y_norm": b.y_norm,
                            "Normalized Intensity": round(b.normalized_intensity, 5),
                            "FWHM (Width)": b.fwhm_y_norm,
                            "Loading Norm Factor": ln.loading_norm_factor,
                        }
                    )
            if rows:
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.divider()

    with tab_qc:
        st.subheader("Cross-Blot Synthesis")
        st.write(report.cross_blot_synthesis)

        st.subheader("Artifact vs. True Biology Judgment")
        st.write(report.artifact_vs_biology_judgment)

        st.subheader("Automated Pre-WB Protocol & Technical QC Checks")
        for flag in report.evidence.cross_blot_qc_flags:
            icon = "ℹ️" if flag.severity == "info" else ("⚠️" if flag.severity == "warning" else "🚨")
            st.markdown(f"- {icon} **[Cross-Blot | `{flag.category}`]** {flag.message}")

        for b_analysis in report.evidence.blots:
            st.markdown(f"**{b_analysis.title}**")
            for flag in b_analysis.qc_flags:
                icon = "ℹ️" if flag.severity == "info" else ("⚠️" if flag.severity == "warning" else "🚨")
                st.markdown(f"- {icon} **[`{flag.category}`]** {flag.message}")

    with tab_hypo:
        st.subheader("Testable Biological Hypotheses & Decisive Validation Experiments")
        for h in report.hypotheses:
            conf_icon = "🟢" if h.confidence == "High" else ("🟡" if h.confidence == "Medium" else "🔵")
            st.markdown(
                f"""<div class="hypo-card">
                <h4>#{h.rank}. {h.title} &nbsp; <small>({conf_icon} {h.confidence} Confidence)</small></h4>
                <p><b>Shift Pattern Explained:</b> {h.shift_pattern_explained}</p>
                <p><b>Proposed Biological Mechanism:</b> {h.proposed_mechanism}</p>
                <p><b>Technical Confounder Check:</b> {h.technical_confounder_check}</p>
                </div>""",
                unsafe_allow_html=True,
            )
            c_ev, c_ex = st.columns(2)
            with c_ev:
                st.markdown("**Supporting Evidence Across Blots:**")
                for ev in h.supporting_evidence_across_blots:
                    st.markdown(f"- {ev}")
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
        st.subheader("Standardized `BlotEvidencePayload` JSON (Phase 1 → Phase 2 Multi-Agent Bridge)")
        st.caption(
            "This structured output decouples computer-vision blot densitometry & QC from downstream multi-agent "
            "hypothesis tournaments (e.g., `Biomni` / `ToolUniverse` / `open-ai-co-scientist`)."
        )
        md_report = format_markdown_report(report)
        evidence_json = report.evidence.model_dump_json(indent=2)

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "⬇️ Download Markdown Hypothesis Report (.md)",
            data=md_report,
            file_name="wb_shift_hypothesis_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        dl2.download_button(
            "⬇️ Download BlotEvidence JSON (.json)",
            data=evidence_json,
            file_name="blot_evidence.json",
            mime="application/json",
            use_container_width=True,
        )
        st.json(report.evidence.model_dump())
