"""Commit the candidate's daily target book before the outcome is known.

Forward collection of public klines is close to worthless on its own: the archive
does not disappear, so the same bars can be downloaded in six months. What cannot
be reconstructed later is the *prediction* -- there is no way to prove after the
fact that a given book would have been chosen on a given morning.

This writes an append-only, hash-chained log of the target book the standing
candidate would submit, stamped before the day it applies to resolves. Each entry
commits to the previous entry's hash, so the record cannot be rewritten without
breaking the chain. Months of these are genuinely unconditioned out-of-sample
evidence with no selection bias at all, which is the one thing this project cannot
buy with any amount of backtesting.

Read-only public data, no credentials, no account, no orders, no mainnet surface,
and no positions of any kind. Running this repeatedly is safe and idempotent: a
date already committed is never rewritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
LOG = REPO / "artifacts" / "forward" / "prediction_log.jsonl"
GENESIS = "0" * 64

# The standing candidate, per PROJECT_STATE.
# The frozen candidate universe. Ranking the whole 801-symbol archive by liquidity
# no longer selects crypto: Binance USD-M now lists commodity and equity-index
# perpetuals, and a naive top-twenty returns XAGUSDT, CLUSDT, BZUSDT and SOXLUSDT.
# Those are a different asset class from the one the candidate was developed on, so
# the forward log stays inside the frozen panel to remain evidence about it.
PANEL_UNIVERSE = [
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "ATOMUSDT", "AVAXUSDT", "BCHUSDT", "BNBUSDT",
    "BTCUSDT", "COMPUSDT", "CRVUSDT", "DOGEUSDT", "DOTUSDT", "EGLDUSDT", "EOSUSDT",
    "ETCUSDT", "ETHUSDT", "FILUSDT", "FTMUSDT", "IOTAUSDT", "KAVAUSDT", "LINKUSDT",
    "LTCUSDT", "LUNAUSDT", "MKRUSDT", "NEARUSDT", "RUNEUSDT", "SNXUSDT", "SOLUSDT",
    "SRMUSDT", "SUSHIUSDT", "THETAUSDT", "TRBUSDT", "TRXUSDT", "UNIUSDT", "WAVESUSDT",
    "XEMUSDT", "XLMUSDT", "XRPUSDT", "YFIUSDT", "ZECUSDT",
]

CANDIDATE = {
    "lineage": "M03-LINEAGE-024-HORIZON-RIDGE-STABLE-SIGNAL-FAST-REBALANCE",
    "contract_sha256": "0ba606fd37cfa2c89ff8c1e921e14f313cbf25afecee0c714f2bf957ad838e09",
    "signal": "CROSS_SECTIONAL_MOMENTUM",
    "lookback_days": 14,
    "hold_days": 5,
    "legs_per_side": 4,
    "gross_fraction_risk_on": 0.5,
    "risk_overlay": {"window_days": 28, "threshold_annualized_volatility": 0.6,
                     "risk_off_gross_multiplier": 0.25},
    "note": "TRAIN-selected; the log exists to accumulate clean forward evidence, "
            "not to assert the candidate is validated",
    "standing_candidate_is_now_lineage_026": (
        "Lineage-026 adds an idiosyncratic-dispersion gate on top of this rule and is the "
        "standing candidate. It CANNOT be logged forward yet: the gate needs a 252-day "
        "trailing percentile of a 28-day correlation, about 280 days of history, and only "
        "post-seal data may be used. Entries stay on the Lineage-024 rule until enough "
        "post-2026-07-01 history exists, and each entry records which candidate it is for."
    ),
}


def last_entry() -> dict | None:
    if not LOG.exists():
        return None
    tail = None
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            tail = json.loads(line)
    return tail


def entry_hash(payload: dict) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def build_book(panel_path: Path, as_of: str) -> dict:
    """Target weights from closes strictly before `as_of`; nothing from the day itself."""
    z = np.load(panel_path, allow_pickle=True)
    close = z["close"]
    dvol = z["quote_volume"]
    symbols = [str(s) for s in z["symbols"]]
    days = z["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")

    cutoff = np.datetime64(as_of)
    usable = int(np.searchsorted(days, cutoff))  # strictly before as_of
    # The binding requirement is the overlay: 28 market returns need 29 closes.
    # Momentum needs 15 and the liquidity screen 20, so 29 is the floor.
    needed = max(CANDIDATE["risk_overlay"]["window_days"] + 1,
                 CANDIDATE["lookback_days"] + 1, 20)
    if usable < needed:
        raise SystemExit(f"need {needed} closes before {as_of}, panel has {usable}")

    lb = CANDIDATE["lookback_days"]
    legs = CANDIDATE["legs_per_side"]
    sig = close[usable - 1] / close[usable - 1 - lb] - 1.0
    liq = np.nanmedian(dvol[usable - 20:usable], axis=0)
    in_panel = np.array([s in set(PANEL_UNIVERSE) for s in symbols])
    ok = (in_panel & np.isfinite(sig) & np.isfinite(liq) & (liq > 0)
          & np.isfinite(close[usable - 1]))
    idx = np.nonzero(ok)[0]
    if idx.size < 2 * legs:
        raise SystemExit("insufficient eligible symbols")

    # Point-in-time universe: the twenty most liquid still-listed panel names.
    take = idx[np.argsort(liq[idx])[::-1][:20]]
    order = take[np.argsort(sig[take], kind="stable")]

    # Causal market volatility for the overlay, all returns ending before as_of.
    logret = np.log(close[1:usable] / close[:usable - 1])
    med = np.nanmedian(np.where(np.isfinite(logret), logret, np.nan), axis=1)
    window = med[-CANDIDATE["risk_overlay"]["window_days"]:]
    vol = float(np.std(window, ddof=1) * np.sqrt(365.25)) if np.isfinite(window).all() else float("nan")
    risk_off = bool(np.isfinite(vol) and vol > CANDIDATE["risk_overlay"]["threshold_annualized_volatility"])
    mult = CANDIDATE["risk_overlay"]["risk_off_gross_multiplier"] if risk_off else 1.0

    per_leg = CANDIDATE["gross_fraction_risk_on"] * mult / (CANDIDATE["hold_days"] * legs * 2)
    last_close = days[usable - 1]
    lag = int((np.datetime64(as_of) - last_close).astype(int))
    return {
        "as_of_utc": as_of,
        "last_close_day": str(last_close),
        # The candidate trades at 00:30 on the day after the close it reads, so a
        # steady-state lag is 1. Anything larger means the archive had not yet
        # published, and the entry is a staler rule than the frozen candidate.
        "signal_lag_days": lag,
        "matches_candidate_lag": lag == 1,
        "universe_rule": "twenty most liquid still-listed names of the frozen 40-symbol "
                         "panel, by trailing 20-day median dollar volume",
        "market_volatility_annualized": vol,
        "risk_off": risk_off,
        "gross_multiplier": mult,
        "weight_per_leg_fraction_of_capital": per_leg,
        "long": [symbols[i] for i in order[-legs:]],
        "short": [symbols[i] for i in order[:legs]],
        "eligible_universe": int(len(take)),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    # Verification must work on the log alone, with no data and no rebuild, so an
    # auditor can check the chain without the panel that produced it.
    ap.add_argument("--panel", default=None)
    ap.add_argument("--as-of", default=None, help="UTC date the book applies to; default tomorrow")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if not args.verify_only and not args.panel:
        ap.error("--panel is required unless --verify-only is given")

    if args.verify_only:
        prev = GENESIS
        n = 0
        for line in (LOG.read_text(encoding="utf-8").splitlines() if LOG.exists() else []):
            if not line.strip():
                continue
            rec = json.loads(line)
            body = {k: v for k, v in rec.items() if k != "entry_sha256"}
            if body["prev_sha256"] != prev or entry_hash(body) != rec["entry_sha256"]:
                raise SystemExit(f"CHAIN BROKEN at entry {n}")
            prev = rec["entry_sha256"]
            n += 1
        print(f"chain intact, {n} entries, head {prev[:16]}...")
        return

    as_of = args.as_of or (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
    prev_rec = last_entry()
    if prev_rec and prev_rec["book"]["as_of_utc"] >= as_of:
        print(f"{as_of} already committed; nothing written")
        return

    book = build_book(Path(args.panel), as_of)
    body = {
        "prev_sha256": prev_rec["entry_sha256"] if prev_rec else GENESIS,
        "committed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "candidate": CANDIDATE,
        "book": book,
    }
    rec = {**body, "entry_sha256": entry_hash(body)}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")

    print(f"committed book for {as_of}")
    print(f"  long  {', '.join(book['long'])}")
    print(f"  short {', '.join(book['short'])}")
    print(f"  market vol {book['market_volatility_annualized']:.3f} -> "
          f"{'RISK-OFF' if book['risk_off'] else 'risk-on'}, gross multiplier "
          f"{book['gross_multiplier']}")
    print(f"  entry {rec['entry_sha256'][:16]}... chained to {body['prev_sha256'][:16]}...")


if __name__ == "__main__":
    main()
