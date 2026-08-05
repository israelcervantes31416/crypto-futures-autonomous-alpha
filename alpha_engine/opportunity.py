"""The opportunity object: one comparable, costed, risk-aware economic proposition.

MISSION-09 needs heterogeneous opportunities -- a two-hour cascade reversion, a multi-day
cross-sectional book, a squeeze, a funding trade -- to be comparable to each other and to
`FLAT`. They cannot be compared by a score with no units. They can be compared by NET
EXPECTED UTILITY per unit of committed capital per day, which is what this object carries.

Deliberately small. It exists because Lineage-041 needs it now, not because a general
platform might want it later: no registry, no plugin system, no inheritance. When a second
mechanism needs a field this does not have, the field gets added then.

Three properties are load-bearing:

  CAUSAL      `decision_ts_ms` is the timestamp of the last bar whose information was used.
              `entry_ts_ms` is strictly later. Construction refuses the reverse.
  NET         `net_expected_return` is already after the round-trip charge. A gross number
              has no place in a comparison because different mechanisms have different costs.
  SURVIVABLE  `stop_distance` and `risk_fraction` together bound the loss by design, so the
              sizing rule cannot be quietly separated from the risk statement.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

FLAT = "FLAT"
LONG = "LONG"
SHORT = "SHORT"


@dataclass(frozen=True)
class Opportunity:
    """One proposition, costed and risk-bounded, or an explicit decision to stay flat."""

    lineage: str
    model_version: str
    mechanism: str
    symbol: str
    decision_ts_ms: int
    entry_ts_ms: int
    direction: str                      # FLAT, LONG or SHORT
    horizon_bars: int
    bar_seconds: int

    # what the mechanism says the market will do
    dislocation: float                  # signed size of the triggering move, log return
    expected_return_gross: float        # on notional, before charges
    round_trip_cost: float              # on notional, the charge actually applied
    net_expected_return: float          # expected_return_gross - round_trip_cost
    probability_favourable: float | None = None
    expected_mfe: float | None = None
    expected_mae: float | None = None
    expected_bars_held: float | None = None

    # what it costs to be wrong, and how much is therefore committed
    target_distance: float = 0.0        # on notional, positive
    stop_distance: float = 0.0          # on notional, positive
    risk_fraction: float = 0.0          # fraction of equity risked if the stop is reached
    notional: float = 0.0
    leverage: float = 0.0

    # why it is or is not taken
    taken: bool = False
    decline_reason: str | None = None
    invalidation: str = ""
    proposed_exit: str = ""

    # context that makes the decision auditable after the fact
    features: dict[str, float] = field(default_factory=dict)
    universe_eligible: int = 0
    concurrent_positions: int = 0

    def __post_init__(self) -> None:
        if self.direction not in (FLAT, LONG, SHORT):
            raise ValueError(f"direction must be FLAT, LONG or SHORT, got {self.direction!r}")
        if self.entry_ts_ms <= self.decision_ts_ms:
            raise ValueError(
                "entry_ts_ms must be strictly after decision_ts_ms: an opportunity may never "
                f"be entered on the bar that produced it ({self.entry_ts_ms} <= "
                f"{self.decision_ts_ms})"
            )
        if self.taken and self.direction == FLAT:
            raise ValueError("an opportunity cannot be taken and FLAT at the same time")
        if self.taken and self.notional <= 0:
            raise ValueError("a taken opportunity needs a positive notional")
        if self.stop_distance < 0 or self.target_distance < 0:
            raise ValueError("target and stop distances are magnitudes and cannot be negative")

    @property
    def net_expected_return_per_day(self) -> float:
        """The comparison unit: net expectancy per day of capital actually committed."""
        bars = self.expected_bars_held or float(self.horizon_bars)
        days = max(bars * self.bar_seconds / 86_400.0, 1e-9)
        return self.net_expected_return / days

    @property
    def utility(self) -> float:
        """Net expectancy per day scaled by the fraction of equity actually put at risk.

        A large per-day number on a position too small to matter is not a better opportunity
        than a smaller one that can be sized. This is the quantity a router should rank on.
        """
        return self.net_expected_return_per_day * self.risk_fraction

    @property
    def identity(self) -> str:
        payload = {
            "lineage": self.lineage, "model_version": self.model_version,
            "symbol": self.symbol, "decision_ts_ms": self.decision_ts_ms,
            "direction": self.direction, "horizon_bars": self.horizon_bars,
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    @property
    def opportunity_id(self) -> str:
        return hashlib.sha256(self.identity.encode("ascii")).hexdigest()[:16]

    def to_record(self) -> dict[str, Any]:
        record = asdict(self)
        record["opportunity_id"] = self.opportunity_id
        record["net_expected_return_per_day"] = self.net_expected_return_per_day
        record["utility"] = self.utility
        return record


def write_jsonl(path: Path, opportunities: list[Opportunity]) -> str:
    """Append-only-shaped dump, one opportunity per line, returning the content hash.

    Not hash-chained: chaining belongs to the runtime ledger, which is the authority for
    anything prospective. This is a research artifact and says so by being a plain file.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(o.to_record(), sort_keys=True, separators=(",", ":"), default=float)
        for o in opportunities
    ]
    body = "\n".join(lines) + ("\n" if lines else "")
    path.write_text(body, encoding="utf-8")
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def rank(opportunities: list[Opportunity]) -> list[Opportunity]:
    """Highest utility first; FLAT decisions sort last because their utility is zero."""
    return sorted(opportunities, key=lambda o: -o.utility)
