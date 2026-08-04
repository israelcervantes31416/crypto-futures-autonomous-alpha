# M03 post-SELECTION autonomous DEVELOPMENT checkpoint

Status: `DEVELOPMENT_REPLAY_PASS_OPERATIONAL_MARGIN_HARDENING_FAIL`

## Decision

The authorized B10 VALIDATION SELECTION was consumed exactly once and lineage-002
was closed after `NO_PASS`. DEVELOPMENT then tested three structurally different
carry hypotheses without reading B10 VALIDATION again or opening TEST:

1. Lineage-003 cross-venue funding-difference persistence: closed `NO_PASS`.
2. Lineage-004 lagged absolute-funding persistence: closed because the
   time-permuted control reproduced 89.1% of the apparent result.
3. Lineage-005 unconditional long-spot/short-perpetual carry: economic replay
   passed, but isolated-margin hardening failed. The mechanism remains open; the
   isolated-margin architecture is rejected.

No candidate is frozen and no SELECTION, TEST, CONFIRMATION, credential, Binance
environment, order endpoint, persistent process, or capital is requested.

## Evidence

### Lineage-003 — cross-venue differential

- Generated Windows bytes SHA: `39958781bb12f0cdd4aa54fdfb7396fa7a11e1d63758697bc6a24643cf415804`;
  versioned LF content SHA: `ff8b0e4ddac7a987964fc894cbec6ee8b65a11ef0bd2aabc9172f82831ed9864`.
- 3/27 configurations positive; screen `false`.
- Best: +$1,052.39 net over five years, 0.659 Sharpe, 1.33% max drawdown.
- Only 1/5 years and 1/2 halves positive; 81.4% profitable-symbol share.
- Adverse costs: -$879.61; inversion: -$10,988.39; permutation: -$6,456.32.
- Decision: close without price/premium acquisition or parameter rescue.

### Lineage-004 — lagged absolute funding

- A provisional output (`de62dc5fdcbaf83676b52f18b5fb6195a097901f02600fd3d81d975440aa2a3b`)
  incorrectly reported pass because implementation omitted the predeclared
  permutation gate. It was superseded; its hash is disclosed rather than hidden.
- Corrected generated SHA: `71045f0a04ac8923d025963fb52719b2ab602dad80f92b98db58ec2934bd7a46`;
  versioned LF SHA: `3553176f013696d4fd4c0f61c3250a2c3cd69d729ffe83a3767d1b83d0977acd`;
  screen `false`.
- Best lagged rule: +$24,924.50 net; time permutation: +$22,211.54 (89.1%).
- Decision: close the timing/persistence lineage. The control revealed that
  unconditional carry, not forecast skill, deserved a separate test.

### Lineage-005 — unconditional cash-and-carry

- Public kline manifest SHA:
  `7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48`;
  20 spot/perpetual artifacts, 32,522 daily rows, no credential/order endpoint or
  sealed data. Dataset remains outside Git.
- The first replay (generated `56b3cf18203c9f81933bc1db630bba897d6eb7a76aebf6279fd33167776e648a`,
  versioned LF `84ddfddde4bad76a84f0c77f134dcb54bd154eef41d5a0e3c17bce88e8aa5780`)
  is provisional because its two legs used equal dollars rather than exact equal
  base quantity. It is preserved and superseded.
- Corrected delta-neutral v2 generated SHA:
  `ca3366486cfc3d687a54ff6fe5259821841ffa9db0becb52338c2e7464251003`;
  versioned LF SHA: `ba655c0d8ff20b19083f48f4152aad533ff37a932fc12f86de6c2436ab61ed24`.
- v2: +$17,257.19 net on $100,000 fixed reference capital; 3.50% annualized,
  3.28% equivalent CAGR, 6.219 daily Sharpe, 4.628 daily profit factor, 0.31%
  max drawdown; 5/5 years, 46/60 months, and both halves positive.
- Components: +$17,580.87 funding, +$36.33 price-basis PnL before $360 costs.
  Funding-zero ablation was -$323.67; funding inversion -$17,904.54. Leave-best
  symbol/month remained +$12,498.51/+15,110.83; max symbol share 27.6%.
- Adverse costs remained +$17,117.19. External reconciled ledger: 18,020 rows,
  SHA `6d3e97abfde31ed7a5653a4d982a95ae66f94726156048a8b62023e892acc6ab`.

### Margin hardening

- Generated SHA: `3ce69e7d39c73f218c7cc777d75259fcb6a51bfd37f84da8b1c592071948aec4`;
  versioned LF SHA: `988f1a18420d81893fe4fe690bf9ba0d6386bbfcc1a2bd6126caee93fa6e3aa4`.
- The predeclared rule chose the longest schedule among 7/28/90/365 days that
  kept maximum daily-high short-leg loss at or below 50% of reset margin. None
  qualified, although every schedule remained economically positive.
- Seven-day rebalance was best for risk but still reached 155.1% of margin during
  DOGE's 2022-10-25→29 move. Longer schedules reached 471.8%–678.4% on XRP/SOL.
- Decision: reject isolated-margin scheduled rebalancing. Do not rescue it by
  ignoring liquidation or assuming free/instant transfers.

## Opinion

Unconditional perpetual carry is the first post-SELECTION mechanism with evidence
I consider economically real: sign inversion destroys it, basis contributes
almost nothing, all five years are positive, concentration is moderate, and
adverse costs barely change the conclusion because turnover is low. It is not yet
a production candidate. The unlevered 3.5% annual return is modest, venue/account
risk is material, and the static hedge can be liquidated in isolated margin even
while its combined economic PnL is stable.

The best architecture is likely cross-product Portfolio Margin or an inverse
coin-margined contract, not increasingly frequent isolated-margin transfers.
Official Binance material documents unified margin and position netting across
Spot and Futures, but eligibility, collateral haircuts, maintenance margin, and
regional availability must be treated as variable runtime constraints rather
than assumptions.

## Criticism, hidden risks, and opportunities

- Daily funding notional uses the UTC open rather than event-time mark prices.
- Daily highs do not reconstruct exact joint spot/perpetual intraday paths.
- Bybit is DEVELOPMENT evidence for a Binance target; venue replication is still
  required without consuming B10 TEST.
- Portfolio Margin may be unavailable, require eligibility, change collateral
  ratios, or net the hedge less favorably than assumed.
- Ten simultaneous venue-held spot assets create custody, delisting, collateral,
  operational, and tail-correlation risk.
- Return on full unlevered capital may be too low after tax, outages, imperfect
  collateral recognition, and production monitoring costs.
- The opportunity is a zero-forecast, low-turnover system whose complexity is in
  collateral and execution rather than statistical prediction. That is simpler
  and more defensible than another mined price signal.

## Concrete improvements and autonomous actions

- Added public Bybit funding and kline acquisition with bounded dates, manifests,
  checksums, atomic output, and fail-closed credential/order/holdout controls.
- Added causal screens, negative controls, exact equal-base hedge quantities,
  component ledgers, adverse costs, basis ablation, and daily-high margin stress.
- Detected and disclosed two provisional-result defects before promotion: a
  missing permutation gate and dollar-notional instead of base-quantity hedge.
- Closed negative lineages without retuning, price-data escalation, or holdout use.
- Preserved raw/generated versus Git-normalized SELECTION hashes explicitly.
- Maintained `independent_cross_agent_reproduction = PENDING`.
- Closed 30/30 economic fixtures and 26/26 engine/data tests; compilation and
  whitespace validation passed.

## Next priority

Build a fail-closed offline account-risk contract for two alternatives:

1. Binance Portfolio Margin with explicit collateral haircuts, maintenance margin,
   spot/futures netting, eligibility, and margin-call thresholds sourced from
   official documentation; or
2. coin-margined inverse carry where the underlying collateral naturally offsets
   the short contract.

Then harden funding at event-time and require a new, human-authorized sealed
venue/time holdout before any SELECTION request. No human decision is strictly
required at this checkpoint; authorization becomes necessary only before sealed
data/SELECTION or any credential/environment access.
