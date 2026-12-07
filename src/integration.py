"""Historical valuation packet and funded Netflix overlay on the classroom 60/40."""

from dataclasses import dataclass, replace
from datetime import datetime
from math import isfinite

from src import valuation
from src.assumptions import ANNUAL_COST, ASSETS, CORRELATIONS
from src.portfolio import TOL, covariance, long_only_weights, portfolio_metrics

SECURITY = ("NFLX", "US64110L1061")
PRICE_AT = datetime.fromisoformat("2026-01-23T16:00:00-05:00")
ANALYSIS_AT = datetime.fromisoformat("2026-01-23T16:06:33-05:00")
SOURCE_VERSION = "NFLX-FY25-10K-0001065280-26-000034+2026-01-23-close"
MODEL_VERSION = "stage2-fcff-v1"
SHARE_BASIS = "post-2025-10-for-1 common share"
PRICE_BASIS = "regular-session close"
REFERENCE_WEIGHTS = (0.60, 0.40, 0.0)  # Legacy classroom reference.


SCENARIO_BOUNDS = {
    "structural_wacc": (0.25, 2.0),
    "structural_revenue_growth": (-2.0, -0.25),
}


def validate_adjustment(adjustment):
    if not isinstance(adjustment, dict) or set(adjustment) != {"driver", "delta", "unit"}:
        raise ValueError("Scenario must contain driver, delta and unit.")
    driver, delta = adjustment["driver"], adjustment["delta"]
    if not isinstance(driver, str) or driver not in SCENARIO_BOUNDS or adjustment["unit"] != "percentage_points":
        raise ValueError("Scenario driver or units are unsupported.")
    low, high = SCENARIO_BOUNDS[driver]
    if type(delta) not in (int, float) or not low <= delta <= high:
        raise ValueError("Scenario delta is outside the permitted bounds.")


@dataclass(frozen=True)
class ValuationInputs:
    wacc: float = valuation.BASE.wacc
    terminal_growth: float = valuation.BASE.terminal_g
    growth_shift: float = 0.

    def __post_init__(self):
        if not .05 <= self.wacc <= .20 or not 0 <= self.terminal_growth <= .06:
            raise ValueError("Operating-case WACC or terminal growth is outside the supported range.")
        if not -.05 <= self.growth_shift <= .05:
            raise ValueError("Revenue growth shift must be within five percentage points.")
        if self.terminal_growth >= self.wacc:
            raise ValueError("Terminal growth must be below WACC.")


def case_assumptions(adjustment=None, valuation_inputs=None):
    inputs = valuation_inputs or ValuationInputs()
    cases = dict(valuation.CASES)
    for key in ("low", "base", "high"):
        case = cases[key]
        cases[key] = replace(case, wacc=inputs.wacc, terminal_g=inputs.terminal_growth,
                             growth=tuple(rate + inputs.growth_shift for rate in case.growth))
    if adjustment is not None:
        validate_adjustment(adjustment)
        key = "structural_impairment"
        structural = cases[key]
        delta = adjustment["delta"] / 100
        if adjustment["driver"] == "structural_wacc":
            cases[key] = replace(structural, wacc=structural.wacc + delta)
        else:
            cases[key] = replace(structural, growth=tuple(rate + delta for rate in structural.growth))
    return cases


@dataclass(frozen=True)
class ValuationCase:
    name: str
    value_per_share: float
    all_cash_value_per_share: float


@dataclass(frozen=True)
class ValuationPacket:
    security: tuple[str, str]
    analysis_at: datetime
    price_at: datetime
    price: float
    currency: str
    share_basis: str
    price_basis: str
    source_version: str
    model_version: str
    validation_status: str
    operating_cash_millions: float
    cases: tuple[ValuationCase, ...]


def historical_packet(operating_cash=valuation.BASE.minimum_cash, *, adjustment=None, valuation_inputs=None):
    """Run the preserved scenarios using a disclosed excess-cash bridge."""
    valuation.base_reconciliation()
    cases = []
    for name, assumptions in case_assumptions(adjustment, valuation_inputs).items():
        rows = valuation.forecast(assumptions)
        cases.append(ValuationCase(
            name,
            valuation.value(rows, assumptions, operating_cash=operating_cash)["price"],
            valuation.value(rows, assumptions)["price"],
        ))
    packet = ValuationPacket(
        SECURITY, ANALYSIS_AT, PRICE_AT, valuation.PRICE, "USD", SHARE_BASIS,
        PRICE_BASIS, SOURCE_VERSION, MODEL_VERSION, "calculation checks passed",
        operating_cash, tuple(cases),
    )
    validate_packet(packet)
    return packet


def validate_packet(packet):
    if packet.security != SECURITY or packet.currency != "USD":
        raise ValueError("Valuation must identify NFLX common equity in USD.")
    if packet.share_basis != SHARE_BASIS or packet.price_basis != PRICE_BASIS:
        raise ValueError("Valuation shares and market price must use the same post-split basis.")
    if packet.analysis_at != ANALYSIS_AT or packet.price_at != PRICE_AT:
        raise ValueError("Expected January 23 post-filing analysis and earlier regular close.")
    if (packet.source_version, packet.model_version) != (SOURCE_VERSION, MODEL_VERSION):
        raise ValueError("Unsupported historical source or valuation model version.")
    if packet.validation_status != "calculation checks passed":
        raise ValueError("Valuation calculation evidence is missing or failed.")
    if not isfinite(packet.price) or packet.price <= 0:
        raise ValueError("Reference price must be positive and finite.")
    if packet.price != valuation.PRICE:
        raise ValueError("Reference price differs from the versioned historical close.")
    if not isfinite(packet.operating_cash_millions) or not 0 <= packet.operating_cash_millions <= valuation.OPENING["cash"]:
        raise ValueError("Operating cash is outside the evidenced balance.")
    if tuple(case.name for case in packet.cases) != tuple(valuation.CASES):
        raise ValueError("Missing, duplicate, or out-of-order valuation scenario.")
    prices = tuple(case.value_per_share for case in packet.cases)
    cash_prices = tuple(case.all_cash_value_per_share for case in packet.cases)
    if not all(isfinite(price) and price >= 0 for price in (*prices, *cash_prices)):
        raise ValueError("Scenario prices must be finite and nonnegative.")
    if not prices[3] <= prices[0] <= prices[1] <= prices[2]:
        raise ValueError("Historical valuation scenarios are inconsistent with their labels.")
    for price, cash_price in zip(prices, cash_prices, strict=True):
        valuation.close(cash_price - price, packet.operating_cash_millions / valuation.SHARES,
                        "operating cash per-share bridge")
    return dict(zip(valuation.CASES, prices, strict=True))


@dataclass(frozen=True)
class OverlayPolicy:
    portfolio_value: float = 5_000_000.0
    proposed_weight: float = 0.05  # Fraction of starting NAV used for the NFLX buy.
    minimum_headroom: float = 0.15  # Base intrinsic value / price minus one.
    max_direct_weight: float = 0.08  # Fraction of post-cost NAV.
    min_bond_weight: float = 0.25
    min_redeemable_weight: float | None = 0.90
    redemption_business_days: int = 5
    max_stress_loss: float | None = 0.15  # Against starting NAV, structural impairment case.
    trading_cost_rate: float = 0.001  # Charged on both sides.
    equity_shock: float = -0.10
    bond_shock: float = 0.0
    max_incremental_stress_loss: float | None = None
    liquidity_reserve: float | None = None
    annual_net_objective: float | None = None
    horizon_years: int = 5
    reference_equity_weight: float = REFERENCE_WEIGHTS[0]
    funding_sleeve: str = "Global equity"


DEMO_POLICY = OverlayPolicy(min_bond_weight=.35, min_redeemable_weight=None,
                            max_stress_loss=None, max_incremental_stress_loss=.02,
                            liquidity_reserve=.05, annual_net_objective=.07)


@dataclass(frozen=True)
class StressResult:
    scenario: str
    nflx_repricing: float
    reference_pnl: float
    proposed_pnl: float
    incremental_pnl: float


@dataclass(frozen=True)
class OverlayResult:
    headroom: float
    valuation_passes: bool
    portfolio_failures: tuple[str, ...]
    evidence_gaps: tuple[str, ...]
    modeled_eligible_weight: float
    cleared_weight: float
    reference_weights: tuple[float, ...]
    proposed_weights: tuple[float, ...]
    buy_dollars: float
    funding_sale_dollars: float
    trading_cost: float
    stress: tuple[StressResult, ...]


def benchmark_annual_metrics():
    """Original classroom benchmark metrics, with no annual NFLX inputs."""
    vol = tuple(asset.volatility for asset in ASSETS)
    returns = tuple(asset.gross_return for asset in ASSETS)
    return portfolio_metrics((0, 0, 0.40, 0.60, 0), returns,
                             covariance(vol, CORRELATIONS), ANNUAL_COST)


def evaluate_overlay(packet, policy=OverlayPolicy(), *, purchase_price=None):
    """Price January results from the evidence, or run a labeled what-if quote."""
    prices = validate_packet(packet)
    price_basis = packet.price if purchase_price is None else purchase_price
    if type(price_basis) not in (int, float) or not isfinite(price_basis) or price_basis <= 0:
        raise ValueError("Hypothetical purchase price must be positive and finite.")
    if not isfinite(policy.portfolio_value) or policy.portfolio_value <= 0:
        raise ValueError("Portfolio value must be positive and finite.")
    if not all(0 <= value <= 1 for value in (
        policy.proposed_weight, policy.max_direct_weight, policy.min_bond_weight,
        policy.trading_cost_rate, policy.reference_equity_weight,
    )) or policy.trading_cost_rate >= 1:
        raise ValueError("Position, risk, bond and cost settings must be valid fractions.")
    if not all(value is None or 0 <= value <= 1 for value in (
        policy.max_stress_loss, policy.max_incremental_stress_loss, policy.min_redeemable_weight,
        policy.liquidity_reserve, policy.annual_net_objective,
    )):
        raise ValueError("Risk, liquidity and return policy settings must be valid fractions.")
    if type(policy.horizon_years) is not int or not 1 <= policy.horizon_years <= 30:
        raise ValueError("Investment horizon must be between one and thirty years.")
    if policy.funding_sleeve not in ("Global equity", "IG bonds"):
        raise ValueError("Choose a supported funding sleeve.")
    if type(policy.redemption_business_days) is not int or policy.redemption_business_days < 1:
        raise ValueError("Redemption window must be a positive number of business days.")
    if not isfinite(policy.minimum_headroom) or policy.minimum_headroom < 0:
        raise ValueError("Minimum headroom must be finite and nonnegative.")
    if not all(isfinite(shock) and shock >= -1 for shock in (policy.equity_shock, policy.bond_shock)):
        raise ValueError("Sleeve shocks cannot be below −100% or nonfinite.")

    nav = policy.portfolio_value
    reference = (policy.reference_equity_weight, 1 - policy.reference_equity_weight, 0.)
    equity, bonds, _ = long_only_weights(reference, 3) * nav
    buy = nav * policy.proposed_weight
    # Project 2 charges the rate on gross traded dollars. The funding sale also
    # pays the fees, so cost = rate * (2 * buy + cost).
    cost = 2 * buy * policy.trading_cost_rate / (1 - policy.trading_cost_rate)
    sale = buy + cost
    from_equity = policy.funding_sleeve == "Global equity"
    sleeve_value, funding_shock = ((equity, policy.equity_shock) if from_equity else (bonds, policy.bond_shock))
    if sale > sleeve_value:
        raise ValueError(f"{policy.funding_sleeve} cannot fund both the NFLX buy and its trading costs.")
    equity_after = equity - sale if from_equity else equity
    bond_after = bonds if from_equity else bonds - sale
    proposed = long_only_weights((equity_after / (nav - cost), bond_after / (nav - cost),
                                  buy / (nav - cost)), 3)
    reference_pnl = equity * policy.equity_shock + bonds * policy.bond_shock
    stress = []
    for name, price in prices.items():
        repricing = price / price_basis - 1
        proposed_pnl = reference_pnl - sale * funding_shock + buy * repricing - cost
        stress.append(StressResult(name, repricing, float(reference_pnl), float(proposed_pnl),
                                   float(proposed_pnl - reference_pnl)))
    headroom = prices["base"] / price_basis - 1
    valuation_passes = headroom >= policy.minimum_headroom
    portfolio_failures = tuple(label for passed, label in (
        (proposed[2] <= policy.max_direct_weight + TOL, "Direct issuer concentration cap"),
        (proposed[1] + TOL >= policy.min_bond_weight, "Investment-grade bond floor"),
        (policy.max_stress_loss is None or -stress[-1].proposed_pnl / nav <= policy.max_stress_loss + TOL,
         "Structural stress loss budget"),
        (policy.max_incremental_stress_loss is None
         or -stress[-1].incremental_pnl / nav <= policy.max_incremental_stress_loss + TOL,
         "Incremental structural stress loss budget"),
    ) if not passed)
    if policy.liquidity_reserve is not None:
        liquidity_gap = f"Eligible assets for the {policy.liquidity_reserve:.0%} liquidity reserve and execution evidence pending"
    elif policy.min_redeemable_weight is not None:
        liquidity_gap = (f"Liquidity evidence pending for {policy.min_redeemable_weight:.0%} redemption within "
                         f"{policy.redemption_business_days} business days, plus execution evidence")
    else:
        liquidity_gap = "Liquidity policy and execution evidence pending"
    evidence_gaps = (
        "Analyst mandate and valuation threshold approval pending",
        "Issuer look-through and eligible instrument evidence pending",
        liquidity_gap,
        "Standalone transaction boundary and annual overlay risk review pending",
    )
    modeled_weight = float(proposed[2]) if valuation_passes and not portfolio_failures else 0.0
    return OverlayResult(headroom, valuation_passes, portfolio_failures, evidence_gaps,
                         modeled_weight, 0.0, reference, tuple(float(w) for w in proposed),
                         buy, float(sale), cost, tuple(stress))


if __name__ == "__main__":
    from dataclasses import asdict
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Print the default historical case as JSON.")
    parser.add_argument("--stage2", action="store_true", help="Use the original Stage 2 policy.")
    args = parser.parse_args()
    packet = historical_packet()
    policy = OverlayPolicy() if args.stage2 else DEMO_POLICY
    print(json.dumps({
        "valuation": asdict(packet),
        "policy": asdict(policy),
        "result": asdict(evaluate_overlay(packet, policy)),
    }, default=lambda value: value.isoformat(), indent=2, allow_nan=False))
