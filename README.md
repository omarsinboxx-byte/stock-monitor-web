# Stock Monitor (web)

Big-text watchlist: ticker, price, change, volume, 3-month average volume, plus a Gold & Silver tab.

- **Lists:** `tickers.txt` is the Main list. Every file in `lists/` becomes another list (file name = list name).
- **Prices:** `update.py` runs on GitHub every ~10 minutes on weekdays during US market hours and writes `data.json`.
- **Manual refresh:** Actions tab -> "Update quotes" -> Run workflow.
