"""Read-only reversal, funded sizing, and scenario analysis."""

from dataclasses import dataclass, replace
from math import isfinite

from src import valuation
from src.integration import OverlayResult, ValuationInputs, ValuationPacket, case_assumptions, evaluate_overlay, historical_packet


@dataclass(frozen=True)
class PositionLimit:
    start_weight: float
    result: OverlayResult
    binding: str


def maximum_position(packet, policy):
    """Intersect the modeled constraints over the funded purchase interval.

    Once multiplied by post-cost NAV where needed, each margin is affine in
    the purchase size. This also handles constraints that improve as size rises.
    """
    start = evaluate_overlay(packet, replace(policy, proposed_weight=0.))
    nav = policy.portfolio_value
    equity_funds = policy.funding_sleeve == "Global equity"
    sleeve = policy.reference_equity_weight if equity_funds else 1 - policy.reference_equity_weight
    cost_multiple = 2 * policy.trading_cost_rate / (1 - policy.trading_cost_rate)
    upper = sleeve / (1 + cost_multiple)
    # Respect the engine's actual floating-point funding check at the endpoint.
    upper = max(0., upper - 1e-14)

    def run(weight):
        return evaluate_overlay(packet, replace(policy, proposed_weight=weight))

    def margins(result):
        post = 1 - result.trading_cost / nav
        severe = result.stress[-1]
        margins = {
            "Direct issuer cap": policy.max_direct_weight * post - result.buy_dollars / nav,
            "Investment-grade bond floor": result.proposed_weights[1] * post - policy.min_bond_weight * post,
        }
        if policy.max_stress_loss is not None:
            margins["Total structural loss budget"] = policy.max_stress_loss + severe.proposed_pnl / nav
        if policy.max_incremental_stress_loss is not None:
            margins["Additional structural loss budget"] = policy.max_incremental_stress_loss + severe.incremental_pnl / nav
        return margins

    first, last = margins(start), margins(run(upper))
    low, high, binding = 0., upper, "Available funding"
    for label, left in first.items():
        right = last[label]
        if left < 0 and right < 0:
            return None
        if right < 0 <= left:
            ceiling = upper * left / (left - right)
            if ceiling < high:
                high, binding = ceiling, label
        elif left < 0 <= right:
            low = max(low, upper * (-left) / (right - left))
    if low > high:
        return None
    result = run(high)
    if result.portfolio_failures:
        raise ValueError("The sizing boundary could not be reproduced by the portfolio engine.")
    return PositionLimit(high, result, binding)


@dataclass(frozen=True)
class ReverseValuation:
    target: float
    current_shift: float
    solution: float | None
    reached: float | None
    ceiling: float


def reverse_growth(case, target):
    """Solve for the minimum uniform annual revenue-growth shift in ±5 pp."""
    if not isfinite(target) or target <= 0:
        raise ValueError("Reverse valuation requires a positive per-share value.")
    active = case.inputs.valuation

    def price(shift):
        assumptions = case_assumptions(valuation_inputs=replace(active, growth_shift=shift))["base"]
        return valuation.value(valuation.forecast(assumptions), assumptions,
                               operating_cash=case.inputs.operating_cash)["price"]

    bounds = [-.05 + index / 1000 for index in range(101)]
    # Only accept a contiguous valid interval and a nondecreasing modeled
    # response over that interval. Invalid forecasts are outside this solve.
    checked = []
    for shift in bounds:
        try:
            checked.append((shift, price(shift)))
        except ValueError:
            continue
    if not checked or len(checked) > 1 and abs(checked[-1][0] - checked[0][0] - (len(checked) - 1) / 1000) > 1e-10:
        raise ValueError("Could not establish one valid forecast interval for the reverse valuation.")
    if any(second[1] < first[1] - 1e-8 for first, second in zip(checked, checked[1:])):
        raise ValueError("The revenue-growth response is not monotonic within the checked range.")
    high, ceiling = checked[-1]
    if ceiling < target:
        return ReverseValuation(target, active.growth_shift, None, None, ceiling)
    index = next(index for index, item in enumerate(checked) if item[1] >= target)
    high, reached = checked[index]
    if index:
        low = checked[index - 1][0]
        for _ in range(40):
            middle = (low + high) / 2
            if price(middle) >= target:
                high = middle
            else:
                low = middle
        reached = price(high)
        if abs(reached - target) > 1e-6:
            raise ValueError("Reverse valuation did not reconcile to the target.")
    return ReverseValuation(target, active.growth_shift, high, reached, ceiling)


@dataclass(frozen=True)
class DecisionPreview:
    packet: ValuationPacket
    result: OverlayResult
    price: float
    stress_budget: float


def preview_decision(case, *, assumptions: ValuationInputs, purchase_price, position, loss_budget,
                     adjustment=None, sleeve_shocks=None):
    policy = replace(case.inputs.policy, proposed_weight=position, max_incremental_stress_loss=loss_budget)
    if sleeve_shocks is not None:
        equity, bonds = sleeve_shocks
        if not all(-1 <= value <= 1 for value in (equity, bonds)):
            raise ValueError("Sleeve shocks must be within ±100%.")
        policy = replace(policy, equity_shock=equity, bond_shock=bonds)
    packet = historical_packet(case.inputs.operating_cash, adjustment=adjustment, valuation_inputs=assumptions)
    result = evaluate_overlay(packet, policy, purchase_price=purchase_price)
    return DecisionPreview(packet, result, purchase_price, loss_budget * policy.portfolio_value)


def comparison_values(packet, result, price):
    return {
        "price": price,
        "intrinsic": packet.cases[1].value_per_share,
        "upside_pp": result.headroom * 100,
        "buy_usd": result.buy_dollars,
        "incremental_loss_usd": -result.stress[-1].incremental_pnl,
        "eligible_pp": result.modeled_eligible_weight * 100,
        "cleared_pp": result.cleared_weight * 100,
        "valuation_passes": result.valuation_passes,
        "failed_limits": list(result.portfolio_failures),
        "open_requirements": list(result.evidence_gaps),
        "investment_action": "Do not initiate a position" if not result.cleared_weight else "Review allocation",
        "system_use": "Defer pending independent verification",
    }
