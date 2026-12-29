# WB Unusual Pattern & Biological Anomaly Report (v2.0): BRD1732

**Provider / Model:** `offline` (`deterministic-v2-anomaly-bio-synthesizer`)
**Biological Surprise Score:** `1.00` | **Technical Artifact Risk:** `0.00` | **Unexpected Biology Findings:** `5` | **Quarantined Technical Artifacts:** `0`
**Scientific Question:** What unusual ubiquitin patterns does BRD1732 induce across complementary Bis-Tris gel architectures, and what biological mechanism explains both the ~17 kDa covalent species and the gel-conditional monomer shift?
**Cell Line:** Human cancer cells (UPS / proteostasis model) | **Perturbation:** BRD1732 | **Disease Context:** Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics

## 1. Executive Discovery Summary
v2.0 Anomaly Scan across 2 blot(s) for **BRD1732** in **Human cancer cells (UPS / proteostasis model)** (Biological Surprise Score: `1.00`, Technical Artifact Risk: `0.00`): Discovered **4 genuine unexpected biological pattern(s)** — led by: *Discrete Induced Upshifted Ubiquitin Species at ~15.9 kDa (Panel A (Right): 12% Bis-Tris Gel (Replicates))*; *Discrete Induced Upshifted Ubiquitin Species at ~17.5 kDa (Panel A (Left): 4–12% Bis-Tris Gel)*; *Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`*.

## 2. Expectation vs. Observation Check
- **Status:** ⚡ VIOLATED (Unexpected Biology Detected)
- **Baseline Textbook Expectation:** Stable monomeric free Ubiquitin pool at ~8.6 kDa (or broad high-MW poly-Ub smear >50 kDa if proteasome is blocked), without discrete ~17 kDa dimer accumulation or monomer mass shift.
- **Observed Reality:** Detected 4 unexpected biological pattern(s): Discrete Induced Upshifted Ubiquitin Species at ~17.5 kDa (Panel A (Left): 4–12% Bis-Tris Gel); Discrete Induced Upshifted Ubiquitin Species at ~15.9 kDa (Panel A (Right): 12% Bis-Tris Gel (Replicates)); Subtle Canonical Monomer Mobility Shift (+0.29 kDa / -23.3 px) on Panel A (Right): 12% Bis-Tris Gel (Replicates).
- **Headline:** *Textbook expectation violated — BRD1732 produces non-canonical major covalent or ptm upshift behavior.*

## 3. Unusual Pattern & Anomaly Triage (5-Class Scanner)
### [🧬 UNEXPECTED BIOLOGY] Discrete Induced Upshifted Ubiquitin Species at ~15.9 kDa (Panel A (Right): 12% Bis-Tris Gel (Replicates)) *(Surprise/Severity: `0.86` | Class: `species_topology_anomaly`)*
- **Subtype:** `major_covalent_or_ptm_upshift` | **Blots:** Panel A (Right): 12% Bis-Tris Gel (Replicates) | **Lanes:** BRD1732-1 (●), BRD1732-2 (●)
- **Quantitative Evidence:** `{'induced_bands_kda': '15.9 kDa', 'upper_to_canonical_ratio_control': 0.0, 'upper_to_canonical_ratio_treated': 0.3636, 'ratio_delta': 0.3636}`
- **Interpretation:** BRD1732 induces/enriches a sharp higher-MW species (~15.9 kDa) under `Reducing (DTT/BME) + 95°C 5 min`, pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct.
- **Recommended Verification:** Excise or IP the upshifted band for top-down/bottom-up LC-MS/MS and test sensitivity to non-reducing vs. reducing prep and enzymatic deconjugation (DUB / phosphatase / PNGase F).

### [🧬 UNEXPECTED BIOLOGY] Expectation Violation: Observed Ubiquitin Gel Topology Diverges from Baseline Model *(Surprise/Severity: `0.86` | Class: `expectation_violation_surprise`)*
- **Subtype:** `mechanism_expectation_divergence` | **Blots:** Panel A (Left): 4–12% Bis-Tris Gel, Panel A (Right): 12% Bis-Tris Gel (Replicates) | **Lanes:** Multi-lane
- **Quantitative Evidence:** `{'n_biological_anomalies': 4, 'n_technical_artifacts_quarantined': 0}`
- **Interpretation:** Expected: 'Stable monomeric free Ubiquitin pool at ~8.6 kDa (or broad high-MW poly-Ub smear >50 kDa if proteasome is blocked), without discrete ~17 kDa dimer accumulation or monomer mass shift.' — Instead observed: Discrete Induced Upshifted Ubiquitin Species at ~17.5 kDa (Panel A (Left): 4–12% Bis-Tris Gel); Discrete Induced Upshifted Ubiquitin Species at ~15.9 kDa (Panel A (Right): 12% Bis-Tris Gel (Replicates)); Subtle Canonical Monomer Mobility Shift (+0.29 kDa / -23.3 px) on Panel A (Right): 12% Bis-Tris Gel (Replicates). This divergence directly motivates revising the mechanistic working model.
- **Recommended Verification:** Prioritize the #1 ranked mechanistic validation experiment in the Hypothesis tab.

### [🧬 UNEXPECTED BIOLOGY] Discrete Induced Upshifted Ubiquitin Species at ~17.5 kDa (Panel A (Left): 4–12% Bis-Tris Gel) *(Surprise/Severity: `0.85` | Class: `species_topology_anomaly`)*
- **Subtype:** `major_covalent_or_ptm_upshift` | **Blots:** Panel A (Left): 4–12% Bis-Tris Gel | **Lanes:** BRD1732 (●)
- **Quantitative Evidence:** `{'induced_bands_kda': '17.5 kDa', 'upper_to_canonical_ratio_control': 0.1365, 'upper_to_canonical_ratio_treated': 0.4774, 'ratio_delta': 0.3409}`
- **Interpretation:** BRD1732 induces/enriches a sharp higher-MW species (~17.5 kDa) under `Reducing (DTT/BME) + 95°C 5 min`, pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct.
- **Recommended Verification:** Excise or IP the upshifted band for top-down/bottom-up LC-MS/MS and test sensitivity to non-reducing vs. reducing prep and enzymatic deconjugation (DUB / phosphatase / PNGase F).

### [🧬 UNEXPECTED BIOLOGY] Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel` *(Surprise/Severity: `0.85` | Class: `cross_blot_stoichiometric_paradox`)*
- **Subtype:** `protocol_conditional_species_emergence` | **Blots:** Panel A (Left): 4–12% Bis-Tris Gel, Panel A (Right): 12% Bis-Tris Gel (Replicates) | **Lanes:** BRD1732-1 (●), BRD1732-2 (●)
- **Quantitative Evidence:** `{'resolving_gel': '12% Bis-Tris fixed-percentage gel', 'compressed_gel': '4–12% Bis-Tris gradient gel', 'resolved_delta_kda': 0.29, 'resolved_delta_px': -23.32}`
- **Interpretation:** Cross-blot synthesis shows why comparing both protocols was essential: `4–12% Bis-Tris gradient gel` proves equal housekeeping loading and major upper-band induction, while the tighter pore matrix of `12% Bis-Tris fixed-percentage gel` physically separates modified vs. unmodified monomeric Ubiquitin (+0.29 kDa), revealing a small covalent adduct or PTM on the monomer itself.
- **Recommended Verification:** Use >= 12–15% Bis-Tris (MES) or Tricine-SDS-PAGE for routine monomer-adduct tracking and confirm adduct mass by intact LC-MS.

### [🧬 UNEXPECTED BIOLOGY] Subtle Canonical Monomer Mobility Shift (+0.29 kDa / -23.3 px) on Panel A (Right): 12% Bis-Tris Gel (Replicates) *(Surprise/Severity: `0.81` | Class: `species_topology_anomaly`)*
- **Subtype:** `subtle_electrophoretic_mobility_shift` | **Blots:** Panel A (Right): 12% Bis-Tris Gel (Replicates) | **Lanes:** BRD1732-1 (●), BRD1732-2 (●)
- **Quantitative Evidence:** `{'delta_kda': 0.29, 'delta_pixels': -23.32, 'gel_type': '12% Bis-Tris fixed-percentage gel'}`
- **Interpretation:** Sub-pixel centroid tracking reveals the canonical Ubiquitin monomer shifts upward (retarded / higher apparent MW) in BRD1732 lanes, characteristic of direct covalent small-molecule adduct formation (+300–900 Da), site-specific phosphorylation, or terminal processing.
- **Recommended Verification:** Run intact-protein high-resolution LC-MS or Phos-tag SDS-PAGE +/- λ-phosphatase to determine exact mass delta in Daltons.

## 4. Quantitative Band-Shift & Densitometry Summary
### Panel A (Left): 4–12% Bis-Tris Gel (`4–12% Bis-Tris gradient gel`)
- **BRD1732 vs Control** — Detected classes: *MW / PTM / Conjugate Upshift, Upper-to-Canonical Species Ratio Shift, Expression / Abundance Shift*
  - Total signal fold-change: `1.61x` | Upper/Canonical ratio: `0.1365` → `0.4774` (`Δ=+0.341`)
  - Induced / enriched upper bands: `~17.5 kDa`
  - Canonical monomer mobility shift: `+0.04 kDa` (`-0.95 px`)

### Panel A (Right): 12% Bis-Tris Gel (Replicates) (`12% Bis-Tris fixed-percentage gel`)
- **BRD1732 vs Control** — Detected classes: *MW / PTM / Conjugate Upshift, Upper-to-Canonical Species Ratio Shift, Subtle Canonical Band Mobility Shift, Expression / Abundance Shift*
  - Total signal fold-change: `1.62x` | Upper/Canonical ratio: `0.0` → `0.3636` (`Δ=+0.364`)
  - Induced / enriched upper bands: `~15.9 kDa`
  - Canonical monomer mobility shift: `+0.29 kDa` (`-23.32 px`)

## 5. Cross-Blot Synthesis & Artifact Forensics
**Cross-Blot Synthesis:** Multi-blot synthesis (Panel A (Left): 4–12% Bis-Tris Gel (`4–12% Bis-Tris gradient gel`) vs. Panel A (Right): 12% Bis-Tris Gel (Replicates) (`12% Bis-Tris fixed-percentage gel`)): Combining complementary gel architectures provides both housekeeping loading verification and high-percentage low-MW spatial resolution, turning protocol differences into a mechanistic filter that uncovers subtle monomer adducts alongside reproducible upper conjugate induction.

**Artifact vs. Biology Forensics:** 2D pixel morphology passed all technical artifact screens (no ECL hollow-core burnout, no transfer air-bubble voids, no thermal gel smiling), and reducing + heated SDS-PAGE prep confirms observed unusual species reflect true covalent/cellular biology.

## 6. Ranked Biological Hypotheses & Decisive Validation Plan
### Hypothesis #1: BRD1732-Induced Covalent Ubiquitin Modification & DUB-Resistant Dimer/Conjugate Formation *(Confidence: High)*
- **Unusual Patterns Explained:** Discrete Induced Upshifted Ubiquitin Species at ~15.9 kDa (Panel A (Right): 12% Bis-Tris Gel (Replicates)) + Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`
- **Proposed Mechanism:** BRD1732 induces a discrete, reducing/boiling-resistant upshifted Ubiquitin species in Human cancer cells (UPS / proteostasis model) (Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics), representing covalent homodimerization or UBL/substrate trapping. Combined with the gel-architecture-dependent monomer shift (Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`), this strongly supports direct covalent modification of monomeric Ubiquitin by BRD1732 coupled to covalent dimerization/conjugation.
- **Technical Confounder Check:** Survives reducing + 95°C SDS denaturation (ruling out disulfide artifacts) and verified against housekeeping loading normalization.
- **Supporting Evidence:**
  - BRD1732 induces/enriches a sharp higher-MW species (~15.9 kDa) under `Reducing (DTT/BME) + 95°C 5 min`, pointing to covalent homodimerization, UBL/ubiquitin conjugation, or trapped covalent enzyme-substrate adduct.
  - Cross-blot synthesis shows why comparing both protocols was essential: `4–12% Bis-Tris gradient gel` proves equal housekeeping loading and major upper-band induction, while the tighter pore matrix of `12% Bis-Tris fixed-percentage gel` physically separates modified vs. unmodified monomeric Ubiquitin (+0.29 kDa), revealing a small covalent adduct or PTM on the monomer itself.
- **Decisive Next Wet-Lab Experiments:**
  1. Top-down intact-protein LC-MS on both the canonical monomer and upshifted Ubiquitin bands to determine exact mass adduct (+Da of BRD1732) and dimer stoichiometry.
  2. Cell-free reconstitution with purified recombinant Ubiquitin +/- BRD1732 +/- E1/E2/ATP to separate direct chemical crosslinking from enzymatic conjugation.
  3. Recombinant broad-spectrum DUB digestion (USP2core) to test canonical isopeptide vs. chemically crosslinked/DUB-resistant linkage.

### Hypothesis #2: BRD1732-Induced Covalent Ubiquitin Modification & DUB-Resistant Dimer/Conjugate Formation *(Confidence: High)*
- **Unusual Patterns Explained:** Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel` + Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`
- **Proposed Mechanism:** BRD1732 induces a discrete, reducing/boiling-resistant upshifted Ubiquitin species in Human cancer cells (UPS / proteostasis model) (Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics), representing covalent homodimerization or UBL/substrate trapping. Combined with the gel-architecture-dependent monomer shift (Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`), this strongly supports direct covalent modification of monomeric Ubiquitin by BRD1732 coupled to covalent dimerization/conjugation.
- **Technical Confounder Check:** Survives reducing + 95°C SDS denaturation (ruling out disulfide artifacts) and verified against housekeeping loading normalization.
- **Supporting Evidence:**
  - Cross-blot synthesis shows why comparing both protocols was essential: `4–12% Bis-Tris gradient gel` proves equal housekeeping loading and major upper-band induction, while the tighter pore matrix of `12% Bis-Tris fixed-percentage gel` physically separates modified vs. unmodified monomeric Ubiquitin (+0.29 kDa), revealing a small covalent adduct or PTM on the monomer itself.
  - Cross-blot synthesis shows why comparing both protocols was essential: `4–12% Bis-Tris gradient gel` proves equal housekeeping loading and major upper-band induction, while the tighter pore matrix of `12% Bis-Tris fixed-percentage gel` physically separates modified vs. unmodified monomeric Ubiquitin (+0.29 kDa), revealing a small covalent adduct or PTM on the monomer itself.
- **Decisive Next Wet-Lab Experiments:**
  1. Top-down intact-protein LC-MS on both the canonical monomer and upshifted Ubiquitin bands to determine exact mass adduct (+Da of BRD1732) and dimer stoichiometry.
  2. Cell-free reconstitution with purified recombinant Ubiquitin +/- BRD1732 +/- E1/E2/ATP to separate direct chemical crosslinking from enzymatic conjugation.
  3. Recombinant broad-spectrum DUB digestion (USP2core) to test canonical isopeptide vs. chemically crosslinked/DUB-resistant linkage.

### Hypothesis #3: BRD1732-Induced Covalent Ubiquitin Modification & DUB-Resistant Dimer/Conjugate Formation *(Confidence: High)*
- **Unusual Patterns Explained:** Subtle Canonical Monomer Mobility Shift (+0.29 kDa / -23.3 px) on Panel A (Right): 12% Bis-Tris Gel (Replicates) + Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`
- **Proposed Mechanism:** BRD1732 induces a discrete, reducing/boiling-resistant upshifted Ubiquitin species in Human cancer cells (UPS / proteostasis model) (Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics), representing covalent homodimerization or UBL/substrate trapping. Combined with the gel-architecture-dependent monomer shift (Gel-Architecture-Dependent Discovery: Monomer Mobility Shift Resolved on `12% Bis-Tris fixed-percentage gel` (+0.29 kDa) While Compressed on `4–12% Bis-Tris gradient gel`), this strongly supports direct covalent modification of monomeric Ubiquitin by BRD1732 coupled to covalent dimerization/conjugation.
- **Technical Confounder Check:** Survives reducing + 95°C SDS denaturation (ruling out disulfide artifacts) and verified against housekeeping loading normalization.
- **Supporting Evidence:**
  - Sub-pixel centroid tracking reveals the canonical Ubiquitin monomer shifts upward (retarded / higher apparent MW) in BRD1732 lanes, characteristic of direct covalent small-molecule adduct formation (+300–900 Da), site-specific phosphorylation, or terminal processing.
  - Cross-blot synthesis shows why comparing both protocols was essential: `4–12% Bis-Tris gradient gel` proves equal housekeeping loading and major upper-band induction, while the tighter pore matrix of `12% Bis-Tris fixed-percentage gel` physically separates modified vs. unmodified monomeric Ubiquitin (+0.29 kDa), revealing a small covalent adduct or PTM on the monomer itself.
- **Decisive Next Wet-Lab Experiments:**
  1. Top-down intact-protein LC-MS on both the canonical monomer and upshifted Ubiquitin bands to determine exact mass adduct (+Da of BRD1732) and dimer stoichiometry.
  2. Cell-free reconstitution with purified recombinant Ubiquitin +/- BRD1732 +/- E1/E2/ATP to separate direct chemical crosslinking from enzymatic conjugation.
  3. Recombinant broad-spectrum DUB digestion (USP2core) to test canonical isopeptide vs. chemically crosslinked/DUB-resistant linkage.
