"""
Runs on GitHub (not your PC). Fetches quotes for every list and writes data.json,
which index.html reads. Lists: tickers.txt (= "Main") and any lists/<name>.txt.
Test locally with fake numbers:  python update.py --demo
"""
import json
import os
import random
import sys
from datetime import datetime, timezone

DEMO = "--demo" in sys.argv
if not DEMO:
    import pandas as pd
    import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
METALS = [("GC=F", "Gold"), ("SI=F", "Silver")]  # COMEX futures, USD per troy ounce


def read_list(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            for t in line.split("#")[0].replace(",", " ").split():
                t = t.strip().upper()
                if t and t not in out:
                    out.append(t)
    return out


def all_lists():
    lists = {"Main": read_list(os.path.join(HERE, "tickers.txt"))}
    d = os.path.join(HERE, "lists")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(".txt"):
                lists[f[:-4]] = read_list(os.path.join(d, f))
    return lists


def fetch_live(tickers):
    df = yf.download(
        tickers, period="4mo", interval="1d", group_by="ticker",
        auto_adjust=False, progress=False, threads=True,
    )
    multi = isinstance(df.columns, pd.MultiIndex)
    level0 = set(df.columns.get_level_values(0)) if multi else set()
    rows = []
    for t in tickers:
        try:
            if multi:
                if t not in level0:
                    raise ValueError("no data")
                sub = df[t]
            else:
                sub = df
            sub = sub.dropna(subset=["Close"])
            if len(sub) < 2:
                raise ValueError("not enough data")
            last, prev = sub.iloc[-1], sub.iloc[-2]
            price, prev_close = float(last["Close"]), float(prev["Close"])
            vol = last["Volume"]
            hist = sub["Volume"].iloc[-64:-1].dropna()  # ~3 months, excluding the latest session
            rows.append({
                "ticker": t,
                "price": price,
                "chg": price - prev_close,
                "chgPct": (price / prev_close - 1) * 100 if prev_close else 0.0,
                "volume": int(vol) if vol == vol else None,
                "avgVolume": int(hist.mean()) if len(hist) else None,
            })
        except Exception:
            rows.append({"ticker": t, "error": True})
    return rows


def fetch_demo(tickers):
    rows = []
    for t in tickers:
        p = random.uniform(5, 600)
        pct = random.uniform(-6, 6)
        avg = random.randint(300_000, 80_000_000)
        rows.append({
            "ticker": t, "price": p, "chg": p * pct / 100, "chgPct": pct,
            "volume": int(avg * random.uniform(0.2, 2.5)), "avgVolume": avg,
        })
    return rows


if __name__ == "__main__":
    lists = all_lists()
    symbols = []
    for tickers in lists.values():
        symbols += [t for t in tickers if t not in symbols]
    symbols += [m for m, _ in METALS if m not in symbols]
    fetched = fetch_demo(symbols) if DEMO else fetch_live(symbols)
    by = {r["ticker"]: r for r in fetched}
    data = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo": DEMO,
        "lists": {name: [by[t] for t in tickers] for name, tickers in lists.items()},
        "metals": [dict(by[s], ticker=n, symbol=s) for s, n in METALS],
    }
    ok = sum(1 for r in fetched if not r.get("error"))
    if not DEMO and ok == 0:
        sys.exit("No quotes came back from Yahoo - keeping the previous data.json")
    with open(os.path.join(HERE, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"Wrote data.json: {ok}/{len(fetched)} symbols OK")
