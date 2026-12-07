"""Student-authored prediction lock and GitHub-gated reproduction."""

from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
import re
import subprocess

from src.ai_review import contains_local_secret
from src.decision_tools import comparison_values, preview_decision
from src.workspace import _unique_pairs

SCHEMA = "boilerportfolio-locked-prediction-v1"
LOCK_PATH = "docs/locked-changed-input.json"
ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "wacc": ("Base operating-case WACC", "% annual", 5., 20.),
    "terminal_growth": ("Long-run growth", "% annual", 0., 6.),
    "growth_shift": ("Uniform annual forecast revenue-growth shift", "percentage points", -5., 5.),
    "purchase_price": ("Hypothetical purchase price", "USD/share", .01, 100000.),
    "position": ("Proposed direct purchase / starting NAV", "% of starting NAV", 0., 100.),
    "loss_budget": ("Maximum additional structural stress loss", "% of starting NAV", 0., 100.),
}
OUTCOMES = {
    "intrinsic": ("Base intrinsic value", "USD/share"),
    "upside_pp": ("Implied valuation upside or downside", "percentage points"),
    "buy_usd": ("Proposed purchase", "USD"),
    "incremental_loss_usd": ("Additional structural stress loss", "USD"),
    "eligible_pp": ("Modeled eligible weight", "percentage points"),
}


def _timestamp():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def engine_digest():
    digest = sha256()
    for name in ("assumptions.py", "valuation.py", "integration.py", "portfolio.py", "workspace.py", "decision_tools.py", "locked_record.py"):
        digest.update(name.encode())
        digest.update((ROOT / "src" / name).read_bytes())
    return digest.hexdigest()


def input_values(case):
    v, policy = case.inputs.valuation, case.inputs.policy
    return {"wacc": v.wacc * 100, "terminal_growth": v.terminal_growth * 100, "growth_shift": v.growth_shift * 100,
            "purchase_price": case.packet.price, "position": policy.proposed_weight * 100,
            "loss_budget": policy.max_incremental_stress_loss * 100}


def _validate_prediction(case, field, new, metric, direction, magnitude, rationale, decision):
    if type(field) is not str or type(metric) is not str or field not in INPUTS or metric not in OUTCOMES:
        raise ValueError("Choose a supported input and one financial outcome.")
    label, units, low, high = INPUTS[field]
    old = input_values(case)[field]
    if type(new) not in (int, float) or not low <= new <= high or abs(new - old) < 1e-10:
        raise ValueError("Choose a different input value within its documented bounds.")
    if direction not in ("Increase", "Decrease", "No material change"):
        raise ValueError("Record your own expected direction.")
    if type(magnitude) not in (int, float) or not isfinite(magnitude) or magnitude < 0:
        raise ValueError("Record a nonnegative approximate magnitude in the outcome’s units.")
    for text in (rationale, decision):
        if not isinstance(text, str) or not 12 <= len(text.strip()) <= 2500 or contains_local_secret(text):
            raise ValueError("Write your own rationale and decision effect without private credentials.")
    return {"field": field, "definition": label, "unit": units, "old": old, "new": new,
            "metric": metric, "metric_unit": OUTCOMES[metric][1], "direction": direction,
            "magnitude": magnitude, "rationale": rationale.strip(), "decision": decision.strip()}


def lock_prediction(case, *, ai_off, field, new, metric, direction, magnitude, rationale, decision):
    if ai_off is not True:
        raise ValueError("Confirm you authored the prediction independently with AI off.")
    prediction = _validate_prediction(case, field, new, metric, direction, magnitude, rationale, decision)
    payload = {"schema": SCHEMA, "locked_at_utc": _timestamp(), "case_version": case.version,
               "engine_sha256": engine_digest(), "ai_off_attested": True, "prediction": prediction}
    return {**payload, "sha256": sha256(_canonical(payload)).hexdigest()}


def validate_lock(raw, case):
    if len(raw) > 32_000:
        raise ValueError("Prediction file is too large.")
    try:
        lock = json.loads(raw, object_pairs_hook=_unique_pairs)
        if not isinstance(lock, dict) or set(lock) != {
            "schema", "locked_at_utc", "case_version", "engine_sha256", "ai_off_attested", "prediction", "sha256",
        }:
            raise ValueError
        body = {key: item for key, item in lock.items() if key != "sha256"}
        if sha256(_canonical(body)).hexdigest() != lock["sha256"] or lock["schema"] != SCHEMA:
            raise ValueError
        locked_at = datetime.fromisoformat(lock["locked_at_utc"])
        if locked_at.utcoffset() != UTC.utcoffset(locked_at) or locked_at > datetime.now(UTC):
            raise ValueError
        entry = lock["prediction"]
        rebuilt = _validate_prediction(case, *(entry[key] for key in
                                       ("field", "new", "metric", "direction", "magnitude", "rationale", "decision")))
        if entry != rebuilt or lock["ai_off_attested"] is not True:
            raise ValueError
    except (KeyError, ValueError, TypeError, UnicodeError, RecursionError):
        raise ValueError("The prediction format or hash is invalid.") from None
    if lock["case_version"] != case.version or lock["engine_sha256"] != engine_digest():
        raise ValueError("The prediction refers to a different baseline or engine version.")
    return lock


def _git(*args, timeout=10):
    try:
        return subprocess.run(["git", "--no-replace-objects", *args], cwd=ROOT, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0",
                                   "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}).stdout
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Git could not verify the committed prediction. Check GitHub access and fetch the branch.") from None


def verify_github_lock(raw, commit, branch):
    """Require an exact Git blob reachable from the branch currently on GitHub."""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Enter the full lowercase GitHub commit SHA.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]{0,100}", branch):
        raise ValueError("Enter a valid GitHub branch name.")
    ref = f"refs/heads/{branch}"
    _git("check-ref-format", ref)
    remote = _git("remote", "get-url", "origin").decode().strip()
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", remote)
    if not match:
        raise ValueError("Configure origin as a GitHub repository using credential-free HTTPS or SSH syntax.")
    if _git("show", f"{commit}:{LOCK_PATH}") != raw:
        raise ValueError("The uploaded file differs from the exact prediction committed to GitHub.")
    # Use the checked GitHub URL, not a locally editable tracking ref.
    response = _git("ls-remote", "--exit-code", "origin", ref, timeout=15).decode().strip()
    match_ref = re.fullmatch(r"([0-9a-f]{40})\t" + re.escape(ref), response)
    if not match_ref:
        raise ValueError("GitHub did not return the requested branch.")
    tip = match_ref[1]
    _git("merge-base", "--is-ancestor", commit, tip)
    return {"commit": commit, "branch": branch, "github_tip": tip, "verified_at_utc": _timestamp()}


def execute_locked_run(case, raw, commit, branch):
    lock = validate_lock(raw, case)
    proof = verify_github_lock(raw, commit, branch)
    entry = lock["prediction"]
    inputs = {**input_values(case), entry["field"]: entry["new"]}
    assumptions = replace(case.inputs.valuation, **{key: inputs[key] / 100 for key in
                          ("wacc", "terminal_growth", "growth_shift")})
    scenario = preview_decision(case, assumptions=assumptions, purchase_price=inputs["purchase_price"],
                                position=inputs["position"] / 100, loss_budget=inputs["loss_budget"] / 100)
    before = comparison_values(case.packet, case.result, case.packet.price)
    after = comparison_values(scenario.packet, scenario.result, scenario.price)
    delta = after[entry["metric"]] - before[entry["metric"]]
    actual_direction = "No material change" if abs(delta) < .005 else "Increase" if delta > 0 else "Decrease"
    return {"schema": "boilerportfolio-locked-result-v1", "prediction": lock, "commitment": proof,
            "run_at_utc": _timestamp(), "before": before, "after": after,
            "comparison": {"direction": actual_direction, "direction_matches": actual_direction == entry["direction"],
                           "signed_delta": delta, "absolute_magnitude": abs(delta),
                           "magnitude_error": abs(delta) - entry["magnitude"], "unit": entry["metric_unit"]}}
