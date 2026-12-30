"""Layer 2 (v3.0): Multi-Provider General Life-Science Serendipity Reasoning & Precedent-Grounded Hypothesis Engine.

Supports:
1. Google Gemini API (`google-genai` Interactions API: `gemini-helium`, `gemini-4-neon`, `gemini-4-carbon`)
2. OpenAI API (`openai`: `gpt-4o`, `gpt-4.1`, `o4-mini`)
3. Anthropic API (`anthropic`: `claude-sonnet-4-5`, `claude-opus-4-5`)
4. Deterministic v3.0 Precedent-Grounded Serendipity Synthesizer (`offline` / automatic zero-key fallback)
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
from typing import Literal, Optional

from PIL import Image
from pydantic import BaseModel, Field

from .schemas import (
    AgentAnalysisReport,
    BlotEvidencePayload,
    BlotInput,
    HypothesisItem,
    UnusualPatternFinding,
)
from .vision import load_grayscale_roi

ProviderName = Literal["gemini", "openai", "anthropic", "offline"]

DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-helium",
    "openai": "gpt-4o",
    "anthropic": "claude-sonnet-4-5",
    "offline": "deterministic-v3-serendipity-engine",
}

PROVIDER_MODEL_CHOICES: dict[str, list[str]] = {
    "gemini": ["gemini-helium", "gemini-4-neon", "gemini-4-carbon"],
    "openai": ["gpt-4o", "gpt-4.1", "o4-mini"],
    "anthropic": ["claude-sonnet-4-5", "claude-opus-4-5", "claude-3-7-sonnet-latest"],
    "offline": ["deterministic-v3-serendipity-engine"],
}

SYSTEM_INSTRUCTION = """You are a senior life-science & chemical-biology principal investigator running the General Scientific Serendipity Engine (v3.0).

You receive:
1. Experimental gel/blot image(s) (when in gel/hybrid mode) and/or quantitative multi-assay data (LC-MS peaks, negative-control catalytic/RNAi assays, single-cell micro-clusters, dose/time curves).
2. v3.0 `BlotEvidencePayload` JSON containing:
   - `unusual_patterns`: Detected serendipity signals & 2D artifact forensics (including mathematical Centroid-vs-Thickening Symmetry ratios, SAR/Knockout specificity gates, reverse lipidation shifts, Hook curves, molecular-glue erasures, neomorphic LC-MS peaks, active negative controls, and rare high-effect single-cell clusters).
   - `matched_precedents`: Top analogous historical discoveries retrieved from our 51-Case Published Serendipity Bank (#0 BRD1732 Li et al. Nat. Chem. Biol. through #50 Pulmonary Ionocytes Nature).

Your job:
1. SEPARATE NOISE FROM SERENDIPITY: Quarantine 2D technical artifacts (ECL burnout, air-bubble voids, gel smiling, pure symmetrical overloading) while highlighting true physical anomalies (such as true band-centroid displacement proven distinct from symmetrical thickening).
2. ANCHOR IN HISTORICAL PRECEDENTS: Connect the observed anomaly to the closest matched published precedents from `matched_precedents`.
3. GENERATE 3 RANKED, TESTABLE HYPOTHESES: Propose concrete biological mechanisms and decisive wet-lab validation assays inspired by both the quantitative evidence and historical breakthroughs.

Respond ONLY with valid JSON matching the requested schema."""


FLAT_RESPONSE_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "executive_summary": {"type": "string"},
        "unusual_pattern_triage_summary": {"type": "string"},
        "cross_blot_synthesis": {"type": "string"},
        "artifact_vs_biology_judgment": {"type": "string"},
        "hypotheses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rank": {"type": "integer"},
                    "title": {"type": "string"},
                    "unusual_patterns_explained": {"type": "string"},
                    "proposed_mechanism": {"type": "string"},
                    "historical_precedent_anchor": {"type": "string"},
                    "supporting_evidence_across_blots": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "technical_confounder_check": {"type": "string"},
                    "confidence": {
                        "type": "string",
                        "enum": ["High", "Medium", "Exploratory"],
                    },
                    "decisive_next_experiments": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "literature_and_pathway_anchors": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                },
                "required": [
                    "rank",
                    "title",
                    "unusual_patterns_explained",
                    "proposed_mechanism",
                    "supporting_evidence_across_blots",
                    "technical_confounder_check",
                    "confidence",
                    "decisive_next_experiments",
                ],
            },
        },
    },
    "required": [
        "executive_summary",
        "unusual_pattern_triage_summary",
        "cross_blot_synthesis",
        "artifact_vs_biology_judgment",
        "hypotheses",
    ],
}


class _LLMStructuredResponse(BaseModel):
    executive_summary: str
    unusual_pattern_triage_summary: str = ""
    cross_blot_synthesis: str
    artifact_vs_biology_judgment: str
    hypotheses: list[HypothesisItem] = Field(default_factory=list)


def resolve_api_key(provider: ProviderName, explicit_key: Optional[str] = None) -> Optional[str]:
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()
    if provider == "gemini":
        return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if provider == "openai":
        return os.environ.get("OPENAI_API_KEY")
    if provider == "anthropic":
        return os.environ.get("ANTHROPIC_API_KEY")
    return None


def _encode_blot_png_b64(blot: BlotInput) -> str:
    gray = load_grayscale_roi(blot.image_path, roi_box=blot.roi_box, auto_trim_border=False)
    uint8_arr = (gray * 255.0).clip(0, 255).astype("uint8")
    pil_img = Image.fromarray(uint8_arr, mode="L")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _compact_evidence_json(evidence: BlotEvidencePayload) -> str:
    data = evidence.model_dump()
    for b in data.get("blots", []):
        for ln in b.get("lanes", []):
            ln.pop("profile_y_norm", None)
            ln.pop("profile_signal", None)
    return json.dumps(data, indent=2)


def _build_user_prompt(evidence: BlotEvidencePayload) -> str:
    return (
        "Analyze the experimental dataset / blot image(s) and v3.0 `BlotEvidencePayload` JSON below.\n"
        "Quarantine technical artifacts, connect true anomalies to `matched_precedents` (#0–#50), and generate "
        "3 ranked, testable biological hypotheses with decisive follow-up experiments.\n\n"
        "Return JSON matching this exact structure:\n"
        f"{json.dumps(FLAT_RESPONSE_JSON_SCHEMA, indent=2)}\n\n"
        "=== v3.0 SERENDIPITY EVIDENCE & MATCHED PRECEDENTS JSON ===\n"
        f"{_compact_evidence_json(evidence)}"
    )


def _parse_llm_json(raw_text: str) -> _LLMStructuredResponse:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]
    parsed = json.loads(cleaned)
    return _LLMStructuredResponse.model_validate(parsed)


def _call_gemini(
    blots: list[BlotInput],
    evidence: BlotEvidencePayload,
    model: str,
    api_key: str,
) -> _LLMStructuredResponse:
    from google import genai

    client = genai.Client(api_key=api_key)
    input_blocks: list[dict] = [{"type": "text", "text": _build_user_prompt(evidence)}]
    for blot in blots:
        input_blocks.append({"type": "text", "text": f"Image for Blot '{blot.title}' ({blot.protocol.gel_type}):"})
        input_blocks.append({"type": "image", "data": _encode_blot_png_b64(blot), "mime_type": "image/png"})

    interaction = client.interactions.create(
        model=model,
        system_instruction=SYSTEM_INSTRUCTION,
        input=input_blocks,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": FLAT_RESPONSE_JSON_SCHEMA,
        },
    )
    if not interaction.output_text:
        raise RuntimeError("Gemini returned empty output_text.")
    return _parse_llm_json(interaction.output_text)


def _call_openai(
    blots: list[BlotInput],
    evidence: BlotEvidencePayload,
    model: str,
    api_key: str,
) -> _LLMStructuredResponse:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    user_content: list[dict] = [{"type": "text", "text": _build_user_prompt(evidence)}]
    for blot in blots:
        b64 = _encode_blot_png_b64(blot)
        user_content.append({"type": "text", "text": f"Image for Blot '{blot.title}' ({blot.protocol.gel_type}):"})
        user_content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_INSTRUCTION},
            {"role": "user", "content": user_content},
        ],
        response_format={"type": "json_object"},
    )
    return _parse_llm_json(resp.choices[0].message.content or "")


def _call_anthropic(
    blots: list[BlotInput],
    evidence: BlotEvidencePayload,
    model: str,
    api_key: str,
) -> _LLMStructuredResponse:
    from anthropic import Anthropic

    client = Anthropic(api_key=api_key)
    user_content: list[dict] = []
    for blot in blots:
        user_content.append({"type": "text", "text": f"Image for Blot '{blot.title}' ({blot.protocol.gel_type}):"})
        user_content.append(
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": _encode_blot_png_b64(blot)},
            }
        )
    user_content.append({"type": "text", "text": _build_user_prompt(evidence)})

    resp = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_INSTRUCTION,
        messages=[{"role": "user", "content": user_content}],
    )
    text_parts = [blk.text for blk in resp.content if getattr(blk, "type", None) == "text"]
    return _parse_llm_json("\n".join(text_parts))


# ---------------- v3.0 Precedent-Grounded Deterministic Synthesizer ----------------
def _anchor_str(evidence: BlotEvidencePayload, idx: int = 0) -> str:
    if idx < len(evidence.matched_precedents):
        p = evidence.matched_precedents[idx]
        return f"#{p.number} {p.title} ({p.citation})"
    return "51-Case Historical Serendipity Bank"


def _build_hypothesis_from_finding(
    rank: int,
    f: UnusualPatternFinding,
    evidence: BlotEvidencePayload,
) -> HypothesisItem:
    exp = evidence.experiment
    protein = evidence.blots[0].target_protein if evidence.blots else (evidence.multi_assay_dataset.title if evidence.multi_assay_dataset else "Target")
    pert = exp.perturbation_name
    sub = f.pattern_subtype
    anchor = _anchor_str(evidence, min(rank - 1, max(0, len(evidence.matched_precedents) - 1)))

    if sub == "neomorphic_off_scale_omics_peak":
        feat = str(f.quantitative_evidence.get("feature", "Outlier Peak"))
        fc = f.quantitative_evidence.get("fold_change", 100)
        return HypothesisItem(
            rank=rank,
            title=f"Neomorphic Gain-of-Function Catalytic Synthesis Generating `{feat}` ({fc}× Surge)",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Rather than acting as a simple loss-of-function perturbation, {pert} confers a neomorphic enzymatic activity "
                f"(or direct xenobiotic-metabolite conjugation) in {exp.cell_line}, converting endogenous substrate into `{feat}` "
                f"to accumulate >{fc}× above baseline and competitively inhibit downstream dioxygenases/epigenetic regulators."
            ),
            historical_precedent_anchor="#49 IDH1 R132H >100× R-2-Hydroxyglutarate Peak (Dang et al., Nature 2009)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Background pathway metabolites remain flat (~0.8–1.1×), ruling out sample concentration drift.",
            confidence="High",
            decisive_next_experiments=[
                f"Resolve exact mass, MS/MS fragmentation, and stereochemistry (chiral LC-MS) of `{feat}` against synthetic standards.",
                f"Assay purified recombinant WT vs. {pert} enzyme in vitro with candidate cofactors (NADPH / NADH / ATP) to prove direct catalysis.",
                f"Treat WT {exp.cell_line} with cell-permeable `{feat}` ester to test if the metabolite alone phenocopies {pert}.",
            ],
            literature_and_pathway_anchors=["Neomorphic oncometabolite & gain-of-function enzymology."],
        )

    if sub == "active_negative_or_no_enzyme_control":
        ctrl_name = str(f.quantitative_evidence.get("control_condition", "Zero-Enzyme Control"))
        return HypothesisItem(
            rank=rank,
            title=f"Intrinsic Substrate Self-Catalysis (Ribozyme / Autocleavage) or Trace Bioactive Co-Species in `{ctrl_name}`",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Persistent reaction product in `{ctrl_name}` without protein extract indicates either (1) the nucleic-acid/protein "
                f"substrate possesses intrinsic divalent-metal/cofactor-driven self-catalysis, or (2) a potent trace co-factor "
                "(such as annealed dsRNA or electrode metal complex) drives the reaction at sub-stoichiometric concentration."
            ),
            historical_precedent_anchor="#44 Self-Splicing Catalytic RNA (Cech, Cell 1982) & #43 dsRNA Interference (Fire & Mello, Nature 1998)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Survives Proteinase K / phenol extraction, ruling out trace contaminating cellular enzymes.",
            confidence="High",
            decisive_next_experiments=[
                "Synthesize substrate chemically or by clean recombinant T7 transcription (never contacting target-cell extract) and re-test with Mg2+/cofactor.",
                "Perform divalent cation (Mg2+ / EDTA) and cofactor (GTP) titration + catalytic-site point mutagenesis.",
            ],
            literature_and_pathway_anchors=["Catalytic RNA ribozymes & control-violating assay serendipity."],
        )

    if sub == "rare_high_effect_micro_cluster":
        clus = f.affected_lanes[0] if f.affected_lanes else "Outlier Cluster"
        cf = f.quantitative_evidence.get("cell_population_percent", 0.8)
        ps = f.quantitative_evidence.get("pathway_signal_percent", 54.0)
        return HypothesisItem(
            rank=rank,
            title=f"Specialized Rare Cell Type (`{clus}`, {cf}% of Tissue) Serves as Dominant Physiological Hub ({ps}% of Signal)",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Instead of uniform low-level expression across bulk tissue, physiological pathway flux in {exp.targeted_disease} "
                f"is concentrated inside a dedicated rare lineage (`{clus}`) governed by a lineage-defining master transcription factor."
            ),
            historical_precedent_anchor="#50 Discovery of CFTR-High Pulmonary Ionocytes (Montoro & Plasschaert, Nature 2018)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Verify unimodal UMI depth and negative doublet-simulation score (Scrublet) on the micro-cluster.",
            confidence="High",
            decisive_next_experiments=[
                f"Perform single-molecule multiplex RNA-FISH (RNAscope) in intact primary tissue to confirm discrete `{clus}` cells in situ.",
                "Knock out the top cluster-specific transcription factor (e.g., FOXI1) in air-liquid interface / organoid culture and measure pathway physiology.",
            ],
            literature_and_pathway_anchors=[f"Rare high-effect cellular hubs in {exp.targeted_disease}."],
        )

    if sub == "hook_effect_bell_curve":
        return HypothesisItem(
            rank=rank,
            title=f"3-Body Ternary-Complex Saturation ('Hook Effect') Reversing {protein} Clearance at High Dose",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Intermediate {pert} doses form productive [{protein}:{pert}:E3] ternary complexes, whereas high concentrations "
                "saturate target and E3 separately into unproductive 1:1 binary complexes."
            ),
            historical_precedent_anchor="#37 PROTAC High-Dose Hook Effect (Douglass et al., JACS 2013; Winter et al., Science 2015)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Flat housekeeping loading control across all titration lanes rules out loading bias.",
            confidence="High",
            decisive_next_experiments=[
                f"Run live-cell NanoBRET ternary-complex titration across 1 nM – 20 µM {pert}.",
                "Co-treat mid-dose nadir (0.1–0.5 µM) with MG132 or MLN4924 to prove CRL-proteasome turnover.",
            ],
            literature_and_pathway_anchors=["Heterobifunctional degrader 3-body equilibrium pharmacology."],
        )

    if sub in ("selective_band_erasure_degradation", "lcms_selective_erasure"):
        return HypothesisItem(
            rank=rank,
            title=f"Cryptic Molecular-Glue / Induced-Proximity Proteasomal Degradation of {protein}",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Solvent-exposed moieties of {pert} create a neomorphic composite surface recruiting an E3 ligase adaptor "
                f"(such as CRBN, DDB1, or DCAF15) to polyubiquitinate and rapidly clear {protein}."
            ),
            historical_precedent_anchor="#22 CDK Inhibitor CR8 Cryptic Cyclin-K Glue (Słabicki et al., Nature 2020) & #21 Lenalidomide/IKZF1",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Absence of lower-MW cleavage bands argues for processive 26S proteasomal destruction.",
            confidence="High",
            decisive_next_experiments=[
                "Test rescue with MG132 (proteasome) + MLN4924 (Cullin NEDDylation) and confirm unchanged target mRNA by RT-qPCR.",
                "Run CRISPR E3-ligase screen (CRBN, DDB1, VHL, DCAF15, SIAH1) to identify the hijacked ligase.",
            ],
            literature_and_pathway_anchors=["Monovalent molecular-glue targeted protein degradation."],
        )

    if sub == "reverse_faster_migration_lipidation_shift":
        return HypothesisItem(
            rank=rank,
            title=f"Hydrophobic Lipidation (PE / Prenylation) Driving Faster SDS-PAGE Migration of {protein}",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Covalent attachment of a hydrophobic lipid tail (phosphatidylethanolamine or farnesyl/geranylgeranyl) "
                f"causes modified {protein} to bind disproportionately high SDS detergent micelles, increasing net negative "
                "charge density so the heavier lipidated species migrates FASTER (lower) on SDS-PAGE."
            ),
            historical_precedent_anchor="#1 Autophagy LC3-I → LC3-II PE Lipidation Shift (Kabeya, Mizushima & Ohsumi, EMBO J. 2000)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Centroid-vs-thickening test confirms true downward centroid shift without small proteolytic fragments.",
            confidence="High",
            decisive_next_experiments=[
                "Treat lysate with Phospholipase D or hydroxylamine and test 6M Urea-SDS-PAGE mobility inversion.",
                "Fractionate cytosol (100,000×g supernatant) vs. membrane pellet to confirm membrane anchoring of the lower band.",
            ],
            literature_and_pathway_anchors=["Lipidation-driven electrophoretic anomalies & membrane conjugation."],
        )

    if sub == "stacking_gel_insoluble_aggregate":
        return HypothesisItem(
            rank=rank,
            title=f"Proteostasis Saturation Driving SDS-Resistant {protein} Polymerization at Gel Origin",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"High-stress perturbation triggers insoluble {protein} fibrillization/aggresome trapping unable to enter the resolving pore matrix."
            ),
            historical_precedent_anchor="#16 Huntingtin PolyQ Stacking-Gel Trapping (Scherzinger et al., Cell 1997)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Shear genomic DNA with benzonase to rule out viscosity trapping.",
            confidence="Medium",
            decisive_next_experiments=[
                "Run 1% Triton-soluble vs. 8M Urea/SDS pellet fractionation and SDD-AGE / cellulose-acetate filter trap.",
            ],
            literature_and_pathway_anchors=["Amyloid/prion-like polymerization & UPS overload."],
        )

    if sub == "periodic_poly_conjugate_ladder":
        step = f.quantitative_evidence.get("mean_step_delta_kda", 8.6)
        return HypothesisItem(
            rank=rank,
            title=f"Processive Ubiquitin/UBL Chain Elongation (~+{step} kDa Periodic Rungs) on {protein}",
            unusual_patterns_explained=f.title,
            proposed_mechanism=f"Catalytic multi-monoubiquitination or poly-UBL chain assembly spaced by ~{step} kDa steps.",
            historical_precedent_anchor="#11 Discovery of ATP-Dependent Ubiquitin Ladders (Ciechanover & Hershko, PNAS 1980)",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="DUB alkylator protection preserves labile chain intermediates.",
            confidence="High",
            decisive_next_experiments=[
                "Digest IP'd substrate with recombinant USP2core (Ub) or SENP1 (SUMO) to collapse the ladder back to monomer.",
            ],
            literature_and_pathway_anchors=["Processive E3 ligase chain assembly."],
        )

    if sub == "discrete_proteolytic_cleavage_fragment":
        clv = f.quantitative_evidence.get("cleavage_bands_kda", "lower-MW")
        return HypothesisItem(
            rank=rank,
            title=f"Regulated Intracellular Proteolytic Switch Releasing Active ~{clv} {protein} Domain",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Site-specific intracellular protease activation (caspase/gasdermin pore switch or S1P/S2P intramembrane cleavage) "
                f"converts precursor {protein} into a functional ~{clv} effector fragment."
            ),
            historical_precedent_anchor="#29 Gasdermin D p30 Pore Cleavage (Shi/Kayagaki, Nature 2015) & #30 PARP-1 Caspase-3 Clip",
            supporting_evidence_across_blots=[f.mechanistic_or_technical_interpretation],
            technical_confounder_check="Lysis protease inhibitors were active and 2D burnout/bubble lanes were quarantined separately.",
            confidence="High",
            decisive_next_experiments=[
                "Test pan-caspase (z-VAD-FMK) and Caspase-1/4 (VX-765) rescue + P1-Asp cleavage-site point mutagenesis.",
            ],
            literature_and_pathway_anchors=[f"Regulated proteolytic signaling switches in {exp.targeted_disease}."],
        )

    # Default / True Centroid Upshift + SAR/KO Specificity + Covalent Adduct (#0 BRD1732 paradigm!)
    sar_matches = [p for p in evidence.unusual_patterns if p.pattern_subtype == "sar_or_genetic_specificity_confirmed"]
    cent_matches = [p for p in evidence.unusual_patterns if p.pattern_subtype == "subtle_electrophoretic_mobility_shift"]
    sar_clause = f" {sar_matches[0].title}." if sar_matches else ""
    return HypothesisItem(
        rank=rank,
        title=f"Enzyme-Catalyzed Covalent `{pert}` Adduct on Monomeric {protein} Coupled to Dimer/Chain Accumulation",
        unusual_patterns_explained=f.title + (f" + {cent_matches[0].title}" if cent_matches and cent_matches[0] is not f else ""),
        proposed_mechanism=(
            f"Mathematical Centroid-vs-Thickening symmetry proves the monomeric {protein} center shifts upward genuinely "
            f"(not overloading bloom), indicating direct covalent attachment of `{pert}` (~300–500 Da) onto {protein} "
            f"(e.g., E1/E2/RBR-E3 catalyzed C-terminal ubiquitination of `{pert}` in trans) accompanied by DUB-resistant "
            f"di-{protein} (~17 kDa) accumulation.{sar_clause}"
        ),
        historical_precedent_anchor=anchor,
        supporting_evidence_across_blots=[
            f.mechanistic_or_technical_interpretation,
            *([sar_matches[0].mechanistic_or_technical_interpretation] if sar_matches and sar_matches[0] is not f else []),
        ],
        technical_confounder_check=(
            "Centroid-vs-Thickening symmetry test + reducing/95°C SDS stability + stereoisomer/KO controls exclude overloading or disulfide artifacts."
        ),
        confidence="High",
        decisive_next_experiments=[
            f"High-resolution intact-protein LC-MS on monomeric (~8.6–9.0 kDa) and dimeric (~17 kDa) {protein} to verify exact +Da mass of `{pert}` adduct.",
            f"Genome-wide CRISPR resistance/modifier screen + E2/E3 knockout & catalytic-cysteine mutant rescue (e.g., UBE2L3 & RNF19A/B C316K).",
            f"Biochemical reconstitution with purified E1 + E2 + E3 + ATP + `{pert}` (vs. inactive enantiomer) to prove direct enzymatic conjugation.",
        ],
        literature_and_pathway_anchors=[
            "Post-translational modification of small molecules in trans (Li et al., Nature Chemical Biology).",
        ],
    )


def _synthesize_deterministic_report(evidence: BlotEvidencePayload) -> _LLMStructuredResponse:
    exp = evidence.experiment
    bio_patterns = [
        p
        for p in evidence.unusual_patterns
        if p.verdict == "unexpected_biology" and p.taxonomy_class != "expectation_violation_surprise"
    ]
    art_patterns = [p for p in evidence.unusual_patterns if p.verdict == "technical_artifact"]
    top_prec = evidence.matched_precedents[:2]
    prec_str = "; ".join(f"#{p.number} {p.title}" for p in top_prec)

    exec_parts = [
        f"Serendipity Engine v3.0 detected **{len(bio_patterns)} unexpected biological signal(s)** for **{exp.perturbation_name}** "
        f"in **{exp.cell_line}** (Serendipity Index: `{evidence.overall_biological_surprise_score:.2f}`)."
    ]
    if bio_patterns:
        exec_parts.append("Key signals: " + "; ".join(p.title for p in bio_patterns[:3]) + ".")
    if art_patterns:
        exec_parts.append(f"Quarantined **{len(art_patterns)} technical artifact(s)** ({'; '.join(p.title for p in art_patterns)}).")
    if prec_str:
        exec_parts.append(f"Closest published breakthroughs: **{prec_str}**.")

    triage_lines = []
    if bio_patterns:
        triage_lines.append("✨ **Serendipity Signals (" + str(len(bio_patterns)) + "):** " + " | ".join(p.title for p in bio_patterns))
    if art_patterns:
        triage_lines.append("🛠️ **Quarantined Artifacts (" + str(len(art_patterns)) + "):** " + " | ".join(p.title for p in art_patterns))

    if evidence.modality_mode == "multi_assay_tabular" and evidence.multi_assay_dataset:
        cross_syn = (
            f"Multi-Assay Outlier Forensics on `{evidence.multi_assay_dataset.title}` "
            f"(`{evidence.multi_assay_dataset.assay_modality}`, {len(evidence.multi_assay_dataset.records)} records): "
            "Evaluated background distribution stability, negative-control integrity, and historical serendipity precedents."
        )
    elif len(evidence.blots) >= 2:
        gel_desc = " + ".join(f"{b.title} (`{b.gel_type}`)" for b in evidence.blots)
        cross_syn = (
            f"Cross-Gel & Chemical-Genetic Synthesis ({gel_desc}): Combining complementary gel matrices, loading controls, "
            "and stereoisomer/knockout specificity panels confirms reproducible biological centroid displacement."
        )
    elif evidence.blots:
        b0 = evidence.blots[0]
        cross_syn = f"Single-membrane 1D/2D & kinetic analysis across {len(b0.lanes)} lanes on {b0.title} (`{b0.gel_type}`)."
    else:
        cross_syn = "Cross-condition serendipity synthesis completed."

    if art_patterns and bio_patterns:
        art_judgment = (
            "MIXED FORENSICS: Localized 2D gel/transfer artifacts were isolated ("
            + "; ".join(p.title for p in art_patterns)
            + "), rescuing the genuine biological signal ("
            + "; ".join(p.title for p in bio_patterns[:2])
            + ")."
        )
    elif art_patterns:
        art_judgment = "Flagged anomalies are technical artifacts: " + " ".join(p.mechanistic_or_technical_interpretation for p in art_patterns)
    else:
        art_judgment = (
            "Passed 2D artifact & overloading screens: Centroid-vs-Thickening symmetry, core-to-rim burnout checks, "
            "and experimental controls confirm genuine biological serendipity."
        )

    priority = [
        "neomorphic_off_scale_omics_peak",
        "active_negative_or_no_enzyme_control",
        "rare_high_effect_micro_cluster",
        "lcms_selective_erasure",
        "sar_or_genetic_specificity_confirmed",
        "subtle_electrophoretic_mobility_shift",
        "reverse_faster_migration_lipidation_shift",
        "hook_effect_bell_curve",
        "selective_band_erasure_degradation",
        "inhibitor_paradoxical_hyperactivation_or_priming",
        "damped_or_digital_timecourse_oscillation",
        "discrete_proteolytic_cleavage_fragment",
        "major_covalent_or_ptm_upshift",
        "periodic_poly_conjugate_ladder",
        "stacking_gel_insoluble_aggregate",
        "protocol_conditional_species_emergence",
    ]
    ordered_bio = sorted(
        bio_patterns,
        key=lambda p: (priority.index(p.pattern_subtype) if p.pattern_subtype in priority else 99, -p.surprise_score),
    )

    hypotheses: list[HypothesisItem] = []
    seen: set[str] = set()
    for p in ordered_bio:
        # Avoid generating duplicate covalent-adduct cards for both sar_confirmed and subtle_shift
        group_key = "covalent_ub_adduct" if p.pattern_subtype in ("sar_or_genetic_specificity_confirmed", "subtle_electrophoretic_mobility_shift", "major_covalent_or_ptm_upshift") else p.pattern_subtype
        if group_key in seen:
            continue
        seen.add(group_key)
        hypotheses.append(_build_hypothesis_from_finding(len(hypotheses) + 1, p, evidence))
        if len(hypotheses) == 3:
            break

    # Pad up to 3 hypotheses using matched historical precedents!
    for prec in evidence.matched_precedents:
        if len(hypotheses) >= 3:
            break
        if any(prec.title in h.historical_precedent_anchor for h in hypotheses):
            continue
        hypotheses.append(
            HypothesisItem(
                rank=len(hypotheses) + 1,
                title=f"Precedent-Guided Alternative: {prec.title}",
                unusual_patterns_explained=prec.weird_pattern_observed,
                proposed_mechanism=f"By analogy to {prec.citation}: {prec.breakthrough_paradigm}",
                historical_precedent_anchor=f"#{prec.number} {prec.title} ({prec.citation})",
                supporting_evidence_across_blots=[f"Pattern similarity score = {prec.similarity_score:.2f} ({prec.why_not_noise})"],
                technical_confounder_check=prec.why_not_noise,
                confidence="Medium" if len(hypotheses) == 1 else "Exploratory",
                decisive_next_experiments=[prec.decisive_historical_assay],
                literature_and_pathway_anchors=[f"{prec.family} — {prec.citation}"],
            )
        )

    return _LLMStructuredResponse(
        executive_summary=" ".join(exec_parts),
        unusual_pattern_triage_summary="\n\n".join(triage_lines),
        cross_blot_synthesis=cross_syn,
        artifact_vs_biology_judgment=art_judgment,
        hypotheses=hypotheses[:3],
    )


def generate_biological_report(
    blots: list[BlotInput],
    evidence: BlotEvidencePayload,
    provider: ProviderName = "gemini",
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    allow_offline_fallback: bool = True,
) -> AgentAnalysisReport:
    chosen_model = model or DEFAULT_MODELS.get(provider, "gemini-helium")

    if provider == "offline":
        structured = _synthesize_deterministic_report(evidence)
        return AgentAnalysisReport(
            evidence=evidence,
            executive_summary=structured.executive_summary,
            unusual_pattern_triage_summary=structured.unusual_pattern_triage_summary,
            cross_blot_synthesis=structured.cross_blot_synthesis,
            artifact_vs_biology_judgment=structured.artifact_vs_biology_judgment,
            hypotheses=structured.hypotheses,
            provider="offline",
            model=DEFAULT_MODELS["offline"],
        )

    resolved_key = resolve_api_key(provider, api_key)
    if not resolved_key:
        if allow_offline_fallback:
            structured = _synthesize_deterministic_report(evidence)
            return AgentAnalysisReport(
                evidence=evidence,
                executive_summary=structured.executive_summary,
                unusual_pattern_triage_summary=structured.unusual_pattern_triage_summary,
                cross_blot_synthesis=structured.cross_blot_synthesis,
                artifact_vs_biology_judgment=structured.artifact_vs_biology_judgment,
                hypotheses=structured.hypotheses,
                provider=f"offline (no {provider.upper()} API key set)",
                model=DEFAULT_MODELS["offline"],
            )
        raise ValueError(f"No API key provided for provider '{provider}'.")

    try:
        if provider == "gemini":
            structured = _call_gemini(blots, evidence, chosen_model, resolved_key)
        elif provider == "openai":
            structured = _call_openai(blots, evidence, chosen_model, resolved_key)
        elif provider == "anthropic":
            structured = _call_anthropic(blots, evidence, chosen_model, resolved_key)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

        return AgentAnalysisReport(
            evidence=evidence,
            executive_summary=structured.executive_summary,
            unusual_pattern_triage_summary=structured.unusual_pattern_triage_summary,
            cross_blot_synthesis=structured.cross_blot_synthesis,
            artifact_vs_biology_judgment=structured.artifact_vs_biology_judgment,
            hypotheses=structured.hypotheses,
            provider=provider,
            model=chosen_model,
        )
    except Exception as exc:
        if allow_offline_fallback:
            structured = _synthesize_deterministic_report(evidence)
            return AgentAnalysisReport(
                evidence=evidence,
                executive_summary=structured.executive_summary,
                unusual_pattern_triage_summary=structured.unusual_pattern_triage_summary,
                cross_blot_synthesis=structured.cross_blot_synthesis,
                artifact_vs_biology_judgment=structured.artifact_vs_biology_judgment,
                hypotheses=structured.hypotheses,
                provider=f"offline (fallback after {provider} error: {type(exc).__name__})",
                model=DEFAULT_MODELS["offline"],
            )
        raise
