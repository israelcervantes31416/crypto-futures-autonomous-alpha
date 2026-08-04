"""Is the frozen forty still there? Post-seal survival of the universe the runtime trades.

The runtime trades a hand-fixed list of forty names, narrowed each month to the top twenty
by liquidity, and the operating candidate takes eight legs per side. Lineage-035 found the
mechanical limit of that design precisely: ten legs per side fails its floors because the
point-in-time universe averages only 18.17 live symbols, so top-10/bottom-10 demands
essentially the whole universe and the campaign count collapses.

That limit was measured on TRAIN, 2020-2024. The list was fixed years ago. Nobody has
checked how much of it is still listed and liquid on the forward data the bot is about to
settle against, and the answer changes the design margin directly:

  40 names, ~18 live/day  -> 8 legs of ~18 uses 89% of the universe, which passed
  fewer live names        -> the same 8 legs walks into the L035 failure region

This is not a research question. It is an operability question about a bot that starts
settling in weeks, and it is answerable from data already acquired: the post-seal forward
panel of 801 symbols, checksum-verified, July 2026 onward.

Reads only post-seal data already on disk. No network, no credentials, no sealed window.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402

FORWARD = REPO / "data" / "derived" / "universe" / "usdm_daily_forward_2026H2.npz"
OUT = REPO / "artifacts" / "results" / "m08_frozen_universe_forward_survival.json"

# The runtime's universe rule, unchanged: top-N by trailing liquidity inside the frozen list.
TOP_N = 20
LEGS_PER_SIDE = 8
# Lineage-035's mechanical finding: legs consume 2 * legs_per_side names out of the live set.
# It failed at 10 legs against ~18.17 live names, i.e. a demand ratio above ~1.10 is broken
# and 8 legs against 18.17 (ratio 0.88) passed.
L035_LIVE_NAMES_ON_TRAIN = 18.17


def main() -> None:
    frozen = rep.load_panel()
    frozen_symbols = [str(s) for s in frozen["symbols"]]
    train_membership = frozen["membership"]

    z = np.load(FORWARD, allow_pickle=True)
    fsyms = [str(s) for s in z["symbols"]]
    qv, close = z["quote_volume"], z["close"]
    days = z["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")

    index = {s: i for i, s in enumerate(fsyms)}
    present, absent = [], []
    for symbol in frozen_symbols:
        j = index.get(symbol)
        if j is None:
            absent.append({"symbol": symbol, "reason": "not listed in the forward universe at all"})
            continue
        live_days = int(np.isfinite(close[:, j]).sum())
        traded_days = int((np.isfinite(qv[:, j]) & (qv[:, j] > 0)).sum())
        if traded_days == 0:
            absent.append({"symbol": symbol, "reason": "listed but printed no volume post-seal"})
            continue
        with np.errstate(invalid="ignore"):
            median_qv = float(np.nanmedian(np.where(qv[:, j] > 0, qv[:, j], np.nan)))
        present.append(
            {
                "symbol": symbol,
                "live_days": live_days,
                "traded_days": traded_days,
                "median_daily_quote_volume_usdt": median_qv,
                "train_membership_days": int(train_membership[:, frozen_symbols.index(symbol)].sum()),
            }
        )

    present.sort(key=lambda r: r["median_daily_quote_volume_usdt"], reverse=True)

    # Live names per forward day inside the frozen list, and the top-N rule applied to them.
    frozen_cols = [index[s] for s in frozen_symbols if s in index]
    alive = np.isfinite(close[:, frozen_cols]) & np.isfinite(qv[:, frozen_cols]) & (qv[:, frozen_cols] > 0)
    live_per_day = alive.sum(axis=1)
    effective_per_day = np.minimum(live_per_day, TOP_N)

    mean_effective = float(effective_per_day.mean())
    demand = 2 * LEGS_PER_SIDE
    ratio_forward = demand / mean_effective if mean_effective else float("inf")
    ratio_train = demand / L035_LIVE_NAMES_ON_TRAIN

    # How many legs the forward universe can carry at the same demand ratio that passed.
    max_legs_at_train_ratio = int(np.floor(mean_effective * ratio_train / 2))

    # Continuity: is the forward top-N made of names the backtest actually traded, or of
    # names that were in the list but rarely eligible? A forward book drawn from names with
    # little TRAIN membership would be largely untested even inside the frozen list.
    forward_top = present[:TOP_N]
    forward_tail = present[TOP_N:]
    thin = [r for r in forward_top if r["train_membership_days"] < 400]
    continuity = {
        "forward_top_n": TOP_N,
        "forward_top_n_symbols": [r["symbol"] for r in forward_top],
        "mean_train_membership_days_in_forward_top_n":
            float(np.mean([r["train_membership_days"] for r in forward_top])),
        "mean_train_membership_days_outside": (
            float(np.mean([r["train_membership_days"] for r in forward_tail]))
            if forward_tail else None
        ),
        "train_days_available": int(train_membership.shape[0]),
        "forward_top_n_with_thin_train_history": [
            {"symbol": r["symbol"], "train_membership_days": r["train_membership_days"]}
            for r in thin
        ],
    }

    # The two names the microstructure validation measured as UNDERCHARGED by the flat
    # spread model. Whether the forward book will actually hold them changes whether that
    # optimism is still live.
    undercharged = ["FTMUSDT", "TRBUSDT"]
    top_names = {r["symbol"] for r in forward_top}
    cost_model_optimism = {
        "undercharged_names": undercharged,
        "status_forward": {
            name: (
                "in the forward top-N and will be traded" if name in top_names
                else "surviving but below the top-N cut, so not traded"
                if any(r["symbol"] == name for r in present)
                else "absent post-seal, so not traded"
            )
            for name in undercharged
        },
        "reading": "the flat spread charge was measured against real quoted books to undercharge "
                   "exactly these two names, and both have been large PnL contributors. If "
                   "neither enters the forward book, that specific optimism is not live forward.",
    }

    payload = {
        "test": "m08_frozen_universe_forward_survival",
        "question": "how much of the hand-fixed forty is still listed and liquid on post-seal "
                    "data, and does the operating candidate's eight legs per side still have "
                    "the design margin Lineage-035 measured on TRAIN?",
        "forward_window": {"first": str(days[0]), "last": str(days[-1]), "days": int(days.size)},
        "seal_compliance": "post-seal data only; the 2026H1 seal ends 2026-07-01 exclusive",
        "frozen_list_size": len(frozen_symbols),
        "surviving": len(present),
        "missing": len(absent),
        "missing_detail": absent,
        "surviving_detail": present,
        "live_names_per_forward_day": {
            "mean": float(live_per_day.mean()),
            "min": int(live_per_day.min()),
            "max": int(live_per_day.max()),
        },
        "effective_universe_per_day_after_top_n": {
            "top_n": TOP_N,
            "mean": mean_effective,
            "min": int(effective_per_day.min()),
            "max": int(effective_per_day.max()),
        },
        "design_margin": {
            "legs_per_side": LEGS_PER_SIDE,
            "names_demanded_per_day": demand,
            "train_live_names_reference": L035_LIVE_NAMES_ON_TRAIN,
            "demand_ratio_on_train": ratio_train,
            "demand_ratio_forward": ratio_forward,
            "max_legs_per_side_at_the_train_demand_ratio": max_legs_at_train_ratio,
            "margin_preserved": bool(ratio_forward <= ratio_train + 1e-9),
        },
        "continuity_with_the_backtest": continuity,
        "cost_model_optimism_forward": cost_model_optimism,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print(f"forward window {days[0]}..{days[-1]}  ({days.size} days)")
    print(f"frozen list: {len(frozen_symbols)} names -> {len(present)} surviving, {len(absent)} gone")
    for row in absent:
        print(f"  MISSING {row['symbol']:12s} {row['reason']}")
    print(f"\nlive frozen names per forward day: mean {live_per_day.mean():.2f} "
          f"(min {live_per_day.min()}, max {live_per_day.max()})")
    print(f"effective universe after top-{TOP_N}: mean {mean_effective:.2f}")
    print(f"\n{LEGS_PER_SIDE} legs per side demands {demand} names/day")
    print(f"  demand ratio on TRAIN   : {ratio_train:.3f}  ({demand}/{L035_LIVE_NAMES_ON_TRAIN})")
    print(f"  demand ratio forward    : {ratio_forward:.3f}  ({demand}/{mean_effective:.2f})")
    print(f"  margin preserved        : {payload['design_margin']['margin_preserved']}")
    print(f"  max legs at TRAIN ratio : {max_legs_at_train_ratio}")

    print(f"\ncontinuity with the backtest (of {continuity['train_days_available']} TRAIN days):")
    print(f"  mean TRAIN membership inside forward top-{TOP_N} : "
          f"{continuity['mean_train_membership_days_in_forward_top_n']:.1f} days")
    print(f"  mean TRAIN membership outside                  : "
          f"{continuity['mean_train_membership_days_outside']:.1f} days")
    print(f"  forward top-{TOP_N} members with thin (<400d) history: "
          f"{len(continuity['forward_top_n_with_thin_train_history'])}")
    for row in continuity["forward_top_n_with_thin_train_history"]:
        print(f"     {row['symbol']:12s} {row['train_membership_days']} days")

    print("\ncost-model optimism, forward:")
    for name, status in cost_model_optimism["status_forward"].items():
        print(f"  {name:12s} {status}")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
