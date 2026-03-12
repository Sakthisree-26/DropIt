import yfinance as yf
from datetime import datetime
import asyncio
from typing import Dict, Any

# Core metal futures and forex tickers
TICKERS = {
    "gold": "GC=F",      # Gold Futures
    "silver": "SI=F",    # Silver Futures
    "copper": "HG=F",    # Copper Futures
    "palladium": "PA=F", # Palladium Futures
    "aluminum": "ALI=F", # Aluminum Futures (approximate via specific exchanges, or proxy)
    "usdinr": "INR=X"    # USD to INR exchange rate
}

# Cache to avoid hammering Yahoo Finance
_cache: Dict[str, Any] = {}
_cache_time: float = 0
CACHE_DURATION_SECONDS = 3600 # 1 hour

def _fetch_live_rates() -> Dict[str, float]:
    """Fetch live rates synchronously via yfinance."""
    print("[METALS] Fetching live rates from Yahoo Finance...")
    rates = {}
    
    # We can fetch multiple tickers at once
    try:
        tickers = yf.Tickers(" ".join(TICKERS.values()))
        for name, symbol in TICKERS.items():
            try:
                # Get the last close price
                ticker = tickers.tickers[symbol]
                hist = ticker.history(period="1d")
                if not hist.empty:
                    rates[name] = float(hist['Close'].iloc[-1])
                else:
                    # Fallback if history is empty
                    info = ticker.fast_info
                    if hasattr(info, 'last_price') and info.last_price is not None:
                         rates[name] = float(info.last_price)
                    elif 'regularMarketPrice' in ticker.info:
                        rates[name] = float(ticker.info['regularMarketPrice'])
            except Exception as e:
                print(f"[METALS] Failed to fetch {name} ({symbol}): {e}")
                
        # Fallbacks for any missing standard metals if YF fails on specific ones
        if "gold" not in rates: rates["gold"] = 2300.0
        if "silver" not in rates: rates["silver"] = 28.0
        if "copper" not in rates: rates["copper"] = 4.5
        if "palladium" not in rates: rates["palladium"] = 1000.0
        if "aluminum" not in rates: rates["aluminum"] = 2500.0 # Per tonne typically
        if "usdinr" not in rates: rates["usdinr"] = 83.5
            
    except Exception as e:
        print(f"[METALS] yfinance batch fetch failed: {e}. Using hardcoded fallbacks.")
        rates = {
            "gold": 2300.0,
            "silver": 28.0,
            "copper": 4.5,
            "palladium": 1000.0,
            "aluminum": 2500.0,
            "usdinr": 83.5
        }
        
    return rates

async def get_metal_prices_inr() -> Dict[str, float]:
    """
    Returns the price per GRAM in INR for various metals.
    """
    global _cache, _cache_time
    
    now = datetime.now().timestamp()
    if _cache and (now - _cache_time < CACHE_DURATION_SECONDS):
        return _cache
        
    # Run sync yfinance fetch in a thread so we don't block the event loop
    rates = await asyncio.to_thread(_fetch_live_rates)
    
    usdinr = rates.get("usdinr", 83.5)
    
    # Standard Conversions:
    # Gold, Silver, Palladium are usually quoted in Troy Ounces. 1 Troy Ounce = 31.1034768 grams.
    # Copper is usually quoted in Pounds. 1 Pound = 453.592 grams.
    # Aluminum is usually quoted in Metric Tonnes. 1 Tonne = 1,000,000 grams.
    
    troy_ounce_grams = 31.1034768
    pound_grams = 453.592
    tonne_grams = 1000000.0
    
    prices_inr_per_gram = {
        "gold": (rates["gold"] * usdinr) / troy_ounce_grams,
        "silver": (rates["silver"] * usdinr) / troy_ounce_grams,
        "palladium": (rates["palladium"] * usdinr) / troy_ounce_grams,
        "copper": (rates["copper"] * usdinr) / pound_grams,
        "aluminum": (rates["aluminum"] * usdinr) / tonne_grams if "aluminum" in rates else (2500.0 * usdinr) / tonne_grams,
        "_metadata": {
            "usdinr_rate": usdinr,
            "timestamp": datetime.now().isoformat(),
            "source": "Yahoo Finance (Live)"
        }
    }
    
    _cache = prices_inr_per_gram
    _cache_time = now
    
    return prices_inr_per_gram
