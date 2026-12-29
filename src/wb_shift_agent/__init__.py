"""WB-Shift-Agent v2.0: Multimodal Western Blot Unusual Pattern, Shift & Biological Anomaly Discovery Engine."""

from .anomaly import discover_unusual_patterns
from .pipeline import extract_blot_evidence, run_wb_agent_pipeline
from .presets import (
    DEMO_PRESET_CATALOG,
    load_artifact_triage_demo_preset,
    load_brd1732_demo_preset,
    load_demo_preset_by_id,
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
    TechnicalProtocol,
    UnusualPatternFinding,
)

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "AgentAnalysisReport",
    "BlotEvidencePayload",
    "BlotInput",
    "DEMO_PRESET_CATALOG",
    "ExpectationCheckResult",
    "ExperimentContext",
    "LadderMarker",
    "LaneSpec",
    "TechnicalProtocol",
    "UnusualPatternFinding",
    "discover_unusual_patterns",
    "extract_blot_evidence",
    "load_artifact_triage_demo_preset",
    "load_brd1732_demo_preset",
    "load_demo_preset_by_id",
    "load_protac_hook_demo_preset",
    "run_wb_agent_pipeline",
]
