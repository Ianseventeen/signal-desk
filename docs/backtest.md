# Forecast backtest

Question: *Will the stock beat the NIFTY 50 over the next 20 trading days?*  
Data: yfinance, 10 years, 8 NSE stocks vs NIFTY 50. Walk-forward test years 2019–present, one sample every 20 trading days (non-overlapping), 776 test forecasts.  
Observed outperformance rate in the test set: 50.6%.

| Anchor model | Brier (lower is better) | Brier skill vs 50% | Log loss |
|---|---|---|---|
| naive ✅ selected | 0.2500 | +0.00% | 0.6931 |
| logistic | 0.2524 | -0.95% | 0.6980 |
| base_rate | 0.2534 | -1.36% | 0.7002 |

## Calibration of the selected model (naive)

| Predicted range | n | Avg predicted | Observed |
|---|---|---|---|
| 0.50-0.55 | 776 | 50.0% | 50.6% |

The AI judges' news-based adjustment cannot be backtested without look-ahead leakage (historical news is not available point-in-time), so it is capped at ±10pp and shrunk by half around this anchor.
