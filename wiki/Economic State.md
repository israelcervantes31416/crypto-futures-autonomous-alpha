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

`PROJECT_STATE.md` is the sole authority for changing state. This page is a compact query view;
when values conflict, follow [[PROJECT_STATE]].

| Question | Current answer | Evidence |
|---|---|---|
| `profitable_strategy_demonstrated` | **false**: no clean out-of-sample or settled prospective profitability | [[PROJECT_STATE]] §3, §7 |
| Human economic frontier | Final equity **≥10× initial equity in ~12 months**, net of costs, with gross ≤1 and no leverage as the return engine | MISSION-12 §1.2–1.3; D-066 |
| Selected economy for prospective evidence | L035, daily market-neutral concentration book | [[PROJECT_STATE]] §5, §12; `artifacts/results/g008_economy_selection.json` |
| Scientific upper benchmark | L028; better modeled return/risk, not yet live-eligible | [[PROJECT_STATE]] §6 |
| Material challengers | None near the 10× frontier. L024/L028 remain comparators; cascades are shadow-only. G015–G020 produced no serious survivor. | [[PROJECT_STATE]] §6–7, §12; D-072 |
| Best modeled evidence | L028: 9.24% annual, Sharpe 1.534. Selected L035: 7.49%, Sharpe 1.367, bootstrap p95 DD 8.64%. | [[Lineage 028 - State Dependent Hold]]; [[Lineage 035 - Leg Concentration]] |
| Geometric growth | Not reported for L035 in the canonical evidence; must be measured before any promotion claim. | [[PROJECT_STATE]] §11 |
| Expected Shortfall / ruin | Not yet canonically quantified for L035; a live promotion gap, not evidence of safety. | [[Risks]]; `artifacts/results/g008_economy_selection.json` only reports these for rejected reconstructions |
| Prospectivo | 20 verified ledger entries; 4 cascade decisions, all `FLAT`; no settlements or prospective PnL. | `python tools/claude_runtime_tick.py --status`, 2026-08-07 |
| Capital / capacity | Full 16-slice routing needs about $80k; current Demo balance supports only the bounded canary. Capacity becomes worse with size outside BTC/ETH. | [[Capacity and Execution]]; [[Execution Cost At Size]] |
| Dominant economic limitation | Edge magnitude relative to conditional cost and turnover; at 15m the measured signal is too small, while daily persistence is affordable. | D-061; [[Passive Execution Does Not Pay]] |
| Main hurdle | Current historical price/volume/sensor domains are exhausted without a serious survivor; obtain genuinely prospective resolution or new causal information without lowering the 10× hurdle. | [[PROJECT_STATE]] §12; D-072 |
| Shadow/Demo gap | Daily warmup, settlement and model-vs-shadow divergence; Demo fills require the human-run canary. | [[Prospective Runtime]] |

Exact resumption: run both status commands in [[Execution and Runtime]], preserve sealed windows,
and continue MISSION-12 from the checkpoint in [[PROJECT_STATE]] §12.
