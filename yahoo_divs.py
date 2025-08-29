import requests
import time
import json
import os
import random
import sys
from datetime import datetime, date
from ics import Calendar, Event

HOLDINGS_FILE = "holdings.json"
CONFIG_FILE = "config.json"
CACHE_FILE = "div_cache.json"

DEFAULT_CONFIG = {
    "min_delay_seconds": 0.1,
    "max_delay_seconds": 0.5,
    "rate_limit_start_delay": 5,
    "rate_limit_increment": 5,
    "max_retries": 5,
    "cache_ttl_hours": 24,
    "min_dividend_year": datetime.now().year
}

def write_default_config():
    with open(CONFIG_FILE, "w") as f:
        json.dump(DEFAULT_CONFIG, f, indent=4)
    print("Default config.json created with standard parameters.")

def load_config():
    if not os.path.exists(CONFIG_FILE):
        print("Config file '{}' not found. Creating with defaults.".format(CONFIG_FILE))
        write_default_config()
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE, "r") as f:
            cfg = json.load(f)
        merged = DEFAULT_CONFIG.copy()
        merged.update(cfg)
        print("Config file '{}' loaded successfully.".format(CONFIG_FILE))
        return merged
    except (json.JSONDecodeError, ValueError):
        print("Config file '{}' is corrupted. Recreating with defaults.".format(CONFIG_FILE))
        write_default_config()
        return DEFAULT_CONFIG

def load_holdings():
    if not os.path.exists(HOLDINGS_FILE):
        print("Error: '{}' not found.".format(HOLDINGS_FILE))
        sys.exit(1)
    try:
        with open(HOLDINGS_FILE, "r") as f:
            holdings = json.load(f)
    except (json.JSONDecodeError, ValueError):
        print("Error: '{}' is empty or corrupted.".format(HOLDINGS_FILE))
        sys.exit(1)
    if not isinstance(holdings, list) or not all("ticker" in h and "shares" in h for h in holdings):
        print("Error: '{}' format invalid.".format(HOLDINGS_FILE))
        sys.exit(1)
    return [(h["ticker"], h["shares"]) for h in holdings]

def safe_get(url, cfg):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/127.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }
    delay = cfg["rate_limit_start_delay"]
    for _ in range(cfg["max_retries"]):
        r = requests.get(url, headers=headers)
        if r.status_code == 429:
            print("Rate limit hit. Waiting {} seconds before retry...".format(delay))
            time.sleep(delay)
            delay += cfg["rate_limit_increment"]
            continue
        r.raise_for_status()
        return r
    raise Exception("Failed to fetch {} after {} retries".format(url, cfg["max_retries"]))

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                raw = json.load(f)
        except (json.JSONDecodeError, ValueError):
            print("Cache file is empty or corrupted, starting fresh.")
            return {}
        for ticker in raw:
            raw[ticker]["dividends"] = [
                (amt, datetime.strptime(dt_str, "%Y-%m-%d").date())
                for amt, dt_str in raw[ticker]["dividends"]
            ]
        return raw
    return {}

def save_cache(cache):
    serializable = {}
    for ticker in cache:
        serializable[ticker] = {
            "fetched": cache[ticker]["fetched"],
            "dividends": [
                (amt, dt_obj.strftime("%Y-%m-%d") if isinstance(dt_obj, date) else dt_obj)
                for amt, dt_obj in cache[ticker]["dividends"]
            ]
        }
    with open(CACHE_FILE, "w") as f:
        json.dump(serializable, f)

def fetch_all_dividends(ticker, cfg):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&events=div&range=max"
    r = safe_get(url, cfg)
    data = r.json()
    events = data.get("chart", {}).get("result", [])[0].get("events", {})
    dividends = events.get("dividends", {})
    if not dividends:
        return []
    result = []
    for div in dividends.values():
        amount = div.get("amount")
        pay_date = datetime.fromtimestamp(div.get("date")).date()
        if pay_date.year >= cfg["min_dividend_year"]:
            result.append((amount, pay_date))
    return sorted(result, key=lambda x: x[1])

def main():
    cfg = load_config()
    holdings = load_holdings()
    cache = load_cache()
    now = datetime.now()
    cal = Calendar()
    missing_tickers = []

    for ticker, shares in holdings:
        if ticker in cache:
            last_fetch = datetime.fromisoformat(cache[ticker]["fetched"])
            if (now - last_fetch).total_seconds() < cfg["cache_ttl_hours"] * 3600:
                print("Using cached data for {}".format(ticker))
                divs = cache[ticker]["dividends"]
            else:
                print("Refreshing data for {}".format(ticker))
                delay = random.uniform(cfg["min_delay_seconds"], cfg["max_delay_seconds"])
                print("Waiting {:.2f} seconds...".format(delay))
                time.sleep(delay)
                divs = fetch_all_dividends(ticker, cfg)
                cache[ticker] = {"fetched": now.isoformat(), "dividends": divs}
        else:
            print("Fetching data for {}".format(ticker))
            delay = random.uniform(cfg["min_delay_seconds"], cfg["max_delay_seconds"])
            print("Waiting {:.2f} seconds...".format(delay))
            time.sleep(delay)
            divs = fetch_all_dividends(ticker, cfg)
            cache[ticker] = {"fetched": now.isoformat(), "dividends": divs}

        if not divs:
            print("No dividend data found for {}".format(ticker))
            missing_tickers.append(ticker)
            continue
        else:
            print("Found {} dividend record(s) for {}".format(len(divs), ticker))

        for per_share, pay_date in divs:
            total_amount = per_share * shares
            e = Event()
            e.name = "{} Dividend Payment".format(ticker)
            e.begin = pay_date.strftime("%Y-%m-%d")
            e.description = "Payment: ${:.2f} AUD ({} x ${:.2f})".format(
                total_amount, shares, per_share
            )
            cal.events.add(e)

    save_cache(cache)
    with open("yahoo_dividends.ics", "w") as f:
        f.writelines(cal)

    print("All past and future dividends written to yahoo_dividends.ics")
    if missing_tickers:
        print("\nTickers with no dividend data returned:")
        for t in missing_tickers:
            print(" - {}".format(t))

if __name__ == "__main__":
    main()