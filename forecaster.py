import numpy as np

_model = None
_model_loaded = False


def load_model():
    global _model, _model_loaded
    if _model_loaded:
        return

    try:
        import timesfm
        _model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(
            "google/timesfm-2.5-200m-pytorch"
        )
        _model_loaded = True
        print("TimesFM model loaded successfully")
    except Exception as e:
        print(f"Failed to load TimesFM model: {e}")
        print("Forecaster will run in fallback mode (simple trend extrapolation)")
        _model = None
        _model_loaded = True


def forecast_prices(prices: list[float], horizon: int) -> dict:
    if not prices or len(prices) < 3:
        return _empty_forecast(horizon)

    if _model is not None:
        return _timesfm_forecast(prices, horizon)
    return _fallback_forecast(prices, horizon)


def _timesfm_forecast(prices: list[float], horizon: int) -> dict:
    try:
        forecast_input = [np.array(prices, dtype=np.float32)]

        point_forecast, quantile_forecast = _model.forecast(
            forecast_input,
            freq=[0],
            horizon=horizon,
        )

        points = [round(float(p), 2) for p in point_forecast[0][:horizon]]

        quantiles = {}
        if quantile_forecast is not None and len(quantile_forecast) > 0:
            qf = quantile_forecast[0][:horizon]
            if qf.ndim == 2 and qf.shape[1] >= 3:
                quantiles["low"] = [round(float(v), 2) for v in qf[:, 0]]
                quantiles["mid"] = [round(float(v), 2) for v in qf[:, qf.shape[1] // 2]]
                quantiles["high"] = [round(float(v), 2) for v in qf[:, -1]]

        if not quantiles:
            std = np.std(prices[-12:]) if len(prices) >= 12 else np.std(prices)
            quantiles = {
                "low": [round(p - 1.5 * std, 2) for p in points],
                "mid": points,
                "high": [round(p + 1.5 * std, 2) for p in points],
            }

        return _build_result(prices, points, quantiles, horizon)

    except Exception as e:
        print(f"TimesFM forecast failed: {e}, falling back")
        return _fallback_forecast(prices, horizon)


def _fallback_forecast(prices: list[float], horizon: int) -> dict:
    recent = prices[-6:] if len(prices) >= 6 else prices
    avg_change = np.mean(np.diff(recent))
    std = np.std(prices[-12:]) if len(prices) >= 12 else np.std(prices)

    last_price = prices[-1]
    points = []
    for i in range(1, horizon + 1):
        predicted = last_price + avg_change * i
        points.append(round(float(predicted), 2))

    quantiles = {
        "low": [round(p - 1.5 * std * np.sqrt(i + 1), 2) for i, p in enumerate(points)],
        "mid": points,
        "high": [round(p + 1.5 * std * np.sqrt(i + 1), 2) for i, p in enumerate(points)],
    }

    return _build_result(prices, points, quantiles, horizon)


def _build_result(prices: list[float], points: list[float], quantiles: dict, horizon: int) -> dict:
    current = prices[-1]
    final_forecast = points[-1]

    pct_change = ((final_forecast - current) / current) * 100

    if pct_change > 3:
        trend = "up"
    elif pct_change < -3:
        trend = "down"
    else:
        trend = "flat"

    avg_width = np.mean([
        (h - l) / m * 100 if m != 0 else 0
        for h, l, m in zip(quantiles["high"], quantiles["low"], quantiles["mid"])
    ])

    if avg_width < 10:
        confidence = "high"
    elif avg_width < 25:
        confidence = "moderate"
    else:
        confidence = "low"

    return {
        "point_forecast": points,
        "quantiles": quantiles,
        "trend_direction": trend,
        "pct_change": round(pct_change, 2),
        "confidence": confidence,
        "avg_band_width_pct": round(float(avg_width), 2),
        "model_used": "timesfm" if _model is not None else "fallback",
    }


def _empty_forecast(horizon: int) -> dict:
    return {
        "point_forecast": [],
        "quantiles": {"low": [], "mid": [], "high": []},
        "trend_direction": "unknown",
        "pct_change": 0,
        "confidence": "none",
        "avg_band_width_pct": 0,
        "model_used": "none",
    }
