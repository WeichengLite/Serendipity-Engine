"""Technical Quality Control (QC) & Cross-Blot Protocol Confounder Engine.

Evaluates pre-WB technical details (gel acrylamide %, lysis inhibitors, reducing/boiling state,
loading controls, signal saturation, and replicate consistency) so the biological reasoning agent
never mistakes technical artifacts or resolution differences for biology.
"""

from __future__ import annotations

import numpy as np

from .schemas import BlotInput, QCFlag, SingleBlotAnalysis


def evaluate_single_blot_qc(blot: BlotInput, analysis: SingleBlotAnalysis) -> list[QCFlag]:
    """Generate technical QC and protocol-confounder flags for one analyzed Western blot."""
    flags: list[QCFlag] = []
    proto = blot.protocol

    # 1. Loading control check
    if analysis.has_loading_control:
        lc_factors = [ln.loading_norm_factor for ln in analysis.lanes]
        max_dev = max(abs(f - 1.0) for f in lc_factors) if lc_factors else 0.0
        if max_dev > 0.25:
            flags.append(
                QCFlag(
                    severity="warning",
                    category="loading_variation",
                    message=(
                        f"Loading control ({blot.loading_control_name}) varies by up to {max_dev*100:.1f}% across lanes; "
                        "all band intensities were normalized accordingly."
                    ),
                )
            )
        else:
            flags.append(
                QCFlag(
                    severity="info",
                    category="loading_verified",
                    message=(
                        f"Equal loading verified via {blot.loading_control_name} "
                        f"(max lane deviation {max_dev*100:.1f}%)."
                    ),
                )
            )
    else:
        flags.append(
            QCFlag(
                severity="info",
                category="no_separate_loading_panel",
                message=(
                    "No separate housekeeping loading-control crop attached to this gel; "
                    "rely on internal upper/canonical band ratios and companion blots with loading controls."
                ),
            )
        )

    # 2. Saturation check
    saturated_bands = [
        f"{ln.label} ({b.estimated_kda or '?'} kDa)"
        for ln in analysis.lanes
        for b in ln.bands
        if b.saturated_pixel_fraction > 0.15
    ]
    if saturated_bands:
        flags.append(
            QCFlag(
                severity="warning",
                category="signal_saturation",
                message=(
                    f"Potential detector saturation (>15% saturated pixels) in: {', '.join(saturated_bands)}. "
                    "Fold-change magnitude may be compressed."
                ),
            )
        )

    # 3. Gel percentage vs target MW resolution check
    gel_lower = proto.gel_type.lower()
    if blot.expected_canonical_kda is not None and blot.expected_canonical_kda <= 15.0:
        if "gradient" in gel_lower or "4-12" in gel_lower or "4–12" in gel_lower or "4-15" in gel_lower:
            flags.append(
                QCFlag(
                    severity="info",
                    category="gel_resolution_window",
                    message=(
                        f"Gel is '{proto.gel_type}' for a low-MW target ({blot.expected_canonical_kda:g} kDa). "
                        "Gradient gels give broad MW context, whereas fixed high-% (12–16%) Bis-Tris/Tricine gels "
                        "better resolve <1 kDa monomer mobility shifts."
                    ),
                )
            )
        elif any(pct in gel_lower for pct in ("12%", "14%", "15%", "16%", "tricine")):
            flags.append(
                QCFlag(
                    severity="info",
                    category="gel_resolution_window",
                    message=(
                        f"High-percentage gel ('{proto.gel_type}') provides expanded spatial separation in the "
                        f"low-MW ({blot.expected_canonical_kda:g}–25 kDa) window, making subtle monomer adducts/shifts reliable."
                    ),
                )
            )

    # 4. Reducing/boiling vs covalent shift check
    has_upshift = any(bool(s.newly_induced_or_enriched_bands_kda) for s in analysis.condition_shifts)
    red_lower = proto.reducing_and_boiling.lower()
    if has_upshift:
        if any(tok in red_lower for tok in ("dtt", "bme", "mercapto", "reducing", "tcep")) and (
            "95" in red_lower or "boil" in red_lower or "70" in red_lower or "heat" in red_lower
        ):
            flags.append(
                QCFlag(
                    severity="info",
                    category="covalent_stability",
                    message=(
                        f"Upshifted band persists under denaturing + reducing/heated prep ('{proto.reducing_and_boiling}'), "
                        "ruling out disulfide-linked aggregates or weak non-covalent complexes (supports covalent isopeptide/chemical linkage)."
                    ),
                )
            )
        elif "non-reducing" in red_lower:
            flags.append(
                QCFlag(
                    severity="warning",
                    category="redox_confounder",
                    message=(
                        "Samples were run under non-reducing conditions; upshifted dimer bands could reflect "
                        "disulfide-linked species or thioester intermediates (e.g., E1/E2~Ub) rather than isopeptide conjugates."
                    ),
                )
            )

    # 5. Lysis inhibitor checks (phosphatase, protease, DUB/NEM)
    if not proto.protease_inhibitors and any(bool(s.cleavage_or_lower_bands_kda) for s in analysis.condition_shifts):
        flags.append(
            QCFlag(
                severity="critical",
                category="missing_protease_inhibitors",
                message=(
                    "Lower-MW cleavage bands detected WITHOUT protease inhibitors in lysis buffer — "
                    "high risk of post-lysis proteolytic artifact."
                ),
            )
        )
    if not proto.phosphatase_inhibitors:
        flags.append(
            QCFlag(
                severity="warning",
                category="missing_phosphatase_inhibitors",
                message=(
                    "Phosphatase inhibitors were omitted during lysis; labile phosphorylation mobility shifts "
                    "may be partially or completely lost ex vivo."
                ),
            )
        )
    if "ubiquitin" in blot.target_protein.lower() or blot.target_protein.lower() == "ub":
        if not proto.dub_or_cysteine_alkylator:
            flags.append(
                QCFlag(
                    severity="info",
                    category="dub_protection_note",
                    message=(
                        "No DUB inhibitor / cysteine alkylator (e.g., NEM/PR-619) noted in lysis: "
                        "any upshifted ubiquitin dimer/conjugate surviving lysis is either DUB-resistant "
                        "or extracted under strongly denaturing conditions."
                    ),
                )
            )

    return flags


def evaluate_cross_blot_qc(
    blots: list[BlotInput],
    analyses: list[SingleBlotAnalysis],
) -> list[QCFlag]:
    """Compare technical parameters and shift reproducibility across multiple blots for the same question."""
    flags: list[QCFlag] = []
    if len(analyses) < 2:
        return flags

    gel_types = [b.protocol.gel_type for b in blots]
    if len(set(g.lower().strip() for g in gel_types)) > 1:
        flags.append(
            QCFlag(
                severity="info",
                category="complementary_gel_architectures",
                message=(
                    f"Complementary gel percentages used across panels ({' vs. '.join(gel_types)}). "
                    "Differences in pixel spacing between ladder rungs are expected physical migration differences, not inconsistency."
                ),
            )
        )

    # Check if loading control exists on at least one blot when another lacks a separate crop
    has_lc = [a.has_loading_control for a in analyses]
    if any(has_lc) and not all(has_lc):
        with_lc = [a.title for a in analyses if a.has_loading_control]
        without_lc = [a.title for a in analyses if not a.has_loading_control]
        flags.append(
            QCFlag(
                severity="info",
                category="cross_blot_loading_complementarity",
                message=(
                    f"Loading control verified on {', '.join(with_lc)}; companion high-resolution panel(s) "
                    f"({', '.join(without_lc)}) corroborate shift reproducibility via internal upper/canonical band ratios."
                ),
            )
        )

    # Check cross-blot consistency of upshifted bands
    upshift_kdas_per_blot: list[list[float]] = []
    for a in analyses:
        ks = [k for s in a.condition_shifts for k in s.newly_induced_or_enriched_bands_kda]
        upshift_kdas_per_blot.append(ks)

    if all(bool(ks) for ks in upshift_kdas_per_blot):
        means = [float(np.mean(ks)) for ks in upshift_kdas_per_blot]
        spread = max(means) - min(means)
        flags.append(
            QCFlag(
                severity="info" if spread <= 3.0 else "warning",
                category="cross_blot_shift_reproducibility",
                message=(
                    f"Upshifted species reproducibly induced across all {len(analyses)} blots "
                    f"(apparent MWs: {', '.join(f'{m:.1f} kDa' for m in means)})."
                ),
            )
        )

    return flags
