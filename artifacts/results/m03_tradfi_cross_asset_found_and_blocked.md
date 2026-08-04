# A 151-instrument cross-asset universe exists on the venue, and the seal blocks it

Date: 2026-08-02. Agent: Claude Code.
Data: public `exchangeInfo` and post-seal July 2026 klines only, read-only and
unauthenticated. **The sealed 2026H1 window was not touched.** No credentials, no
account, no orders.
Results `89f3dacc…` (screen), panel `6179a747…`.

## What exists

Binance USD-M runs a contract type this project had never looked at:
**`TRADIFI_PERPETUAL`**, 151 contracts, same venue, same USDT settlement, same
margin engine as the crypto book.

| Class | Count | Examples |
| --- | --- | --- |
| COMMODITY | 8 | XAUUSDT, XAGUSDT, XPTUSDT, XPDUSDT, COPPERUSDT, NATGASUSDT, CLUSDT, BZUSDT |
| EQUITY (US) | 131 | AAPL, NVDA, TSLA, MSFT, AMZN, GOOGL, META, SPY, QQQ, JPM, BRKB |
| HK_EQUITY | 7 | TENCENTUSDT, HK0700USDT, POPMARTUSDT |
| KR_EQUITY | 3 | SAMSUNGUSDT, SKHYNIXUSDT, HYUNDAIUSDT |
| PREMARKET | 2 | ANTHROPICUSDT, OPENAIUSDT |

An earlier filter on `contractType == "PERPETUAL"` hid all of it, which is why the
first pass reported only two non-crypto contracts.

This matters because cross-asset momentum carries decades of *published*
out-of-sample evidence rather than anything mined from this panel, so it does not
consume multiple-testing budget the way the ninety-configuration signal screen did.
It is also precisely the uncorrelated diversification Lineage-023 sought inside
crypto and failed to find.

## Both cheap screens pass

Measured from post-seal July 2026 alone, because either result could have killed
the thesis with no gate needed.

**Liquidity.** The candidate needs a $1,250 leg at $100k and $12,500 at $1m. With a
2% participation cap a day must print about fifty times the leg.

| Class | Median daily $ volume | Tradeable at $1m |
| --- | --- | --- |
| COMMODITY | **$117,725,235** | **8 / 8** |
| KR_EQUITY | **$123,543,774** | **3 / 3** |
| CRYPTO | $2,101,853 | 497 / 530 |
| EQUITY | $1,951,420 | 92 / 130 |
| HK_EQUITY | $2,469,641 | 5 / 6 |

Commodities and Korean equities are **more liquid than the median crypto
perpetual**. US equities are comparable to crypto.

**Diversification**, correlation of daily returns against the equal-weighted crypto
factor:

| Class | Median rho | Share \|rho\| > 0.5 |
| --- | --- | --- |
| CRYPTO | 0.528 | 54.3% |
| KR_EQUITY | 0.532 | 100% |
| COMMODITY | 0.423 | 25.0% |
| **EQUITY (130)** | **0.298** | **15.8%** |
| **PREMARKET** | **0.172** | 0.0% |

US equities diversify materially — 0.298 against crypto's own 0.528. Commodities
are moderate. Korean equities do not diversify, on three names.

Stated limit: thirty-one days of a single month. Liquidity is reliable at that
length; correlation is indicative and month-specific. If July 2026 was broadly
risk-on, every correlation is inflated, which would make the equity figure a
conservative read rather than an optimistic one.

## The blocker, and why it is a human decision

Every one of these instruments was onboarded between **2025-12-11 and 2026-06-22**.
Usable history outside the sealed window is **one pre-seal month for XAUUSDT alone,
plus one post-seal month for all of them**. A momentum study needs at least a year.

So the cross-asset line is blocked by the 2026H1 seal until roughly mid-2027 — and
the seal exists to protect a clean holdout for Lineage-021 whose **measured gate
power is 13.6–13.7%** on a candidate worth about **6% annual** once drawdown is
sized honestly.

The narrow request that would unblock it: authorize acquiring 2026-01-01 to
2026-07-01 for **`TRADIFI_PERPETUAL` instruments only**. The freeze's `symbols`
array enumerates forty crypto names explicitly; none of these 151 is among them, so
no sealed file would be opened.

**The argument against, stated honestly rather than buried.** Studying 2026H1 in any
form teaches the macro regime of that window, and the correlation just measured —
equities at 0.298 with the crypto factor — means TradFi returns in 2026H1 carry
*some* information about crypto behaviour in 2026H1. Not much, but not zero.
`CLAUDE.md` resolves doubt toward keeping a holdout closed, and this is doubt.

**My recommendation, as advice.** The sharper question is not whether to carve out
TradFi. It is whether the 2026H1 crypto holdout is worth preserving at all. At
13.6% power it cannot discriminate between a real candidate and a dead one, so what
it currently protects is close to nothing, while its only active effect is blocking
the most promising direction found in this project. If that holdout is retired
deliberately, the conflict dissolves and both lines open. If it is kept, the
cross-asset line waits for calendar time and the forward prediction log keeps
accruing in the meantime.

Either way this is not a decision to take unilaterally: the seal is a
human-authorised boundary and widening what may be acquired inside its window is a
human call. Nothing inside it has been touched.
