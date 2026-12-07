"""Deterministic intent and input interpretation for the registered workflows."""

from dataclasses import dataclass, field
import re

from copilot.registry import PARAMETERS, SCENARIO_BOUNDS

FOLLOW_UP = re.compile(r"\b(simpler|in plain (?:english|language)|previous answer|explain (?:that|it)|"
                       r"rephrase|summari[sz]e that|what does (?:that|it) mean|make that clearer|"
                       r"and what about (?:that|it|those)|same (?:case|assumption|measure))\b", re.I)
SCENARIO = re.compile(r"\b(what if|scenarios?|sensitivity|stress[ -]test|simulate|hypothetical(?:ly)?|"
                      r"recalculate|rerun|model the effect|run a preview)\b", re.I)
SEVERE = re.compile(r"\b(severe|structural|deterioration|impairment|downside case)\b", re.I)
MISSING = re.compile(r"\b(missing|contradiction|contradict(?:s|ory)?|unverified|evidence gap)\b", re.I)
CHALLENGE = re.compile(r"\b(challenge|audit|validate|counterargument|bear case and bull case)\b", re.I)
HISTORICAL = re.compile(r"\b(historical (?:return|performance|volatility|drawdown)|drawdown|VT/LQD|"
                         r"updated market|backtest|realized (?:volatility|return))\b", re.I)
COMPANY = re.compile(r"\b(margins?|cash flows?|revenues?|profitab\w*|operating (?:income|performance|profit)|"
                     r"earnings|capex|capital (?:expenditure|spending)|debt|reported|financial statements?|balance sheet|liabilities)\b", re.I)
VALUATION = re.compile(r"\b(valuation|intrinsic|fair value|base value|upside|share price|price hurdle|wacc|"
                       r"terminal growth|discount rate|deterioration|impairment|target price|worth)\b", re.I)
PORTFOLIO = re.compile(r"\b(portfolio|funding|allocation|stress loss|risk budget|trading costs|transaction costs|"
                       r"trade costs|downside|loss under stress|risk measure|fund the (?:trade|purchase)|stress drawdown)\b", re.I)
DECISION = re.compile(r"\b(invest(?:ing|ment requirements|ment decision)?|buy|purchase|position|reconsider\w*|"
                      r"eligib\w*|qualif\w*|clearance|authorized|initiate|pass the (?:screen|hurdle))\b", re.I)
SIZE = re.compile(r"\b(maximum|max|largest|upper limit|how much can|how large|headroom for)\b", re.I)
REVERSE = re.compile(r"\b(reverse (?:dcf|valuation|the valuation)|growth (?:shift|rate|path) would|"
                     r"growth (?:is |would be )?(?:needed|required)|growth .*justify|implied growth|growth would it take|"
                     r"what would .*growth need)\b", re.I)


@dataclass(frozen=True)
class Route:
    workflow: str
    topics: tuple[str, ...] = ()
    arguments: dict = field(default_factory=dict)
    follow_up: bool = False
    notice: str = ""


def infer_action(question, *, scenario_allowed=True):
    if scenario_allowed and SCENARIO.search(question):
        return "propose_scenario"
    return "missing_evidence" if MISSING.search(question) else "challenge_assumptions"


SMALL_NUMBERS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORDS = dict(enumerate(SMALL_NUMBERS))
WORD_VALUES = {word: value for value, word in WORDS.items()}
WORD_VALUES.update({word: 20 + index * 10 for index, word in enumerate(TENS)})
NUMBER = re.compile(
    r"(?<![\w.])(?P<value>[+-]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)|half(?: a)?|a quarter|a|an|"
    + "|".join(TENS) + r"(?:[ -](?:" + "|".join(SMALL_NUMBERS[1:10]) + r"))?|"
    + "|".join(SMALL_NUMBERS)
    + r")(?=\s*(?:%|percent(?:age[ -]points?)?\b|pp\b|bps?\b|basis points?\b|dollars?\b|points?\b)|\s*[,.!?]?$)", re.I)
UNIT = re.compile(r"\s*(percentage[ -]points?|percent\b|%|pp\b|bps?\b|basis points?\b|dollars?\b|points?\b)", re.I)
UP = re.compile(r"\b(rises?|rose|raise[sd]?|increase[sd]?|higher|up|add|plus)\b", re.I)
DOWN = re.compile(r"\b(falls?|fell|drop[sp]?|lower[sed]*|reduce[sd]?|decrease[sd]?|down|cut|minus|slows?)\b", re.I)
ABSOLUTE = re.compile(r"\b(to|at|of|equals?|is|set|becomes?|use|assume)\s*\$?\s*$", re.I)
DRIVERS = {
    "wacc": r"\b(wacc|discount rate|cost of capital)\b",
    "terminal_growth": r"\b(terminal growth|long.run growth|perpetual growth)\b",
    "growth_shift": r"\b(revenue growth|sales growth|forecast growth|growth shift)\b",
    "purchase_price": r"\b(purchase price|entry price|share price|buy at|pay)\b",
    "position": r"\b(position|stake|allocation|weight)\b",
    "loss_budget": r"\b(stress.loss budget|loss budget|risk budget)\b",
}


def number(text):
    words = text.lower().replace("-", " ").split()
    if words and words[0] in WORD_VALUES:
        return sum(WORD_VALUES[item] for item in words)
    if text.lower() in {"a", "an", "half", "half a", "a quarter"}:
        return {"a": 1., "an": 1., "half": .5, "half a": .5, "a quarter": .25}[text.lower()]
    return float(text.replace(",", ""))


def scenario_route(question, evidence):
    severe = bool(SEVERE.search(question))
    found = [(match.start(), match.end(), key) for key, pattern in DRIVERS.items()
             for match in [re.search(pattern, question, re.I)] if match]
    found.sort()
    if not found:
        return Route("reject", notice="Specify a financial assumption and its new value or change. "
                     "You can preview discount rate, forecast growth, entry price, position size or risk budget.")
    if (len(list(NUMBER.finditer(question))) > len(found) or
            re.search(r"\band a (?:half|quarter)\b|\b(?:one third|two thirds)\b", question, re.I)):
        return Route("reject", notice="I found multiple values for the requested assumption. Give one value or change per assumption.")
    settings = {}
    for index, (start, end, key) in enumerate(found):
        next_start = found[index + 1][0] if index + 1 < len(found) else len(question)
        fragment = question[end:next_start]
        match = (re.search(r"(?<=\$)\d+(?:,\d{3})*(?:\.\d+)?", fragment)
                 if key == "purchase_price" else None)
        match = match or NUMBER.search(fragment)
        if not match:
            if severe and len(found) == 1 and key in {"wacc", "growth_shift"}:
                return Route("propose_scenario", arguments={"driver": (
                    "structural_wacc" if key == "wacc" else "structural_revenue_growth")})
            return Route("reject", notice=f"Please give the new {PARAMETERS[key].label.lower()} or a change with units before I preview it.")
        raw = match[0]
        unit_match = UNIT.match(fragment[match.end():])
        unit = unit_match[1].lower() if unit_match else ""
        value = number(raw)
        phrasing = fragment[:match.start()]
        direction = -1 if DOWN.search(phrasing) or DOWN.search(question[max(0, start - 18):start]) else (
            1 if UP.search(phrasing) or UP.search(question[max(0, start - 18):start]) else 0)
        if direction and raw.startswith(("+", "-")) and (value < 0) != (direction < 0):
            return Route("reject", notice="The sign conflicts with the direction in the question. Please restate the change.")
        absolute = bool(ABSOLUTE.search(phrasing.rstrip("$ "))) or key == "purchase_price" and "$" in phrasing
        basis_points = unit in {"bp", "bps", "basis point", "basis points"}
        if basis_points:
            value, unit = value / 100, "pp"
        points = unit in {"pp", "point", "points"} or unit.startswith(("percentage ", "percentage-"))
        if key == "purchase_price":
            if unit not in {"", "dollar", "dollars"} or re.search(r"\bby\b", phrasing, re.I):
                return Route("reject", notice="Give the assumed purchase price in dollars per share.")
            settings[key] = value
            continue
        if absolute:
            if severe:
                return Route("reject", notice="Give a change to the severe-case assumption in percentage points or basis points.")
            if key == "growth_shift" and points and "shift" in question.lower():
                settings[key] = value
                continue
            if key != "growth_shift" and (unit in {"%", "percent"} or basis_points):
                settings[key] = value
                continue
            return Route("reject", notice="Give a new percentage for a rate, or specify a shift in forecast growth in percentage points.")
        if not points or not (direction or raw.startswith(("+", "-"))):
            if abs(value) > 100:
                return Route("reject", notice="That change is outside the permitted bounds. State a supported change in percentage points.")
            return Route("reject", notice="Please distinguish a new percentage from a change in percentage points or basis points.")
        delta = abs(value) * direction if direction else value
        if severe:
            if len(found) != 1 or key not in {"wacc", "growth_shift"}:
                return Route("reject", notice="Use one severe-case change at a time, for discount rate or forecast revenue growth.")
            driver = "structural_wacc" if key == "wacc" else "structural_revenue_growth"
            low, high = SCENARIO_BOUNDS[driver]
            if not low <= delta <= high:
                return Route("reject", notice=f"The severe-case change is outside the permitted bounds of {low:g} to {high:g} percentage points.")
            return Route("preview_stress", arguments={"driver": driver, "delta": delta, "unit": "percentage_points"})
        settings[key] = PARAMETERS[key].current(evidence["evidence"], key) + delta
    if severe:
        return Route("reject", notice="For a severe-case preview, state the requested change in percentage points or basis points.")
    try:
        for key, value in settings.items():
            PARAMETERS[key].validate(value)
    except ValueError as error:
        return Route("reject", notice=f"That scenario is outside the permitted bounds. {error}")
    return Route("base_preview", arguments=settings)


def route_question(question, evidence=None, *, market=False, prior=None, override="auto", scenario_allowed=True):
    if market:
        return Route("market", follow_up=bool(prior and FOLLOW_UP.search(question)))
    security = re.search(r"(?:\$(?=[A-Z])|(?i:\b(?:ticker|shares of|buy|sell) )\$?)([A-Z]{2,5})\b", question)
    if security and security[1] != "NFLX":
        return Route("decline", notice="The decision tools cover Netflix. Open Market Research for the supported portfolio comparison.")
    if override != "auto":
        if override == "propose_scenario" and evidence and NUMBER.search(question):
            return scenario_route(question, evidence)
        return Route(override)
    if FOLLOW_UP.search(question) and not (SCENARIO.search(question) and NUMBER.search(question)):
        if prior:
            trace = prior.tool_trace or {}
            return Route(trace.get("workflow", prior.action), tuple(trace.get("topics", ())),
                         trace.get("parameters", {}), follow_up=True)
        return Route("decline", notice="Ask a financial question in this case before requesting a follow-up.")
    if HISTORICAL.search(question):
        return Route("decline", notice="Updated market data is unavailable in the January decision. "
                     "Open Market Research and choose Ask about these historical results.")
    if REVERSE.search(question):
        return Route("reverse_valuation")
    if SCENARIO.search(question) or (NUMBER.search(question) and
            (UP.search(question) or DOWN.search(question) or re.search(r"\bset\b", question, re.I)) and
            any(re.search(pattern, question, re.I) for pattern in DRIVERS.values())):
        if not scenario_allowed and SEVERE.search(question):
            return Route("reject", notice="Remove the active severe-case comparison before previewing another.")
        return scenario_route(question, evidence) if evidence else Route("propose_scenario")
    if CHALLENGE.search(question):
        return Route(infer_action(question, scenario_allowed=scenario_allowed))
    if MISSING.search(question) and re.match(r"\s*(what|which)\s+(evidence|information|data)\b", question, re.I):
        return Route("missing_evidence")
    company, valuation, portfolio, decision = (bool(pattern.search(question)) for pattern in
                                               (COMPANY, VALUATION, PORTFOLIO, DECISION))
    if company and (portfolio or valuation or decision):
        return Route("multi", tuple(name for test, name in
                                     ((company, "company"), (valuation, "valuation"), (portfolio, "portfolio"),
                                      (decision, "decision")) if test))
    if SIZE.search(question) and (portfolio or decision):
        return Route("decision", ("position_limit",))
    if portfolio:
        return Route("multi", ("valuation", "portfolio")) if valuation else Route("portfolio")
    if decision:
        return Route("decision")
    if company:
        return Route("company")
    if valuation:
        return Route("valuation")
    if MISSING.search(question):
        return Route("missing_evidence")
    return Route("decline", notice="I can help with Netflix fundamentals, valuation, portfolio risk, and bounded scenarios. "
                 "That request is outside the supported financial case.")
