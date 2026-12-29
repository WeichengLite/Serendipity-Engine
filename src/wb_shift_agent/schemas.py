"""Pydantic data models for Western Blot inputs, technical metadata, CV BlotEvidence, and AI hypotheses.

Designed so Phase 1 (CV + single-pass multimodal reasoning) outputs a clean `BlotEvidencePayload`
that plugs directly into Phase 2 (multi-agent Generate -> Critique -> Rank biological reasoning).
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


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
    """Metadata for a single vertical lane in a Western blot."""

    index: int = Field(..., ge=0, description="0-based left-to-right lane index")
    label: str = Field(..., description="Short display label, e.g. 'Ctrl-1' or 'BRD1732-1'")
    condition: str = Field(..., description="Experimental treatment condition, e.g. 'Control' or 'BRD1732'")
    is_control: bool = Field(default=False, description="True if this lane is a baseline/untreated control")
    replicate_id: str = Field(default="rep1", description="Replicate identifier, e.g. 'rep1', 'rep2'")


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
    expected_canonical_kda: Optional[float] = Field(
        default=None,
        gt=0,
        description="Expected unmodified canonical molecular weight in kDa (e.g., 8.6 for Ubiquitin)",
    )
    lanes: list[LaneSpec]
    ladder_markers: list[LadderMarker] = Field(default_factory=list)
    protocol: TechnicalProtocol = Field(default_factory=TechnicalProtocol)


class ExperimentContext(BaseModel):
    """Biological, perturbation, and disease metadata shared across blots for the same scientific question."""

    scientific_question: str = Field(
        ...,
        description="Core question uniting the blots, e.g. 'How does BRD1732 alter ubiquitin species in cells?'",
    )
    cell_line: str = Field(default="Human cancer cell line (e.g., MM.1S / HEK293T)", description="Cell line or tissue")
    cell_line_background: str = Field(
        default="",
        description="Lineage, driver mutations, proteasome/UPS sensitivity, or baseline pathway state",
    )
    perturbation_name: str = Field(..., description="Compound, genetic perturbation, or stimulus (e.g., 'BRD1732')")
    perturbation_details: str = Field(
        default="",
        description="Dose, treatment time, co-treatments, or known chemical class",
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
    band_role: Literal[
        "canonical_species",
        "upshifted_species",
        "downshifted_cleavage_species",
        "secondary_species",
    ] = "secondary_species"


class LaneMeasurement(BaseModel):
    """Quantitative measurements extracted from one lane."""

    lane_index: int
    label: str
    condition: str
    is_control: bool
    replicate_id: str
    loading_control_intensity: Optional[float] = None
    loading_norm_factor: float = 1.0
    total_lane_signal: float
    normalized_total_signal: float
    smear_index: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of lane signal outside discrete resolved band windows (poly-PTM / degradation smear)",
    )
    bands: list[DetectedBand] = Field(default_factory=list)
    canonical_band_kda: Optional[float] = None
    canonical_band_y_norm: Optional[float] = None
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
    canonical_mobility_shift_kda: Optional[float] = Field(
        default=None,
        description="Subtle apparent MW shift of the canonical band itself (treated minus control, in kDa)",
    )
    canonical_mobility_shift_px: Optional[float] = Field(
        default=None,
        description="Subtle vertical shift of canonical band centroid in pixels (negative = shifted upward / higher MW)",
    )
    smear_index_delta: float = 0.0
    detected_shift_categories: list[str] = Field(default_factory=list)
    replicate_consistency_note: str = ""


class SingleBlotAnalysis(BaseModel):
    """Complete structured CV + QC evidence for a single blot."""

    blot_id: str
    title: str
    target_protein: str
    gel_type: str
    cropped_width_px: int
    cropped_height_px: int
    has_loading_control: bool
    loading_control_name: Optional[str] = None
    lanes: list[LaneMeasurement]
    condition_shifts: list[ConditionShiftSummary]
    qc_flags: list[QCFlag] = Field(default_factory=list)


class BlotEvidencePayload(BaseModel):
    """Standardized intermediate JSON bridging Layer 1 (CV + QC) and Layer 2 (Biological Hypothesis Agents)."""

    experiment: ExperimentContext
    blots: list[SingleBlotAnalysis]
    cross_blot_qc_flags: list[QCFlag] = Field(default_factory=list)
    external_bio_context: list[str] = Field(default_factory=list)


class HypothesisItem(BaseModel):
    """A testable biological hypothesis explaining the observed Western blot protein shift patterns."""

    rank: int
    title: str
    shift_pattern_explained: str
    proposed_mechanism: str
    supporting_evidence_across_blots: list[str]
    technical_confounder_check: str
    confidence: Literal["High", "Medium", "Exploratory"] = "Medium"
    decisive_next_experiments: list[str]
    literature_and_pathway_anchors: list[str] = Field(default_factory=list)


class AgentAnalysisReport(BaseModel):
    """Final report combining structured CV BlotEvidence, cross-blot judgment, and biological hypotheses."""

    evidence: BlotEvidencePayload
    executive_summary: str
    cross_blot_synthesis: str
    artifact_vs_biology_judgment: str
    hypotheses: list[HypothesisItem]
    provider: str
    model: str
