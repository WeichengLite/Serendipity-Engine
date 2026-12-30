"""Pydantic v3.0 data models for the General Life-Science Serendipity Engine.

Supports:
- Deep Western Blot & Gel Forensics (#0–#42):
  - Mathematical Centroid-vs-Thickening Symmetry Test (`y_top_hm_norm`, `y_bot_hm_norm`, `centroid_vs_thickening_ratio`)
  - SAR / Stereoisomer & Genetic Knockout Specificity Filters (`LaneSpec.perturbation_role`)
  - Reverse/faster lipidation shifts (LC3-II), molecular-glue band erasure (CR8/IMiDs), paradoxical kinase surges, oscillations
- General Multi-Assay Serendipity Inputs (#37–#50):
  - Untargeted LC-MS metabolomics/proteomics volcano/peak tables, negative-control/ribozyme/RNAi assays,
    single-cell rare high-effect micro-clusters, and plate-reader dose/time curves
- 51-Case Historical Serendipity Precedent Matcher (`SerendipityPrecedent`)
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
    "multi_assay_outlier_or_control_anomaly",
]

AnomalyVerdict = Literal[
    "unexpected_biology",
    "technical_artifact",
    "ambiguous_needs_control",
]

PerturbationRole = Literal[
    "vehicle_control",
    "active_perturbation",
    "inactive_analog_or_enantiomer",
    "genetic_ko_or_rescue_control",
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
    """Metadata for a single vertical lane, supporting conditions, dose/time series, and SAR/genetic specificity roles."""

    index: int = Field(..., ge=0, description="0-based left-to-right lane index")
    label: str = Field(..., description="Short display label, e.g. 'BRD 5µM', 'BRD-E 5µM', 'E2-KO 5µM'")
    condition: str = Field(..., description="Experimental treatment or genotype+treatment group")
    is_control: bool = Field(default=False, description="True if this lane is a baseline/untreated vehicle control")
    perturbation_role: PerturbationRole = Field(
        default="active_perturbation",
        description="Role for SAR/KO specificity validation: vehicle_control, active_perturbation, inactive_analog_or_enantiomer, or genetic_ko_or_rescue_control",
    )
    replicate_id: str = Field(default="rep1", description="Replicate identifier")
    dose_value: Optional[float] = Field(default=None, ge=0.0)
    dose_unit: str = Field(default="µM")
    time_hours: Optional[float] = Field(default=None, ge=0.0)


class TechnicalProtocol(BaseModel):
    """Pre-WB technical and sample-preparation parameters critical for artifact vs. biology judgment."""

    gel_type: str = Field(default="4-12% Bis-Tris gradient")
    running_buffer: str = Field(default="MES SDS running buffer")
    lysis_buffer: str = Field(default="Denaturing SDS / RIPA lysis buffer")
    reducing_and_boiling: str = Field(default="Reducing (DTT/BME) + 95°C 5 min")
    protease_inhibitors: bool = Field(default=True)
    phosphatase_inhibitors: bool = Field(default=True)
    dub_or_cysteine_alkylator: bool = Field(default=False)
    primary_antibody: str = Field(default="Anti-Ubiquitin")
    antibody_notes: str = Field(default="")


class BlotInput(BaseModel):
    """Configuration and image reference(s) for one Western blot or gel membrane/panel."""

    blot_id: str
    title: str
    image_path: str
    roi_box: Optional[tuple[float, float, float, float]] = None
    loading_control_name: Optional[str] = None
    loading_control_image_path: Optional[str] = None
    loading_roi_box: Optional[tuple[float, float, float, float]] = None
    target_protein: str
    target_role: Literal["primary_target", "modified_form_or_ptm", "pathway_partner"] = "primary_target"
    expected_canonical_kda: Optional[float] = Field(default=None, gt=0)
    lanes: list[LaneSpec]
    ladder_markers: list[LadderMarker] = Field(default_factory=list)
    protocol: TechnicalProtocol = Field(default_factory=TechnicalProtocol)


class ExperimentContext(BaseModel):
    """Biological, perturbation, expectation, and disease metadata shared across assays."""

    scientific_question: str
    cell_line: str = Field(default="Human cancer cell line")
    cell_line_background: str = Field(default="")
    perturbation_name: str
    perturbation_mechanism_class: Literal[
        "unknown_or_novel_small_molecule",
        "degrader_or_protac_or_molecular_glue",
        "enzyme_or_kinase_inhibitor",
        "dub_or_protease_or_phosphatase_inhibitor",
        "genetic_knockdown_or_knockout",
        "activator_or_stressor",
    ] = "unknown_or_novel_small_molecule"
    perturbation_details: str = Field(default="")
    expected_textbook_outcome: str = Field(default="")
    targeted_disease: str = Field(default="Cancer / Proteostasis & Signaling")
    additional_notes: str = Field(default="")


class DetectedBand(BaseModel):
    """Single detected protein/nucleic-acid band peak within a lane, with sub-pixel centroid & half-max edges."""

    band_id: str
    y_norm: float = Field(..., description="Sub-pixel intensity-weighted peak centroid in [0, 1]")
    y_px: float = Field(..., description="Sub-pixel vertical centroid in cropped blot pixels")
    y_top_hm_norm: float = Field(default=0.0, description="Upper half-maximum band edge in [0, 1]")
    y_bot_hm_norm: float = Field(default=0.0, description="Lower half-maximum band edge in [0, 1]")
    estimated_kda: Optional[float] = None
    delta_kda_from_canonical: Optional[float] = None
    integrated_intensity: float
    normalized_intensity: float
    peak_height: float
    fwhm_y_norm: float
    saturated_pixel_fraction: float = 0.0
    hollow_center_ratio: float = 1.0
    void_puncture_fraction: float = 0.0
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
    perturbation_role: PerturbationRole = "active_perturbation"
    replicate_id: str
    dose_value: Optional[float] = None
    dose_unit: str = "µM"
    time_hours: Optional[float] = None
    loading_control_intensity: Optional[float] = None
    loading_norm_factor: float = 1.0
    total_lane_signal: float
    normalized_total_signal: float
    well_origin_signal_fraction: float = Field(default=0.0, ge=0.0, le=1.0)
    smear_index: float = Field(..., ge=0.0, le=1.0)
    bands: list[DetectedBand] = Field(default_factory=list)
    canonical_band_kda: Optional[float] = None
    canonical_band_y_norm: Optional[float] = None
    canonical_band_top_hm_norm: Optional[float] = None
    canonical_band_bot_hm_norm: Optional[float] = None
    canonical_band_fwhm: Optional[float] = None
    upper_to_canonical_ratio: Optional[float] = None
    lower_to_canonical_ratio: Optional[float] = None
    profile_y_norm: list[float] = Field(default_factory=list)
    profile_signal: list[float] = Field(default_factory=list)


class QCFlag(BaseModel):
    severity: Literal["info", "warning", "critical"]
    category: str
    message: str


class ConditionShiftSummary(BaseModel):
    """Quantitative comparison of a condition against vehicle control lanes within one blot."""

    condition: str
    control_condition: str
    perturbation_role: PerturbationRole = "active_perturbation"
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
    top_edge_shift_px: Optional[float] = Field(
        default=None,
        description="Upper half-max edge shift in pixels (negative = moved upward)",
    )
    bottom_edge_shift_px: Optional[float] = Field(
        default=None,
        description="Lower half-max edge shift in pixels (negative = moved upward; positive = widened downward)",
    )
    centroid_vs_thickening_ratio: Optional[float] = Field(
        default=None,
        description="|Δy_centroid| / max(0.5, 0.5 * |ΔFWHM_px|) — distinguishes true centroid shift (>=0.55) from pure symmetrical thickening (<0.35)",
    )
    centroid_shift_symmetry_verdict: Literal[
        "true_centroid_displacement",
        "symmetrical_band_thickening",
        "no_significant_shift",
    ] = "no_significant_shift"
    canonical_fwhm_ratio: Optional[float] = None
    well_aggregate_delta: float = 0.0
    smear_index_delta: float = 0.0
    detected_shift_categories: list[str] = Field(default_factory=list)
    replicate_consistency_note: str = ""


class SingleBlotAnalysis(BaseModel):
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
    """First-Class Unusual Pattern or Serendipity Signal across 1D/2D gels, kinetics, controls, or multi-assay tables."""

    pattern_id: str
    taxonomy_class: AnomalyTaxonomyClass
    pattern_subtype: str
    title: str
    verdict: AnomalyVerdict
    surprise_score: float = Field(..., ge=0.0, le=1.0)
    affected_blots: list[str] = Field(default_factory=list)
    affected_lanes: list[str] = Field(default_factory=list)
    quantitative_evidence: dict[str, Union[float, int, str]] = Field(default_factory=dict)
    mechanistic_or_technical_interpretation: str
    recommended_verification: str


class SerendipityPrecedent(BaseModel):
    """A landmark published discovery from our 51-case Historical Serendipity Memory Bank (#0–#50)."""

    number: int = Field(..., ge=0, le=50)
    precedent_id: str
    title: str
    citation: str
    family: str
    modality: str
    anomaly_tags: list[str] = Field(default_factory=list)
    weird_pattern_observed: str
    why_not_noise: str
    breakthrough_paradigm: str
    decisive_historical_assay: str
    similarity_score: float = Field(default=0.0, description="Relevance match score to current experiment [0, 1]")


class MultiAssayRecord(BaseModel):
    """Row in a general multi-assay serendipity dataset (omics/LC-MS peak, single-cell cluster, control assay, or curve)."""

    feature_or_sample_id: str
    group_or_role: Literal[
        "baseline_or_wt",
        "perturbed",
        "negative_or_no_enzyme_control",
        "positive_control",
        "cell_cluster",
    ] = "perturbed"
    value: float
    reference_value: Optional[float] = None
    fold_change: Optional[float] = None
    p_value_or_fdr: Optional[float] = None
    cell_fraction: Optional[float] = Field(
        default=None,
        description="For single-cell / flow clusters: fraction of total cells in [0, 1]",
    )
    pathway_signal_share: Optional[float] = Field(
        default=None,
        description="For single-cell / spatial clusters: share of total transcript/pathway signal in [0, 1]",
    )
    x_numeric: Optional[float] = Field(default=None, description="Optional dose, time, or radial distance coordinate")
    notes: str = ""


class MultiAssayDataset(BaseModel):
    """General non-blot experimental dataset for Multi-Assay Serendipity Discovery (Families V–VI, #37–#50)."""

    dataset_id: str
    title: str
    assay_modality: Literal[
        "lcms_metabolomics_or_proteomics",
        "negative_control_or_ribozyme_rnai_assay",
        "single_cell_subpopulation_atlas",
        "dose_or_time_signaling_curve",
    ]
    measurement_unit: str = "Relative Signal"
    records: list[MultiAssayRecord]


class ExpectationCheckResult(BaseModel):
    baseline_expectation: str
    observed_reality: str
    expectation_violated: bool
    surprise_headline: str


class BlotEvidencePayload(BaseModel):
    """v3.0 Standardized Serendipity Evidence Payload bridging CV/Multi-Assay Detectors, 51 Precedents, and AI Agents."""

    schema_version: str = "3.0.0"
    modality_mode: Literal["western_blot_or_gel", "multi_assay_tabular", "hybrid"] = "western_blot_or_gel"
    experiment: ExperimentContext
    blots: list[SingleBlotAnalysis] = Field(default_factory=list)
    multi_assay_dataset: Optional[MultiAssayDataset] = None
    unusual_patterns: list[UnusualPatternFinding] = Field(default_factory=list)
    matched_precedents: list[SerendipityPrecedent] = Field(default_factory=list)
    expectation_check: Optional[ExpectationCheckResult] = None
    overall_biological_surprise_score: float = Field(default=0.0, ge=0.0, le=1.0)
    overall_technical_artifact_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    cross_blot_qc_flags: list[QCFlag] = Field(default_factory=list)
    external_bio_context: list[str] = Field(default_factory=list)


class HypothesisItem(BaseModel):
    rank: int
    title: str
    unusual_patterns_explained: str = Field(..., alias="shift_pattern_explained")
    proposed_mechanism: str
    historical_precedent_anchor: str = Field(
        default="",
        description="Closest published precedent from the 51-case bank supporting this mechanistic logic",
    )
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
    report_version: str = "3.0.0"
    evidence: BlotEvidencePayload
    executive_summary: str
    unusual_pattern_triage_summary: str = ""
    cross_blot_synthesis: str
    artifact_vs_biology_judgment: str
    hypotheses: list[HypothesisItem]
    provider: str
    model: str
