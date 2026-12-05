"""Compact display units for financial cards; retain raw amounts for comparisons."""


def short_usd(value):
    sign = "−" if value < 0 else ""
    magnitude = abs(value)
    for factor, suffix, decimals in ((1e9, "B", 2), (1e6, "M", 2), (1e3, "K", 1)):
        if magnitude >= factor:
            return f"{sign}${magnitude / factor:,.{decimals}f}{suffix}"
    return f"{sign}${magnitude:,.0f}"
