# Lineage-028 — the holding period should depend on the state

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only.
**2026H1 seal untouched; the TradFi carve-out was declined and is recorded in both
new contracts.**
Contracts: Lineage-027 `01f8e0c6e861b6f87ff8945116076d0bf47223b31cc7d3364570cba74549921b`
(closed NO_PASS), Lineage-028 below.

## The question that produced this

Lineage-026 used idiosyncratic dispersion as an on/off switch, which is the poorest
possible use of what it measured. Three deeper questions were asked instead: does
the state predict **sign**, **duration**, and is it **persistent** enough to
anticipate?

**Sign.** Only one joint state is negative and sign-consistent across both windows
— low dispersion with high volatility, −46 bp full sample, −33 in and −117 out,
n=278. Real but small and unstable in magnitude, so inverting the book has a trigger
but a weak one. Not pursued.

**Persistence.** Dispersion autocorrelation is **0.98 at one day**, 0.883 at five,
0.764 at ten and 0.503 at twenty-one. The state is knowable in advance rather than
only contemporaneously, so conditioning on it is not a disguised look-ahead.

**Duration — the large one.** Per-day tail spread by state and horizon:

| State | h1 | h2 | h3 | h5 | h10 | h21 | Best |
| --- | --- | --- | --- | --- | --- | --- | --- |
| idio high | **58.9** | 55.1 | 50.6 | 40.2 | 33.9 | 26.4 | h1 |
| idio mid | 15.7 | 17.9 | 20.0 | 23.9 | **24.6** | 16.6 | h10 |
| idio low | 8.7 | 2.1 | 1.5 | **−4.0** | −5.3 | −5.2 | negative past h2 |

The optimal horizon moves with the state — and **every horizon sweep in this project
varied a fixed hold.** A state-dependent hold had never been tested.

## Lineage-027 failed exactly where its contract said it would

The predeclared 1/10/flat mapping reached Sharpe **1.430** at $100k, but:

- drawdown **10.63%**, breaching the 10% floor;
- $1m baseline **5.46%** with 19.77% drawdown;
- **$1m adverse −1.72%**, drawdown 33.23%, 1 of 5 positive years — it loses money.

The contract had recorded before the run that hold 1 turns the whole book over
daily and that participation caps, impact and slicing biting harder than a linear
proxy cost was the most likely failure mode. That is precisely what happened.

## Lineage-028: buy back turnover, keep the edge

The per-day table offers the trade directly — 58.9 bp at hold 1, 55.1 at 2, 50.6 at
3. Barely less edge for a third of the turnover.

| High arm | Annual | Sharpe | DD | Turnover | $1m | $1m adverse | WF in | WF out |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 10.65% | 1.430 | 10.63% | $11.9m | 5.46% | **−1.72%** | 1.362 | 1.566 |
| 2 | 11.44% | 1.526 | 8.89% | $10.1m | 8.31% | 3.86% | 1.407 | 1.713 |
| **3** | **11.54%** | **1.532** | **8.77%** | **$9.2m** | **9.02%** | **5.54%** | **1.419** | **1.720** |
| 5 | 10.61% | 1.412 | 8.68% | $8.2m | 8.63% | 5.93% | 1.238 | 1.648 |

A smooth plateau at 2–3, not a knife-edge. **20/20 floors pass**, including the two
$1m floors that killed Lineage-027.

Turnover *falls* to $9.2m against Lineage-026's $10.2m, so none of this is bought
with trading: standing flat on 734 of 1,826 days and holding 10 in the middle third
more than pays for a faster high arm.

## The progression, all at matched risk

Under the declared rule that the bootstrapped p95 maximum drawdown stays inside the
10% budget:

| | Risk-honest gross | Annualised | Sharpe | p95 drawdown |
| --- | --- | --- | --- | --- |
| Lineage-021 | 0.35 | 5.12% | 1.156 | 9.49% |
| Lineage-024 | 0.30 | 6.13% | 1.222 | 8.76% |
| Lineage-026 | 0.35 | 7.08% | 1.245 | 9.55% |
| **Lineage-028** | **0.40** | **9.24%** | **1.534** | **8.86%** |

**+30.5% over Lineage-026 and +80% over Lineage-021**, with a higher Sharpe *and* a
lower p95 drawdown, carrying more gross inside an unchanged risk budget.

Two side effects worth naming. **Scale improved**: $1m baseline 9.02% against
Lineage-026's 6.35%. And **temporal concentration improved as a by-product**:
2023's share of PnL falls from 54% to **44.7%**, with 2021 rising from $4,260 to
$10,171 — the concentration that neither breadth nor carry diversification could
touch moved here without being targeted.

## Honest status and costs

**TRAIN-informed in three rounds.** The conditioner came from a ten-variable
quintile map; the tercile-to-hold mapping from a measured per-day table; and the
high arm was set to 3 only *after* hold 1 failed at scale. That is the same standing
as every prior overlay and horizon choice in this project, and it is not a clean
out-of-sample result.

The strongest counter-evidence to overfitting is that **walk-forward Sharpe improves
in both windows** — 1.419 and 1.720 against Lineage-026's 0.911 and 1.543 — and that
the $1m floors which killed the previous version now pass with margin.

Costs, disclosed rather than netted away. The low-dispersion third stands flat on
734 of 1,826 days, so the system is explicitly dependent on dispersion being
present. And $1m adverse drawdown is **15.44%** against the $100k baseline's 8.77% —
larger than any prior candidate's, and the clearest remaining obstacle to operating
this at size.

## Standing

Lineage-028 becomes the standing candidate. Lineage-027 is closed NO_PASS.
9.24% risk-honest is not yet an exceptional system, but it is the largest single
step this project has taken and the first that improved return, Sharpe, drawdown,
scale and temporal concentration simultaneously.
