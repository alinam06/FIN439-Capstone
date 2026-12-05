"""One serializable set of analyst inputs for the frozen January workspace."""

from dataclasses import asdict, dataclass, fields
import json
from math import isfinite

from src.ai_review import prepare_evidence_packet
from src.integration import (DEMO_POLICY, OverlayPolicy, OverlayResult, ValuationInputs, ValuationPacket,
                             evaluate_overlay, historical_packet)
from src.valuation import BASE

CASE_SCHEMA = "boilerportfolio-january-inputs-v2"


@dataclass(frozen=True)
class WorkspaceInputs:
    policy: OverlayPolicy = DEMO_POLICY
    operating_cash: float = BASE.minimum_cash
    valuation: ValuationInputs = ValuationInputs()


DEFAULT_INPUTS = WorkspaceInputs()


@dataclass(frozen=True)
class WorkspaceCase:
    inputs: WorkspaceInputs
    packet: ValuationPacket
    result: OverlayResult
    evidence: dict

    @property
    def version(self):
        return self.evidence["case_version"]


def calculate_case(inputs=DEFAULT_INPUTS, adjustment=None):
    policy = inputs.policy
    if (not 1_000 <= policy.portfolio_value <= 1e10 or not 0 <= policy.trading_cost_rate <= .1
            or not all(-1 <= shock <= 1 for shock in (policy.equity_shock, policy.bond_shock))
            or not 0 <= policy.minimum_headroom <= 1):
        raise ValueError("Portfolio value, headroom, trade fee or stress marks exceed workspace bounds.")
    if any(getattr(policy, key) is None for key in ("max_incremental_stress_loss", "liquidity_reserve",
                                                    "annual_net_objective")):
        raise ValueError("The workspace requires the incremental risk budget, reserve and return objective.")
    packet = historical_packet(inputs.operating_cash, adjustment=adjustment, valuation_inputs=inputs.valuation)
    result = evaluate_overlay(packet, inputs.policy)
    return WorkspaceCase(inputs, packet, result,
                         prepare_evidence_packet(packet, inputs.policy, result, adjustment, inputs.valuation))


def export_case(case):
    return json.dumps({"schema": CASE_SCHEMA, "inputs": asdict(case.inputs),
                       "result": case.evidence}, indent=2, ensure_ascii=False, allow_nan=False)


def _checked_fields(data, template):
    if not isinstance(data, dict) or set(data) != {field.name for field in fields(template)}:
        raise ValueError("Case input fields do not match the supported schema.")
    for key, value in data.items():
        default = getattr(template, key)
        if type(default) is int:
            valid = type(value) is int
        elif isinstance(default, str):
            valid = isinstance(value, str)
        elif default is None:
            valid = value is None or (type(value) in (int, float) and isfinite(value))
        else:
            valid = type(value) in (int, float) and isfinite(value)
        if not valid:
            raise ValueError(f"Case input {key} has an unsupported type or value.")
    return data


def _unique_pairs(pairs):
    mapping = dict(pairs)
    if len(mapping) != len(pairs):
        raise ValueError("Case file contains duplicate keys.")
    return mapping


def restore_case(raw):
    """Restore validated inputs only; discard uploaded results and approval status."""
    if len(raw) > 256_000:
        raise ValueError("Case file exceeds the size limit.")
    try:
        payload = json.loads(raw, object_pairs_hook=_unique_pairs)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("Case file is not valid JSON.") from None
    if not isinstance(payload, dict) or payload.get("schema") != CASE_SCHEMA:
        raise ValueError("Unsupported January case snapshot version.")
    inputs = payload.get("inputs")
    if not isinstance(inputs, dict) or set(inputs) != {"policy", "operating_cash", "valuation"}:
        raise ValueError("Snapshot is missing the supported input sections.")
    cash = inputs["operating_cash"]
    if type(cash) not in (int, float) or not isfinite(cash):
        raise ValueError("Operating cash must be a finite number.")
    policy = OverlayPolicy(**_checked_fields(inputs["policy"], DEMO_POLICY))
    valuation = ValuationInputs(**_checked_fields(inputs["valuation"], ValuationInputs()))
    return calculate_case(WorkspaceInputs(policy, cash, valuation))
