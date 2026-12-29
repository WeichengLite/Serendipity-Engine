"""Pydantic v2.0 data models for Western Blot Unusual Pattern & Biological Anomaly Discovery.

Covers:
- Rich experimental metadata (cell line, perturbation, dose/time kinetics, expected textbook outcome, pre-WB protocol)
- Layer 1A: Band-shift & lane densitometry (`SingleBlotAnalysis`)
- Layer 1B: 5-Class Unusual Pattern & Anomaly Discovery (`UnusualPatternFinding`, `ExpectationCheckResult`)
- Layer 2: Multi-provider multimodal biological triage & hypothesis generation (`AgentAnalysisReport`)
"""

from __future__ import annotations

from typing import Literal, Optional, Union
from pydantic import BaseModel, Field

AnomalyTaxonomyClass = Literal[
    "species_topology_anomaly",
    "kinetics_dose_paradox",
    "cross_blot_stoichiometric_paradox",
    "expectation_violation_surprise",
    "technical_artifact_anomaly",
]

AnomalyVerdict = Literal[
    "unexpected_biology",
    "technical_artifact",
    "ambiguous_needs_control",
]


class LadderMarker(BaseModel):
    """Calibration rung mapping vertical migration position y_norm in [0, 1] to molecular weight (kDa)."""

    kda: float = Field(..., gt=0, description="Molecular weight marker value in kDa")
    y_norm: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized vertical position from top (0.0) to bottom (1.0) of cropped blot box",
    )


class LaneSpec(BaseModel):
    """Metadata for a single vertical lane, supporting categorical conditions AND quantitative dose/time series."""

    index: int = Field(..., ge=0, description="0-based left-to-right lane index")
    label: str = Field(..., description="Short display label, e.g. 'Ctrl-1', 'BRD1732-1', or '1.0 µM'")
    condition: str = Field(..., description="Experimental treatment condition, e.g. 'Control' or 'BRD1732'")
    is_control: bool = Field(default=False, description="True if this lane is a baseline/untreated control")
    replicate_id: str = Field(default="rep1", description="Replicate identifier, e.g. 'rep1', 'rep2'")
    dose_value: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Optional numeric dose concentration for dose-response kinetics / Hook-effect detection",
    )
    dose_unit: str = Field(default="µM", description="Concentration unit when dose_value is provided")
    time_hours: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Optional treatment time in hours for biphasic rebound / time-course paradox detection",
    )


class TechnicalProtocol(BaseModel):
    """Pre-WB technical and sample-preparation parameters critical for artifact vs. biology judgment."""

    gel_type: str = Field(
        default="4-12% Bis-Tris gradient",
        description="Gel acrylamide percentage & buffer chemistry (e.g., '4-12% Bis-Tris', '12% Bis-Tris', 'Phos-tag')",
    )
    running_buffer: str = Field(
        default="MES SDS running buffer",
        description="Running buffer (e.g., MES resolves low-MW 3-30 kDa better than MOPS)",
    )
    lysis_buffer: str = Field(
        default="Denaturing SDS / RIPA lysis buffer",
        description="Cell lysis buffer composition",
    )
    reducing_and_boiling: str = Field(
        default="Reducing (DTT/BME) + 95°C 5 min",
        description="Whether samples were reduced and boiled prior to loading",
    )
    protease_inhibitors: bool = Field(default=True, description="Protease inhibitor cocktail included in lysis")
    phosphatase_inhibitors: bool = Field(default=True, description="Phosphatase inhibitors included in lysis")
    dub_or_cysteine_alkylator: bool = Field(
        default=False,
        description="DUB inhibitor / NEM / IAA included during lysis (important for ubiquitin conjugates)",
    )
    primary_antibody: str = Field(default="Anti-Ubiquitin", description="Primary antibody target / clone")
    antibody_notes: str = Field(default="", description="Epitope specificity or cross-reactivity notes")


class BlotInput(BaseModel):
    """Configuration and image reference(s) for one Western blot membrane/panel."""

    blot_id: str
    title: str
    image_path: str
    roi_box: Optional[tuple[float, float, float, float]] = Field(
        default=None,
        description="Optional normalized (x0, y0, x1, y1) crop inside image_path for the target blot area",
    )
    loading_control_name: Optional[str] = Field(default=None, description="e.g., 'GAPDH', 'Beta-Actin', 'Vinculin'")
    loading_control_image_path: Optional[str] = None
    loading_roi_box: Optional[tuple[float, float, float, float]] = None
    target_protein: str = Field(..., description="Target protein probed on this blot")
    target_role: Literal["primary_target", "modified_form_or_ptm", "pathway_partner"] = Field(
        default="primary_target",
        description="Role of target protein in multi-blot comparisons (enables phospho-vs-total stoichiometry checks)",
    )
    expected_canonical_kda: Optional[float] = Field(
        default=None,
        gt=0,
        description="Expected unmodified canonical molecular weight in kDa (e.g., 8.6 for Ubiquitin)",
    )
    lanes: list[LaneSpec]
    ladder_markers: list[LadderMarker] = Field(default_factory=list)
    protocol: TechnicalProtocol = Field(default_factory=TechnicalProtocol)


class ExperimentContext(BaseModel):
    """Biological, perturbation, expectation, and disease metadata shared across blots."""

    scientific_question: str = Field(
        ...,
        description="Core question uniting the blots, e.g. 'What unusual ubiquitin patterns does BRD1732 induce?'",
    )
    cell_line: str = Field(default="Human cancer cell line (e.g., MM.1S / HEK293T)", description="Cell line or tissue")
    cell_line_background: str = Field(
        default="",
        description="Lineage, driver mutations, proteasome/UPS sensitivity, or baseline pathway state",
    )
    perturbation_name: str = Field(..., description="Compound, genetic perturbation, or stimulus (e.g., 'BRD1732')")
    perturbation_mechanism_class: Literal[
        "unknown_or_novel_small_molecule",
        "degrader_or_protac_or_molecular_glue",
        "enzyme_or_kinase_inhibitor",
        "dub_or_protease_or_phosphatase_inhibitor",
        "genetic_knockdown_or_knockout",
        "activator_or_stressor",
    ] = Field(
        default="unknown_or_novel_small_molecule",
        description="Perturbation class used to infer textbook baseline expectations when not explicitly specified",
    )
    perturbation_details: str = Field(
        default="",
        description="Dose, treatment time, co-treatments, or known chemical class",
    )
    expected_textbook_outcome: str = Field(
        default="",
        description="Optional explicit hypothesis/expectation prior to seeing the blot (e.g. 'Monotonic target loss')",
    )
    targeted_disease: str = Field(
        default="Cancer / Ubiquitin-Proteasome System (UPS) dysregulation",
        description="Disease or therapeutic area context",
    )
    additional_notes: str = Field(default="", description="Any prior observations or orthogonal assay hints")


class DetectedBand(BaseModel):
    """Single detected protein band peak within a lane."""

    band_id: str
    y_norm: float = Field(..., description="Sub-pixel intensity-weighted peak center in [0, 1]")
    y_px: float = Field(..., description="Sub-pixel vertical position in cropped blot pixels")
    estimated_kda: Optional[float] = None
    delta_kda_from_canonical: Optional[float] = None
    integrated_intensity: float = Field(..., description="Background-subtracted area under the band peak")
    normalized_intensity: float = Field(..., description="Intensity normalized by loading control factor")
    peak_height: float
    fwhm_y_norm: float = Field(..., description="Full width at half maximum in normalized gel height units")
    saturated_pixel_fraction: float = Field(default=0.0, description="Fraction of near-saturated pixels in peak ROI")
    hollow_center_ratio: float = Field(
        default=1.0,
        description="Ratio of 2D band core signal to surrounding rim signal (< 0.74 indicates ECL burnout hollow band)",
    )
    void_puncture_fraction: float = Field(
        default=0.0,
        description="Fraction of localized near-zero void pixels embedded inside strong band interior (transfer bubble)",
    )
    band_role: Literal[
        "canonical_species",
        "upshifted_species",
        "downshifted_cleavage_species",
        "stacking_well_aggregate",
        "secondary_species",
    ] = "secondary_species"


class LaneMeasurement(BaseModel):
    """Quantitative measurements extracted from one lane."""

    lane_index: int
    label: str
    condition: str
    is_control: bool
    replicate_id: str
    dose_value: Optional[float] = None
    dose_unit: str = "µM"
    time_hours: Optional[float] = None
    loading_control_intensity: Optional[float] = None
    loading_norm_factor: float = 1.0
    total_lane_signal: float
    normalized_total_signal: float
    well_origin_signal_fraction: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Fraction of lane signal retained at top well/stacking boundary y_norm in [0.0, 0.08]",
    )
    smear_index: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of lane signal outside discrete resolved band windows (poly-PTM / degradation smear)",
    )
    bands: list[DetectedBand] = Field(default_factory=list)
    canonical_band_kda: Optional[float] = None
    canonical_band_y_norm: Optional[float] = None
    canonical_band_fwhm: Optional[float] = None
    upper_to_canonical_ratio: Optional[float] = None
    lower_to_canonical_ratio: Optional[float] = None
    profile_y_norm: list[float] = Field(default_factory=list, description="Downsampled y grid for plotting")
    profile_signal: list[float] = Field(default_factory=list, description="Downsampled baseline-corrected intensity")


class QCFlag(BaseModel):
    """Automated technical quality-control or protocol-confounder flag."""

    severity: Literal["info", "warning", "critical"]
    category: str
    message: str


class ConditionShiftSummary(BaseModel):
    """Quantitative comparison of a treated condition against control lanes within one blot."""

    condition: str
    control_condition: str
    n_treated_lanes: int
    n_control_lanes: int
    total_signal_fold_change: float
    canonical_band_fold_change: Optional[float] = None
    newly_induced_or_enriched_bands_kda: list[float] = Field(default_factory=list)
    depleted_bands_kda: list[float] = Field(default_factory=list)
    cleavage_or_lower_bands_kda: list[float] = Field(default_factory=list)
    upper_to_canonical_ratio_control: Optional[float] = None
    upper_to_canonical_ratio_treated: Optional[float] = None
    upper_ratio_delta: Optional[float] = None
    canonical_mobility_shift_kda: Optional[float] = None
    canonical_mobility_shift_px: Optional[float] = None
    canonical_fwhm_ratio: Optional[float] = Field(
        default=None,
        description="Treated vs control canonical band FWHM ratio (> 1.45 indicates micro-heterogeneity broadening)",
    )
    well_aggregate_delta: float = 0.0
    smear_index_delta: float = 0.0
    detected_shift_categories: list[str] = Field(default_factory=list)
    replicate_consistency_note: str = ""


class SingleBlotAnalysis(BaseModel):
    """Complete structured CV + QC evidence for a single blot."""

    blot_id: str
    title: str
    target_protein: str
    target_role: str = "primary_target"
    gel_type: str
    cropped_width_px: int
    cropped_height_px: int
    has_loading_control: bool
    loading_control_name: Optional[str] = None
    lanes: list[LaneMeasurement]
    condition_shifts: list[ConditionShiftSummary]
    qc_flags: list[QCFlag] = Field(default_factory=list)


class UnusualPatternFinding(BaseModel):
    """v2.0 First-Class Unusual Pattern or Anomaly detected across 1D profiles, 2D morphology, kinetics, or blots."""

    pattern_id: str
    taxonomy_class: AnomalyTaxonomyClass
    pattern_subtype: str = Field(..., description="Machine-readable subtype, e.g. 'hook_effect_bell_curve'")
    title: str = Field(..., description="Human-readable pattern headline")
    verdict: AnomalyVerdict = Field(
        ...,
        description="Triage classification: 'unexpected_biology', 'technical_artifact', or 'ambiguous_needs_control'",
    )
    surprise_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized anomaly / biological-surprise magnitude from 0.0 to 1.0",
    )
    affected_blots: list[str] = Field(default_factory=list)
    affected_lanes: list[str] = Field(default_factory=list)
    quantitative_evidence: dict[str, Union[float, int, str]] = Field(default_factory=dict)
    mechanistic_or_technical_interpretation: str
    recommended_verification: str


class ExpectationCheckResult(BaseModel):
    """v2.0 Explicit comparison between expected textbook behavior and observed gel patterns."""

    baseline_expectation: str
    observed_reality: str
    expectation_violated: bool
    surprise_headline: str


class BlotEvidencePayload(BaseModel):
    """v2.0 Standardized intermediate JSON bridging Layer 1 (CV + Anomaly Discovery) and Layer 2 (Bio-Agents)."""

    schema_version: str = "2.0.0"
    experiment: ExperimentContext
    blots: list[SingleBlotAnalysis]
    unusual_patterns: list[UnusualPatternFinding] = Field(default_factory=list)
    expectation_check: Optional[ExpectationCheckResult] = None
    overall_biological_surprise_score: float = Field(default=0.0, ge=0.0, le=1.0)
    overall_technical_artifact_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    cross_blot_qc_flags: list[QCFlag] = Field(default_factory=list)
    external_bio_context: list[str] = Field(default_factory=list)


class HypothesisItem(BaseModel):
    """A testable biological hypothesis explaining the observed unusual Western blot patterns."""

    rank: int
    title: str
    unusual_patterns_explained: str = Field(
        ...,
        alias="shift_pattern_explained",
        description="Which unusual patterns / anomalies / shifts this hypothesis accounts for",
    )
    proposed_mechanism: str
    supporting_evidence_across_blots: list[str]
    technical_confounder_check: str
    confidence: Literal["High", "Medium", "Exploratory"] = "Medium"
    decisive_next_experiments: list[str]
    literature_and_pathway_anchors: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}

    @property
    def shift_pattern_explained(self) -> str:
        return self.unusual_patterns_explained


class AgentAnalysisReport(BaseModel):
    """v2.0 Final report combining CV BlotEvidence, Unusual Pattern Triage, and Ranked Biological Hypotheses."""

    report_version: str = "2.0.0"
    evidence: BlotEvidencePayload
    executive_summary: str
    unusual_pattern_triage_summary: str = ""
    cross_blot_synthesis: str
    artifact_vs_biology_judgment: str
    hypotheses: list[HypothesisItem]
    provider: str
    model: str
