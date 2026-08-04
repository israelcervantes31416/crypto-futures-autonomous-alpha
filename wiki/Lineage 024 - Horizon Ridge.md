---
id: lineage-024-horizon-ridge
type: lineage
status: development-pass-standing-candidate
updated: 2026-08-02
sources:
  - artifacts/freezes/m03_lineage_024_horizon_ridge_development_contract.json
  - artifacts/results/m03_lineage_024_horizon_ridge_checkpoint.md
  - artifacts/results/m03_horizon_economics_map.json
  - artifacts/results/m03_white_reality_check.json
---

# Lineage 024 — horizon ridge

## Mechanism

The [[Lineage 021 - Volatility Managed Momentum]] system with **two integers
changed**: lookback 7 → 14 and hold 14 → 5. Universe, legs, gross, overlay
28d/60%/0.25, costs, funding, liquidity bounds, netting, 16-slice execution,
participation cap and gap policy are byte-identical.

Lineage-021 paired a noisy 7-day signal with a long 14-day hold — the worst of
both. A 14-day signal is far more stable, so consecutive rankings overlap and
account netting cancels most of the nominal turnover of a fast rebalance. That
prediction held: hold fell 14 → 5, nominal turnover rose 2.8× and realised
turnover only 1.6×. See [[Capacity and Execution]].

## Discovery

A causal lookback × hold economics map over 144 cells, built with the signal
ending one day before the fill so the 1.9 bp intraday reversal could not leak in.
Short-lookback cells collapsed under that gap as bounce should; a broad ridge at
lookback 14–28 with holds 1–10 did not, and it dominates the lookback 7 / hold 14
corner where all 23 prior lineages sat. See [[Mechanisms]].

The map was prompted by surveying the intraday panel, which 23 lineages had used
only to fill orders. 15-minute cross-sectional reversal has IC t = −30.3 but a
gross spread of 1.92 bp against 16 bp of taker cost — statistically overwhelming,
economically dead, and not honestly harvestable without bid/ask data this panel
does not contain.

## Result: 20/20 floors, promoted when it closed

Baseline $45,711 (9.79%) against $33,996 (7.28%); Sharpe 1.189 against 1.153;
drawdown 7.08% against 8.37%; adverse 8.75%; inversion −$56,864; zero-funding
retention 90.4%; $1m baseline 6.68%.

It is the **first candidate whose median 154-day window (5.07%) and ex-best-year
return (5.73%) both clear the 5% bar** — the two central failures of
Lineage-021, which neither breadth ([[Lineage 022 - Maximum Breadth Momentum]])
nor mechanism diversification ([[Lineage 023 - Multi Mechanism Book]]) could fix.

Honest costs: at $1m under adverse costs it is worse (4.84% against 5.13%,
drawdown 10.21% against 5.80%); 2023 still carries 54.0% of PnL; and gate power
is unchanged at 13.6%, which says the 2026H1 instrument does not reward the
improvements that matter. See [[Risks]] and [[Splits and Gates]].

A causal audit of the execution router left every number above unchanged to the
cent, so the alpha never depended on the look-ahead it removed. See
[[artifacts/results/m03_mission06_causal_audit_checkpoint|causal audit]].

## Revisión walk-forward: mejora modesta, no material

Aplicando el mismo estándar que retiró RANGE_POS, sobre el motor completo y con
split declarado: L021 (7,14) da Sharpe +0.763 en 2020-22 y +1.538 en 2023-24;
L024 (14,5) da +0.883 y +1.504. Cada uno gana una ventana y promedian 1.151
contra 1.194 — empatados. **El retorno de L024 sobrevive (15.27% OOS contra
11.97%), su Sharpe no.** La brecha in-sample de 9.79% contra 7.28% sobreestimaba
la mejora, como haría cualquier horizonte elegido sobre la muestra completa.

Lo robusto no es la configuración sino la familia: **20/20 configuraciones de
horizonte positivas en 2020-22 y 19/20 en 2023-24**. Elegir el horizonte compra
~0.04 de Sharpe, que es ruido. Véase
[[artifacts/results/m03_horizon_walk_forward_the_family_is_the_alpha|la familia es la alpha]].

## Standing

TRAIN-selected, exactly like the Lineage-021 overlay. The first reality check
used a tail-spread proxy that undercharges high-turnover configurations and
misranked hold 1 first, so its p of 0.187 was attached to the wrong object.
Recomputed on the promotable engine's series over the twenty (L, H) pairs
actually replayed: single-configuration p **0.0025**, reality-check p **0.0295**,
12 effective independent tries of 20, and a conservative **0.083** if the
144-cell scouting map is charged as well. A better candidate at the same
epistemic standing, not a validated one.

Freeze `cb5fe635…` names Lineage-021 and is **not** redirected here. Evidence:
[[artifacts/results/m03_lineage_024_horizon_ridge_checkpoint|Lineage-024 checkpoint]].
