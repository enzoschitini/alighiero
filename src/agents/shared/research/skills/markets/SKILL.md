---
name: markets
metadata:
  title: Markets, companies and brands
  summary: Quotes, results, positioning and news
description: Use for requests about stock quotes, a company's results, a brand's positioning, market share or recent business news.
---

# Markets, companies and brands

## Plan the sub-questions
Pick only what the request needs: current price or quote; latest results (revenue, profit, guidance); strategy and positioning; recent news and events; competitors.

## Tell each web researcher
- Quotes: `topic="finance"`, then `read_page` on the quote page. A quote is only valid with the **exchange, the value, the currency and the date and time shown by the source**. Search results are pages, not live market data: say the value may be delayed.
- Results: the company's investor relations site or the regulator's filings first (`include_domains`), then financial press. Name the period of each number (quarter, year).
- News: `topic="news"` with `time_range` ("month" by default), and the date of each item.
- Brands: the brand's own site for positioning and prices; press and reviews as support.

## In the report
- Every number with its period, currency and source date.
- Keep "announced" apart from "delivered".
- Never recommend buying, selling or holding. No price targets of your own.
