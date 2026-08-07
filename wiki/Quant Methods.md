---
id: quant-methods
type: method-matrix
status: active
updated: 2026-08-07
sources:
  - docs/missions/MISSION_12_GREENFIELD_PROFITABLE_CRYPTO_FUTURES_BOT.md
  - DECISIONS.md
  - artifacts/results
---

# Quant Methods

`USED` means material use in an economic evaluation, not mention, source reading or helper code.

| Status | Methods | Honest scope |
|---|---|---|
| **USED** | descriptive/predictive statistics; bootstrap; walk-forward; panel/cross-sectional models; regularized regression; calibrated probability; deterministic and histogram gradient boosting; quantile regression; fixed-gain Kalman state features; two-state Gaussian HMM; ensembles; first-passage labels; expected log-growth scoring; online utility allocation; EVT-style tail summaries; Monte Carlo/bootstrap path risk; capped risk sizing | G009–G019 used these materially; none produced a superior challenger. Use is not success. |
| **PARTIALLY_USED** | survival/time-to-event concepts; regime/state models; conformal uncertainty; geometric-growth optimization; Kelly/capped Kelly; adaptive/optimal stopping | G016 showed uncapped, state-driven exits improve payoff sign but not identification/frequency; richer stopping control remains unjustified until new information discriminates entries. |
| **NOT_MATERIALLY_USED** | XGBoost, CatBoost, explicit survival models, full state-space estimation, mixture models, Bayesian inference, OU, jump diffusion, Lévy, Heston/CIR, Hawkes, conditional Monte Carlo, optimal stopping, stochastic control, temporal ML, deep learning, reinforcement learning | Open only where a predeclared economic question and sample size justify it. |
| **REJECTED / NOT_JUSTIFIED** | LLM-as-trader; agent consensus as probability; deep/RL complexity without a strong baseline; stochastic models chosen for appearance | No evidence that complexity alone creates alpha; TradingAgents signal route rejected in D-053. |

## Next legitimate quantitative question

Can a causal, walk-forward model predict a **persistent conditional payoff distribution** whose lower
confidence bound clears symbol/size-specific cost and improves geometric growth, ES and ruin relative
to L035? Candidate tools may include boosting, state probability, survival/first-passage and quantile
loss, but model selection follows the question—not the reverse. Evidence: [[Alpha Memory]], D-061.
