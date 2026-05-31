"""
test_parity.py -- parity tests for phage_calc_core.

Verifies that the refactored compute module exactly replicates the
original Hphage_calc2.py formulas and format_scientific output.

Run with:
    python3 test_parity.py          # plain assert script
    python3 -m pytest test_parity.py -v   # pytest runner
"""

import math
from phage_calc_core import (
    STRAIN_MULTIPLIERS,
    calculate,
    format_scientific,
    _get_superscript,
)


# -------------------------------------------------------------------------
# Reference implementation (copied verbatim from Hphage_calc2.py)
# -- used only in tests to cross-check the core module
# -------------------------------------------------------------------------
import re as _re

_MULTIPLIERS_REF = {
    "XL1-Blue": 8.0e8,
    "TG1": 8.5e8,
    "Lemo21": 6.5e8,
}


def _ref_get_superscript(text: str) -> str:
    normal = "0123456789-+"
    superscript = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
    return text.translate(str.maketrans(normal, superscript))


def _ref_format_scientific(number: float) -> str:
    sci_str = f"{number:.2e}"
    match = _re.match(r"(\d+\.\d+)e([+-])(\d+)", sci_str)
    if match:
        mantissa, sign, exponent = match.groups()
        mantissa_float = float(mantissa)
        if sign == "-":
            exponent = "-" + exponent
        exponent = str(int(exponent))
        return f"{mantissa_float:.2f} × 10{_ref_get_superscript(exponent)}"
    return sci_str


def _ref_calculate(stock_conc, moi, volume_ml, od600, strain):
    """Inline replica of Hphage_calc2.calculate() logic."""
    cfu_ml = od600 * _MULTIPLIERS_REF[strain]
    total_cells = cfu_ml * volume_ml
    required_phage = total_cells * moi
    phage_vol_ul = (required_phage / stock_conc) * 1000
    return cfu_ml, total_cells, required_phage, phage_vol_ul


# -------------------------------------------------------------------------
# Test cases  (stock_conc, moi, volume_ml, od600, strain)
# -------------------------------------------------------------------------
CASES = [
    # Default inputs from the Tkinter app
    (2e12, 10.0, 1.0, 0.2, "XL1-Blue"),
    # README example (same inputs, confirms 0.8 uL)
    (2e12, 10.0, 1.0, 0.2, "XL1-Blue"),
    # Different strain
    (2e12, 10.0, 1.0, 0.2, "TG1"),
    (2e12, 10.0, 1.0, 0.2, "Lemo21"),
    # Higher OD
    (2e12, 20.0, 5.0, 0.8, "XL1-Blue"),
    # Low stock concentration
    (1e10, 5.0, 2.0, 0.5, "TG1"),
    # Edge: OD=0 -> 0 phage needed
    (2e12, 10.0, 1.0, 0.0, "XL1-Blue"),
]


def test_strain_multipliers():
    """Strain multiplier dict must match original exactly."""
    assert STRAIN_MULTIPLIERS == _MULTIPLIERS_REF, (
        f"Multiplier mismatch:\n  core: {STRAIN_MULTIPLIERS}\n  ref:  {_MULTIPLIERS_REF}"
    )


def test_calculate_parity():
    """Core calculate() must match reference formulas for all test cases."""
    for args in CASES:
        stock_conc, moi, volume_ml, od600, strain = args
        ref = _ref_calculate(stock_conc, moi, volume_ml, od600, strain)
        res = calculate(stock_conc, moi, volume_ml, od600, strain)

        assert math.isclose(res.cfu_ml, ref[0], rel_tol=1e-12), (
            f"cfu_ml mismatch for {args}: {res.cfu_ml} vs {ref[0]}"
        )
        assert math.isclose(res.total_cells, ref[1], rel_tol=1e-12), (
            f"total_cells mismatch for {args}: {res.total_cells} vs {ref[1]}"
        )
        assert math.isclose(res.required_phage, ref[2], rel_tol=1e-12), (
            f"required_phage mismatch for {args}: {res.required_phage} vs {ref[2]}"
        )
        assert math.isclose(res.phage_vol_ul, ref[3], rel_tol=1e-12), (
            f"phage_vol_ul mismatch for {args}: {res.phage_vol_ul} vs {ref[3]}"
        )


def test_phage_vol_rounding():
    """phage_vol_ul_rounded must equal round(raw, 2)."""
    for args in CASES:
        stock_conc, moi, volume_ml, od600, strain = args
        res = calculate(stock_conc, moi, volume_ml, od600, strain)
        assert res.phage_vol_ul_rounded == round(res.phage_vol_ul, 2)


def test_add_line_format():
    """add_line property must match the original highlight label text."""
    for args in CASES:
        stock_conc, moi, volume_ml, od600, strain = args
        res = calculate(stock_conc, moi, volume_ml, od600, strain)
        _, _, _, phage_vol_ul = _ref_calculate(*args)
        expected = f"Add {round(phage_vol_ul, 2)} µL of helper phage"
        assert res.add_line == expected, (
            f"add_line mismatch for {args}:\n  got:      {res.add_line!r}\n  expected: {expected!r}"
        )


def test_format_scientific_parity():
    """format_scientific must match the original for representative numbers."""
    test_numbers = [
        1.6e8, 1.6e9, 1.6e12, 8.5e8,
        1.0e0, 1.23456e-3, 9.99e15,
        1.0e10, 2.5e-7,
    ]
    for n in test_numbers:
        core_result = format_scientific(n)
        ref_result = _ref_format_scientific(n)
        assert core_result == ref_result, (
            f"format_scientific({n}) mismatch:\n  core: {core_result!r}\n  ref:  {ref_result!r}"
        )


def test_readme_example():
    """Explicit check: README says XL1-Blue OD=0.2 vol=1mL MOI=10 stock=2e12 -> Add 0.8 uL."""
    res = calculate(stock_conc=2e12, moi=10.0, volume_ml=1.0, od600=0.2, strain="XL1-Blue")
    assert res.phage_vol_ul_rounded == 0.8, (
        f"README example failed: expected 0.8 uL, got {res.phage_vol_ul_rounded}"
    )
    assert res.add_line == "Add 0.8 µL of helper phage"


# -------------------------------------------------------------------------
# Run as plain script
# -------------------------------------------------------------------------
if __name__ == "__main__":
    tests = [
        test_strain_multipliers,
        test_calculate_parity,
        test_phage_vol_rounding,
        test_add_line_format,
        test_format_scientific_parity,
        test_readme_example,
    ]
    passed = 0
    for fn in tests:
        try:
            fn()
            print(f"  PASS  {fn.__name__}")
            passed += 1
        except AssertionError as exc:
            print(f"  FAIL  {fn.__name__}: {exc}")
    print(f"\n{passed}/{len(tests)} tests passed")
    if passed < len(tests):
        raise SystemExit(1)
