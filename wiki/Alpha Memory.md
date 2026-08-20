---
id: alpha-memory
type: synthesis
status: active
updated: 2026-08-07
sources:
  - PROJECT_STATE.md
  - DECISIONS.md
  - artifacts/results/g006_batch.json
  - artifacts/results/g007_batch_two.json
  - artifacts/results/g008_economy_selection.json
---

# Alpha Memory

This is the anti-rediscovery map. `MEASURED` is evidence; `INTERPRETATION` explains it;
`HYPOTHESIS` is an untested route. Detailed lineage history remains in [[Lineages]].

## Compiled economic law

**INTERPRETATION — ACTIVE.** Viability is joint, not attributable to one knob:

`conditional edge magnitude × persistence ÷ turnover ÷ execution loss × tail survival`.

Lower fees did not rescue weak intraday signals because passive adverse selection remained about
17bp/fill. Daily movement has enough scale, but daily re-ranking can still spend 51–106%/year; only
persistent holdings make that horizon affordable. Leverage multiplies `(gross − cost)` and cannot
change its sign. Evidence: D-047, D-054–D-061; [[Execution Cost At Size]]; [[Passive Execution Does Not Pay]].

## Families and reopening rules

| Family | Durable evidence and economy | Verdict | Legitimate reopening condition |
|---|---|---|---|
| Daily cross-sectional momentum/state holds | Concentrated persistent book is +7.49% annual modeled; state hold reaches +9.24% but needs 281 days. Universe composition remains load-bearing. | **ACTIVE, LIMITED**: selected for prospectivo, not demonstrated profit | Settled prospective divergence or genuinely new causal universe evidence; never retune consumed splits |
| Intraday taker flow | Bar-level flow contribution is near zero; best gross cell +1.54bp versus 42bp taker cost. | **REJECTED** | New information beyond aggregate taker flow with predeclared magnitude arithmetic |
| Passive execution | Fees/spread fall, but random fills lose in every cell and adverse selection is flat with distance; signal increment is too small. | **REJECTED** | Real queue/L2 data capable of resolving fill bias, not a friendlier fill assumption |
| Cascade exhaustion | Mechanism replicated, but widened economy decayed, F3 calibration failed twice and search had 84 trades for 289 strategies. | **REJECTED FOR PROMOTION; SHADOW OBSERVATION ONLY** | Human authorization naming a different estimator class or genuinely new prospective evidence; no fourth same-class F3 attempt |
| Funding/carry | Gross magnitude exists, but realized funding and tails produce Sharpe 0.447/DD 53% in G004; G008 reconstruction is negative and unstable. | **REJECTED STANDALONE** | New carry mechanism that models funding, regime/tail risk and passes arithmetic before backtest |
| Breadth / wider universe | More names do not imply independent bets; causal breadth raised turnover and underperformed. G006 daily screens all closed. | **REJECTED AS GENERIC FIX** | A signal with demonstrated cross-sectional IC, persistence and point-in-time universe—not breadth alone |
| External stops/targets | Risk-parity target/stop and tight passive targets cut favorable tails; target-touch probability was not trade profitability. | **REJECTED AS DEFAULT** | Mechanism-specific optimal stopping/utility proof with full-path costs and beyond-stop loss |
| Reconstructed momentum + carry | Both sleeves negative; negative correlation improved ES but not return. | **REJECTED**: diversification of losses | At least one independently positive sleeve |
| Direct forced-flow response | G021B direct COIN-M liquidation → USD-M absorption added +11.12pp annualized marginal log growth with −0.033 active correlation; 45 trades averaged +0.922% net, but half/window stability and combined ES failed. | **ACTIVE, LIMITED; LIVE SHADOW** | Accumulate immutable G025A resolved outcomes; do not retune G021B or extrapolate 127 days |

## Greenfield screens already consumed

- G006: breadth regime, dispersion regime, liquidation proxy, ticket size and volume shock all
  `AUTO_CLOSED`; no survivors (`artifacts/results/g006_batch.json`).
- G007: basis change rejected arithmetically; basis level, clamp gap, persistent ticket size and
  volume shock all priced negative; no survivors (`artifacts/results/g007_batch_two.json`).
- G008: reconstructed momentum, carry and equal-risk combination all negative; none reproduces the
  incumbent economics (`artifacts/results/g008_economy_selection.json`).
- G009: five causal walk-forward models trained on absolute five-day returns produced almost no
  gross edge (−0.28% to +0.70% annual) and lost −3.46% to −6.56% net. Learning from scratch erased
  rather than improved the known momentum prior (`artifacts/results/g009_adaptive_challenger.json`).
- G010: preserving L035 and learning only exposure produced one screen survivor. Boosted meta-sizing
  raised identical-window net/geometry from 6.97%/6.75% to 8.36%/8.10%, but worsened DD and ES and
  failed paired audit: CI crossed zero, 6/11 windows, worse risk. Durable residue: predicted adverse
  states support abstention; predicted high confidence did not support upsize (D-063).
- G011: turning predicted adverse states fully `FLAT` improved return, Sharpe, DD and ES, but the
  delta missed the material margin, only 6/11 windows improved and the second-half delta was
  negative. The abstention mechanism is plausible; the current information set is insufficiently stable (D-064).
- G013: a causal two-state Gaussian HMM found persistent states, but both had positive resolved L035
  utility in every refit. It added no abstention and lost 0.25pp. Do not change state count on the
  same outcomes; new information is required (D-065).
- G015: a calibrated first-passage engine on 396 causal names proved that +10% events are abundant
  but not discriminated well enough: selected target rate 28.2% versus ~35% breakeven; −29.74%
  geometric annual, DD 77.49%. The oracle ceiling is not alpha. Fixed +10/−5 exits also cap the
  favourable tail, so this exact path policy is closed rather than retuned (D-067).
- G016: removing the profit cap corrected the sign (+2.16% geometric annual; +7.23% mean trade), but
  only 13 trades survived the honest 10× hurdle and the book was 97.46% FLAT. Tail preservation is
  necessary and OHLCV-only identification is insufficient; do not lower the hurdle to manufacture
  frequency. Reopen only with genuinely new information (D-068).
- G017: Binance OI/mark/funding/intraday state did not supply that information. BASE stayed FLAT;
  sensors lost 5.48% geometric annual and had only 15.35% bootstrap probability of beating BASE.
  Same-venue participation is closed without subsets; reopening requires external venue data (D-069).
- G018: Coinbase spot leadership improved like-for-like sign (+1.01% versus −0.22% geometric), but
  six trades, 2/6 windows and bootstrap P(delta>0)=64.8% are not usable economy. Cross-venue daily
  confirmation is weak information, not an alpha engine; no feature subsets (D-070).
- Listing lifecycle was genuinely under-tested as alpha: the 90d age gate was recovered to reproduce
  L035 and improved established-universe quality, but it also excluded price discovery by design.
  G019 tested it separately: early/discovery long and short were destructive, and no online sleeve
  cleared the 10× utility/probability hurdles. The lifecycle route is closed, not merged into L035 (D-071).
- G020 tested the remaining directional OHLCV payoff with a causal three-state HMM and an uncapped
  high-beta regime book. Every state mapped to `FLAT` under the frozen 10× utility/probability rule.
  Forced controls were destructive: always-long −20.92%, always-short −69.93% and BTC60-sign
  −63.70% geometric annual growth. This closes the frozen G020 mapping, not DEVELOPMENT or every use
  of price/volume/sensors; portfolio contribution requires a correctly decomposed test (D-072/D-073).
- G021B is the first new-information component with material portfolio contribution: +11.76%
  annualized geometric over 127 days, 45 trades, +0.922% mean, +11.12pp marginal log growth and
  −0.033 active correlation. It is not promoted: first half <1, 2/5 windows, combined ES worse and
  aggressive mean +2.19% on only two trades (D-074).
- G022–G024 locate rather than rescue that edge. Systemic clusters had insufficient causal training
  density and stayed FLAT; intraday Coinbase participation selected zero OOS; beta-neutral pairs
  were negative while the unhedged control remained positive. Do not reopen these representations.
- G026 trained direct six-hour liquidation hazards on 149,064 hourly states. It produced 162 OOS
  signals at −0.657% mean and −28.0% geometric; OI/funding worsened the price-volume ablation. Direct
  forced flow is useful as observed event information, not predictably front-runnable here.

## Information not yet exploited materially

**Current gap.** Gradient boosting, calibrated state probability, first-passage distributions,
survival-style persistence, online allocation, hidden-state estimation and geometric-growth scoring
have all served as alpha engines. Direct forced orders finally supplied material new information,
but only six months exist historically and the archive is absent post-sello. G025A now accumulates
the merged UM/CM stream prospectively. The remaining high-value gap is participant-level information
that can distinguish exceptional post-liquidation responses—L2/queue, signed cross-venue aggression
or options positioning—not another estimator or subset on G021/G026.

Every component is judged on marginal portfolio contribution and full-distribution aggressive mean,
not standalone 10×. Preserve G021B while awaiting resolved forward evidence; continue DEVELOPMENT in
independent information domains.
