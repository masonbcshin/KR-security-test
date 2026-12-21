# US equity strategy research — isolated track

Research-only extension to KR Security Strategy Tournament. No brokerage/credentials, live orders, servers, account configuration, or existing Korean strategy files are used or changed. The branch is intentionally separate from main and the domestic research branches.

## Question & frozen comparison

Does any candidate deliver a meaningful benefit over SPY long-hold after trading cost and illustrative Korean taxes? The default is no implementation of active trading unless evidence justifies the complexity. We revisit known historical data; **this is not preregistered out-of-sample evidence**.

- 2000-02–2026-11: real SPY and QQQ, 50:50, 70:30, 80:20, and half-core 8/10/12-month SPY trend overlay.
- 2006-01–2026-11: common trading history plus GLD, IEF, TLT, VTV; fixed allocation, annual/quarterly/5 percentage point monthly band, 50% SPY core + positive 6/12 month ranked diversifier sleeve. Starts after dot-com crash; does not establish survivability in that episode.
- 2018-01–2026-11: actual SPY, QQQ, SPMO, QUAL, MTUM, factor mixes, and half-core trend overlay; short history, shared growth-stock exposures. SPMO had some earlier zero-volume flat-price data; no trade simulation before 2018.
- The distinct 1996–2025 S&P historical index work was hypothetical prior to launch: preserve summarized findings separately, never splice a pre-launch index into a real ETF tax backtest. Academic factors and Dow historical direct-stock results are also archived only as compact research summaries.
- Fee sensitivity: 0.05%, 0.30%, 0.60% each side, KRW 10m vs 100m, alternative no annual deduction. 5/10/15-year annual-start rolling, market subperiods, paired circular 12-month blocks (10,000 simulated 120-month paths, seed 20261221; skip shorter history). Bootstrap uses observed pre-tax USD joint portfolio returns, not forecasts, and omits renewed initial/final fees for each resampled block; does not preserve all serial dependencies. Report CAGR edge, maximum drawdown improvement and relative downside; overlapping windows are not independent.
- Descriptive screening: after-tax KRW CAGR edge ≥ 0.5 percentage points and no worse daily MDD; alternatively CAGR edge ≥ -0.5 points and MDD improvement ≥ 10 points, with better MDD in ≥70% of available 10-year windows. These are research thresholds chosen now on already-known historical data, not approval gates. Require independent forward validation and comparable regime coverage before claiming a strategy is robust.

## Execution

From research/us_equity/:

    python -m pip install -r requirements.txt
    python -m unittest -v
    python fetch_data.py --data /tmp/us-equity-data
    python run.py --data /tmp/us-equity-data --output /tmp/us-equity-results

End date locked to 2026-11-30, inclusive. To avoid redistributing source historical price data, the repo contains code and aggregate results only. The fetcher uses Yahoo Finance via yfinance (noncommercial/personal research, subject to provider terms; no bulk data committed) and FRED DEXKOUS; errors, missing or stale observations fail the run rather than silently substituting future data. Upstream corrections/change of provider can change results. The GitHub Action branch-specific push trigger runs tests and a fresh re-computation; only results and summary are uploaded as artifacts. An old snapshot can be replayed if the investigator has the privately retained compact inputs (symbol_*.json and fx_*.json); raw data remains outside Git.

## Model assumptions and known limits

- Previous closed month signals, first regular session open, fractional shares, split-adjusted raw prices, actual dividend events credited at ex-date (approximation). BIL after availability, USD cash earns zero beforehand. No look-ahead at open; fixed band uses observable open valuation as a fill approximation. Quotes, execution slippage, round lots, withholding on BIL and other distributions, FX spreads, real tax lots and settlement-date rates differ in practice.
- USD-to-KRW proxy: daily FRED observation (NY noon, prior value for missing FX days). 22% annual net realized gains and 2.5m KRW deduction; 15% dividend withholding. Historical law applied uniformly, next May paid from portfolio, final sale included for terminal CAGR; MDD on invested daily NAV after incurred tax liability, not hypothetical liquidation. No actual taxpayer other accounts or financial income aggregation. Neither tax nor forecast advice.
- No proof of future performance, transaction feasibility or operational readiness. Investable ETF data and historical hypothetical index/academic data have separate result categories.
- Tax references: Korean Investment & Securities overseas investment tax guide https://securities.koreainvestment.com/main/bond/research/_static/TF03ca030100.jsp ; NTS https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=8800&mi=12274 ; US-Korea treaty https://www.irs.gov/pub/irs-trty/korea.pdf.
- Historical factor-index sources: S&P DJI 2026 Style Matters, December 2023 and December 2025 dashboards; https://www.spglobal.com/spdji/en/indices/dividends-factors/sp-500-momentum-index/ . Pre-launch values are hypothetical. S&P announced a constituent weighting cap methodology change May 2026.
- French data: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/det_6_port_form_sz_pr_12_2.html ; historical academic mirror in prior research through March 2018. Not a proxy for exact SPMO.
