# M03 Lineage-007 — pre-freeze falsification screen

The authoritative 28d/72bp/36bp candidate result is immutable at SHA-256
`7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`.
This screen cannot replace it with a better variant or alter its floors.

Run these predeclared diagnostics on the same open 2021–2024 DEVELOPMENT data:

1. 14-day horizon with thresholds scaled by time: 36/18 bps;
2. 56-day horizon with thresholds scaled by time: 144/72 bps;
3. original 28-day horizon with both thresholds at 75%: 54/27 bps;
4. original 28-day horizon with both thresholds at 125%: 90/45 bps;
5. original rule delayed one additional complete day;
6. original rule with 50 bps transition friction per entry/exit and 100 bps
   funding-sweep friction.

Every scenario must produce positive net PnL, positive PnL in both chronological
halves and negative PnL when the funding cash-flow sign is inverted while the
causal signal is held fixed. The default recomputation must match the immutable
candidate's net PnL within `1e-8`.

Failure blocks a freeze and sends the lineage back to DEVELOPMENT or closure; it
does not authorize selecting the best scenario. Passing permits final freeze
engineering but does not open Binance 2025 or any sealed stage.
