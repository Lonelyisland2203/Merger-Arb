ARCHETYPE_PRIORS: dict[str, float] = {
    "strategic_friendly_cash": 0.94,
    "strategic_friendly_stock": 0.92,
    "strategic_mixed": 0.93,
    "hostile_contested": 0.38,
    "pe_lbo": 0.88,
    "mega_cap": 0.78,
    "cross_border": 0.75,
    "spac": 0.70,
}

FACTOR_WEIGHT_CAPS: dict[str, float] = {
    "reg_primary": 2.0,
    "reg_secondary": 1.0,
    "hostility": 1.5,
    "shareholder": 1.5,
    "financing": 1.5,
    "litigation": 1.0,
    "mac": 1.0,
    "timeline": 1.0,
    "strategic": 1.0,
    "options": 1.5,
    "arb_positioning": 1.0,
    "macro": 1.0,
}

FACTOR_DISPLAY_NAMES: dict[str, str] = {
    "reg_primary": "Regulatory primary",
    "reg_secondary": "Regulatory secondary",
    "hostility": "Hostility / board",
    "shareholder": "Shareholder vote",
    "financing": "Financing",
    "litigation": "Litigation material",
    "mac": "MAC clause",
    "timeline": "Timeline",
    "strategic": "Strategic rationale",
    "options": "Options market signal",
    "arb_positioning": "Arbitrageur positioning",
    "macro": "Macro overlay",
}
