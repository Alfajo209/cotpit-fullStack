# Bugs fixed in the quote feature

| # | Ticket | Side (client / server / contract) | Cause in the code | Fix | Test that proves it |
|---|---|---|---|---|---|
| 1 | T1: Every quote on the page says Validation failed | contract (`buildQuoteUrl` in `static/quote.js`) | TODO | TODO | `T1: buildQuoteUrl uses the names in the API contract` in `tests/quote.test.js` |
| 2 | T2: The total shows ₹NaN | contract (`quoteSummary` in `static/quote.js`) | TODO | TODO | `T2: quoteSummary shows the total from the API response` in `tests/quote.test.js` |
| 3 | T3: 6 PM on a weekday was charged the normal price | server (`is_peak` in `pricing.py`) | TODO | TODO | `test_t3_peak_price_starts_at_6_pm` in `tests/test_app.py` |
| 4 | T4: Nobody can book the 9 PM slot | server (`check_slot` in `pricing.py`) | TODO | TODO | `test_t4_last_slot_of_the_day_can_be_booked` in `tests/test_app.py` |
| 5 | T5: GST shows ₹67 instead of ₹68 | server (`quote` in `pricing.py`) | TODO | TODO | `test_t5_gst_rounds_half_up` in `tests/test_app.py` |
| 6 | T6: After midnight the date box shows yesterday's date | client (`todayISO` in `static/quote.js`) | TODO | TODO | `T6: todayISO gives the date in India after midnight` in `tests/quote.test.js` |
