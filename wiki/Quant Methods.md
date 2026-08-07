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
| **USED** | descriptive/predictive statistics; bootstrap; walk-forward; panel/cross-sectional models; regularized regression; calibrated probability; deterministic and histogram gradient boosting; quantile regression; fixed-gain Kalman state features; two/three-state causal Gaussian HMM; ensembles; first-passage labels; survival-style persistence; expected log-growth scoring; online utility allocation; EVT-style tail summaries; Monte Carlo/bootstrap path risk; capped risk sizing | G009–G020 used these materially; none produced a superior challenger. Use is not success. |
| **PARTIALLY_USED** | explicit survival regression; conformal uncertainty; full state-space estimation; geometric-growth optimization; Kelly/capped Kelly; adaptive/optimal stopping | G016 showed uncapped, state-driven exits improve payoff sign but not identification/frequency; G020 showed richer regime routing cannot clear the 10× hurdle from current information. Further sophistication on the same matrix is closed. |
| **NOT_MATERIALLY_USED** | XGBoost, CatBoost, mixture models, Bayesian inference, OU, jump diffusion, Lévy, Heston/CIR, Hawkes, conditional Monte Carlo, optimal stopping, stochastic control, temporal ML, deep learning, reinforcement learning | Open only where a predeclared economic question, new information and sample size justify it. |
| **REJECTED / NOT_JUSTIFIED** | LLM-as-trader; agent consensus as probability; deep/RL complexity without a strong baseline; stochastic models chosen for appearance | No evidence that complexity alone creates alpha; TradingAgents signal route rejected in D-053. |

## Next legitimate quantitative question

No additional estimator question is authorized on the current historical matrix. The next legitimate
quantitative observation is either a resolved prospective outcome from the immutable runtime or a
predeclared test on genuinely new causal information / an explicitly authorized sealed split. The
10× hurdle is unchanged. Evidence: [[Alpha Memory]], D-072.
