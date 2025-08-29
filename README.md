# Yahoo Finance Dividend Calendar Generator

A Python utility for retrieving declared dividend events from public market data endpoints, calculating per-holding cash flows, and exporting an iCalendar (.ics) feed. It's designed for seamless integration with portfolio monitoring workflows and calendaring systems.

---

## Features

This tool provides automated data retrieval from Yahoo Finance's public JSON endpoints for any supported equity ticker. You can configure its operational parameters, including request delays, retry counts, and cache time-to-live, in `config.json`. The script automatically generates a default `config.json` if it's missing or corrupted.

It manages your portfolio through `holdings.json`, which contains ticker symbols and share counts. This file is excluded from version control to protect your sensitive data, and a template, `holdings.example.json`, is provided for easy setup. The script uses randomised inter-request delays and exponential back-off on `HTTP 429` responses to mitigate rate limiting. It also employs local caching in `div_cache.json` to reduce redundant API calls, with automatic recovery if the cache is corrupted. The tool filters dividend events before the configured minimum dividend year and includes operational logging that shows cache usage, the number of records found per ticker, and which tickers returned no data.

The final output is a standards-compliant `.ics` calendar file containing dividend payment events with calculated total cash flow per holding.

---

## File Structure

* `yahoo_divs.py`: The main application script.
* `config.json`: User-configurable operational parameters.
* `holdings.example.json`: A template for your portfolio.
* `.gitignore`: Excludes sensitive and generated files.
* `README.md`: This project documentation.
* `requirements.txt`: Python dependencies.

### Local-Only Files (Excluded from the Repository)

* `holdings.json`: Your user portfolio with tickers and share counts.
* `yahoo_dividends.ics`: The generated calendar file.
* `div_cache.json`: The local API response cache.

---

## Installation

1.  **Clone the repository:**
    `git clone https://github.com/<adrianv-code>/yahoo-dividend-calendar.git`
    `cd yahoo-dividend-calendar`

2.  **Install dependencies:**
    `pip install -r requirements.txt`

3.  **Copy and edit the holdings file:**
    `cp holdings.example.json holdings.json`

    Then, open `holdings.json` and add your portfolio's tickers and share counts. You may also adjust `config.json` as needed.

---

## Usage

Simply run the script with `python yahoo_divs.py`.

The script will load your configuration and holdings, retrieve dividend data from Yahoo Finance, apply its filters and caching, and generate `yahoo_dividends.ics` in your working directory.

---

## Configuration Parameters

* `min_delay_seconds`: Minimum random delay between requests.
* `max_delay_seconds`: Maximum random delay between requests.
* `rate_limit_start_delay`: Initial wait time after an `HTTP 429` response.
* `rate_limit_increment`: Additional wait time added after each retry.
* `max_retries`: Maximum number of retries per request.
* `cache_ttl_hours`: The cache's time-to-live in hours.
* `min_dividend_year`: The minimum year for included dividend events.

---

## Data Source

The script uses the Yahoo Finance public chart API with the `events=div` parameter.

---

## Output

`yahoo_dividends.ics` contains dividend payment events with the following details:

* **Event title:** `<TICKER> Dividend Payment`
* **Event date:** The payment date.
* **Description:** The total payment amount and a breakdown of its calculation.

---

## License

This project is released under the **Unlicense**. This is a public domain dedication, allowing you to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the software without restriction. No attribution is required. See the `LICENSE` file for the full text.