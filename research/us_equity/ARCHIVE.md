# Prior research archive (aggregate metrics only)

## Phases 1–2: long-run ETF screening
2000-02 to 2026-11, USD before tax; transaction cost 0.30% each side; original Phase 2 run (values differ slightly from current engine because terminal sale/dividend reinvestment conventions changed).

| Candidate | CAGR | MDD |
|---|---:|---:|
| SPY | 8.24% | -55.19% |
| QQQ | 8.40% | -82.96% |
| Fixed SPY 60 / short cash 40 | 5.55% | -36.87% |
| 8/10/12m trend ensemble | 7.42% | -23.52% |
| Half core + half trend | 8.00% | -33.85% |
| Sector relative momentum | 7.18% | -43.18% |

## Phase 3: direct stock screening
Point-in-time-like Dow constituent source (community repository), not official complete membership. 41 historical tickers, 80,745 price rows, 552 of 2,718 trading dates not exactly 30 members. Missing holdings priced at prior mark with 5/20/100% haircut scenarios. This is not evidence against all US individual-stock strategies. 2018–2025-08-22 USD pre-tax, dividends via adjusted price, 0.30% each side.

| Candidate | CAGR | MDD |
|---|---:|---:|
| SPY | 13.88% | -33.72% |
| QQQ | 19.17% | -35.12% |
| SPMO | 18.59% | -30.95% |
| DIA | 10.32% | -36.70% |
| DOW_EW_0.05 | 10.43% | -33.97% |
| MOM12_TOP10_Q_0.05 | 9.78% | -32.73% |
| MOM12_TOP10_M_0.05 | 7.99% | -33.30% |
| MOM12_TOP5_M_0.05 | 7.00% | -34.82% |
| MOM12_TREND_TOP10_M_0.05 | 5.13% | -30.25% |

Source: https://github.com/AndyLongest/HistoricalIndexPrices/tree/main/data/dow30

## Phase 4: historical official factor index scenarios
**Hypothetical before launch**, not actual ETF return or tax simulation. USD annual rebalancing, annual cost assumptions 0.10% market / 0.50% factors, 0.30% each trade side; 1996–2007 source returns rounded to whole percentage points; MDD uses calendar-year ends only and understates intrayear declines.

| Candidate | 1996–2025 CAGR | 2000–2025 CAGR | 1996–2025 annual-end MDD | 10y windows beat SP500 |
|---|---:|---:|---:|---:|
| SP500 | 10.23% | 7.95% | -37.80% | 0/21 |
| MOM | 12.00% | 7.90% | -52.28% | 15/21 |
| QUAL | 12.26% | 10.22% | -34.39% | 14/21 |
| SP500_MOM_50 | 11.21% | 8.00% | -45.13% | 15/21 |
| CORE_MOM_QUAL | 11.31% | 8.61% | -35.86% | 18/21 |

Source: S&P DJI https://www.spglobal.com/spdji/en/documents/commentary/market-commentary-style-matters.pdf (2026 Q1 exhibit 4), https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-sp-500-factor-2023-12.pdf and https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-sp-500-factor-2025-12.pdf (annual total-return tables). Yahoo ^SP500TR monthly as market proxy crosscheck. Raw data deliberately not redistributed.

## Independent academic factor portfolio sensitivity
1963-07–2018-03, CRSP vintage March 2018 academic portfolios; annual account-level rebalance, 0.50% factor annual drag, 0.10% market drag, 0.30% per trade; USD before tax, monthly-end MDD. Not the same universe or methodology as S&P factor indexes.

| Candidate | CAGR | monthly-end MDD |
|---|---:|---:|
| MARKET | 10.14% | -50.46% |
| MOM | 12.70% | -48.38% |
| OP | 10.78% | -48.26% |
| CORE_MOM | 11.47% | -49.40% |
| CORE_MOM_OP | 10.99% | -47.72% |

Source: Kenneth French data library definitions and archived public mirror https://github.com/jothamteo/PortfolioMgt. No underlying historical returns are committed.

## Decision
Long-horizon real ETF: no return screen passes in the 2000-start set; half-core trend passes descriptive defense screen. 2006-start diversification and 2018-start factor screens are shorter-history candidates only; no live trading recommendation or strategy selection. Use current run.py to reproduce actual-ETF comparisons; earlier academic/index and direct-stock archival methods documented here, not rerun by GitHub Action.
