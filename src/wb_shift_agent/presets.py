"""v2.0 Pre-Loaded Discovery & Anomaly Triage Demo Presets.

Includes 3 built-in cases:
1. `brd1732`: Real Wet-Lab Paper Case — BRD1732 Two-Gel Ubiquitin Discovery (`4–12%` vs `12% Bis-Tris`)
2. `protac_hook`: Kinetic & Topology Paradox Case — PROTAC Hook Effect + Mid-Dose Poly-Ub Ladder + High-Dose Well Aggregate
3. `artifact_triage`: Technical Artifact vs. True Biology Triage — Rescuing True Cleavage from ECL Burnout, Bubble Void & Gel Smiling
"""

from __future__ import annotations

from pathlib import Path

from .benchmarks import ensure_v2_benchmark_images
from .schemas import (
    BlotInput,
    ExperimentContext,
    LadderMarker,
    LaneSpec,
    TechnicalProtocol,
)

DEMO_PRESET_CATALOG: dict[str, str] = {
    "brd1732": "🧪 Case 1 (Real Paper Data): BRD1732 Multi-Gel Ubiquitin Shift & Gel-Conditional Monomer Adduct",
    "protac_hook": "📈 Case 2 (Kinetic + Topology Paradox): PROTAC Hook Effect, Poly-Ub Ladder & Stacking Aggregate",
    "artifact_triage": "🛡️ Case 3 (Artifact vs. Biology Triage): Cleavage Discovery Amid ECL Burnout, Bubble Void & Smiling",
}


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_brd1732_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Return pre-configured ExperimentContext and both BRD1732 BlotInputs."""
    ex_dir = get_project_root() / "examples" / "brd1732"

    experiment = ExperimentContext(
        scientific_question=(
            "What unusual ubiquitin patterns does BRD1732 induce across complementary Bis-Tris gel architectures, "
            "and what biological mechanism explains both the ~17 kDa covalent species and the gel-conditional monomer shift?"
        ),
        cell_line="Human cancer cells (UPS / proteostasis model)",
        cell_line_background="Active ubiquitin-proteasome system (UPS); sensitive to ubiquitin pool & deubiquitinase perturbation.",
        perturbation_name="BRD1732",
        perturbation_mechanism_class="unknown_or_novel_small_molecule",
        perturbation_details="BRD1732 treatment (●) vs. vehicle/DMSO control (○) under denaturing whole-cell extraction.",
        expected_textbook_outcome=(
            "Stable monomeric free Ubiquitin pool at ~8.6 kDa (or broad high-MW poly-Ub smear >50 kDa if proteasome is blocked), "
            "without discrete ~17 kDa dimer accumulation or monomer mass shift."
        ),
        targeted_disease="Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics",
        additional_notes=(
            "Two valid blots probe Ubiquitin for the same BRD1732 question using complementary Bis-Tris acrylamide "
            "architectures: a 4–12% gradient gel with GAPDH loading control, and a 12% fixed Bis-Tris gel with "
            "two biological replicate pairs for higher low-MW resolution."
        ),
    )

    blot1 = BlotInput(
        blot_id="brd1732_gel1_4_12",
        title="Panel A (Left): 4–12% Bis-Tris Gel",
        image_path=str(ex_dir / "gel1_4_12_bistris_ubiquitin.png"),
        loading_control_name="GAPDH (~30–37 kDa)",
        loading_control_image_path=str(ex_dir / "gel1_4_12_bistris_gapdh.png"),
        target_protein="Ubiquitin",
        expected_canonical_kda=8.6,
        lanes=[
            LaneSpec(index=0, label="Ctrl (○)", condition="Control", is_control=True, replicate_id="rep1"),
            LaneSpec(index=1, label="BRD1732 (●)", condition="BRD1732", is_control=False, replicate_id="rep1"),
        ],
        ladder_markers=[
            LadderMarker(kda=25.0, y_norm=0.015),
            LadderMarker(kda=15.0, y_norm=0.424),
            LadderMarker(kda=10.0, y_norm=0.760),
        ],
        protocol=TechnicalProtocol(
            gel_type="4–12% Bis-Tris gradient gel",
            running_buffer="MES SDS running buffer",
            lysis_buffer="Denaturing whole-cell SDS / RIPA lysis",
            reducing_and_boiling="Reducing (DTT/BME) + 95°C 5 min",
            protease_inhibitors=True,
            phosphatase_inhibitors=True,
            dub_or_cysteine_alkylator=False,
            primary_antibody="Anti-Ubiquitin (plus Anti-GAPDH loading control)",
            antibody_notes="Detects both free monomeric ubiquitin (~8.6 kDa) and dimeric/conjugated ubiquitin (~17 kDa).",
        ),
    )

    blot2 = BlotInput(
        blot_id="brd1732_gel2_12pct",
        title="Panel A (Right): 12% Bis-Tris Gel (Replicates)",
        image_path=str(ex_dir / "gel2_12_bistris_ubiquitin.png"),
        target_protein="Ubiquitin",
        expected_canonical_kda=8.6,
        lanes=[
            LaneSpec(index=0, label="Ctrl-1 (○)", condition="Control", is_control=True, replicate_id="rep1"),
            LaneSpec(index=1, label="BRD1732-1 (●)", condition="BRD1732", is_control=False, replicate_id="rep1"),
            LaneSpec(index=2, label="Ctrl-2 (○)", condition="Control", is_control=True, replicate_id="rep2"),
            LaneSpec(index=3, label="BRD1732-2 (●)", condition="BRD1732", is_control=False, replicate_id="rep2"),
        ],
        ladder_markers=[
            LadderMarker(kda=15.0, y_norm=0.214),
            LadderMarker(kda=10.0, y_norm=0.682),
        ],
        protocol=TechnicalProtocol(
            gel_type="12% Bis-Tris fixed-percentage gel",
            running_buffer="MES SDS running buffer",
            lysis_buffer="Denaturing whole-cell SDS / RIPA lysis",
            reducing_and_boiling="Reducing (DTT/BME) + 95°C 5 min",
            protease_inhibitors=True,
            phosphatase_inhibitors=True,
            dub_or_cysteine_alkylator=False,
            primary_antibody="Anti-Ubiquitin",
            antibody_notes="Higher 12% acrylamide density expands the 8–18 kDa migration window across 2 replicate pairs.",
        ),
    )

    return experiment, [blot1, blot2]


def load_protac_hook_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 2: PROTAC 6-point dose response showing Hook reversal, mid-dose poly-Ub ladder, and high-dose well aggregate."""
    paths = ensure_v2_benchmark_images(get_project_root())

    experiment = ExperimentContext(
        scientific_question=(
            "Why does heterobifunctional degrader MZ-Degrader-7 fail to clear OncoTarget-65 at 2.5–10 µM despite "
            "strong clearance at 0.1–0.5 µM, and what are the extra high-MW and well-origin bands?"
        ),
        cell_line="MV4-11 (AML leukemia line)",
        cell_line_background="CRBN-wildtype, high proteasomal flux, dependent on OncoTarget-65.",
        perturbation_name="MZ-Degrader-7 (CRBN-recruiting PROTAC)",
        perturbation_mechanism_class="degrader_or_protac_or_molecular_glue",
        perturbation_details="6 h log-dose titration: 0, 0.02, 0.1, 0.5, 2.5, 10 µM.",
        expected_textbook_outcome="Monotonic dose-dependent degradation of 65 kDa target saturating near 0% remaining at 10 µM.",
        targeted_disease="Acute Myeloid Leukemia (AML)",
    )

    doses = [0.0, 0.02, 0.1, 0.5, 2.5, 10.0]
    lanes = [
        LaneSpec(
            index=i,
            label="DMSO" if d == 0.0 else f"{d:g} µM",
            condition="Control" if d == 0.0 else "MZ-Degrader-7",
            is_control=(d == 0.0),
            dose_value=d,
            dose_unit="µM",
        )
        for i, d in enumerate(doses)
    ]

    blot = BlotInput(
        blot_id="protac_hook_blot",
        title="OncoTarget-65 Dose-Response (6 h Titration)",
        image_path=str(paths["protac_target"]),
        loading_control_name="Beta-Actin (42 kDa)",
        loading_control_image_path=str(paths["protac_actin"]),
        target_protein="OncoTarget-65",
        expected_canonical_kda=65.0,
        lanes=lanes,
        ladder_markers=[
            LadderMarker(kda=180.0, y_norm=0.06),
            LadderMarker(kda=95.0, y_norm=0.28),
            LadderMarker(kda=65.0, y_norm=0.62),
            LadderMarker(kda=40.0, y_norm=0.88),
        ],
        protocol=TechnicalProtocol(
            gel_type="4–12% Tris-Glycine SDS-PAGE",
            running_buffer="Tris-Glycine SDS",
            lysis_buffer="RIPA + 1% SDS whole-cell lysis",
            reducing_and_boiling="Reducing (50 mM DTT) + 95°C 5 min",
            protease_inhibitors=True,
            phosphatase_inhibitors=True,
            dub_or_cysteine_alkylator=True,
            primary_antibody="Anti-OncoTarget-65 monoclonal",
        ),
    )
    return experiment, [blot]


def load_artifact_triage_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 3: Separating true proteolytic cleavage from ECL burnout hollow band, transfer bubble void, and gel smiling."""
    paths = ensure_v2_benchmark_images(get_project_root())

    experiment = ExperimentContext(
        scientific_question=(
            "Several unusual features appear on this 5-lane GSDMD/Substrate blot after Stressor-9 treatment "
            "(band splitting in Lane 2, a missing bite in Lane 4, curved outer lanes, and a ~25 kDa lower band in Lanes 3–4). "
            "Which anomalies are technical artifacts vs. real biological cleavage?"
        ),
        cell_line="THP-1 macrophages",
        cell_line_background="Inflammasome-competent myeloid cells.",
        perturbation_name="Stressor-9",
        perturbation_mechanism_class="activator_or_stressor",
        perturbation_details="5 µM Stressor-9 for 4 h (Lanes 3–4) vs. Vehicle Controls (Lanes 1, 2, 5).",
        expected_textbook_outcome="Intact 53 kDa precursor unless regulated inflammatory protease cleavage is triggered.",
        targeted_disease="Innate immune pyroptosis / inflammatory signaling",
    )

    blot = BlotInput(
        blot_id="triage_blot_1",
        title="Substrate-53 Blot (HRP-ECL Detection, High Voltage Run)",
        image_path=str(paths["artifact_triage"]),
        target_protein="Gasdermin-Substrate-53",
        expected_canonical_kda=53.0,
        lanes=[
            LaneSpec(index=0, label="Ctrl-1", condition="Control", is_control=True, replicate_id="rep1"),
            LaneSpec(index=1, label="Ctrl-2 (HiLoad)", condition="Control", is_control=True, replicate_id="rep2"),
            LaneSpec(index=2, label="Stressor-1", condition="Stressor-9", is_control=False, replicate_id="rep1"),
            LaneSpec(index=3, label="Stressor-2", condition="Stressor-9", is_control=False, replicate_id="rep2"),
            LaneSpec(index=4, label="Ctrl-3", condition="Control", is_control=True, replicate_id="rep3"),
        ],
        ladder_markers=[
            LadderMarker(kda=75.0, y_norm=0.18),
            LadderMarker(kda=53.0, y_norm=0.40),
            LadderMarker(kda=25.0, y_norm=0.73),
            LadderMarker(kda=15.0, y_norm=0.90),
        ],
        protocol=TechnicalProtocol(
            gel_type="10% Tris-Glycine SDS-PAGE (run at 180V)",
            running_buffer="Tris-Glycine SDS",
            lysis_buffer="NP-40 lysis buffer + Complete protease inhibitor cocktail",
            reducing_and_boiling="Reducing (BME) + 95°C 5 min",
            protease_inhibitors=True,
            phosphatase_inhibitors=True,
            primary_antibody="Anti-Substrate-53 (1:500 + concentrated HRP-secondary + Pico ECL)",
        ),
    )
    return experiment, [blot]


def load_demo_preset_by_id(preset_id: str) -> tuple[ExperimentContext, list[BlotInput]]:
    """Load any of the 3 v2.0 built-in demo cases by key."""
    if preset_id == "brd1732":
        return load_brd1732_demo_preset()
    if preset_id == "protac_hook":
        return load_protac_hook_demo_preset()
    if preset_id == "artifact_triage":
        return load_artifact_triage_demo_preset()
    raise ValueError(f"Unknown demo preset '{preset_id}'. Valid keys: {list(DEMO_PRESET_CATALOG.keys())}")
