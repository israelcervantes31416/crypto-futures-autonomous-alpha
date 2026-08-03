---
id: lineage-023-multi-mechanism-book
type: lineage
status: closed-no-pass
updated: 2026-08-02
sources:
  - docs/research/M03_LINEAGE_023_MULTI_MECHANISM_RISK_PARITY_SPEC.md
  - artifacts/freezes/m03_lineage_023_multi_mechanism_development_contract.json
  - artifacts/results/m03_lineage_023_multi_mechanism_checkpoint.md
---

# Lineage 023 — multi-mechanism equal-risk book

## Mechanism

Four mechanisms declared before any was measured, all built from the same
verified cache: `XS_MOM` (the reproduced [[Lineage 021 - Volatility Managed Momentum]]
tail bet), `XS_REV` (one-day cross-sectional reversal), `XS_CARRY` (trailing
realised funding per unit notional) and `TS_MOM` (28-day time-series trend).
Every horizon inherited from an existing freeze or the canonical minimum.
Combined at signal level into one netted book at equal risk, with no mechanism
droppable after observation. Motivated by portfolio Sharpe scaling with `√k`
rather than by anything found in the data.

## Result: closed `NO_PASS`

The blend earns 1.50% at Sharpe 0.459, failing the return, Sharpe and
profit-factor floors outright. `XS_REV` proved strongly negative (−$23,028,
Sharpe −1.909): one-day reversal does not survive costs in perpetual futures.

The failure is a **specification error**, not a data surprise. Inverse-volatility
risk parity allocates by volatility rather than conviction, and `XS_REV` had the
lowest volatility of the four, so the rule handed it 50.7% of the risk budget —
over half the book to the only losing leg. The no-dropping rule worked exactly as
designed and prevented cherry-picking; the weighting rule was wrong.

## Durable finding: carry is orthogonal to price momentum

`XS_CARRY` correlates +0.104 with `XS_MOM` and +0.004 with `TS_MOM`. The
diversification premise was sound — see [[Funding Carry]] and [[Mechanisms]].
A post-hoc `XS_MOM`+`XS_CARRY` book cuts drawdown from 8.37% to 5.04% and removes
almost all capacity decay, but it **cannot be promoted**: the subset was chosen
after seeing standalone results.

More importantly it is *worse* under the frozen gate — power 6.0% against 13.7% —
because zero-funding retention falls to 71.47% full-sample and 45.3% of windows,
and concentration worsens. A material share of its apparent alpha is funding
income rather than price alpha. The frozen twenty-floor gate caught what the five
simpler consistency criteria missed, which is evidence for [[Splits and Gates]]
keeping freeze `cb5fe635…` exactly as it is.

## Lo que el carry realmente aporta

Separando funding de precio: el sleeve de carry es **53.4% ingreso de funding**,
con residual ex-funding débil (2.18%, Sharpe 0.321). Añadirlo **baja** el alpha
de precio puro de 6.38% a 5.12% y el Sharpe de 1.023 a 0.879. La mejora de
drawdown y capacidad no es alpha extra: es sustituir apuesta de precio por un
cupón que suaviza la curva.

El carry es una prima real, no falsa, pero es otro negocio —política de funding
del exchange, compresión de régimen, crowding— y [[Funding Carry]] ya se cerró
tres veces por razones defendibles. Esto descarta una combinación ciega al
desempeño como sucesora: heredaría la misma dilución.

Evidence: [[artifacts/results/m03_lineage_023_multi_mechanism_checkpoint|Lineage-023 checkpoint]].
