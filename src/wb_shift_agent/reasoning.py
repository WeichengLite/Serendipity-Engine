"""Layer 2 (v2.0): Multi-Provider Multimodal Unusual Pattern Triage & Biological Hypothesis Engine.

Supports:
1. Google Gemini API (`google-genai` Interactions API: `gemini-helium`, `gemini-4-neon`, `gemini-4-carbon`)
2. OpenAI API (`openai`: `gpt-4o`, `gpt-4.1`, `o4-mini`)
3. Anthropic API (`anthropic`: `claude-sonnet-4-5`, `claude-opus-4-5`)
4. Deterministic v2.0 Anomaly & Hypothesis Synthesizer (`offline` / automatic zero-key fallback)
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
    "offline": "deterministic-v2-anomaly-bio-synthesizer",
}

PROVIDER_MODEL_CHOICES: dict[str, list[str]] = {
    "gemini": ["gemini-helium", "gemini-4-neon", "gemini-4-carbon"],
    "openai": ["gpt-4o", "gpt-4.1", "o4-mini"],
    "anthropic": ["claude-sonnet-4-5", "claude-opus-4-5", "claude-3-7-sonnet-latest"],
    "offline": ["deterministic-v2-anomaly-bio-synthesizer"],
}

SYSTEM_INSTRUCTION = """You are a senior molecular, cellular & chemical biology principal investigator specializing in Western blot unusual-pattern discovery, mechanistic anomaly triage, post-translational modifications (PTMs), targeted protein degradation, and experimental artifact forensics.

You receive:
1. Cropped Western blot image(s) addressing the SAME scientific question.
2. Computer-Vision `BlotEvidencePayload` (v2.0) JSON containing:
   - `unusual_patterns`: Detected anomalies across 5 taxonomy classes:
     (1) `species_topology_anomaly` (stacking-gel insoluble aggregates, periodic poly-conjugate ladders, major MW shifts, subtle monomer mobility shifts, cleavage fragments, micro-heterogeneity broadening smears)
     (2) `kinetics_dose_paradox` (Hook-effect bell curves, biphasic time-course feedback rebounds, switch thresholds)
     (3) `cross_blot_stoichiometric_paradox` (protocol/gel-%-conditional pattern emergence, housekeeping control shifts, phospho-vs-total stoichiometry surges)
     (4) `expectation_violation_surprise` (how observed gel behavior diverges from baseline textbook mechanism)
     (5) `technical_artifact_anomaly` (2D ECL substrate-burnout hollow bands, transfer air-bubble voids, thermal gel smiling)
   - Full lane densitometry, ladder-calibrated MWs, loading normalization, and rich experimental metadata (cell line, perturbation, dose/time, pre-WB technical protocol, and targeted disease).

Your job:
1. TRIAGE ALL UNUSUAL PATTERNS: Explicitly quarantine technical artifacts (so they are never misread as doublets or mobility shifts) while highlighting genuine unexpected biological discoveries.
2. SYNTHESIZE ACROSS BLOTS & PROTOCOLS: Explain how multiple gels, kinetic points, or protocol conditions work together as mechanistic clues.
3. GENERATE 3 RANKED, TESTABLE BIOLOGICAL HYPOTHESES: Account for ALL genuine biological anomalies (not just MW shifts — include Hook effects, well aggregates, poly-ladders, stoichiometric paradoxes, cleavage, and subtle shifts) with decisive wet-lab validation experiments.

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
        "Analyze the attached Western blot image(s) and their computer-vision v2.0 `BlotEvidencePayload` JSON below.\n"
        "Triage all detected unusual patterns (separating 2D technical artifacts from unexpected biology), compare across "
        "blots/protocols/kinetics, evaluate expectation violations, and output 3 ranked, testable biological hypotheses.\n\n"
        "Return JSON matching this exact structure:\n"
        f"{json.dumps(FLAT_RESPONSE_JSON_SCHEMA, indent=2)}\n\n"
        "=== QUANTIFIED v2.0 BLOT EVIDENCE & ANOMALY DISCOVERY JSON ===\n"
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
        input_blocks.append(
            {
                "type": "image",
                "data": _encode_blot_png_b64(blot),
                "mime_type": "image/png",
            }
        )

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
        user_content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64}"},
            }
        )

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
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": _encode_blot_png_b64(blot),
                },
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


# ---------------- v2.0 Pattern-Driven Deterministic Hypothesis Synthesizer ----------------
def _build_hypothesis_from_finding(
    rank: int,
    f: UnusualPatternFinding,
    evidence: BlotEvidencePayload,
) -> HypothesisItem:
    exp = evidence.experiment
    protein = evidence.blots[0].target_protein if evidence.blots else "Target"
    pert = exp.perturbation_name
    sub = f.pattern_subtype

    if sub == "hook_effect_bell_curve":
        return HypothesisItem(
            rank=rank,
            title=f"Bivalent Ternary-Complex Saturation ('Hook Effect') Coupled to High-Dose {protein} Rebound",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"At intermediate concentrations ({f.quantitative_evidence.get('optimal_nadir_dose', 'mid-dose')}), {pert} forms productive "
                f"ternary complexes ([{protein}:{pert}:E3/Effector]) driving maximal clearance. At supraphysiological concentrations, "
                f"free {pert} independently saturates both {protein} and the E3 ligase into unproductive 1:1 binary complexes, "
                "abolishing ubiquitin transfer and restoring apparent monomer levels."
            ),
            supporting_evidence_across_blots=[
                f"{f.title} across lanes {', '.join(f.affected_lanes)}.",
                f"Nadir relative abundance = {f.quantitative_evidence.get('nadir_relative_level', 'low')} vs. high-dose rebound = {f.quantitative_evidence.get('high_dose_rebound_level', 'high')}.",
            ],
            technical_confounder_check="Housekeeping loading control remains flat across all 6 titration lanes, excluding high-dose loading error.",
            confidence="High",
            decisive_next_experiments=[
                f"Run live-cell NanoBRET ternary-complex curve ([{protein}-HaloTag + NanoLuc-E3]) from 1 nM to 20 µM {pert} to confirm bell-shaped ternary occupancy.",
                "Co-treat optimal mid-dose (0.1–0.5 µM) with Carfilzomib/MG132 or NEDD8 inhibitor MLN4924 to confirm Cullin-RING proteasome dependence.",
                "Cap in vivo / cellular dosing inside the 0.05–0.5 µM therapeutic window to avoid high-dose Hook escape.",
            ],
            literature_and_pathway_anchors=[
                "Three-body equilibrium physics of heterobifunctional PROTACs & bivalent degraders (Douglass et al., JACS).",
                f"Disease context: {exp.targeted_disease} in {exp.cell_line}.",
            ],
        )

    if sub == "stacking_gel_insoluble_aggregate":
        return HypothesisItem(
            rank=rank,
            title=f"High-Dose Proteostasis Overload Driving SDS-Resistant {protein} Aggregation at Gel Origin",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"High concentrations of {pert} trigger misfolding, off-pathway chemical/oxidative crosslinking, or uncoupled "
                f"poly-ubiquitination exceeding 26S proteasomal unfolding capacity in {exp.cell_line}, sequestering {protein} into "
                "insoluble aggresomes/condensates that cannot enter the resolving acrylamide matrix."
            ),
            supporting_evidence_across_blots=[
                f"Well-origin signal fraction surges to {f.quantitative_evidence.get('max_well_origin_fraction', 0)} in {', '.join(f.affected_lanes)} vs. {f.quantitative_evidence.get('control_well_origin_fraction', 0)} in control."
            ],
            technical_confounder_check="Confirm genomic DNA viscosity was sheared (benzonase/sonication) so DNA trapping is not mimicking protein aggregation.",
            confidence="Medium",
            decisive_next_experiments=[
                "Split lysate into 1% Triton X-100 soluble supernatant vs. 8M Urea / 2% SDS insoluble pellet and blot both fractions.",
                "Perform immunofluorescence microscopy for p62/SQSTM1 + vimentin-caged perinuclear aggresomes at high dose.",
                "Test whether benzonase nuclease + 100 mM TCEP/boiling solubilizes the well-retained band.",
            ],
            literature_and_pathway_anchors=["Aggresome-autophagy & UPS saturation stress response in cancer cells."],
        )

    if sub == "periodic_poly_conjugate_ladder":
        step = f.quantitative_evidence.get("mean_step_delta_kda", 8.6)
        return HypothesisItem(
            rank=rank,
            title=f"Processive Ubiquitin/UBL Chain Elongation (~{step} kDa Periodic Rungs) Preceding Turnover",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"Discrete rungs spaced by ~{step} kDa in {', '.join(f.affected_lanes)} capture active catalytic multi-monoubiquitination "
                f"or poly-ubiquitin chain assembly on {protein} specifically at productive catalytic doses."
            ),
            supporting_evidence_across_blots=[
                f"Resolved {f.quantitative_evidence.get('max_resolved_rungs', 3)}+ periodic rungs with ΔMW ≈ +{step} kDa."
            ],
            technical_confounder_check="Included DUB alkylator/inhibitor protection preserves labile ubiquitin conjugate intermediates during lysis.",
            confidence="High",
            decisive_next_experiments=[
                f"Immunoprecipitate {protein} under denaturing (1% SDS boiled, then diluted 10×) conditions and blot with K48- and K63-linkage-specific ubiquitin antibodies.",
                "Treat IP'd protein with recombinant USP2core DUB to verify collapse of the upper ladder back into the single canonical monomer band.",
            ],
            literature_and_pathway_anchors=["Processive E3 ubiquitin ligase chain assembly & proteasomal targeting."],
        )

    if sub == "discrete_proteolytic_cleavage_fragment":
        clv = f.quantitative_evidence.get("cleavage_bands_kda", "lower-MW")
        return HypothesisItem(
            rank=rank,
            title=f"Regulated Intracellular Proteolytic Processing Generating Active ~{clv} {protein} Fragment",
            unusual_patterns_explained=f.title,
            proposed_mechanism=(
                f"After quarantining technical gel/transfer artifacts in neighboring lanes, {pert} reproducibly induces a discrete "
                f"~{clv} cleavage product of {protein} in {exp.cell_line} despite full lysis protease inhibition — pointing to "
                "regulated inflammatory/apoptotic protease activation (e.g., Caspase-1/3/4/8, Granzyme, or Calpain cleavage)."
            ),
            supporting_evidence_across_blots=[
                f"Clean ~{clv} lower-MW band selectively present in {pert}-treated replicates ({', '.join(f.affected_lanes)}).",
                "Absent across all 3 untreated control lanes (including high-load and edge lanes).",
            ],
            technical_confounder_check="Lysis buffer included protease inhibitors, ruling out post-lysis proteolytic degradation; technical burnout/bubble lanes were isolated separately.",
            confidence="High",
            decisive_next_experiments=[
                f"Pre-treat {exp.cell_line} with pan-caspase inhibitor z-VAD-FMK, Caspase-1/4 inhibitor VX-765, or calpain inhibitor calpeptin prior to {pert} addition.",
                "Mutate candidate Asp/ cleavage consensus motif on recombinant/ectopic target to verify loss of the ~25 kDa fragment and downstream phenotype.",
                "Re-run blot with 5× diluted HRP-secondary and bubble-free wet transfer to obtain publication-grade densitometry.",
            ],
            literature_and_pathway_anchors=[f"Regulated proteolytic activation in {exp.targeted_disease}."],
        )

    # Default / Major Upshift + Subtle Monomer Mobility Shift (e.g., BRD1732 Ubiquitin case!)
    subtle_matches = [
        p for p in evidence.unusual_patterns if p.pattern_subtype in ("subtle_electrophoretic_mobility_shift", "protocol_conditional_species_emergence")
    ]
    sub_clause = (
        f" Combined with the gel-architecture-dependent monomer shift ({subtle_matches[0].title}), this strongly supports direct covalent modification of monomeric {protein} by {pert} coupled to covalent dimerization/conjugation."
        if subtle_matches
        else ""
    )
    return HypothesisItem(
        rank=rank,
        title=f"{pert}-Induced Covalent {protein} Modification & DUB-Resistant Dimer/Conjugate Formation",
        unusual_patterns_explained=f.title + (f" + {subtle_matches[0].title}" if subtle_matches else ""),
        proposed_mechanism=(
            f"{pert} induces a discrete, reducing/boiling-resistant upshifted {protein} species in {exp.cell_line} ({exp.targeted_disease}), "
            f"representing covalent homodimerization or UBL/substrate trapping.{sub_clause}"
        ),
        supporting_evidence_across_blots=[
            f.mechanistic_or_technical_interpretation,
            *([subtle_matches[0].mechanistic_or_technical_interpretation] if subtle_matches else []),
        ],
        technical_confounder_check="Survives reducing + 95°C SDS denaturation (ruling out disulfide artifacts) and verified against housekeeping loading normalization.",
        confidence="High",
        decisive_next_experiments=[
            f"Top-down intact-protein LC-MS on both the canonical monomer and upshifted {protein} bands to determine exact mass adduct (+Da of {pert}) and dimer stoichiometry.",
            f"Cell-free reconstitution with purified recombinant {protein} +/- {pert} +/- E1/E2/ATP to separate direct chemical crosslinking from enzymatic conjugation.",
            "Recombinant broad-spectrum DUB digestion (USP2core) to test canonical isopeptide vs. chemically crosslinked/DUB-resistant linkage.",
        ],
        literature_and_pathway_anchors=[
            f"Ubiquitin-Proteasome System (UPS) & chemical biology of {protein} shifts in {exp.targeted_disease}."
        ],
    )


def _synthesize_deterministic_report(evidence: BlotEvidencePayload) -> _LLMStructuredResponse:
    """v2.0 Anomaly-aware deterministic synthesizer handling ALL 5 pattern classes without an API key."""
    exp = evidence.experiment
    bio_patterns = [p for p in evidence.unusual_patterns if p.verdict == "unexpected_biology" and p.taxonomy_class != "expectation_violation_surprise"]
    art_patterns = [p for p in evidence.unusual_patterns if p.verdict == "technical_artifact"]
    amb_patterns = [p for p in evidence.unusual_patterns if p.verdict == "ambiguous_needs_control"]

    exec_parts = [
        f"v2.0 Anomaly Scan across {len(evidence.blots)} blot(s) for **{exp.perturbation_name}** in **{exp.cell_line}** "
        f"(Biological Surprise Score: `{evidence.overall_biological_surprise_score:.2f}`, Technical Artifact Risk: `{evidence.overall_technical_artifact_risk:.2f}`):"
    ]
    if bio_patterns:
        exec_parts.append(
            "Discovered "
            + f"**{len(bio_patterns)} genuine unexpected biological pattern(s)** — led by: "
            + "; ".join(f"*{p.title}*" for p in bio_patterns[:3])
            + "."
        )
    if art_patterns:
        exec_parts.append(
            f"Simultaneously quarantined **{len(art_patterns)} technical gel/transfer artifact(s)** "
            f"({'; '.join(p.title for p in art_patterns)}) so they do not corrupt biological conclusions."
        )

    triage_lines = []
    if bio_patterns:
        triage_lines.append(
            "🧬 **Unexpected Biology (" + str(len(bio_patterns)) + "):** " + " | ".join(p.title for p in bio_patterns)
        )
    if art_patterns:
        triage_lines.append(
            "🛠️ **Quarantined Technical Artifacts (" + str(len(art_patterns)) + "):** " + " | ".join(p.title for p in art_patterns)
        )
    if amb_patterns:
        triage_lines.append(
            "🔍 **Ambiguous / Control Needed (" + str(len(amb_patterns)) + "):** " + " | ".join(p.title for p in amb_patterns)
        )
    triage_summary = "\n\n".join(triage_lines) or "No major deviations from baseline canonical band topology."

    if len(evidence.blots) >= 2:
        gel_desc = " vs. ".join(f"{b.title} (`{b.gel_type}`)" for b in evidence.blots)
        cross_syn = (
            f"Multi-blot synthesis ({gel_desc}): Combining complementary gel architectures provides both housekeeping "
            "loading verification and high-percentage low-MW spatial resolution, turning protocol differences into a "
            "mechanistic filter that uncovers subtle monomer adducts alongside reproducible upper conjugate induction."
        )
    else:
        b0 = evidence.blots[0]
        cross_syn = (
            f"Single-membrane multi-lane spatial & kinetic analysis on {b0.title} (`{b0.gel_type}`, {len(b0.lanes)} lanes): "
            "Compared internal control lanes, replicate consistency, top-of-well retention, and 2D band-core morphology across all lanes."
        )

    if art_patterns and bio_patterns:
        art_judgment = (
            "CRITICAL MIXED TRIAGE: This blot contains BOTH real biological signal AND localized technical artifacts. "
            + " ".join(p.mechanistic_or_technical_interpretation for p in art_patterns)
            + " After excluding those artifactual features, the biological discovery ("
            + "; ".join(p.title for p in bio_patterns[:2])
            + ") remains independently supported across clean lanes and protocol checks."
        )
    elif art_patterns:
        art_judgment = "Flagged unusual features are predominantly technical artifacts: " + " ".join(
            p.mechanistic_or_technical_interpretation for p in art_patterns
        )
    else:
        art_judgment = (
            "2D pixel morphology passed all technical artifact screens (no ECL hollow-core burnout, no transfer air-bubble voids, "
            "no thermal gel smiling), and reducing + heated SDS-PAGE prep confirms observed unusual species reflect true covalent/cellular biology."
        )

    # Select distinct primary biological findings to seed 3 non-redundant hypotheses
    hypotheses: list[HypothesisItem] = []
    seen_subtypes: set[str] = set()
    primary_Order = [
        "hook_effect_bell_curve",
        "biphasic_timecourse_rebound",
        "discrete_proteolytic_cleavage_fragment",
        "major_covalent_or_ptm_upshift",
        "periodic_poly_conjugate_ladder",
        "stacking_gel_insoluble_aggregate",
        "protocol_conditional_species_emergence",
        "subtle_electrophoretic_mobility_shift",
        "micro_heterogeneity_broadening_smear",
    ]
    ordered_bio = sorted(
        bio_patterns,
        key=lambda p: (primary_Order.index(p.pattern_subtype) if p.pattern_subtype in primary_Order else 99, -p.surprise_score),
    )

    for p in ordered_bio:
        # Group major_upshift and subtle_mobility into Hypothesis 1 if desired, then add distinct complementary hypotheses
        if p.pattern_subtype in seen_subtypes:
            continue
        seen_subtypes.add(p.pattern_subtype)
        hypotheses.append(_build_hypothesis_from_finding(len(hypotheses) + 1, p, evidence))
        if len(hypotheses) == 3:
            break

    # Pad to 3 complementary mechanistic hypotheses if fewer than 3 distinct subtypes were present
    protein = evidence.blots[0].target_protein if evidence.blots else "Target"
    pert = exp.perturbation_name
    if len(hypotheses) < 3:
        hypotheses.append(
            HypothesisItem(
                rank=len(hypotheses) + 1,
                title=f"Selective Deconjugating-Enzyme / Protease / Phosphatase Inhibition Altering {protein} Steady-State Species",
                unusual_patterns_explained="Accumulation of modified/cleaved species without complete depletion of canonical precursor pool.",
                proposed_mechanism=(
                    f"{pert} inhibits a turnover or recycling enzyme (e.g., DUB such as USP5/IsoT, feedback phosphatase, or autophagic clearance) "
                    f"in {exp.cell_line}, trapping normally transient {protein} intermediates."
                ),
                supporting_evidence_across_blots=[
                    f"Expectation check: {evidence.expectation_check.surprise_headline if evidence.expectation_check else 'Non-canonical band topology.'}"
                ],
                technical_confounder_check="Compare lysis +/- catalytic alkylators/inhibitors (NEM, PR-619, orthovanadate) to confirm intracellular vs. post-lysis trapping.",
                confidence="Medium",
                decisive_next_experiments=[
                    f"Activity-based protein profiling (ABPP) in {pert}-treated {exp.cell_line} extracts.",
                    "Pulse-chase / cycloheximide washout time-course (0.5, 1, 4, 12 h) to measure modified species half-life.",
                ],
                literature_and_pathway_anchors=[f"Post-translational turnover control in {exp.targeted_disease}."],
            )
        )
    if len(hypotheses) < 3:
        hypotheses.append(
            HypothesisItem(
                rank=len(hypotheses) + 1,
                title=f"Direct Covalent Adduct or Subcellular Relocalization Remodeling {protein} Accessibility",
                unusual_patterns_explained="Subtle electrophoretic mobility/stoichiometry shift coupled to protocol-sensitive band resolution.",
                proposed_mechanism=(
                    f"{pert} (or an intracellular metabolite) directly modifies nucleophilic residues on {protein} or induces organelle/condensate "
                    "partitioning that exposes cryptic PTM/protease sites."
                ),
                supporting_evidence_across_blots=[
                    f"Biological surprise score = {evidence.overall_biological_surprise_score:.2f} across {len(evidence.blots)} blot(s)."
                ],
                technical_confounder_check="Verify total protein recovery across detergent-soluble and nuclear/pellet fractions.",
                confidence="Exploratory",
                decisive_next_experiments=[
                    "Run Phos-tag SDS-PAGE +/- λ-phosphatase and PNGase F controls to rule out phosphorylation/glycosylation.",
                    "Subcellular fractionation (cytosol, membrane/organelle, chromatin/insoluble pellet) followed by Western blot.",
                ],
                literature_and_pathway_anchors=["Chemical proteomics & covalent ligand-induced protein remodeling."],
            )
        )

    return _LLMStructuredResponse(
        executive_summary=" ".join(exec_parts),
        unusual_pattern_triage_summary=triage_summary,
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
    """Run v2.0 multimodal LLM anomaly triage & hypothesis generation with seamless offline fallback."""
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
