from datetime import datetime


def analyze(market_data: dict, forecast: dict, horizon: int) -> dict:
    signals = _score_signals(market_data, forecast)
    total_score = sum(s["score"] for s in signals)

    if total_score > 4:
        recommendation = "Strong Buy"
        color = "#16a34a"
    elif total_score > 1:
        recommendation = "Buy"
        color = "#22c55e"
    elif total_score >= -1:
        recommendation = "Hold"
        color = "#eab308"
    elif total_score >= -4:
        recommendation = "Sell"
        color = "#ef4444"
    else:
        recommendation = "Strong Sell"
        color = "#dc2626"

    report = _generate_report(market_data, forecast, signals, recommendation, total_score, horizon)

    return {
        "recommendation": recommendation,
        "color": color,
        "total_score": total_score,
        "max_possible_score": 14,
        "signals": signals,
        "report": report,
    }


def _score_signals(market_data: dict, forecast: dict) -> list:
    signals = []

    signals.append(_score_forecast_trend(forecast, market_data))
    signals.append(_score_forecast_confidence(forecast))
    signals.append(_score_analyst_consensus(market_data))
    signals.append(_score_price_vs_target(market_data))
    signals.append(_score_insider_activity(market_data))
    signals.append(_score_revenue_growth(market_data))
    signals.append(_score_earnings_trend(market_data))

    return signals


def _score_forecast_trend(forecast: dict, market_data: dict) -> dict:
    pct = forecast.get("pct_change", 0)
    trend = forecast.get("trend_direction", "unknown")

    if pct > 10:
        score = 2
        detail = f"TimesFM predicts +{pct}% — strong upward trend"
    elif pct > 3:
        score = 1
        detail = f"TimesFM predicts +{pct}% — moderate upside"
    elif pct > -3:
        score = 0
        detail = f"TimesFM predicts {pct:+}% — roughly flat"
    elif pct > -10:
        score = -1
        detail = f"TimesFM predicts {pct}% — moderate downside"
    else:
        score = -2
        detail = f"TimesFM predicts {pct}% — significant downside"

    return {"name": "AI Forecast Trend", "score": score, "detail": detail, "icon": "chart_up" if score > 0 else "chart_down" if score < 0 else "chart_flat"}


def _score_forecast_confidence(forecast: dict) -> dict:
    confidence = forecast.get("confidence", "none")
    width = forecast.get("avg_band_width_pct", 0)

    if confidence == "high":
        score = 1
        detail = f"Forecast confidence is high (band width {width}%) — model is fairly certain"
    elif confidence == "moderate":
        score = 0
        detail = f"Forecast confidence is moderate (band width {width}%) — typical uncertainty"
    else:
        score = -1
        detail = f"Forecast confidence is low (band width {width}%) — wide uncertainty range"

    return {"name": "Forecast Confidence", "score": score, "detail": detail, "icon": "confidence"}


def _score_analyst_consensus(market_data: dict) -> dict:
    rec = market_data.get("analyst", {}).get("recommendation", "")
    num = market_data.get("analyst", {}).get("num_analysts", 0)

    if not rec:
        return {"name": "Analyst Consensus", "score": 0, "detail": "No analyst data available", "icon": "analyst"}

    rec_lower = rec.lower()
    if rec_lower in ("strong_buy", "strongbuy"):
        score = 2
        detail = f"Analysts rate Strong Buy ({num} analysts)"
    elif rec_lower in ("buy", "outperform", "overweight"):
        score = 1
        detail = f"Analysts rate Buy ({num} analysts)"
    elif rec_lower in ("hold", "neutral", "equal-weight", "sector perform"):
        score = 0
        detail = f"Analysts rate Hold ({num} analysts)"
    elif rec_lower in ("underperform", "underweight"):
        score = -1
        detail = f"Analysts rate Underperform ({num} analysts)"
    elif rec_lower in ("sell", "strong_sell"):
        score = -2
        detail = f"Analysts rate Sell ({num} analysts)"
    else:
        score = 0
        detail = f"Analyst consensus: {rec} ({num} analysts)"

    return {"name": "Analyst Consensus", "score": score, "detail": detail, "icon": "analyst"}


def _score_price_vs_target(market_data: dict) -> dict:
    price = market_data.get("current", {}).get("price")
    target = market_data.get("analyst", {}).get("target_mean")

    if not price or not target:
        return {"name": "Price vs Target", "score": 0, "detail": "No price target available", "icon": "target"}

    upside_pct = ((target - price) / price) * 100

    if upside_pct > 20:
        score = 2
        detail = f"Price ${price:.2f} is {upside_pct:.0f}% below analyst target ${target:.2f} — significant upside"
    elif upside_pct > 5:
        score = 1
        detail = f"Price ${price:.2f} is {upside_pct:.0f}% below analyst target ${target:.2f} — moderate upside"
    elif upside_pct > -5:
        score = 0
        detail = f"Price ${price:.2f} is near analyst target ${target:.2f} — fairly valued"
    elif upside_pct > -15:
        score = -1
        detail = f"Price ${price:.2f} is {abs(upside_pct):.0f}% above analyst target ${target:.2f} — stretched"
    else:
        score = -2
        detail = f"Price ${price:.2f} is {abs(upside_pct):.0f}% above analyst target ${target:.2f} — significantly overvalued"

    return {"name": "Price vs Target", "score": score, "detail": detail, "icon": "target"}


def _score_insider_activity(market_data: dict) -> dict:
    direction = market_data.get("insiders", {}).get("net_direction", "unknown")
    txns = market_data.get("insiders", {}).get("transactions", [])

    if direction == "unknown" or not txns:
        return {"name": "Insider Activity", "score": 0, "detail": "No recent insider transaction data", "icon": "insider"}

    if direction == "net_buying":
        score = 1
        detail = f"Insiders are net buyers ({len(txns)} recent transactions) — bullish signal"
    elif direction == "net_selling":
        score = -1
        detail = f"Insiders are net sellers ({len(txns)} recent transactions) — bearish signal"
    else:
        score = 0
        detail = f"Insider activity is neutral ({len(txns)} recent transactions)"

    return {"name": "Insider Activity", "score": score, "detail": detail, "icon": "insider"}


def _score_revenue_growth(market_data: dict) -> dict:
    growth = market_data.get("fundamentals", {}).get("revenue_growth")

    if growth is None:
        return {"name": "Revenue Growth", "score": 0, "detail": "No revenue growth data available", "icon": "revenue"}

    growth_pct = growth * 100

    if growth_pct > 25:
        score = 2
        detail = f"Revenue growth is {growth_pct:.1f}% YoY — exceptional growth"
    elif growth_pct > 5:
        score = 1
        detail = f"Revenue growth is {growth_pct:.1f}% YoY — healthy growth"
    elif growth_pct > -5:
        score = 0
        detail = f"Revenue growth is {growth_pct:.1f}% YoY — roughly flat"
    elif growth_pct > -15:
        score = -1
        detail = f"Revenue growth is {growth_pct:.1f}% YoY — declining"
    else:
        score = -2
        detail = f"Revenue growth is {growth_pct:.1f}% YoY — significant decline"

    return {"name": "Revenue Growth", "score": score, "detail": detail, "icon": "revenue"}


def _score_earnings_trend(market_data: dict) -> dict:
    estimates = market_data.get("earnings", {}).get("estimates", [])

    if not estimates:
        return {"name": "Earnings Trend", "score": 0, "detail": "No earnings data available", "icon": "earnings"}

    beats = 0
    misses = 0
    for est in estimates:
        surprise = est.get("surprise_pct")
        if surprise is not None:
            if surprise > 0:
                beats += 1
            elif surprise < 0:
                misses += 1

    if beats > misses and beats >= 2:
        score = 1
        detail = f"Company beat earnings {beats}/{beats + misses} recent quarters — positive trend"
    elif misses > beats and misses >= 2:
        score = -1
        detail = f"Company missed earnings {misses}/{beats + misses} recent quarters — negative trend"
    else:
        score = 0
        detail = f"Mixed earnings results ({beats} beats, {misses} misses in recent quarters)"

    return {"name": "Earnings Trend", "score": score, "detail": detail, "icon": "earnings"}


def _generate_report(market_data: dict, forecast: dict, signals: list, recommendation: str, total_score: int, horizon: int) -> str:
    name = market_data.get("current", {}).get("name", market_data.get("ticker", "Unknown"))
    price = market_data.get("current", {}).get("price", 0)
    currency = market_data.get("current", {}).get("currency", "USD")

    sections = []

    # Summary
    trend_signal = next((s for s in signals if s["name"] == "AI Forecast Trend"), {})
    sections.append(f"## Summary\n\n**{recommendation}** — {name} scores {total_score}/14 on our composite analysis. {trend_signal.get('detail', '')}")

    # TimesFM Forecast
    points = forecast.get("point_forecast", [])
    quantiles = forecast.get("quantiles", {})
    model = forecast.get("model_used", "unknown")

    if points:
        forecast_lines = []
        for i, p in enumerate(points):
            month_label = f"Month {i + 1}"
            low = quantiles.get("low", [None] * len(points))[i]
            high = quantiles.get("high", [None] * len(points))[i]
            if low is not None and high is not None:
                forecast_lines.append(f"  - {month_label}: **{currency} {p:,.2f}** (range: {currency} {low:,.2f} — {currency} {high:,.2f})")
            else:
                forecast_lines.append(f"  - {month_label}: **{currency} {p:,.2f}**")

        conf = forecast.get("confidence", "unknown")
        pct = forecast.get("pct_change", 0)
        sections.append(
            f"## AI Forecast ({model.upper()})\n\n"
            f"Based on the historical price pattern, the model projects a **{pct:+.1f}%** move over {horizon} months "
            f"with **{conf}** confidence:\n\n" + "\n".join(forecast_lines)
        )

    # Analyst Consensus
    analyst = market_data.get("analyst", {})
    if analyst.get("target_mean"):
        upside = ((analyst["target_mean"] - price) / price) * 100 if price else 0
        sections.append(
            f"## Analyst Consensus\n\n"
            f"Wall Street consensus: **{analyst.get('recommendation', 'N/A').replace('_', ' ').title()}** "
            f"({analyst.get('num_analysts', '?')} analysts)\n\n"
            f"  - Target Low: {currency} {analyst.get('target_low', 0):,.2f}\n"
            f"  - Target Mean: {currency} {analyst['target_mean']:,.2f} ({upside:+.1f}% from current)\n"
            f"  - Target High: {currency} {analyst.get('target_high', 0):,.2f}"
        )

        recs = analyst.get("recommendations_summary", [])
        if recs:
            recent_lines = [f"  - {r['firm']}: {r['grade']} ({r['action']})" for r in recs[:5] if r.get("firm")]
            if recent_lines:
                sections[-1] += "\n\nRecent analyst actions:\n\n" + "\n".join(recent_lines)

    # Fundamentals
    fund = market_data.get("fundamentals", {})
    fund_lines = []
    if fund.get("pe_ratio") is not None:
        fund_lines.append(f"  - P/E (trailing): {fund['pe_ratio']:.1f}")
    if fund.get("forward_pe") is not None:
        fund_lines.append(f"  - P/E (forward): {fund['forward_pe']:.1f}")
    if fund.get("revenue") is not None:
        rev_b = fund["revenue"] / 1e9
        fund_lines.append(f"  - Revenue: {currency} {rev_b:.2f}B")
    if fund.get("revenue_growth") is not None:
        fund_lines.append(f"  - Revenue Growth: {fund['revenue_growth'] * 100:.1f}%")
    if fund.get("profit_margins") is not None:
        fund_lines.append(f"  - Profit Margin: {fund['profit_margins'] * 100:.1f}%")
    if fund.get("debt_to_equity") is not None:
        fund_lines.append(f"  - Debt/Equity: {fund['debt_to_equity']:.1f}")
    if fund.get("beta") is not None:
        fund_lines.append(f"  - Beta: {fund['beta']:.2f}")

    if fund_lines:
        sections.append("## Fundamentals\n\n" + "\n".join(fund_lines))

    # Insider & Institutional
    insiders = market_data.get("insiders", {})
    institutions = market_data.get("institutions", {})

    insider_section = "## Insider & Institutional Activity\n\n"
    if insiders.get("net_direction") and insiders["net_direction"] != "unknown":
        insider_section += f"Insider activity: **{insiders['net_direction'].replace('_', ' ').title()}**\n\n"
        for txn in insiders.get("transactions", [])[:3]:
            insider_section += f"  - {txn.get('insider', 'Unknown')}: {txn.get('type', 'unknown')} ({txn.get('shares', 'N/A')} shares)\n"
    else:
        insider_section += "No recent insider transaction data available.\n"

    holders = institutions.get("holders", [])
    if holders:
        insider_section += "\nTop institutional holders:\n\n"
        for h in holders[:5]:
            pct = h.get("pct_held")
            pct_str = f" ({pct * 100:.1f}%)" if pct and pct < 1 else ""
            insider_section += f"  - {h.get('holder', 'Unknown')}{pct_str}\n"

    sections.append(insider_section)

    # Earnings
    earnings = market_data.get("earnings", {})
    if earnings.get("next_date"):
        earn_section = f"## Upcoming Earnings\n\nNext earnings date: **{earnings['next_date']}**\n\n"
        for est in earnings.get("estimates", [])[:4]:
            surprise = est.get("surprise_pct")
            surprise_str = f" (surprise: {surprise:+.1f}%)" if surprise is not None else ""
            earn_section += f"  - {est.get('date', '?')}: EPS est {est.get('eps_estimate', 'N/A')} → actual {est.get('eps_actual', 'N/A')}{surprise_str}\n"
        sections.append(earn_section)

    # News
    news = market_data.get("news", [])
    if news:
        news_lines = [f"  - [{n.get('title', 'Untitled')}]({n.get('link', '#')}) — {n.get('publisher', '')}" for n in news[:5]]
        sections.append("## Recent News\n\n" + "\n".join(news_lines))

    # Risks
    risks = _identify_risks(market_data, forecast)
    if risks:
        sections.append("## Key Risks\n\n" + "\n".join(f"  - {r}" for r in risks))

    # Verdict
    if points:
        final_price = points[-1]
        low_end = quantiles.get("low", [0])[-1] if quantiles.get("low") else 0
        high_end = quantiles.get("high", [0])[-1] if quantiles.get("high") else 0
        sections.append(
            f"## Verdict\n\n"
            f"**{recommendation}** at {currency} {price:,.2f}. "
            f"Our {horizon}-month AI forecast range is {currency} {low_end:,.2f} — {currency} {high_end:,.2f} "
            f"(base case {currency} {final_price:,.2f}). "
            f"Combined with market data signals, this stock scores {total_score}/14 on our composite scale.\n\n"
            f"*This analysis combines AI-based price pattern forecasting with fundamental and market data. "
            f"It is not financial advice. Always do your own research and consider your risk tolerance.*"
        )

    return "\n\n".join(sections)


def _identify_risks(market_data: dict, forecast: dict) -> list:
    risks = []

    conf = forecast.get("confidence", "")
    if conf == "low":
        risks.append("High forecast uncertainty — the price pattern is volatile and difficult to predict")

    fund = market_data.get("fundamentals", {})
    pe = fund.get("pe_ratio")
    if pe is not None and pe > 50:
        risks.append(f"Elevated valuation (P/E: {pe:.1f}) — priced for perfection, any miss could cause a sharp pullback")
    if pe is not None and pe < 0:
        risks.append("Company is currently unprofitable (negative P/E)")

    dte = fund.get("debt_to_equity")
    if dte is not None and dte > 200:
        risks.append(f"High debt load (D/E: {dte:.0f}) — vulnerable to rising interest rates")

    beta = fund.get("beta")
    if beta is not None and beta > 1.5:
        risks.append(f"High beta ({beta:.2f}) — stock moves significantly more than the market")

    insiders = market_data.get("insiders", {})
    if insiders.get("net_direction") == "net_selling":
        risks.append("Insiders are net sellers — those with the most knowledge are reducing exposure")

    current = market_data.get("current", {})
    high52 = current.get("fifty_two_week_high")
    price = current.get("price")
    if high52 and price:
        pct_from_high = ((high52 - price) / high52) * 100
        if pct_from_high > 30:
            risks.append(f"Stock is {pct_from_high:.0f}% below 52-week high — could indicate a broken trend")
        if pct_from_high < 5:
            risks.append("Trading near 52-week high — limited upside before resistance, potential for profit-taking")

    return risks
