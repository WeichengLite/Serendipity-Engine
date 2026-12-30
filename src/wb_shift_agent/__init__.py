"""Serendipity Engine v3.0: General Life-Science Unusual Pattern, Anomaly Forensics & Precedent-Guided Discovery."""

from .anomaly import discover_unusual_patterns
from .multi_assay import analyze_multi_assay_dataset
from .pipeline import extract_blot_evidence, run_wb_agent_pipeline
from .precedents import (
    HISTORICAL_SERENDIPITY_BANK,
    match_historical_precedents,
    search_precedents,
)
from .presets import (
    DEMO_PRESET_CATALOG,
    MULTI_ASSAY_PRESET_CATALOG,
    load_artifact_triage_demo_preset,
    load_brd1732_demo_preset,
    load_brd1732_natchembio_sar_ko_preset,
    load_demo_preset_by_id,
    load_multi_assay_preset_by_id,
    load_protac_hook_demo_preset,
)
from .schemas import (
    AgentAnalysisReport,
    BlotEvidencePayload,
    BlotInput,
    ExpectationCheckResult,
    ExperimentContext,
    LadderMarker,
    LaneSpec,
    MultiAssayDataset,
    MultiAssayRecord,
    SerendipityPrecedent,
    TechnicalProtocol,
    UnusualPatternFinding,
)

__version__ = "0.3.0"

__all__ = [
    "__version__",
    "AgentAnalysisReport",
    "BlotEvidencePayload",
    "BlotInput",
    "DEMO_PRESET_CATALOG",
    "ExpectationCheckResult",
    "ExperimentContext",
    "HISTORICAL_SERENDIPITY_BANK",
    "LadderMarker",
    "LaneSpec",
    "MULTI_ASSAY_PRESET_CATALOG",
    "MultiAssayDataset",
    "MultiAssayRecord",
    "SerendipityPrecedent",
    "TechnicalProtocol",
    "UnusualPatternFinding",
    "analyze_multi_assay_dataset",
    "discover_unusual_patterns",
    "extract_blot_evidence",
    "load_artifact_triage_demo_preset",
    "load_brd1732_demo_preset",
    "load_brd1732_natchembio_sar_ko_preset",
    "load_demo_preset_by_id",
    "load_multi_assay_preset_by_id",
    "load_protac_hook_demo_preset",
    "match_historical_precedents",
    "run_wb_agent_pipeline",
    "search_precedents",
]
