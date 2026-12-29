# WB Unusual Pattern & Biological Anomaly Report (v2.0): MZ-Degrader-7 (CRBN-recruiting PROTAC)

**Provider / Model:** `offline` (`deterministic-v2-anomaly-bio-synthesizer`)
**Biological Surprise Score:** `1.00` | **Technical Artifact Risk:** `0.00` | **Unexpected Biology Findings:** `5` | **Quarantined Technical Artifacts:** `0`
**Scientific Question:** Why does heterobifunctional degrader MZ-Degrader-7 fail to clear OncoTarget-65 at 2.5–10 µM despite strong clearance at 0.1–0.5 µM, and what are the extra high-MW and well-origin bands?
**Cell Line:** MV4-11 (AML leukemia line) | **Perturbation:** MZ-Degrader-7 (CRBN-recruiting PROTAC) | **Disease Context:** Acute Myeloid Leukemia (AML)

## 1. Executive Discovery Summary
v2.0 Anomaly Scan across 1 blot(s) for **MZ-Degrader-7 (CRBN-recruiting PROTAC)** in **MV4-11 (AML leukemia line)** (Biological Surprise Score: `1.00`, Technical Artifact Risk: `0.00`): Discovered **4 genuine unexpected biological pattern(s)** — led by: *High-MW Insoluble Aggregate Trapped at Well / Stacking Interface (OncoTarget-65 Dose-Response (6 h Titration))*; *Discrete Induced Upshifted OncoTarget-65 Species at ~79.8 kDa, 96.2 kDa, 189.0 kDa (OncoTarget-65 Dose-Response (6 h Titration))*; *Non-Monotonic Hook Effect Across Dose Curve: Nadir at 0.5 µM (0.17×) Followed by High-Dose Rebound (0.92×)*.

## 2. Expectation vs. Observation Check
- **Status:** ⚡ VIOLATED (Unexpected Biology Detected)
- **Baseline Textbook Expectation:** Monotonic dose-dependent degradation of 65 kDa target saturating near 0% remaining at 10 µM.
- **Observed Reality:** Detected 4 unexpected biological pattern(s): High-MW Insoluble Aggregate Trapped at Well / Stacking Interface (OncoTarget-65 Dose-Response (6 h Titration)); Periodic Poly-Conjugate Ladder (4 Rungs, ΔMW ≈ +10.55 kDa/step); Discrete Induced Upshifted OncoTarget-65 Species at ~79.8 kDa, 96.2 kDa, 189.0 kDa (OncoTarget-65 Dose-Response (6 h Titration)).
- **Headline:** *Textbook expectation violated — MZ-Degrader-7 (CRBN-recruiting PROTAC) produces non-canonical stacking gel insoluble aggregate behavior.*

## 3. Unusual Pattern & Anomaly Triage (5-Class Scanner)
### [🧬 UNEXPECTED BIOLOGY] High-MW Insoluble Aggregate Trapped at Well / Stacking Interface (OncoTarget-65 Dose-Response (6 h Titration)) *(Surprise/Severity: `0.95` | Class: `species_topology_anomaly`)*
- **Subtype:** `stacking_gel_insoluble_aggregate` | **Blots:** OncoTarget-65 Dose-Response (6 h Titration) | **Lanes:** 2.5 µM, 10 µM
- **Quantitative Evidence:** `{'max_well_origin_fraction': 0.335, 'control_well_origin_fraction': 0.002}`
- **Interpretation:** SDS-resistant high-molecular-weight OncoTarget-65 species remains trapped near the top well/stacking gel boundary (y_norm < 0.085), diagnostic of covalent crosslinking, amyloid/aggresome formation, or hyper-poly-ubiquitinated insoluble complexes induced at high perturbation stress.
- **Recommended Verification:** Fractionate detergent-soluble (NP-40/Triton) vs. insoluble pellet (8M Urea / 2% SDS + benzonase) or run filter-trap / SDD-AGE aggregation assay.

### [🧬 UNEXPECTED BIOLOGY] Expectation Violation: Observed OncoTarget-65 Gel Topology Diverges from Baseline Model *(Surprise/Severity: `0.95` | Class: `expectation_violation_surprise`)*
- **Subtype:** `mechanism_expectation_divergence` | **Blots:** OncoTarget-65 Dose-Response (6 h Titration) | **Lanes:** Multi-lane
- **Quantitative Evidence:** `{'n_biological_anomalies': 4, 'n_technical_artifacts_quarantined': 0}`
- **Interpretation:** Expected: 'Monotonic dose-dependent degradation of 65 kDa target saturating near 0% remaining at 10 µM.' — Instead observed: High-MW Insoluble Aggregate Trapped at Well / Stacking Interface (OncoTarget-65 Dose-Response (6 h Titration)); Periodic Poly-Conjugate Ladder (4 Rungs, ΔMW ≈ +10.55 kDa/step); Discrete Induced Upshifted OncoTarget-65 Species at ~79.8 kDa, 96.2 kDa, 189.0 kDa (OncoTarget-65 Dose-Response (6 h Titration)). This divergence directly motivates revising the mechanistic working model.
- **Recommended Verification:** Prioritize the #1 ranked mechanistic validation experiment in the Hypothesis tab.

### [🧬 UNEXPECTED BIOLOGY] Discrete Induced Upshifted OncoTarget-65 Species at ~79.8 kDa, 96.2 kDa, 189.0 kDa (OncoTarget-65 Dose-Response (6 h Titration)) *(Surprise/Severity: `0.94` | Class: `species_topology_anomaly`)*
- **Subtype:** `major_covalent_or_ptm_upshift` | **Blots:** OncoTarget-65 Dose-Response (6 h Titration) | **Lanes:** 0.02 µM, 0.1 µM, 0.5 µM, 2.5 µM, 10 µM
- **Quantitative Evidence:** `{'induced_bands_kda': '79.8 kDa, 96.2 kDa, 189.0 kDa', 'upper_to_canonical_ratio_control': 0.0, 'upper_to_canonical_ratio_treated': 1.8949, 'ratio_delta': 1.8949}`
- **Interpretation:** MZ-Degrader-7 induces/enriches a sharp higher-MW species (~79.8 kDa, 96.2 kDa, 189.0 kDa) under `Reducing (50 mM DTT) + 95°C 5 min`, pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct.
- **Recommended Verification:** Excise or IP the upshifted band for top-down/bottom-up LC-MS/MS and test sensitivity to non-reducing vs. reducing prep and enzymatic deconjugation (DUB / phosphatase / PNGase F).

### [🧬 UNEXPECTED BIOLOGY] Non-Monotonic Hook Effect Across Dose Curve: Nadir at 0.5 µM (0.17×) Followed by High-Dose Rebound (0.92×) *(Surprise/Severity: `0.93` | Class: `kinetics_dose_paradox`)*
- **Subtype:** `hook_effect_bell_curve` | **Blots:** OncoTarget-65 Dose-Response (6 h Titration) | **Lanes:** DMSO, 0.02 µM, 0.1 µM, 0.5 µM, 2.5 µM, 10 µM
- **Quantitative Evidence:** `{'baseline_rel': 1.0, 'optimal_nadir_dose': '0.5 µM', 'nadir_relative_level': 0.169, 'high_dose_rebound_level': 0.916}`
- **Interpretation:** Target depletion peaks at intermediate dose (0.5 µM) and paradoxically reverses at high dose (10 µM). This is the hallmark biophysical Hook Effect of heterobifunctional degraders (PROTACs) or bivalent recruiters, where excess compound saturates E3 and target into unproductive binary complexes instead of productive ternary [Target:Compound:E3] complexes (or triggers insoluble aggregation).
- **Recommended Verification:** Measure ternary vs. binary complex formation by NanoBRET / AlphaLISA across the same log-dose range and verify proteasome dependence at the optimal mid-dose via MG132 / Carfilzomib or MLN4924 rescue.

### [🧬 UNEXPECTED BIOLOGY] Periodic Poly-Conjugate Ladder (4 Rungs, ΔMW ≈ +10.55 kDa/step) *(Surprise/Severity: `0.86` | Class: `species_topology_anomaly`)*
- **Subtype:** `periodic_poly_conjugate_ladder` | **Blots:** OncoTarget-65 Dose-Response (6 h Titration) | **Lanes:** 0.02 µM, 0.1 µM, 0.5 µM, 2.5 µM
- **Quantitative Evidence:** `{'max_resolved_rungs': 4, 'mean_step_delta_kda': 10.55}`
- **Interpretation:** Regularly spaced discrete rungs separated by ~10.55 kDa steps strongly indicate processive chain elongation (e.g., mono-/di-/tri-Ubiquitin at ~8.6 kDa/step, SUMO/NEDD8 chains, or multi-site PTM).
- **Recommended Verification:** Digest lysate with recombinant chain-cleaving enzyme (USP2core for Ub, SENP1 for SUMO) or probe with linkage-specific antibodies (K48 vs. K63 Ub).

## 4. Quantitative Band-Shift & Densitometry Summary
### OncoTarget-65 Dose-Response (6 h Titration) (`4–12% Tris-Glycine SDS-PAGE`)
- **MZ-Degrader-7 vs Control** — Detected classes: *Stacking-Gel / Well Aggregate Retention, MW / PTM / Conjugate Upshift, Upper-to-Canonical Species Ratio Shift, Expression / Abundance Shift*
  - Total signal fold-change: `0.97x` | Upper/Canonical ratio: `0.0` → `1.8949` (`Δ=+1.895`)
  - Induced / enriched upper bands: `~79.8 kDa, ~96.2 kDa, ~189.0 kDa`
  - Canonical monomer mobility shift: `+0.00 kDa` (`+0.04 px`)

## 5. Cross-Blot Synthesis & Artifact Forensics
**Cross-Blot Synthesis:** Single-membrane multi-lane spatial & kinetic analysis on OncoTarget-65 Dose-Response (6 h Titration) (`4–12% Tris-Glycine SDS-PAGE`, 6 lanes): Compared internal control lanes, replicate consistency, top-of-well retention, and 2D band-core morphology across all lanes.

**Artifact vs. Biology Forensics:** 2D pixel morphology passed all technical artifact screens (no ECL hollow-core burnout, no transfer air-bubble voids, no thermal gel smiling), and reducing + heated SDS-PAGE prep confirms observed unusual species reflect true covalent/cellular biology.

## 6. Ranked Biological Hypotheses & Decisive Validation Plan
### Hypothesis #1: Bivalent Ternary-Complex Saturation ('Hook Effect') Coupled to High-Dose OncoTarget-65 Rebound *(Confidence: High)*
- **Unusual Patterns Explained:** Non-Monotonic Hook Effect Across Dose Curve: Nadir at 0.5 µM (0.17×) Followed by High-Dose Rebound (0.92×)
- **Proposed Mechanism:** At intermediate concentrations (0.5 µM), MZ-Degrader-7 (CRBN-recruiting PROTAC) forms productive ternary complexes ([OncoTarget-65:MZ-Degrader-7 (CRBN-recruiting PROTAC):E3/Effector]) driving maximal clearance. At supraphysiological concentrations, free MZ-Degrader-7 (CRBN-recruiting PROTAC) independently saturates both OncoTarget-65 and the E3 ligase into unproductive 1:1 binary complexes, abolishing ubiquitin transfer and restoring apparent monomer levels.
- **Technical Confounder Check:** Housekeeping loading control remains flat across all 6 titration lanes, excluding high-dose loading error.
- **Supporting Evidence:**
  - Non-Monotonic Hook Effect Across Dose Curve: Nadir at 0.5 µM (0.17×) Followed by High-Dose Rebound (0.92×) across lanes DMSO, 0.02 µM, 0.1 µM, 0.5 µM, 2.5 µM, 10 µM.
  - Nadir relative abundance = 0.169 vs. high-dose rebound = 0.916.
- **Decisive Next Wet-Lab Experiments:**
  1. Run live-cell NanoBRET ternary-complex curve ([OncoTarget-65-HaloTag + NanoLuc-E3]) from 1 nM to 20 µM MZ-Degrader-7 (CRBN-recruiting PROTAC) to confirm bell-shaped ternary occupancy.
  2. Co-treat optimal mid-dose (0.1–0.5 µM) with Carfilzomib/MG132 or NEDD8 inhibitor MLN4924 to confirm Cullin-RING proteasome dependence.
  3. Cap in vivo / cellular dosing inside the 0.05–0.5 µM therapeutic window to avoid high-dose Hook escape.

### Hypothesis #2: MZ-Degrader-7 (CRBN-recruiting PROTAC)-Induced Covalent OncoTarget-65 Modification & DUB-Resistant Dimer/Conjugate Formation *(Confidence: High)*
- **Unusual Patterns Explained:** Discrete Induced Upshifted OncoTarget-65 Species at ~79.8 kDa, 96.2 kDa, 189.0 kDa (OncoTarget-65 Dose-Response (6 h Titration))
- **Proposed Mechanism:** MZ-Degrader-7 (CRBN-recruiting PROTAC) induces a discrete, reducing/boiling-resistant upshifted OncoTarget-65 species in MV4-11 (AML leukemia line) (Acute Myeloid Leukemia (AML)), representing covalent homodimerization or UBL/substrate trapping.
- **Technical Confounder Check:** Survives reducing + 95°C SDS denaturation (ruling out disulfide artifacts) and verified against housekeeping loading normalization.
- **Supporting Evidence:**
  - MZ-Degrader-7 induces/enriches a sharp higher-MW species (~79.8 kDa, 96.2 kDa, 189.0 kDa) under `Reducing (50 mM DTT) + 95°C 5 min`, pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct.
- **Decisive Next Wet-Lab Experiments:**
  1. Top-down intact-protein LC-MS on both the canonical monomer and upshifted OncoTarget-65 bands to determine exact mass adduct (+Da of MZ-Degrader-7 (CRBN-recruiting PROTAC)) and dimer stoichiometry.
  2. Cell-free reconstitution with purified recombinant OncoTarget-65 +/- MZ-Degrader-7 (CRBN-recruiting PROTAC) +/- E1/E2/ATP to separate direct chemical crosslinking from enzymatic conjugation.
  3. Recombinant broad-spectrum DUB digestion (USP2core) to test canonical isopeptide vs. chemically crosslinked/DUB-resistant linkage.

### Hypothesis #3: Processive Ubiquitin/UBL Chain Elongation (~10.55 kDa Periodic Rungs) Preceding Turnover *(Confidence: High)*
- **Unusual Patterns Explained:** Periodic Poly-Conjugate Ladder (4 Rungs, ΔMW ≈ +10.55 kDa/step)
- **Proposed Mechanism:** Discrete rungs spaced by ~10.55 kDa in 0.02 µM, 0.1 µM, 0.5 µM, 2.5 µM capture active catalytic multi-monoubiquitination or poly-ubiquitin chain assembly on OncoTarget-65 specifically at productive catalytic doses.
- **Technical Confounder Check:** Included DUB alkylator/inhibitor protection preserves labile ubiquitin conjugate intermediates during lysis.
- **Supporting Evidence:**
  - Resolved 4+ periodic rungs with ΔMW ≈ +10.55 kDa.
- **Decisive Next Wet-Lab Experiments:**
  1. Immunoprecipitate OncoTarget-65 under denaturing (1% SDS boiled, then diluted 10×) conditions and blot with K48- and K63-linkage-specific ubiquitin antibodies.
  2. Treat IP'd protein with recombinant USP2core DUB to verify collapse of the upper ladder back into the single canonical monomer band.
