import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from market_data import get_market_data
from forecaster import load_model, forecast_prices
from analyzer import analyze


@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, load_model)
    yield


app = FastAPI(title="Stock Oracle", lifespan=lifespan)
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


class AnalyzeRequest(BaseModel):
    ticker: str
    horizon_months: int = 3


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/analyze")
async def analyze_stock(req: AnalyzeRequest):
    ticker = req.ticker.strip().upper()
    horizon = max(1, min(12, req.horizon_months))

    loop = asyncio.get_event_loop()

    market = await loop.run_in_executor(None, get_market_data, ticker)

    if not market.get("valid"):
        return {"error": f"Could not find stock data for '{ticker}'. Check the ticker symbol."}

    prices = market.get("price_history", {}).get("prices", [])
    if len(prices) < 3:
        return {"error": f"Not enough price history for '{ticker}' to generate a forecast (need at least 3 months)."}

    forecast = await loop.run_in_executor(None, forecast_prices, prices, horizon)

    analysis = analyze(market, forecast, horizon)

    dates = market.get("price_history", {}).get("dates", [])
    last_date = dates[-1] if dates else "2026-01-01"

    from datetime import datetime
    from dateutil.relativedelta import relativedelta
    try:
        base = datetime.strptime(last_date, "%Y-%m-%d")
    except ValueError:
        base = datetime.now()

    forecast_dates = [(base + relativedelta(months=i + 1)).strftime("%Y-%m-%d") for i in range(horizon)]

    return {
        "ticker": ticker,
        "market_data": market,
        "forecast": forecast,
        "forecast_dates": forecast_dates,
        "analysis": analysis,
    }


if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
