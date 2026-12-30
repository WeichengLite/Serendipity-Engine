# Serendipity Engine Report (v3.0): IDH1 R132H Mutation

**Provider / Model:** `offline` (`deterministic-v3-serendipity-engine`) | **Mode:** `multi_assay_tabular`
**Serendipity Index:** `1.00` | **Artifact Risk:** `0.00` | **Biological Discoveries:** `2` | **Quarantined Artifacts:** `0`
**Scientific Question:** Why do IDH1-R132H mutant glioma cells show an off-scale m/z 147 peak in untargeted LC-MS metabolomics?
**System:** U87MG Isogenic IDH1-WT vs IDH1-R132H Glioblastoma | **Perturbation:** IDH1 R132H Mutation | **Disease:** IDH-Mutant Glioma & Acute Myeloid Leukemia

## 1. Executive Serendipity Summary
Serendipity Engine v3.0 detected **1 unexpected biological signal(s)** for **IDH1 R132H Mutation** in **U87MG Isogenic IDH1-WT vs IDH1-R132H Glioblastoma** (Serendipity Index: `1.00`). Key signals: Extreme Off-Scale Feature `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge Amid Flat Background). Closest published breakthroughs: **#49 IDH1 R132H >100× Off-Scale R-2-Hydroxyglutarate Peak; #28 HIF-1α Normoxic Invisibility vs. Hypoxic Explosion**.

## 2. Textbook Expectation vs. Observed Reality
- **Status:** ⚡ DIVERGED (New Mechanism Trigger)
- **Expected Baseline:** Modest (~0.5×) drop in α-ketoglutarate without any brand-new >50× metabolite peak.
- **Observed Reality:** Detected 1 serendipitous biological signal(s): Extreme Off-Scale Feature `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge Amid Flat Background).

## 3. Serendipity Signals & Quarantined Noise
### [✨ SERENDIPITY SIGNAL] Extreme Off-Scale Feature `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge Amid Flat Background) *(Score: `0.96` | `multi_assay_outlier_or_control_anomaly`)*
- **Quantitative Proof:** `{'feature': 'R-2-Hydroxyglutarate (m/z 147)', 'fold_change': 118.4, 'dataset_median_fold_change': 0.95, 'p_or_fdr': 1e-09}`
- **Why It Matters:** `R-2-Hydroxyglutarate (m/z 147)` surges 118.4× while background analytes stay near 0.95×. Hallmark of a **neomorphic gain-of-function catalytic product** (like R-2-hydroxyglutarate in IDH1-R132H tumors, Dang et al., Nature 2009) or covalent drug-metabolite adduct rather than generic pathway drift.
- **Fastest Check:** Confirm structure & chirality by MS/MS fragmentation + authentic chemical standard, and test purified mutant/perturbed enzyme kinetics.

### [✨ SERENDIPITY SIGNAL] Serendipity Trigger: Observed target feature Pattern Violates Textbook Baseline Model *(Score: `0.96` | `expectation_violation_surprise`)*
- **Quantitative Proof:** `{'n_serendipity_signals': 1, 'n_artifacts_quarantined': 0}`
- **Why It Matters:** Expected: 'Modest (~0.5×) drop in α-ketoglutarate without any brand-new >50× metabolite peak.' — Observed instead: Extreme Off-Scale Feature `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge Amid Flat Background).
- **Fastest Check:** Follow matched historical precedents and Hypothesis #1 decisive assay.

## 4. Closest Published Precedents (51-Case Historical Serendipity Bank)
- **#49 IDH1 R132H >100× Off-Scale R-2-Hydroxyglutarate Peak** (*Dang et al., Nature (2009)*, Match `0.80`): Founded neomorphic oncometabolite biology and clinical IDH inhibitors (Ivosidenib / Vorasidenib). — *Decisive Assay:* Chiral LC-MS derivatization (R- vs S-2-HG) + NADPH consumption kinetics with α-KG.
- **#28 HIF-1α Normoxic Invisibility vs. Hypoxic Explosion** (*Wang & Semenza, PNAS (1993); Ivan et al., Science (2001); Jaakkola et al., Science (2001)*, Match `0.66`): Uncovered cellular oxygen sensing via PHD–VHL degradation (2019 Nobel Prize). — *Decisive Assay:* DMOG / CoCl2 / MG132 normoxic stabilization + VHL KO check.

## 6. Ranked Biological Hypotheses & Decisive Wet-Lab Tests
### Hypothesis #1: Neomorphic Gain-of-Function Catalytic Synthesis Generating `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge) *(Confidence: High)*
- **Pattern Explained:** Extreme Off-Scale Feature `R-2-Hydroxyglutarate (m/z 147)` (118.4× Surge Amid Flat Background)
- **Historical Precedent Anchor:** #49 IDH1 R132H >100× R-2-Hydroxyglutarate Peak (Dang et al., Nature 2009)
- **Proposed Mechanism:** Rather than acting as a simple loss-of-function perturbation, IDH1 R132H Mutation confers a neomorphic enzymatic activity (or direct xenobiotic-metabolite conjugation) in U87MG Isogenic IDH1-WT vs IDH1-R132H Glioblastoma, converting endogenous substrate into `R-2-Hydroxyglutarate (m/z 147)` to accumulate >118.4× above baseline and competitively inhibit downstream dioxygenases/epigenetic regulators.
- **Artifact Guard:** Background pathway metabolites remain flat (~0.8–1.1×), ruling out sample concentration drift.
- **Decisive Wet-Lab Experiments:**
  1. Resolve exact mass, MS/MS fragmentation, and stereochemistry (chiral LC-MS) of `R-2-Hydroxyglutarate (m/z 147)` against synthetic standards.
  2. Assay purified recombinant WT vs. IDH1 R132H Mutation enzyme in vitro with candidate cofactors (NADPH / NADH / ATP) to prove direct catalysis.
  3. Treat WT U87MG Isogenic IDH1-WT vs IDH1-R132H Glioblastoma with cell-permeable `R-2-Hydroxyglutarate (m/z 147)` ester to test if the metabolite alone phenocopies IDH1 R132H Mutation.

### Hypothesis #2: Precedent-Guided Alternative: IDH1 R132H >100× Off-Scale R-2-Hydroxyglutarate Peak *(Confidence: Medium)*
- **Pattern Explained:** Assumed 'loss-of-function' IDH1 R132H tumors showed a >100-fold off-scale LC-MS peak at m/z 147 (R-2-HG).
- **Historical Precedent Anchor:** #49 IDH1 R132H >100× Off-Scale R-2-Hydroxyglutarate Peak (Dang et al., Nature (2009))
- **Proposed Mechanism:** By analogy to Dang et al., Nature (2009): Founded neomorphic oncometabolite biology and clinical IDH inhibitors (Ivosidenib / Vorasidenib).
- **Artifact Guard:** Mutant IDH1 gained a neomorphic NADPH-consuming activity reducing α-KG to R-2-HG.
- **Decisive Wet-Lab Experiments:**
  1. Chiral LC-MS derivatization (R- vs S-2-HG) + NADPH consumption kinetics with α-KG.

### Hypothesis #3: Precedent-Guided Alternative: HIF-1α Normoxic Invisibility vs. Hypoxic Explosion *(Confidence: Exploratory)*
- **Pattern Explained:** Abundant HIF-1α mRNA produced zero WB band in normoxia, then surged >20× within 15 min of hypoxia or CoCl2.
- **Historical Precedent Anchor:** #28 HIF-1α Normoxic Invisibility vs. Hypoxic Explosion (Wang & Semenza, PNAS (1993); Ivan et al., Science (2001); Jaakkola et al., Science (2001))
- **Proposed Mechanism:** By analogy to Wang & Semenza, PNAS (1993); Ivan et al., Science (2001); Jaakkola et al., Science (2001): Uncovered cellular oxygen sensing via PHD–VHL degradation (2019 Nobel Prize).
- **Artifact Guard:** PHD prolyl-hydroxylation targeted HIF-1α to VHL E3 ligase with t1/2 < 5 min in O2.
- **Decisive Wet-Lab Experiments:**
  1. DMOG / CoCl2 / MG132 normoxic stabilization + VHL KO check.
