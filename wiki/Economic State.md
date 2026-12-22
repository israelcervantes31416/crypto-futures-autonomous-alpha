---
id: economic-state
type: compiled-view
status: active
updated: 2026-08-07
sources:
  - PROJECT_STATE.md
  - artifacts/results/g008_economy_selection.json
  - artifacts/forward/runtime_ledger.jsonl
---

# Economic State

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

`PROJECT_STATE.md` is the sole authority for changing state. This page is a compact query view;
when values conflict, follow [[PROJECT_STATE]].

| Question | Current answer | Evidence |
|---|---|---|
| `profitable_strategy_demonstrated` | **false**: no clean out-of-sample or settled prospective profitability | [[PROJECT_STATE]] §3, §7 |
| Human economic frontier | Final equity **≥10× initial equity in ~12 months**, net of costs, with gross ≤1 and no leverage as the return engine | MISSION-12 §1.2–1.3; D-066 |
| Selected economy for prospective evidence | L035, daily market-neutral concentration book | [[PROJECT_STATE]] §5, §12; `artifacts/results/g008_economy_selection.json` |
| Scientific upper benchmark | L028; better modeled return/risk, not yet live-eligible | [[PROJECT_STATE]] §6 |
| Material challengers | No promoted challenger near 10×. G021B is a material independent component: +11.12pp annualized marginal log growth and −0.033 active correlation, but fails stability/combined-ES gates. | [[PROJECT_STATE]] §6ter; D-074 |
| Best modeled evidence | L028: 9.24% annual, Sharpe 1.534. Selected L035: 7.49%, Sharpe 1.367, bootstrap p95 DD 8.64%. | [[Lineage 028 - State Dependent Hold]]; [[Lineage 035 - Leg Concentration]] |
| Geometric growth | Not reported for L035 in the canonical evidence; must be measured before any promotion claim. | [[PROJECT_STATE]] §11 |
| Expected Shortfall / ruin | Not yet canonically quantified for L035; a live promotion gap, not evidence of safety. | [[Risks]]; `artifacts/results/g008_economy_selection.json` only reports these for rejected reconstructions |
| Prospectivo | Existing daily ledger remains unsettled. G025A direct forced-order collector is `CONNECTED` and captured its first in-universe USD-M snapshot; no G021B outcome is resolved. | `artifacts/results/g025a_force_order_checkpoint.json` |
| Capital / capacity | Full 16-slice routing needs about $80k; current Demo balance supports only the bounded canary. Capacity becomes worse with size outside BTC/ETH. | [[Capacity and Execution]]; [[Execution Cost At Size]] |
| Dominant economic limitation | The best new information is short-history direct liquidation response: expectancy is positive and independent, but regime/window stability, tail interaction and prospective sample are insufficient. | D-061; D-074 |
| Main hurdle | Build a portfolio whose combined unlevered geometry can approach 10×; components are judged marginally, while aggressive signals aspire to ≥+10% net mean over their complete distribution. | [[PROJECT_STATE]] §12; D-073 |
| Shadow/Demo gap | Daily warmup, settlement and model-vs-shadow divergence; Demo fills require the human-run canary. | [[Prospective Runtime]] |

Exact resumption: run both status commands in [[Execution and Runtime]], preserve sealed windows,
and continue MISSION-12 from the checkpoint in [[PROJECT_STATE]] §12.
