"""Pre-loaded Real-World Western Blot Demo Preset: BRD1732 Ubiquitin Gel Comparison.

Uses the two complementary Western blots from the user's BRD1732 study:
- Gel 1: 4–12% Bis-Tris gradient gel (Ubiquitin + GAPDH loading control; untreated vs BRD1732)
- Gel 2: 12% Bis-Tris gel (Ubiquitin across two biological replicate pairs: Ctrl, BRD1732, Ctrl, BRD1732)
"""

from __future__ import annotations

from pathlib import Path

from .schemas import (
    BlotInput,
    ExperimentContext,
    LadderMarker,
    LaneSpec,
    TechnicalProtocol,
)


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_brd1732_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Return pre-configured ExperimentContext and both BRD1732 BlotInputs ready for instant analysis."""
    ex_dir = get_project_root() / "examples" / "brd1732"

    experiment = ExperimentContext(
        scientific_question=(
            "How does small-molecule perturbation BRD1732 alter cellular ubiquitin species and electrophoretic "
            "migration across complementary Bis-Tris gel architectures, and what biological mechanism explains "
            "both the ~17 kDa induced band and the monomer shift?"
        ),
        cell_line="Human cancer cells (UPS / proteostasis model)",
        cell_line_background="Active ubiquitin-proteasome system (UPS); high sensitivity to ubiquitin chain/pool perturbation.",
        perturbation_name="BRD1732",
        perturbation_details="BRD1732 treatment (●) vs. vehicle/DMSO control (○) under denaturing whole-cell extraction.",
        targeted_disease="Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics",
        additional_notes=(
            "Both blots probe Ubiquitin for the same BRD1732 question using two different Bis-Tris acrylamide "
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
        loading_control_name=None,
        loading_control_image_path=None,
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
