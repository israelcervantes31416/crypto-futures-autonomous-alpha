# M03 checkpoint — Lineage-008 diversified trend NO_PASS

Date: 2026-08-01
Status: `NO_PASS_LINEAGE_CLOSED`

Lineage-008 tested one predeclared weekly 20/60/120-day time-series trend ensemble
on ten linear perps, using 2021 only as warmup and scoring 2022–2024. The loader
enforced source hashes and ignored every timestamp from 2025 onward.

Baseline gained $10,551.79 and adverse costs retained $4,324.90, but the apparent
profit was economically unusable: first half -$11,481.71, Sharpe 0.137, PF 1.023,
drawdown 52.77%, only 4/12 positive quarters and leave-best-year -$1,070.80.
Funding cost $6,580; funding-zero increased PnL to $17,131 but did not repair the
negative first half. A one-day delay gained overall yet also lost its first half.
The exact candidate failed 7 immutable floors and was closed without horizon,
weight or cost search.

Result SHA-256:
`e4fd6b4d9658e58f2fe7f9275d305fd46523d12d0949c5182d055693ee83a342`.
