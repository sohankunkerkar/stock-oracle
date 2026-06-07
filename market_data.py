import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta


def get_market_data(ticker: str) -> dict:
    stock = yf.Ticker(ticker)
    result = {
        "ticker": ticker,
        "valid": False,
        "price_history": {},
        "current": {},
        "fundamentals": {},
        "analyst": {},
        "earnings": {},
        "insiders": {},
        "institutions": {},
        "major_holders": {},
        "news": [],
    }

    info = _get_info(stock)
    if not info:
        return result
    result["valid"] = True

    result["current"] = _get_current_snapshot(info)
    result["price_history"] = _get_price_history(stock)
    result["fundamentals"] = _get_fundamentals(info)
    result["analyst"] = _get_analyst_data(stock, info)
    result["earnings"] = _get_earnings(stock)
    result["insiders"] = _get_insider_data(stock)
    result["institutions"] = _get_institutional_data(stock)
    result["major_holders"] = _get_major_holders(stock)
    result["news"] = _get_news(stock)

    return result


def _get_info(stock: yf.Ticker) -> dict | None:
    try:
        info = stock.info
        if not info or info.get("regularMarketPrice") is None:
            return None
        return info
    except Exception:
        return None


def _get_current_snapshot(info: dict) -> dict:
    return {
        "name": info.get("longName", info.get("shortName", "Unknown")),
        "price": info.get("regularMarketPrice") or info.get("currentPrice"),
        "previous_close": info.get("previousClose"),
        "open": info.get("regularMarketOpen"),
        "day_high": info.get("dayHigh"),
        "day_low": info.get("dayLow"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        "volume": info.get("volume"),
        "avg_volume": info.get("averageVolume"),
        "market_cap": info.get("marketCap"),
        "currency": info.get("currency", "USD"),
    }


def _get_price_history(stock: yf.Ticker) -> dict:
    try:
        end = datetime.now()
        start = end - timedelta(days=730)
        hist = stock.history(start=start, end=end, interval="1mo")
        if hist.empty:
            return {"dates": [], "prices": []}
        dates = [d.strftime("%Y-%m-%d") for d in hist.index]
        prices = [round(float(p), 2) for p in hist["Close"]]
        return {"dates": dates, "prices": prices}
    except Exception:
        return {"dates": [], "prices": []}


def _get_fundamentals(info: dict) -> dict:
    return {
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "peg_ratio": info.get("pegRatio"),
        "price_to_book": info.get("priceToBook"),
        "revenue": info.get("totalRevenue"),
        "revenue_growth": info.get("revenueGrowth"),
        "gross_margins": info.get("grossMargins"),
        "operating_margins": info.get("operatingMargins"),
        "profit_margins": info.get("profitMargins"),
        "eps_trailing": info.get("trailingEps"),
        "eps_forward": info.get("forwardEps"),
        "debt_to_equity": info.get("debtToEquity"),
        "return_on_equity": info.get("returnOnEquity"),
        "free_cash_flow": info.get("freeCashflow"),
        "dividend_yield": info.get("dividendYield"),
        "beta": info.get("beta"),
    }


def _get_analyst_data(stock: yf.Ticker, info: dict) -> dict:
    result = {
        "target_low": info.get("targetLowPrice"),
        "target_mean": info.get("targetMeanPrice"),
        "target_median": info.get("targetMedianPrice"),
        "target_high": info.get("targetHighPrice"),
        "recommendation": info.get("recommendationKey"),
        "num_analysts": info.get("numberOfAnalystOpinions"),
        "recommendations_summary": [],
    }

    try:
        rec = stock.recommendations
        if rec is not None and not rec.empty:
            recent = rec.tail(10)
            result["recommendations_summary"] = [
                {
                    "firm": str(row.get("Firm", "")),
                    "grade": str(row.get("To Grade", row.get("toGrade", ""))),
                    "action": str(row.get("Action", row.get("action", ""))),
                }
                for _, row in recent.iterrows()
            ]
    except Exception:
        pass

    return result


def _get_earnings(stock: yf.Ticker) -> dict:
    result = {
        "next_date": None,
        "estimates": [],
    }

    try:
        dates = stock.earnings_dates
        if dates is not None and not dates.empty:
            future = dates[dates.index >= pd.Timestamp.now(tz="UTC")]
            if not future.empty:
                result["next_date"] = future.index[0].strftime("%Y-%m-%d")
            recent = dates.head(4)
            result["estimates"] = [
                {
                    "date": d.strftime("%Y-%m-%d"),
                    "eps_estimate": _safe_float(row.get("EPS Estimate")),
                    "eps_actual": _safe_float(row.get("Reported EPS")),
                    "surprise_pct": _safe_float(row.get("Surprise(%)")),
                }
                for d, row in recent.iterrows()
            ]
    except Exception:
        pass

    return result


def _get_insider_data(stock: yf.Ticker) -> dict:
    result = {
        "transactions": [],
        "net_direction": "unknown",
    }

    try:
        txns = stock.insider_transactions
        if txns is not None and not txns.empty:
            recent = txns.head(10)
            buys = 0
            sells = 0
            for _, row in recent.iterrows():
                txn_type = str(row.get("Transaction", row.get("Text", ""))).lower()
                shares = _safe_float(row.get("Shares"))
                if "purchase" in txn_type or "buy" in txn_type:
                    buys += 1
                elif "sale" in txn_type or "sell" in txn_type:
                    sells += 1
                result["transactions"].append({
                    "insider": str(row.get("Insider", row.get("Name", "Unknown"))),
                    "relation": str(row.get("Relationship", row.get("Position", ""))),
                    "type": txn_type,
                    "shares": shares,
                    "date": str(row.get("Start Date", row.get("Date", ""))),
                })

            if buys > sells:
                result["net_direction"] = "net_buying"
            elif sells > buys:
                result["net_direction"] = "net_selling"
            else:
                result["net_direction"] = "neutral"
    except Exception:
        pass

    return result


def _get_institutional_data(stock: yf.Ticker) -> dict:
    result = {"holders": []}

    try:
        holders = stock.institutional_holders
        if holders is not None and not holders.empty:
            for _, row in holders.head(10).iterrows():
                result["holders"].append({
                    "holder": str(row.get("Holder", "")),
                    "shares": _safe_float(row.get("Shares")),
                    "pct_held": _safe_float(row.get("% Out", row.get("pctHeld"))),
                    "value": _safe_float(row.get("Value")),
                })
    except Exception:
        pass

    return result


def _get_major_holders(stock: yf.Ticker) -> dict:
    result = {"breakdown": {}}

    try:
        mh = stock.major_holders
        if mh is not None and not mh.empty:
            for _, row in mh.iterrows():
                label = str(row.iloc[-1]) if len(row) > 1 else ""
                value = row.iloc[0]
                if "insider" in label.lower():
                    result["breakdown"]["insiders_pct"] = _safe_float(value)
                elif "institution" in label.lower() and "float" not in label.lower():
                    result["breakdown"]["institutions_pct"] = _safe_float(value)
                elif "float" in label.lower():
                    result["breakdown"]["institutions_float_pct"] = _safe_float(value)
    except Exception:
        pass

    return result


def _get_news(stock: yf.Ticker) -> list:
    try:
        news = stock.news
        if not news:
            return []
        items = []
        for article in news[:8]:
            content = article.get("content", article)
            items.append({
                "title": content.get("title", article.get("title", "")),
                "link": content.get("canonicalUrl", {}).get("url", "")
                    if isinstance(content.get("canonicalUrl"), dict)
                    else article.get("link", ""),
                "publisher": content.get("provider", {}).get("displayName", "")
                    if isinstance(content.get("provider"), dict)
                    else article.get("publisher", ""),
                "published": content.get("pubDate", article.get("providerPublishTime", "")),
            })
        return items
    except Exception:
        return []


def _safe_float(val) -> float | None:
    if val is None:
        return None
    try:
        import math
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 4)
    except (ValueError, TypeError):
        return None
