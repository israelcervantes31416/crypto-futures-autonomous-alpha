# M03 checkpoint — Binance Demo Portfolio Margin

Date: 2026-08-01
Status: `DEMO_PREFLIGHT_COMPLETE_LINEAR_CARRY_CLOSED`

## Evidence

- The authorized external Demo credential file was read only in process memory;
  no value, signature, signed URL, raw account response, balance or position was
  serialized or printed.
- One public server-time GET plus ten allowlisted signed GET calls used only
  `demo-fapi.binance.com` and `demo-api.binance.com`; orders, transfers, changes,
  production endpoints and persistent processes were zero.
- Signed USD-M account/configuration/multi-assets/commission calls returned
  semantic JSON. Demo observations: tier 0, BTCUSDT maker 2 bps, taker 4 bps,
  Multi-Assets false.
- Four signed Portfolio Margin calls returned non-JSON `ok`, exactly like an
  impossible `/papi` negative control. Demo collateral rate returned HTTP 404.
  Therefore Demo does not expose a usable Portfolio Margin account surface.
- Redacted evidence SHA-256:
  `2e1404c6fccb70925d5c19283a240b8ec8b4e3ce594a1038317aac2e063acaee`.
- TEST and CONFIRMATION remain `SEALED_UNOPENED`;
  `independent_cross_agent_reproduction = PENDING`.

## Economic decision and opinion

I am closing the Portfolio-Margin rescue path for the current Lineage-005, not
requesting production access and not creating Lineage-010. Demo proved the
integration plumbing but not PM. More importantly, the seven-day carry's
+2.196% baseline/+1.919% adverse annualized return falls to about +1.07%/+0.94%
under the already required fully funded safety scaling. That residual is too
small to compensate venue, custody, stablecoin, ADL, outage and capital
opportunity risks, even before account-specific uncertainty.

The earlier gate overweighted the possibility that margin netting would rescue
an economically thin strategy. Better netting changes capital efficiency; it
does not create funding edge. A Demo fee tier is also not production evidence.

## Risks, opportunity and autonomous actions

- Hidden risk: an empty production read-only account still cannot demonstrate
  maintenance/netting under representative positions; doing that experimentally
  would need a separate state-changing authorization.
- Opportunity: the tested HMAC/time/parser layer is reusable for a future
  economically stronger candidate without exposing secrets.
- Improvement made: a negative endpoint control prevents a false Portfolio
  Margin PASS from Binance's `/papi` catchall `ok` behavior.
- Actions: implemented the fail-closed preflight, added secret-safety fixtures,
  executed it once, preserved a redacted artifact and closed the current carry
  rescue decision without touching production or sealed data.

## Exact missing production evidence

A future reconsideration would require Portfolio Margin eligibility/mode,
collateral tiers/haircuts, leverage brackets, production commissions and a
valid maintenance/netting model for the intended spot/UM portfolio. The minimum
credential would be IP-restricted, `USER_DATA` only, with `TRADE` and withdrawals
disabled, and a GET endpoint allowlist. It would decide whether a new, already
economically compelling carry design is account-operable. It is not requested
now because it cannot make the present low-return route attractive.

## Next priority

Do not mine Portfolio Margin or retune consumed periods. The next DEVELOPMENT
cycle should start from a prospective, public, non-carry mechanism or a new
venue/data source with a predeclared economic hurdle; only build a new lineage
after that data contract is clean. No human authorization is currently required
for that public DEVELOPMENT work.
