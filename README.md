---
title: Stock Oracle
emoji: 📈
colorFrom: indigo
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# Stock Oracle

AI-powered stock analysis tool that combines **TimesFM** (Google's time-series foundation model) with comprehensive market data from Yahoo Finance to generate forecasts and Buy/Hold/Sell recommendations.

## What It Does

Type any stock ticker, pick a forecast horizon, and get:

- **AI Price Forecast** with confidence bands (powered by TimesFM 2.5)
- **Interactive Chart** showing historical prices + forecast + uncertainty range
- **Signal Scorecard** scoring 7 independent signals from -2 to +2
- **Complete Market Data** — fundamentals, analyst targets, insider trades, institutional holders
- **Written Analysis Report** with a Buy/Hold/Sell verdict

## Quick Start

```bash
git clone https://github.com/sohankunkerkar/stock-oracle.git
cd stock-oracle
pip install -r requirements.txt
python3 app.py
```

Open **http://localhost:8000** in your browser.

First run downloads the TimesFM model (~800MB). After that, startup takes ~5 seconds.

## How It Works

```
Browser (you)
    │
    └── POST /analyze {ticker: "BE", horizon: 3}
            │
            ├── yfinance    → prices, fundamentals, analysts, insiders, news
            ├── TimesFM     → point forecast + quantile confidence bands
            └── Analyzer    → scores 7 signals → Buy/Hold/Sell + written report
            │
            └── JSON → rendered with Plotly.js chart + Tailwind UI
```

## Signal Scoring

| Signal | What It Measures | Range |
|---|---|---|
| AI Forecast Trend | TimesFM predicted direction | -2 to +2 |
| Forecast Confidence | Width of prediction bands | -1 to +1 |
| Analyst Consensus | Wall Street buy/hold/sell | -2 to +2 |
| Price vs Target | Current price vs analyst target | -2 to +2 |
| Insider Activity | Net insider buying or selling | -1 to +1 |
| Revenue Growth | Year-over-year revenue change | -2 to +2 |
| Earnings Trend | Recent earnings beats/misses | -1 to +1 |

**Total score mapping:** Strong Buy (>+4), Buy (+2 to +4), Hold (-1 to +1), Sell (-4 to -1), Strong Sell (<-4)

## Requirements

- Python 3.10+
- ~4 GB RAM (for TimesFM model)
- GPU optional (CPU works, just slower)

## Tech Stack

- **Backend:** FastAPI
- **Forecasting:** TimesFM 2.5 (200M parameters, PyTorch)
- **Market Data:** yfinance (free, no API key needed)
- **Charts:** Plotly.js
- **UI:** Tailwind CSS

## Disclaimer

This tool is for educational and research purposes only. It is not financial advice. Always do your own research and consider your risk tolerance before making investment decisions.
