"""v3.0 Pre-Loaded Gel/Blot & General Multi-Assay Serendipity Benchmark Presets.

Gel / Western Blot Benchmarks (4 Cases):
1. `brd1732`: High-Resolution 2-Gel Ubiquitin Discovery (`4–12%` vs `12% Bis-Tris` True Centroid Shift Proof)
2. `brd1732_natchembio_sar_ko`: Li et al. *Nature Chemical Biology* 24-Lane Chemical-Genetic Proof
   (Panel a: KP4 12-lane Stereoisomer SAR `BRD` vs `BRD-E` vs `BRD-D`; Panel c: HAP1 12-lane `WT` vs `UBE2L3 E2-KO`)
3. `protac_hook`: PROTAC 6-Dose Hook Effect + 3-Rung Poly-Ub Ladder + High-Dose Well Aggregate
4. `artifact_triage`: 2D Artifact Forensics (ECL Hollow Burnout + Bubble Void + Smiling) vs. True Cleavage

General Multi-Assay Life-Science Benchmarks (3 Cases):
1. `idh1_2hg_lcms`: Untargeted LC-MS Metabolomics (#49 Dang et al., Nature 2009 — >115× Neomorphic R-2-HG Peak)
2. `cech_ribozyme_control`: Control-Violating Self-Splicing RNA (#44 Cech, Cell 1982 — Active 'Zero-Protein Control')
3. `ionocyte_rare_cluster`: Single-Cell Airway Atlas (#50 Montoro/Plasschaert, Nature 2018 — <1% FOXI1+ Cluster Carrying 54% of CFTR)
"""

from __future__ import annotations

from pathlib import Path

from .benchmarks import ensure_v2_benchmark_images
from .schemas import (
    BlotInput,
    ExperimentContext,
    LadderMarker,
    LaneSpec,
    MultiAssayDataset,
    MultiAssayRecord,
    TechnicalProtocol,
)

DEMO_PRESET_CATALOG: dict[str, str] = {
    "brd1732": "🧪 Case 1 (Real 2-Gel Shift): BRD1732 True Monomer Centroid Shift vs. Thickening (4–12% vs 12% Gel)",
    "brd1732_natchembio_sar_ko": "🧬 Case 2 (Nat. Chem. Biol. 24-Lane Proof): BRD1732 Stereoisomer SAR (BRD vs E/D) & UBE2L3 E2-KO",
    "protac_hook": "📈 Case 3 (Kinetic + Topology Paradox): PROTAC Hook Effect, Poly-Ub Ladder & Stacking Aggregate",
    "artifact_triage": "🛡️ Case 4 (2D Forensics vs. Biology): Cleavage Discovery Amid ECL Burnout, Bubble Void & Smiling",
}

MULTI_ASSAY_PRESET_CATALOG: dict[str, str] = {
    "idh1_2hg_lcms": "⚗️ Multi-Assay 1 (LC-MS Metabolomics, #49): IDH1-R132H >115× Neomorphic R-2-HG Oncometabolite Peak",
    "cech_ribozyme_control": "🧫 Multi-Assay 2 (Control Violation, #44): Self-Splicing Catalytic RNA in 'Zero-Enzyme Control'",
    "ionocyte_rare_cluster": "🔬 Multi-Assay 3 (Single-Cell Atlas, #50): <0.8% Rare Pulmonary Ionocytes Carrying 54.5% of CFTR",
}


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_brd1732_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 1: High-resolution 2-gel comparison proving true monoubiquitin centroid shift vs symmetrical thickening."""
    ex_dir = get_project_root() / "examples" / "brd1732"

    experiment = ExperimentContext(
        scientific_question=(
            "Is the higher, thicker monoubiquitin band under BRD1732 treatment just symmetrical band thickening, "
            "or a true upward band-centroid displacement (+Da covalent modification) coupled to ~17 kDa dimer formation?"
        ),
        cell_line="Human cancer cells (UPS / proteostasis model)",
        cell_line_background="Active ubiquitin-proteasome system (UPS); sensitive to ubiquitin C-terminal modification.",
        perturbation_name="BRD1732",
        perturbation_mechanism_class="unknown_or_novel_small_molecule",
        perturbation_details="BRD1732 treatment (●) vs. vehicle/DMSO control (○) under denaturing whole-cell extraction.",
        expected_textbook_outcome=(
            "Fixed monoubiquitin band centroid at ~8.6 kDa without sub-kDa upward centroid displacement or discrete ~17 kDa dimer."
        ),
        targeted_disease="Cancer / Ubiquitin-Proteasome System (UPS) & chemical biology",
        additional_notes=(
            "Two valid blots probe Ubiquitin for BRD1732 across complementary Bis-Tris acrylamide matrices: "
            "4–12% gradient gel (+GAPDH control) and 12% fixed Bis-Tris gel (2 biological replicate pairs)."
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
            primary_antibody="Anti-Ubiquitin (+ Anti-GAPDH)",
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
            primary_antibody="Anti-Ubiquitin",
        ),
    )

    return experiment, [blot1, blot2]


def load_brd1732_natchembio_sar_ko_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 2: Nature Chemical Biology (Li et al.) Panel a (KP4 Stereoisomer SAR) & Panel c (HAP1 UBE2L3 E2-KO)."""
    nc_dir = get_project_root() / "examples" / "brd1732_natchembio"

    experiment = ExperimentContext(
        scientific_question=(
            "Does the BRD1732-induced monoubiquitin upward centroid shift and di-/tri-Ub formation require stereospecific "
            "small-molecule recognition (BRD vs inactive stereoisomers BRD-E / BRD-D) and cellular E2 enzyme UBE2L3?"
        ),
        cell_line="KP4 (pancreatic cancer) & HAP1 (WT vs UBE2L3-KO clones)",
        cell_line_background="RNF19A/RNF19B + UBE2L3 RBR E3-E2 ubiquitin conjugation axis.",
        perturbation_name="BRD1732 (vs stereoisomers BRD-E, BRD-D & UBE2L3-KO)",
        perturbation_mechanism_class="unknown_or_novel_small_molecule",
        perturbation_details="0, 1, 5, 10 µM titration across stereoisomers (Panel a) and UBE2L3 E2-KO clones (Panel c).",
        expected_textbook_outcome="Small molecules do not get directly ubiquitinated by cellular E1–UBE2L3–RNF19A/B enzymes.",
        targeted_disease="Pancreatic & solid-tumor UPS proteostasis vulnerability",
        additional_notes="Directly from Li et al., Nature Chemical Biology ('Highly specific intracellular ubiquitination of a small molecule').",
    )

    doses = [0.0, 1.0, 5.0, 10.0]
    pa_lanes: list[LaneSpec] = []
    for g_idx, (cmpd, role) in enumerate(
        [
            ("BRD", "active_perturbation"),
            ("BRD-E", "inactive_analog_or_enantiomer"),
            ("BRD-D", "inactive_analog_or_enantiomer"),
        ]
    ):
        for d_idx, d in enumerate(doses):
            idx = g_idx * 4 + d_idx
            is_c = d == 0.0
            pa_lanes.append(
                LaneSpec(
                    index=idx,
                    label=f"{cmpd} {d:g}",
                    condition=f"{cmpd}_0" if is_c else cmpd,
                    is_control=is_c,
                    perturbation_role="vehicle_control" if is_c else role,
                    dose_value=d,
                    dose_unit="µM",
                )
            )

    blot_a = BlotInput(
        blot_id="natchembio_panel_a_sar",
        title="Nat. Chem. Biol. Panel a: KP4 Stereoisomer SAR (BRD vs BRD-E vs BRD-D)",
        image_path=str(nc_dir / "panel_a_kp4_sar_ubiquitin.png"),
        loading_control_name="Beta-Actin (50 kDa)",
        loading_control_image_path=str(nc_dir / "panel_a_kp4_sar_actin.png"),
        target_protein="Ubiquitin",
        expected_canonical_kda=8.6,
        lanes=pa_lanes,
        ladder_markers=[
            LadderMarker(kda=30.0, y_norm=0.05),
            LadderMarker(kda=15.0, y_norm=0.58),
            LadderMarker(kda=10.0, y_norm=0.88),
        ],
        protocol=TechnicalProtocol(
            gel_type="12% Bis-Tris MES SDS-PAGE (12-lane SAR)",
            reducing_and_boiling="Reducing (DTT) + 95°C 5 min",
            primary_antibody="Anti-Ubiquitin (+ Beta-Actin)",
        ),
    )

    pc_lanes: list[LaneSpec] = []
    for g_idx, (geno, role) in enumerate(
        [
            ("WT+BRD", "active_perturbation"),
            ("E2KO1+BRD", "genetic_ko_or_rescue_control"),
            ("E2KO2+BRD", "genetic_ko_or_rescue_control"),
        ]
    ):
        for d_idx, d in enumerate(doses):
            idx = g_idx * 4 + d_idx
            is_c = d == 0.0
            pc_lanes.append(
                LaneSpec(
                    index=idx,
                    label=f"{geno.split('+')[0]} {d:g}",
                    condition=f"{geno}_0" if is_c else geno,
                    is_control=is_c,
                    perturbation_role="vehicle_control" if is_c else role,
                    dose_value=d,
                    dose_unit="µM",
                )
            )

    blot_c = BlotInput(
        blot_id="natchembio_panel_c_e2ko",
        title="Nat. Chem. Biol. Panel c: HAP1 WT vs UBE2L3 (E2-KO Clones 1 & 2)",
        image_path=str(nc_dir / "panel_c_hap1_e2ko_ubiquitin.png"),
        loading_control_name="Beta-Actin (50 kDa)",
        loading_control_image_path=str(nc_dir / "panel_c_hap1_e2ko_actin.png"),
        target_protein="Ubiquitin",
        expected_canonical_kda=8.6,
        lanes=pc_lanes,
        ladder_markers=[
            LadderMarker(kda=15.0, y_norm=0.14),
            LadderMarker(kda=10.0, y_norm=0.82),
        ],
        protocol=TechnicalProtocol(
            gel_type="12% Bis-Tris MES SDS-PAGE (12-lane E2-KO)",
            reducing_and_boiling="Reducing (DTT) + 95°C 5 min",
            primary_antibody="Anti-Ubiquitin (+ UBE2L3 / Beta-Actin)",
        ),
    )

    return experiment, [blot_a, blot_c]


def load_protac_hook_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 3: PROTAC 6-point dose response showing Hook reversal, mid-dose poly-Ub ladder, and high-dose well aggregate."""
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
            dub_or_cysteine_alkylator=True,
            primary_antibody="Anti-OncoTarget-65 monoclonal",
        ),
    )
    return experiment, [blot]


def load_artifact_triage_demo_preset() -> tuple[ExperimentContext, list[BlotInput]]:
    """Case 4: Separating true proteolytic cleavage from ECL burnout hollow band, transfer bubble void, and gel smiling."""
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
            primary_antibody="Anti-Substrate-53 (1:500 + concentrated HRP-secondary + Pico ECL)",
        ),
    )
    return experiment, [blot]


def load_demo_preset_by_id(preset_id: str) -> tuple[ExperimentContext, list[BlotInput]]:
    if preset_id == "brd1732":
        return load_brd1732_demo_preset()
    if preset_id == "brd1732_natchembio_sar_ko":
        return load_brd1732_natchembio_sar_ko_preset()
    if preset_id == "protac_hook":
        return load_protac_hook_demo_preset()
    if preset_id == "artifact_triage":
        return load_artifact_triage_demo_preset()
    raise ValueError(f"Unknown blot demo preset '{preset_id}'. Valid keys: {list(DEMO_PRESET_CATALOG.keys())}")


# ---------------- General Multi-Assay Serendipity Presets (Families V–VI, #37–#50) ----------------
def load_multi_assay_preset_by_id(preset_id: str) -> tuple[ExperimentContext, MultiAssayDataset]:
    if preset_id == "idh1_2hg_lcms":
        exp = ExperimentContext(
            scientific_question="Why do IDH1-R132H mutant glioma cells show an off-scale m/z 147 peak in untargeted LC-MS metabolomics?",
            cell_line="U87MG Isogenic IDH1-WT vs IDH1-R132H Glioblastoma",
            cell_line_background="Heterozygous active-site Arg132His mutation assumed to be catalytic loss-of-function.",
            perturbation_name="IDH1 R132H Mutation",
            perturbation_mechanism_class="genetic_knockdown_or_knockout",
            expected_textbook_outcome="Modest (~0.5×) drop in α-ketoglutarate without any brand-new >50× metabolite peak.",
            targeted_disease="IDH-Mutant Glioma & Acute Myeloid Leukemia",
        )
        ds = MultiAssayDataset(
            dataset_id="idh1_lcms_peaks",
            title="Untargeted TCA & Central Carbon LC-MS Metabolomics (IDH1-R132H vs WT)",
            assay_modality="lcms_metabolomics_or_proteomics",
            measurement_unit="Peak Area Ratio (R132H / WT)",
            records=[
                MultiAssayRecord(feature_or_sample_id="Citrate", fold_change=0.92, value=0.92, p_value_or_fdr=0.31),
                MultiAssayRecord(feature_or_sample_id="Isocitrate", fold_change=0.88, value=0.88, p_value_or_fdr=0.22),
                MultiAssayRecord(feature_or_sample_id="α-Ketoglutarate", fold_change=0.74, value=0.74, p_value_or_fdr=0.04),
                MultiAssayRecord(feature_or_sample_id="R-2-Hydroxyglutarate (m/z 147)", fold_change=118.4, value=118.4, p_value_or_fdr=1e-9),
                MultiAssayRecord(feature_or_sample_id="Succinate", fold_change=1.05, value=1.05, p_value_or_fdr=0.45),
                MultiAssayRecord(feature_or_sample_id="Fumarate", fold_change=0.97, value=0.97, p_value_or_fdr=0.61),
                MultiAssayRecord(feature_or_sample_id="Malate", fold_change=1.02, value=1.02, p_value_or_fdr=0.70),
                MultiAssayRecord(feature_or_sample_id="Glutamate", fold_change=0.83, value=0.83, p_value_or_fdr=0.08),
            ],
        )
        return exp, ds

    if preset_id == "cech_ribozyme_control":
        exp = ExperimentContext(
            scientific_question="Why does the 'No-Nuclear-Extract Negative Control' still excise the Tetrahymena rRNA intron whenever Mg2+ and GTP are present?",
            cell_line="In vitro Pre-rRNA Splicing Reaction",
            perturbation_name="Mg2+ + Guanosine Cofactor Buffer (No Protein Extract)",
            perturbation_mechanism_class="activator_or_stressor",
            expected_textbook_outcome="Zero intron excision in the protein-free negative control lane (all enzymes assumed to be proteins).",
            targeted_disease="Fundamental RNA Catalysis & Ribozyme Therapeutics",
        )
        ds = MultiAssayDataset(
            dataset_id="ribozyme_splicing_controls",
            title="Pre-rRNA Intron Excision Yield Across Cofactor & Extract Controls",
            assay_modality="negative_control_or_ribozyme_rnai_assay",
            measurement_unit="% Excised IVS Intron Band",
            records=[
                MultiAssayRecord(feature_or_sample_id="EDTA (No Mg2+, No GTP)", group_or_role="baseline_or_wt", value=1.2),
                MultiAssayRecord(feature_or_sample_id="+Nuclear Extract +Mg2+ +GTP", group_or_role="positive_control", value=88.5),
                MultiAssayRecord(feature_or_sample_id="NO-EXTRACT CTRL (+Mg2+ +GTP)", group_or_role="negative_or_no_enzyme_control", value=84.2),
                MultiAssayRecord(feature_or_sample_id="Proteinase-K Boiled RNA (+Mg2+ +GTP)", group_or_role="negative_or_no_enzyme_control", value=81.7),
            ],
        )
        return exp, ds

    if preset_id == "ionocyte_rare_cluster":
        exp = ExperimentContext(
            scientific_question="Which airway epithelial cell population actually carries CFTR chloride-channel expression in human bronchial epithelium?",
            cell_line="Primary Human Bronchial Epithelium (scRNA-seq Atlas)",
            perturbation_name="Single-Cell Transcriptomic Profiling",
            perturbation_mechanism_class="unknown_or_novel_small_molecule",
            expected_textbook_outcome="Uniform moderate CFTR expression distributed across abundant ciliated epithelial cells (~45% of epithelium).",
            targeted_disease="Cystic Fibrosis (CFTR Channelopathy)",
        )
        ds = MultiAssayDataset(
            dataset_id="airway_cftr_scrna",
            title="Human Airway Epithelial Subpopulations: Cell Abundance vs. Total CFTR Transcript Share",
            assay_modality="single_cell_subpopulation_atlas",
            measurement_unit="% Total Tissue CFTR Signal",
            records=[
                MultiAssayRecord(feature_or_sample_id="Basal Stem Cells", group_or_role="cell_cluster", value=7.5, cell_fraction=0.31, pathway_signal_share=0.075),
                MultiAssayRecord(feature_or_sample_id="Ciliated Cells", group_or_role="cell_cluster", value=11.0, cell_fraction=0.42, pathway_signal_share=0.110),
                MultiAssayRecord(feature_or_sample_id="Club / Secretory", group_or_role="cell_cluster", value=21.5, cell_fraction=0.20, pathway_signal_share=0.215),
                MultiAssayRecord(feature_or_sample_id="Goblet Cells", group_or_role="cell_cluster", value=4.0, cell_fraction=0.052, pathway_signal_share=0.040),
                MultiAssayRecord(feature_or_sample_id="Tuft / Neuroendocrine", group_or_role="cell_cluster", value=1.5, cell_fraction=0.010, pathway_signal_share=0.015),
                MultiAssayRecord(feature_or_sample_id="FOXI1+ Outlier Cluster (Ionocytes)", group_or_role="cell_cluster", value=54.5, cell_fraction=0.008, pathway_signal_share=0.545),
            ],
        )
        return exp, ds

    raise ValueError(f"Unknown multi-assay preset '{preset_id}'.")
