# Western Blot Shift & Hypothesis Report: BRD1732

**Provider / Model:** `offline` (`deterministic-cv-bio-synthesizer`)
**Scientific Question:** How does small-molecule perturbation BRD1732 alter cellular ubiquitin species and electrophoretic migration across complementary Bis-Tris gel architectures, and what biological mechanism explains both the ~17 kDa induced band and the monomer shift?
**Cell Line:** Human cancer cells (UPS / proteostasis model) | **Perturbation:** BRD1732 | **Disease Context:** Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics

## 1. Executive Summary
Across 2 Western blot(s) (Panel A (Left): 4–12% Bis-Tris Gel [4–12% Bis-Tris gradient gel], Panel A (Right): 12% Bis-Tris Gel (Replicates) [12% Bis-Tris fixed-percentage gel]), BRD1732 reproducibly induces a discrete upshifted Ubiquitin species at ~16.7 kDa (Panel A (Left): 4–12% Bis-Tris Gel: upper/canonical ratio 0.136 → 0.478 (Δ=+0.342); Panel A (Right): 12% Bis-Tris Gel (Replicates): upper/canonical ratio 0.000 → 0.364 (Δ=+0.364)), accompanied by a subtle upward electrophoretic mobility shift of the canonical monomer band (+0.29 kDa / -23.3 px) resolved on Panel A (Right): 12% Bis-Tris Gel (Replicates) (12% Bis-Tris fixed-percentage gel).

## 2. Quantitative Band-Shift Summary Across Blots
### Panel A (Left): 4–12% Bis-Tris Gel (`4–12% Bis-Tris gradient gel`)
- **BRD1732 vs Control** — Shift classes: *MW / PTM / Conjugate Upshift, Upper-to-Canonical Species Ratio Shift, Expression / Abundance Shift*
  - Total signal fold-change: `1.61x` | Upper/Canonical ratio: `0.1363` → `0.478` (`Δ=+0.342`)
  - Newly induced / enriched upshifted bands: `~17.5 kDa`
  - Canonical monomer mobility shift: `+0.04 kDa` (`-0.95 px`)
  - Replicate consistency: Single treated lane on this blot (verify reproducibility on companion blot/replicates).

### Panel A (Right): 12% Bis-Tris Gel (Replicates) (`12% Bis-Tris fixed-percentage gel`)
- **BRD1732 vs Control** — Shift classes: *MW / PTM / Conjugate Upshift, Upper-to-Canonical Species Ratio Shift, Subtle Canonical Band Mobility Shift, Expression / Abundance Shift*
  - Total signal fold-change: `1.62x` | Upper/Canonical ratio: `0.0` → `0.3641` (`Δ=+0.364`)
  - Newly induced / enriched upshifted bands: `~15.9 kDa`
  - Canonical monomer mobility shift: `+0.29 kDa` (`-23.32 px`)
  - Replicate consistency: Consistent across 2 treated replicates (upper/canonical ratio SD=0.061).

## 3. Cross-Blot Comparison & Artifact vs. Biology Judgment
**Cross-Blot Synthesis:** Comparing 2 blot panel(s) for 'How does small-molecule perturbation BRD1732 alter cellular ubiquitin species and electrophoretic migration across complementary Bis-Tris gel architectures, and what biological mechanism explains both the ~17 kDa induced band and the monomer shift?': The gradient gel establishes broad MW specificity and housekeeping loading equivalence, while the higher-percentage gel expands vertical resolution in the low-MW zone and confirms biological replicate reproducibility across independent control/treated pairs.

**Artifact vs. Biology:** Technical QC strongly favors a true biological / covalent chemical-biological modification over gel artifact: (1) Equal sample loading is confirmed by housekeeping normalization; (2) Persistence of the shifted band under reducing + heated SDS-PAGE rules out non-covalent aggregation or simple disulfide artifacts; (3) Sharp band FWHM rather than diffuse lane-wide smearing indicates a defined stoichiometric species rather than nonspecific degradation.

## 4. Ranked Biological Hypotheses & Validation Plan
### Hypothesis #1: BRD1732-Induced Covalent Ubiquitin Dimerization or ~8.0 kDa Homotypic/UBL Conjugation *(Confidence: High)*
- **Shift Pattern Explained:** Appearance/enrichment of the ~16.7 kDa species (ΔMW ≈ +8.0 kDa above ~8.7 kDa monomer, ~1.9× monomer mass) plus subtle upward shift of the modified monomer pool.
- **Proposed Mechanism:** Because +8.0 kDa closely matches one Ubiquitin unit (~8.7 kDa) and survives reducing/boiling SDS-PAGE, BRD1732 may act directly or enzymatically (via E1/E2/E3 activation, chemical crosslinking/adduct formation, or trapping a DUB-resistant di-Ubiquitin species) in Human cancer cells (UPS / proteostasis model) (Cancer / Ubiquitin-Proteasome System (UPS) & proteostasis therapeutics). The subtle upward mobility shift of the ~8–9 kDa monomer on the higher-resolution gel specifically points to direct covalent modification of monomeric Ubiquitin by BRD1732 (or an active metabolite) that promotes or accompanies dimer formation.
- **Technical Confounder Check:** Survives reducing + 95°C SDS sample prep (excludes disulfide dimer) and shows no GAPDH loading bias.
- **Supporting Evidence:**
  - Panel A (Left): 4–12% Bis-Tris Gel: upper/canonical ratio 0.136 → 0.478 (Δ=+0.342)
  - Panel A (Right): 12% Bis-Tris Gel (Replicates): upper/canonical ratio 0.000 → 0.364 (Δ=+0.364)
  - Canonical Ubiquitin band shifted by +0.29 kDa (-23.3 px) on Panel A (Right): 12% Bis-Tris Gel (Replicates) (12% Bis-Tris fixed-percentage gel).
- **Decisive Next Wet-Lab Experiments:**
  1. Intact-protein LC-MS (top-down MS) on excised/immunoprecipitated ~8.7 kDa and ~16.7 kDa bands to measure exact mass adduct (+Da of BRD1732) and di-Ubiquitin stoichiometry.
  1. Cell-free reconstitution: incubate recombinant purified Ubiquitin (monomer & linkage-defined dimers) +/- BRD1732 +/- E1/E2/ATP to test direct chemical crosslinking vs. enzyme-dependent conjugation.
  1. Broad-spectrum recombinant DUB digestion (e.g., USP2core) on lysates from BRD1732-treated cells to test whether the ~16.7 kDa band is a canonical isopeptide linkage or a DUB-resistant chemical/atypical linkage.

### Hypothesis #2: Selective Inhibition of Deconjugating Enzymes (DUBs / Isopeptidases) Trapping Unanchored Di-Ubiquitin *(Confidence: Medium)*
- **Shift Pattern Explained:** Selective accumulation of discrete ~16.7 kDa species without massive depletion of the free monomer pool.
- **Proposed Mechanism:** BRD1732 inhibits a specialized deconjugating enzyme (such as USP5/IsoT or a linkage-selective DUB/protease) responsible for disassembling unanchored Ubiquitin dimers in Human cancer cells (UPS / proteostasis model), causing rapid buildup of the ~16.7 kDa dimer and perturbing downstream proteasomal substrate turnover.
- **Technical Confounder Check:** Check whether adding NEM/PR-619 during cell lysis increases basal ~17 kDa signal in untreated controls.
- **Supporting Evidence:**
  - Discrete ~16.7 kDa peak enrichment rather than indiscriminate whole-lane protein loss.
  - Reproducible across gel architectures (Panel A (Left): 4–12% Bis-Tris Gel [4–12% Bis-Tris gradient gel], Panel A (Right): 12% Bis-Tris Gel (Replicates) [12% Bis-Tris fixed-percentage gel]).
- **Decisive Next Wet-Lab Experiments:**
  1. Activity-based protein profiling (ABPP) with HA-Ub-VME or Ub-PA probes in BRD1732-treated Human cancer cells (UPS / proteostasis model) extracts to profile DUB active-site occupancy.
  1. Linkage-specific immunoblot or AQUA-PRM mass spectrometry (K48, K63, K11, M1 linear) on the enriched ~17 kDa species.
  1. Compare lysis with vs. without 10 mM NEM / PR-619 to verify in-cell accumulation vs. post-lysis DUB protection.

### Hypothesis #3: Covalent Small-Molecule Adduct on Ubiquitin Coupled to Secondary PTM / Small-Protein Conjugate *(Confidence: Exploratory)*
- **Shift Pattern Explained:** Dual observation of subtle monomer retardation on high-% Bis-Tris gel plus discrete +8–9 kDa upper band.
- **Proposed Mechanism:** BRD1732 (or a cellular metabolite) covalently modifies a nucleophilic residue (Cys/Lys/His/N-terminus) or triggers phosphorylation (e.g., PINK1-like Ser65-pUb shift) on monomeric Ubiquitin, altering SDS binding/hydrodynamic radius on 12% Bis-Tris gels and recruiting a secondary modifier (Ub/NEDD8/small cofactor).
- **Technical Confounder Check:** Compare reducing vs. non-reducing and λ-phosphatase-treated lysates to separate phosphorylation/thioester from irreversible covalent adduct.
- **Supporting Evidence:**
  - Panel A (Right): 12% Bis-Tris Gel (Replicates) (12% Bis-Tris fixed-percentage gel): +0.29 kDa (-23.3 px) monomer mobility shift
- **Decisive Next Wet-Lab Experiments:**
  1. Run Phos-tag SDS-PAGE +/- λ-phosphatase and anti-phospho-Ub (Ser65) blot to rule in/out phosphorylation-driven shift.
  1. Probe parallel blots for NEDD8 / ISG15 / SUMO1-2/3 to test heterotypic UBL conjugation vs. homotypic di-Ub.
  1. Dose-response & washout time-course of BRD1732 (15 min, 1 h, 4 h, 24 h) to establish kinetic irreversibility.
