"""Deterministic later-vintage monthly research. This module never enters the January case."""

from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite
from zoneinfo import ZoneInfo

import numpy as np

from src.research_data import SYMBOLS


def month_id(day):
    return day.year * 12 + day.month - 1


@dataclass(frozen=True)
class ReturnWindow:
    dates: tuple[date, ...]  # Includes the starting price observation.
    monthly_returns: np.ndarray
    vintages: dict[str, str]


def align_returns(snapshots, months, *, cutoff=None):
    """Align the latest consecutive full months; an as-of cutoff also gates availability."""
    if type(months) is not int or months < 2 or set(snapshots) != set(SYMBOLS):
        raise ValueError("Supply NFLX, VT and LQD snapshots and at least two return months.")
    if cutoff is not None and cutoff.utcoffset() is None:
        raise ValueError("Use a timezone-aware historical cutoff.")
    series, vintages = {}, {}
    for symbol in SYMBOLS:
        snapshot = snapshots[symbol]
        if snapshot["dataset"] != symbol:
            raise ValueError(f"{symbol}: snapshot identity mismatch.")
        retrieved = datetime.fromisoformat(snapshot["retrieved_at"])
        if retrieved.utcoffset() is None or (cutoff is not None and retrieved > cutoff):
            raise ValueError(f"{symbol}: snapshot was unavailable by the historical cutoff.")
        latest_month = month_id(retrieved.astimezone(ZoneInfo("America/New_York")).date())
        if cutoff is not None:
            latest_month = min(latest_month, month_id(cutoff.astimezone(ZoneInfo("America/New_York")).date()))
        bars = {}
        for row in snapshot["months"]:
            day = date.fromisoformat(row["date"])
            month, adjusted = month_id(day), row["adjusted_close_usd"]
            if month in bars or day.weekday() >= 5:
                raise ValueError(f"{symbol}: duplicate month or invalid exchange date.")
            if type(adjusted) not in (int, float) or not isfinite(adjusted) or adjusted <= 0:
                raise ValueError(f"{symbol}: invalid adjusted close.")
            bars[month] = (day, adjusted)
        eligible = {month: bar for month, bar in bars.items() if month < latest_month}
        if not eligible:
            raise ValueError(f"{symbol}: no completed monthly prices available.")
        series[symbol], vintages[symbol] = eligible, snapshot["retrieved_at"]
    end = min(max(bars) for bars in series.values())
    selected = range(end - months, end + 1)
    if any(month not in bars for bars in series.values() for month in selected):
        raise ValueError(f"Need {months + 1} consecutive aligned prices per symbol.")
    dates = tuple(series[SYMBOLS[0]][month][0] for month in selected)
    if any(tuple(bars[month][0] for month in selected) != dates for bars in series.values()):
        raise ValueError("Observation dates disagree within the aligned monthly window.")
    prices = np.array([[series[symbol][month][1] for symbol in SYMBOLS] for month in selected])
    return ReturnWindow(dates, prices[1:] / prices[:-1] - 1, vintages)


def annual_risk(returns):
    """Sample covariance annualized from monthly returns. Zero variance has undefined correlation."""
    values = np.asarray(returns, dtype=float)
    if values.ndim != 2 or values.shape[0] < 2 or values.shape[1] < 1 or not np.isfinite(values).all():
        raise ValueError("Supply a finite monthly return matrix with at least two observations.")
    covariance = np.atleast_2d(np.cov(values, rowvar=False, ddof=1)) * 12
    vol = np.sqrt(np.diag(covariance))
    denominator = np.outer(vol, vol)
    correlation = np.divide(covariance, denominator, out=np.full_like(covariance, np.nan), where=denominator > 0)
    correlation = np.clip(correlation, -1, 1)
    return vol, covariance, correlation


def drawdown(nav):
    values = np.asarray(nav, dtype=float)
    return values / np.maximum.accumulate(values, axis=0) - 1


def performance(nav):
    values = np.asarray(nav, dtype=float)
    months = len(values) - 1
    terminal = values[-1] / values[0]
    monthly = values[1:] / values[:-1] - 1
    return {"cumulative": terminal - 1, "annualized": terminal ** (12 / months) - 1,
            "volatility": np.std(monthly, axis=0, ddof=1) * np.sqrt(12),
            "max_drawdown": np.min(drawdown(values), axis=0)}


@dataclass(frozen=True)
class HistoricalPortfolio:
    nav: np.ndarray
    trading_cost: float
    recurring_cost: float


def portfolio_path(window, weights, *, initial_weights, trade_rate=0., annual_fee=0., start=10_000.):
    """Rebalance before the January return; pay all costs from held capital."""
    targets, initial = (np.asarray(item, dtype=float) for item in (weights, initial_weights))
    for allocation in (targets, initial):
        if (allocation.shape != (len(SYMBOLS),) or not np.isfinite(allocation).all()
                or (allocation < 0).any() or not np.isclose(allocation.sum(), 1, atol=1e-9, rtol=0)):
            raise ValueError("Historical weights must be long-only and total 100%.")
    if not isfinite(start) or start <= 0 or not 0 <= trade_rate < .5 or not 0 <= annual_fee < 1:
        raise ValueError("Historical starting capital or fee is out of range.")
    holdings, nav = initial * start, [start]
    trading_cost = recurring_cost = 0.
    monthly_fee_multiplier = (1 - annual_fee) ** (1 / 12)
    for index, (day, returns) in enumerate(zip(window.dates[1:], window.monthly_returns, strict=True)):
        if index == 0 or day.month == 1:
            total = holdings.sum()
            # Solve fee = rate * gross buys and sells on the post-fee target.
            low, high = 0., total
            for _ in range(48):
                fee = (low + high) / 2
                trades = np.abs(targets * (total - fee) - holdings).sum()
                if fee < trade_rate * trades:
                    low = fee
                else:
                    high = fee
            fee = low
            trading_cost += fee
            holdings = targets * (total - fee)
        holdings *= 1 + returns
        recurring_cost += holdings.sum() * (1 - monthly_fee_multiplier)
        holdings *= monthly_fee_multiplier
        nav.append(holdings.sum())
    return HistoricalPortfolio(np.asarray(nav), trading_cost, recurring_cost)
