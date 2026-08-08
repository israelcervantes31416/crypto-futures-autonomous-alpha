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
| **USED** | descriptive/predictive statistics; bootstrap; walk-forward; panel/cross-sectional models; regularized regression; calibrated probability; deterministic and histogram gradient boosting; quantile regression; fixed-gain Kalman state features; two/three-state causal Gaussian HMM; ensembles; first-passage and first-arrival hazard labels; survival-style persistence; expected log-growth scoring; online utility allocation; causal beta-residual hedging; EVT-style tail summaries; Monte Carlo/bootstrap path risk; capped risk sizing | G009–G026 used these materially. G021B found a material component from new direct information; G026 hazard boosting failed to anticipate it. Use is not success. |
| **PARTIALLY_USED** | explicit survival regression; conformal uncertainty; full state-space estimation; geometric-growth optimization; Kelly/capped Kelly; adaptive/optimal stopping | G016 showed uncapped exits improve payoff sign; G019/G020 used an over-restrictive local 10× hurdle. Portfolio-marginal allocation remains open under D-073. |
| **NOT_MATERIALLY_USED** | XGBoost, CatBoost, mixture models, Bayesian inference, OU, jump diffusion, Lévy, Heston/CIR, Hawkes, conditional Monte Carlo, optimal stopping, stochastic control, temporal ML, deep learning, reinforcement learning | Open only where a predeclared economic question, new information and sample size justify it. |
| **REJECTED / NOT_JUSTIFIED** | LLM-as-trader; agent consensus as probability; deep/RL complexity without a strong baseline; stochastic models chosen for appearance | No evidence that complexity alone creates alpha; TradingAgents signal route rejected in D-053. |

## Next legitimate quantitative question

Can participant-level information distinguish the exceptional subset of the already positive,
independent post-liquidation response without retuning G021B? Forward force orders now accumulate;
the missing information is L2/queue, signed cross-venue aggression or options positioning. The
system still targets 10×; no component inherits that hurdle automatically. Evidence: [[Alpha Memory]],
D-073/D-074.
