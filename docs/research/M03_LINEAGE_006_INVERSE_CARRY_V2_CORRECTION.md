# M03 Lineage-006 — v2 funding-collateral correction

The first replay preserved every funding payment as settlement coin. That made
the coin appreciate or depreciate after receipt and introduced a growing long
beta that was not explicit in the lineage contract. It produced a nominal pass,
but is not eligible for promotion.

The exact v1 result is preserved as
`artifacts/results/m03_lineage_006_inverse_carry_v1_retained_funding_coin.json`
with SHA-256
`d77bc4a730135b6e50225a9858e1c6b9ea191b0b8b4708a49f0a909297e1d38e`.
Its external ledger remains at the path recorded inside it with SHA-256
`f7ac3fc48d0d1ee3bb0480e5bc15689d344e8bfbcf9afe67086afb27bd815e33`.

## Corrected contract fixed before v2

- Universe, dates, manifests, inverse notional, pass floors and margin grid stay
  unchanged.
- Value each inverse funding cash flow in USD at its event-day mark and remove it
  from settlement-coin exposure. Algebraically, `(N / mark) * rate` coins are
  worth `N * rate` USD at that mark.
- Charge 25 bps of absolute funding cash flow for baseline sweeping/conversion
  and 50 bps adverse. These deliberately conservative costs were chosen before
  v2 and will not be retuned.
- Do not accumulate funding coin inside the mark-to-market component.
- The structural margin screen remains conservative: positive funding is not
  available as collateral; negative funding debits are charged.

This correction tests pure inverse carry rather than a carry-plus-beta strategy.
V1 is diagnostic only; v2 becomes authoritative if implementation invariants,
ledger reconciliation and the unchanged predeclared economic/risk floors pass.
