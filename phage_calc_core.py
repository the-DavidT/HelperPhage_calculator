"""
phage_calc_core.py -- pure-computation core for the Helper Phage Calculator.

This module is the single source of truth for formulas and formatting.
Both the Streamlit UI and the parity tests import from here.
No UI dependencies; stdlib only.
"""

import re
from typing import NamedTuple

# -------------------------------------------------------------------------
# Strain multipliers (CFU/mL per OD600 unit)
# Values copied verbatim from Hphage_calc2.py
# -------------------------------------------------------------------------
STRAIN_MULTIPLIERS: dict[str, float] = {
    "XL1-Blue": 8.0e8,
    "TG1": 8.5e8,
    "Lemo21": 6.5e8,
}

STRAINS = list(STRAIN_MULTIPLIERS.keys())


# -------------------------------------------------------------------------
# Scientific-notation formatting (mirrors Hphage_calc2.format_scientific /
# get_superscript exactly)
# -------------------------------------------------------------------------

def _get_superscript(text: str) -> str:
    """Convert digit/sign characters to Unicode superscripts."""
    normal = "0123456789-+"
    superscript = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
    return text.translate(str.maketrans(normal, superscript))


def format_scientific(number: float) -> str:
    """
    Format a float as 'm.mm x 10^n' using Unicode superscripts and x.
    Matches the original Hphage_calc2.format_scientific output exactly.

    Example: 1.6e9 -> '1.60 x 10^9'  (where ^ represents superscript)
    """
    sci_str = f"{number:.2e}"
    match = re.match(r"(\d+\.\d+)e([+-])(\d+)", sci_str)
    if match:
        mantissa, sign, exponent = match.groups()
        mantissa_float = float(mantissa)
        if sign == "-":
            exponent = "-" + exponent
        exponent = str(int(exponent))          # strip leading zeros
        return f"{mantissa_float:.2f} × 10{_get_superscript(exponent)}"
    return sci_str


# -------------------------------------------------------------------------
# Calculation result container
# -------------------------------------------------------------------------

class PhageCalcResult(NamedTuple):
    cfu_ml: float          # estimated CFU/mL
    total_cells: float     # total cells in culture
    required_phage: float  # required phage PFU
    phage_vol_ul: float    # volume of phage stock to add (uL)
    strain: str
    od600: float

    # Formatted strings (match original UI display)
    @property
    def cfu_ml_fmt(self) -> str:
        return format_scientific(self.cfu_ml)

    @property
    def total_cells_fmt(self) -> str:
        return format_scientific(self.total_cells)

    @property
    def required_phage_fmt(self) -> str:
        return format_scientific(self.required_phage)

    @property
    def phage_vol_ul_rounded(self) -> float:
        return round(self.phage_vol_ul, 2)

    @property
    def add_line(self) -> str:
        """The highlighted 'Add X uL of helper phage' line."""
        return f"Add {self.phage_vol_ul_rounded} µL of helper phage"


# -------------------------------------------------------------------------
# Core calculation function
# -------------------------------------------------------------------------

def calculate(
    stock_conc: float,
    moi: float,
    volume_ml: float,
    od600: float,
    strain: str,
) -> PhageCalcResult:
    """
    Compute phage dosing.

    Parameters
    ----------
    stock_conc  : helper-phage stock concentration (PFU/mL)
    moi         : multiplicity of infection
    volume_ml   : bacterial culture volume (mL)
    od600       : OD600 reading of the culture
    strain      : one of STRAINS

    Returns
    -------
    PhageCalcResult with raw floats and formatted strings.

    Raises
    ------
    KeyError  if strain is not in STRAIN_MULTIPLIERS
    ZeroDivisionError if stock_conc == 0
    """
    multiplier = STRAIN_MULTIPLIERS[strain]
    cfu_ml = od600 * multiplier
    total_cells = cfu_ml * volume_ml
    required_phage = total_cells * moi
    phage_vol_ul = (required_phage / stock_conc) * 1000

    return PhageCalcResult(
        cfu_ml=cfu_ml,
        total_cells=total_cells,
        required_phage=required_phage,
        phage_vol_ul=phage_vol_ul,
        strain=strain,
        od600=od600,
    )
