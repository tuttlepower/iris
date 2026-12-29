"""Option chains as a grid of implied vol: strikes across, expiries down."""
import math
import random
import re
from datetime import date, datetime, timedelta
from statistics import median

import numpy as np
import requests
from flask import Blueprint, jsonify

bp = Blueprint("options", __name__)

# Free quotes, delayed 15 minutes. Indexes need an underscore: _SPX
CHAIN_URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; IrisOptions/1.0)"}
RATE = 0.04  # only discounts; each expiry's forward comes from put-call parity
MAX_EXPIRIES = 12
MAX_STRIKES = 25
STEPS = [m * 10 ** e for e in range(-1, 4) for m in (1, 2.5, 5)]


class ChainError(Exception):
    pass


@bp.route("/chain/<symbol>")
def chain(symbol):
    symbol = symbol.upper().replace(".", "")
    if not re.fullmatch(r"[A-Z]{1,6}", symbol):
        return jsonify(error="That doesn't look like a ticker."), 400
    try:
        data = demo_chain() if symbol == "DEMO" else fetch_chain(symbol)
        response = jsonify(build_grid(symbol, data))
    except ChainError as e:
        return jsonify(error=str(e)), 502
    response.headers["Cache-Control"] = "public, s-maxage=300, stale-while-revalidate=600"
    return response


def fetch_chain(symbol):
    try:
        for name in (symbol, f"_{symbol}"):
            response = requests.get(CHAIN_URL.format(name), timeout=8, headers=HEADERS)
            if response.ok:
                return response.json()["data"]
    except (requests.exceptions.RequestException, ValueError, KeyError):
        raise ChainError("Could not reach Cboe for quotes.") from None
    # A 403 page means its bot filter; a missing ticker's 403 isn't HTML
    if response.status_code == 403 and "html" in response.headers.get("Content-Type", ""):
        raise ChainError("Cboe refused this server's request for quotes.")
    if response.status_code in (403, 404):
        raise ChainError(f"Cboe has no options for {symbol}.")
    raise ChainError(f"Cboe answered with HTTP {response.status_code}.")


# Black-Scholes on the forward

def cdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def price(kind, forward, strike, years, vol):
    d1 = (math.log(forward / strike) + vol * vol * years / 2) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    sign = 1 if kind == "C" else -1
    return math.exp(-RATE * years) * sign * (forward * cdf(sign * d1) - strike * cdf(sign * d2))


def implied_vol(kind, value, forward, strike, years):
    low, high = 0.01, 5.0
    if not price(kind, forward, strike, years, low) < value < price(kind, forward, strike, years, high):
        return None
    for _ in range(40):
        middle = (low + high) / 2
        if price(kind, forward, strike, years, middle) < value:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def greeks(kind, spot, forward, strike, years, vol):
    """Delta per $1, theta per calendar day, vega per vol point."""
    root, sign = math.sqrt(years), 1 if kind == "C" else -1
    d1 = (math.log(forward / strike) + vol * vol * years / 2) / (vol * root)
    d2 = d1 - vol * root
    discount, density = math.exp(-RATE * years), math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi)
    carry = math.log(forward / spot) / years - RATE  # minus the dividend yield
    present = forward * discount
    theta = (-present * density * vol / (2 * root)
             - sign * carry * present * cdf(sign * d1)
             - sign * RATE * strike * discount * cdf(sign * d2))
    return {"delta": sign * present / spot * cdf(sign * d1),
            "theta": theta / 365, "vega": present * density * root / 100}


# From a raw chain to the grid

def read_quotes(symbol, options):
    """{expiry: {strike: {"C" or "P": quote}}}, leaving out contracts adjusted for splits."""
    quotes = {}
    for option in options:
        match = re.fullmatch(r"(.+?)(\d{6})([CP])(\d{8})", option["option"])
        if not match or match[1] not in (symbol, f"{symbol}W"):
            continue
        expiry = datetime.strptime(match[2], "%y%m%d").date()
        sides = quotes.setdefault(expiry, {}).setdefault(int(match[4]) / 1000, {})
        # SPX and SPXW can share a date; keep SPXW, which settles at the close like the rest
        if match[3] not in sides or match[1] != symbol:
            sides[match[3]] = option
    return quotes


def mid(quote):
    if not quote or not quote.get("bid") or (quote.get("ask") or 0) < quote["bid"]:
        return None
    return (quote["bid"] + quote["ask"]) / 2


def pick_expiries(dates):
    """The next five, then monthlies out to the last one."""
    dates = sorted(dates)
    if len(dates) <= MAX_EXPIRIES:
        return dates
    near, later = dates[:5], dates[5:]
    # Monthlies expire on the third Friday, or the Thursday when that's a holiday
    fridays = {d for d in later if d.weekday() == 4 and 15 <= d.day <= 21}
    monthly = [d for d in later if d in fridays
               or d.weekday() == 3 and 14 <= d.day <= 20 and d + timedelta(1) not in later]
    monthly = monthly or later
    count = min(MAX_EXPIRIES - 5, len(monthly))
    # Bunch the picks toward the near end, where the surface moves most
    picks = {round((len(monthly) - 1) * (i / max(count - 1, 1)) ** 1.4) for i in range(count)}
    for i in range(len(monthly)):
        if len(picks) >= count:
            break
        picks.add(i)
    return near + [monthly[i] for i in sorted(picks)]


def pick_strikes(listed, spot, vol):
    """Evenly spaced strikes, up to about two standard deviations of a quarter each side."""
    reach = spot * min(max(vol, 0.08), 0.6)
    # Settle for a narrower range if that allows a finer step
    step = next((s for s in STEPS if 1.4 * reach / s < MAX_STRIKES), STEPS[-1])
    strikes = [k for k in listed if abs(k - spot) <= reach and abs(k / step - round(k / step)) < 1e-6]
    return sorted(sorted(strikes, key=lambda k: abs(k - spot))[:MAX_STRIKES])


def implied_forward(sides, spot, years):
    """Put-call parity: C - P = discount * (F - K)."""
    guesses = []
    for strike in sorted(sides, key=lambda k: abs(k - spot))[:8]:
        call, put = mid(sides[strike].get("C")), mid(sides[strike].get("P"))
        if call and put and abs(strike / spot - 1) < 0.1:
            guesses.append(strike + (call - put) * math.exp(RATE * years))
    return median(guesses) if guesses else spot * math.exp(RATE * years)


def previous_session(day):
    day -= timedelta(1)
    while day.weekday() > 4:
        day -= timedelta(1)
    return day


def build_grid(symbol, data):
    spot = data.get("current_price")
    if not spot:
        raise ChainError(f"Cboe has no price for {symbol}.")
    now = datetime.fromisoformat(data["last_trade_time"])  # New York time
    previous = data.get("prev_day_close") or spot
    # Options expiring today are all noise
    quotes = {d: sides for d, sides in read_quotes(symbol, data["options"]).items() if d > now.date()}
    if not quotes:
        raise ChainError(f"Cboe has no options for {symbol}.")

    terms = {}
    for expiry in pick_expiries(quotes):
        years = (datetime(expiry.year, expiry.month, expiry.day, 16) - now).total_seconds() / 86400 / 365
        terms[expiry] = years, implied_forward(quotes[expiry], spot, years)

    def make_cell(expiry, strike):
        years, forward = terms[expiry]
        sides = quotes[expiry].get(strike, {})
        # The out-of-the-money side trades more, and early exercise hardly matters for it
        kind = "P" if strike < forward else "C"
        value = mid(sides.get(kind))
        vol = value and implied_vol(kind, value, forward, strike, years)
        if not vol:
            return None
        quote = sides[kind]
        cell = {"kind": kind, "iv": vol, "change": None, "edge": None, "legs": {}}
        for side, q in sides.items():
            if mid(q):
                cell["legs"][side] = {"bid": q["bid"], "ask": q["ask"], **greeks(side, spot, forward, strike, years, vol)}
        # What the bid/ask alone could move the vol
        cell["noise"] = (quote["ask"] - quote["bid"]) / 2 / max(cell["legs"][kind]["vega"], 1e-6) / 100
        if before := quote.get("prev_day_close"):
            gap = (now.date() - previous_session(now.date())).days
            old = implied_vol(kind, before, forward * previous / spot, strike, years + gap / 365)
            cell["change"] = old and vol - old
        return cell

    # Size the strike range by the at-the-money vol nearest three months out
    middle = min(terms, key=lambda d: abs(terms[d][0] - 0.25))
    near_money = sorted(quotes[middle], key=lambda k: abs(k - spot))[:6]
    vols = [c["iv"] for k in near_money if (c := make_cell(middle, k))]
    if not vols:
        raise ChainError(f"No live quotes for {symbol} right now.")
    strikes = pick_strikes({k for d in terms for k in quotes[d]}, spot, median(vols))

    cells = [[make_cell(d, k) for k in strikes] for d in terms]
    mark_edges(cells, strikes, list(terms.values()))
    return {
        "symbol": symbol, "simulated": symbol == "DEMO", "time": now.isoformat(),
        "spot": spot, "change": spot / previous - 1, "strikes": strikes,
        "expiries": [{"date": d.isoformat(), "days": (d - now.date()).days} for d in terms],
        "cells": cells,
    }


def mark_edges(cells, strikes, terms):
    """Rich or cheap: each vol minus a smooth surface fitted through the whole grid."""
    points = []
    for row, (years, forward) in zip(cells, terms):
        for strike, cell in zip(strikes, row):
            if cell:
                z = math.log(strike / forward) / math.sqrt(years)
                if abs(z) < 3 * cell["iv"]:  # past here the quotes say little
                    points.append((cell, years, z, cell["legs"][cell["kind"]]["vega"] / math.sqrt(years)))
    if len(points) < 30:
        return
    # Level bends with time; skew and curvature each drift with it
    x = np.array([[1, t ** .5, math.exp(-t / .1), z, z * t ** .5, z * z, z * z * t ** .5, z ** 3]
                  for _, t, z, _ in points])
    y = np.array([cell["iv"] for cell, *_ in points])
    weight = np.sqrt([w for *_, w in points])
    fit, *_ = np.linalg.lstsq(x * weight[:, None], y * weight, rcond=None)
    for (cell, *_), fair in zip(points, x @ fit):
        cell["edge"] = cell["iv"] - float(fair)


# A made-up chain in Cboe's format, for working offline

def demo_chain():
    rng = random.Random(7)
    day = date.today()
    while day.weekday() > 4:
        day -= timedelta(1)
    now, spot, before = datetime(day.year, day.month, day.day, 15, 45), 187.42, 184.03
    fridays = [day + timedelta((4 - day.weekday()) % 7 or 7) + timedelta(7 * i) for i in range(110)]
    monthlies = [d for d in fridays if 15 <= d.day <= 21]
    expiries = sorted(set(fridays[:6]) | set(monthlies[:6]) | set(monthlies[6::3]))
    earnings = day + timedelta(50)

    def surface(strike, spot, years, expiry, today):
        z = math.log(strike / spot) / math.sqrt(years)
        vol = .37 + .03 * math.sqrt(years) - (.05 if today else 0) * math.exp(-years / .08) - .10 * z + .16 * z * z / (1 + abs(z))
        if expiry > earnings:  # one big day, spread over the time left
            vol = math.sqrt(vol ** 2 + .0035 / years)
        return vol

    options = []
    for expiry in expiries:
        years = (datetime(expiry.year, expiry.month, expiry.day, 16) - now).total_seconds() / 86400 / 365
        gap = (day - previous_session(day)).days / 365
        for strike in range(100, 305, 5):
            bump = rng.gauss(0, .003)
            for kind in "CP":
                grow, old_years = math.exp(RATE * years), years + gap
                value = price(kind, spot * grow, strike, years, surface(strike, spot, years, expiry, True) + bump)
                old = price(kind, before * grow, strike, old_years, surface(strike, before, old_years, expiry, False) + bump)
                half = .01 + .006 * value
                options.append({
                    "option": f"DEMO{expiry:%y%m%d}{kind}{strike * 1000:08d}",
                    "bid": max(round(value - half, 2), 0), "ask": round(value + half, 2), "prev_day_close": round(old, 3),
                })
    return {"current_price": spot, "prev_day_close": before, "last_trade_time": now.isoformat(), "options": options}
