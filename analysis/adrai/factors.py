"""Published coefficient tables used by the framework, with provenance.

Every number here is transcribed from a cited public source. Where a mapping
is an analyst assumption (not a published table) it is labelled ASSUMPTION and
can be overridden from ``config/model.json``.
"""
from __future__ import annotations

L_PER_GAL = 3.78541

# --------------------------------------------------------------------------
# Operational water CONSUMPTION factors, median values, gal/MWh.
# Source: Macknick, Newmark, Heath & Hallett (2012), "Operational water
# consumption and withdrawal factors for electricity generating technologies:
# a review of existing literature", Environ. Res. Lett. 7 045802, Table 1.
# Keys: (fuel, technology, cooling) with cooling in {tower, once, pond, dry}.
# --------------------------------------------------------------------------
MACKNICK_CONSUMPTION_GAL_MWH: dict[tuple[str, str, str], float] = {
    ("nuclear", "steam", "tower"): 672, ("nuclear", "steam", "once"): 269,
    ("nuclear", "steam", "pond"): 610,
    ("gas", "cc", "tower"): 205, ("gas", "cc", "once"): 100,
    ("gas", "cc", "pond"): 240, ("gas", "cc", "dry"): 2,
    ("gas", "steam", "tower"): 826, ("gas", "steam", "once"): 240,
    ("coal", "steam", "tower"): 687, ("coal", "steam", "once"): 250,
    ("coal", "steam", "pond"): 545,
    ("coal", "igcc", "tower"): 380,
    ("biomass", "steam", "tower"): 553, ("biomass", "steam", "once"): 300,
    ("biomass", "steam", "pond"): 390,
    ("biomass", "biogas", "tower"): 235, ("biomass", "biogas", "dry"): 35,
    ("geothermal", "flash", "tower"): 15, ("geothermal", "flash", "dry"): 5,
    ("geothermal", "binary", "dry"): 270,
    ("solar", "pv", "none"): 1,
    ("solar", "csp_trough", "tower"): 906, ("solar", "csp_trough", "dry"): 78,
    ("solar", "csp_tower", "tower"): 786, ("solar", "csp_tower", "dry"): 26,
    ("wind", "turbine", "none"): 0,
    ("hydro", "any", "none"): 4491,  # in-stream + reservoir, evaporative loss
}

# ASSUMPTION: technologies/cooling pairs that Macknick et al. do not tabulate.
#  - simple-cycle combustion turbines and reciprocating engines need no
#    steam-cycle cooling; treated as 0 (configurable).
#  - oil and "other fossil" steam units use the natural-gas steam factors.
#  - a missing (fuel, tech, cooling) combination falls back to the tower value.
SIMPLE_CYCLE_GAL_MWH = 0.0

# EIA-860 cooling-system type codes (EIA-860 2022 layout, Table 20) mapped to
# Macknick cooling categories.
EIA_COOLING_CATEGORY = {
    "DC": "dry",            # Dry (air) cooling system
    "HRC": "pond",          # Hybrid: cooling pond(s)/canal(s) with dry cooling
    "HRF": "tower",         # Hybrid: forced draft tower(s) with dry cooling
    "HRI": "tower",         # Hybrid: induced draft tower(s) with dry cooling
    "OC": "pond",           # Once through with cooling pond(s)
    "ON": "once",           # Once through without cooling pond(s)
    "RC": "pond",           # Recirculating with cooling pond(s) or canal(s)
    "RF": "tower",          # Recirculating with forced draft tower(s)
    "RI": "tower",          # Recirculating with induced draft tower(s)
    "RN": "tower",          # Recirculating with natural draft tower(s)
    "OT": None,             # Other -> fuel default
}

# --------------------------------------------------------------------------
# EPA "Public Health Benefits per kWh of Energy Efficiency and Renewable
# Energy in the United States" (2024 edition; 2023$, 2% discount rate),
# uniform energy-efficiency profile, low and high estimates, cents/kWh.
# Benefits of *avoided* generation = damages of *incremental* generation at
# the margin, which is how we use them. Regions are AVERT regions.
# --------------------------------------------------------------------------
EPA_BPK_CENTS_PER_KWH = {
    "California": (0.75, 1.26), "Carolinas": (5.13, 8.04),
    "Central": (4.63, 7.49), "Florida": (2.82, 4.38),
    "Mid-Atlantic": (5.26, 8.97), "Midwest": (6.27, 10.70),
    "New England": (1.07, 1.81), "New York": (4.25, 7.91),
    "Northwest": (1.64, 2.43), "Rocky Mountains": (1.80, 2.73),
    "Southeast": (3.64, 5.00), "Southwest": (0.88, 1.21),
    "Tennessee": (3.10, 5.42), "Texas": (3.13, 5.01),
}

# ASSUMPTION: eGRID balancing-authority code -> AVERT region. AVERT defines its
# regions from balancing authorities; this table follows that construction but
# was compiled by the authors and should be checked against the current AVERT
# region definitions before publication. Only BA codes present in eGRID2023
# are listed. Unmapped BAs fall back to the state default below.
BA_TO_AVERT = {
    **{b: "California" for b in ("CISO", "BANC", "LDWP", "IID", "TIDC")},
    **{b: "Carolinas" for b in ("DUK", "CPLE", "CPLW", "SC", "SCEG", "YAD")},
    **{b: "Central" for b in ("SWPP", "SPA")},
    **{b: "Florida" for b in ("FPL", "FPC", "TEC", "FMPP", "SEC", "JEA", "TAL", "GVL", "HST")},
    "PJM": "Mid-Atlantic",
    **{b: "Midwest" for b in ("MISO", "AECI", "LGEE")},
    **{b: "New England" for b in ("ISNE", "NBSO")},
    "NYIS": "New York",
    **{b: "Northwest" for b in ("BPAT", "PACW", "PGE", "PSEI", "AVA", "CHPD", "DOPD",
                                "GCPD", "SCL", "TPWR", "NWMT", "IPCO", "PACE", "AVRN",
                                "GWA", "WWA", "GRID", "WAUW")},
    **{b: "Rocky Mountains" for b in ("PSCO", "WACM")},
    **{b: "Southeast" for b in ("SOCO", "SEPA")},
    **{b: "Southwest" for b in ("AZPS", "SRP", "TEPC", "PNM", "EPE", "WALC", "NEVP",
                                "DEAA", "GRIF", "HGMA", "GRIS")},
    "TVA": "Tennessee",
    "ERCO": "Texas",
}

# --------------------------------------------------------------------------
# Large-load tariff status by state, from EEI, "Large Load Tariffs" tracker,
# July 2026 edition (EEI reports 24 approved and 6 pending). EEI tracks
# investor-owned utilities only: states served wholly or mainly by public
# power (e.g. Nebraska) do not appear and are coded "not_tracked".
# --------------------------------------------------------------------------
EEI_APPROVED = {"AL", "CA", "CO", "FL", "GA", "ID", "IL", "IN", "IA", "KS", "KY", "MI",
                "MN", "MO", "NV", "ND", "OH", "OR", "PA", "TX", "VA", "WV", "WI", "WY"}
EEI_PENDING = {"AZ", "DE", "MT", "NM", "NC", "OK"}


# States outside the EEI (investor-owned utility) tracker whose legislature has enacted a statewide
# large-load cost-allocation framework for public power. NE: LB1010 (approved 14 Apr 2026) requires
# public power suppliers to set interconnection standards with financial-commitment requirements for
# loads > 20 MW and authorizes them to require data centers to pay the full cost of service.
STATE_STATUTE = {"NE"}


def tariff_status(state: str) -> str:
    if state in STATE_STATUTE:
        return "statute"
    if state in EEI_APPROVED:
        return "approved"
    if state in EEI_PENDING:
        return "pending"
    return "not_tracked"
