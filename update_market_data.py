#!/usr/bin/env python3
"""
Local One-Step Daily Refresh Script for Daily Global Market Monitor.
Usage: python3 update_market_data.py
- Fetches latest Yahoo Finance daily + intraday data for all ETFs, indices, FX, commodities & US Treasury futures.
- Fetches latest FRED Credit Spreads (OAS), 10Y-2Y Curve & Breakeven Inflation via FRED CSV.
- Preserves any non-Yahoo sovereign cash yields already in daily_global_market_monitor.html.
- Updates daily_global_market_monitor.html in place (so you can double-click to open) AND writes market_data.json.
"""
import urllib.request, urllib.parse, json, datetime, calendar, concurrent.futures, re, os, sys

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
_pos_args = [a for a in sys.argv[1:] if not a.startswith("-")]
HTML_FILE = _pos_args[0] if _pos_args else "index.html"
ITEMS = [["^GSPC", "S&P 500 Index", "Indicators", "Equities", "level_pct"], ["^DJI", "Dow Jones Industrial Average", "Indicators", "Equities", "level_pct"], ["^NDX", "Nasdaq-100 Index", "Indicators", "Equities", "level_pct"], ["^RUT", "Russell 2000 Index", "Indicators", "Equities", "level_pct"], ["^STOXX", "STOXX Europe 600", "Indicators", "Equities", "level_pct"], ["^STOXX50E", "EURO STOXX 50", "Indicators", "Equities", "level_pct"], ["^FTSE", "FTSE 100 (UK)", "Indicators", "Equities", "level_pct"], ["^N225", "Nikkei 225 (Japan)", "Indicators", "Equities", "level_pct"], ["^HSI", "Hang Seng Index (HK)", "Indicators", "Equities", "level_pct"], ["^KS11", "KOSPI (South Korea)", "Indicators", "Equities", "level_pct"], ["^VIX", "CBOE VIX Index", "Indicators", "Volatility", "level_pts"], ["DX-Y.NYB", "US Dollar Index (DXY)", "Indicators", "FX", "level_pct"], ["EURUSD=X", "EUR / USD", "Indicators", "FX", "level_pct"], ["USDJPY=X", "USD / JPY", "Indicators", "FX", "level_pct"], ["GBPUSD=X", "GBP / USD", "Indicators", "FX", "level_pct"], ["KRW=X", "USD / KRW", "Indicators", "EM FX (Asia)", "level_pct"], ["SI=F", "Silver Futures", "Indicators", "Commodities", "level_pct"], ["BZ=F", "Brent Crude Futures", "Indicators", "Commodities", "level_pct"], ["NG=F", "Natural Gas Futures", "Indicators", "Commodities", "level_pct"], ["ZC=F", "Corn Futures", "Indicators", "Commodities", "level_pct"], ["ZW=F", "Wheat Futures", "Indicators", "Commodities", "level_pct"], ["GC=F", "Gold Futures", "Indicators", "Commodities", "level_pct"], ["CL=F", "WTI Crude Futures", "Indicators", "Commodities", "level_pct"], ["HG=F", "Copper Futures", "Indicators", "Commodities", "level_pct"], ["BTC-USD", "Bitcoin Spot (USD)", "Indicators", "Digital", "level_pct"], ["QQQE", "Direxion Nasdaq-100 Equal Wt", "US Equities", "Nasdaq Equal Weight", "etf"], ["EWI", "iShares MSCI Italy", "Global Equities", "Italy", "etf"], ["EWP", "iShares MSCI Spain", "Global Equities", "Spain", "etf"], ["VPL", "Vanguard FTSE Pacific", "Global Equities", "Asia-Pacific", "etf"], ["INDA", "iShares MSCI India", "Global Equities", "India", "etf"], ["ASHR", "Xtrackers Harvest CSI 300 China A", "Global Equities", "China A-Shares", "etf"], ["CNXT", "VanEck ChiNext ETF", "Global Equities", "China ChiNext", "etf"], ["MCHI", "iShares MSCI China", "Global Equities", "China", "etf"], ["IUSG", "iShares Core S&P US Growth", "US Equities", "Broad Growth", "etf"], ["IUSV", "iShares Core S&P US Value", "US Equities", "Broad Value", "etf"], ["VOO", "Vanguard S&P 500", "US Equities", "Large Cap Core", "etf"], ["QQQ", "Invesco QQQ (Nasdaq 100)", "US Equities", "Large Cap Tech", "etf"], ["RSP", "Invesco S&P 500 Equal Weight", "US Equities", "Equal Weight", "etf"], ["DIA", "SPDR Dow Jones Industrial", "US Equities", "Blue Chip", "etf"], ["IJH", "iShares Core S&P Mid-Cap", "US Equities", "Mid Cap Core", "etf"], ["IWM", "iShares Russell 2000", "US Equities", "Small Cap Core", "etf"], ["VUG", "Vanguard Growth", "US Equities", "Large Growth", "etf"], ["VTV", "Vanguard Value", "US Equities", "Large Value", "etf"], ["VOT", "Vanguard Mid-Cap Growth", "US Equities", "Mid Growth", "etf"], ["VOE", "Vanguard Mid-Cap Value", "US Equities", "Mid Value", "etf"], ["VBK", "Vanguard Small-Cap Growth", "US Equities", "Small Growth", "etf"], ["VBR", "Vanguard Small-Cap Value", "US Equities", "Small Value", "etf"], ["MTUM", "iShares MSCI USA Momentum", "US Equities", "Factor: Momentum", "etf"], ["SPHQ", "Invesco S&P 500 Quality", "US Equities", "Factor: Quality", "etf"], ["USMV", "iShares MSCI USA Min Vol", "US Equities", "Factor: Min Vol", "etf"], ["VIG", "Vanguard Dividend Appreciation", "US Equities", "Factor: Div Growth", "etf"], ["XLK", "Technology Select Sector", "US Sectors", "Tech", "etf"], ["SOXX", "iShares Semiconductor", "US Sectors", "Semiconductors", "etf"], ["SMH", "VanEck Semiconductor", "US Sectors", "Semiconductors", "etf"], ["XLC", "Comm Services Select Sector", "US Sectors", "Comm Services", "etf"], ["XLY", "Cons Discretionary Select", "US Sectors", "Cons Disc", "etf"], ["XLF", "Financial Select Sector", "US Sectors", "Financials", "etf"], ["XLV", "Health Care Select Sector", "US Sectors", "Health Care", "etf"], ["XLI", "Industrial Select Sector", "US Sectors", "Industrials", "etf"], ["XLE", "Energy Select Sector", "US Sectors", "Energy", "etf"], ["XLP", "Cons Staples Select Sector", "US Sectors", "Cons Staples", "etf"], ["XLU", "Utilities Select Sector", "US Sectors", "Utilities", "etf"], ["XLB", "Materials Select Sector", "US Sectors", "Materials", "etf"], ["XLRE", "Real Estate Select Sector", "US Sectors", "Real Estate", "etf"], ["VT", "Vanguard Total World Stock", "Global Equities", "Global All-Cap", "etf"], ["URTH", "iShares MSCI World (DM)", "Global Equities", "Developed World", "etf"], ["VXUS", "Vanguard Total Intl ex-US", "Global Equities", "Intl All-Cap", "etf"], ["VEA", "Vanguard FTSE Developed", "Global Equities", "Developed ex-US", "etf"], ["VSS", "Vanguard FTSE ex-US Small", "Global Equities", "Intl Small-Cap", "etf"], ["IEMG", "iShares Core MSCI EM", "Global Equities", "Emerging Markets", "etf"], ["EFG", "iShares MSCI EAFE Growth", "Global Equities", "DM ex-US Growth", "etf"], ["EFV", "iShares MSCI EAFE Value", "Global Equities", "DM ex-US Value", "etf"], ["IQLT", "iShares MSCI Intl Quality", "Global Equities", "Intl Quality", "etf"], ["VYMI", "Vanguard Intl High Div Yield", "Global Equities", "Intl High Div", "etf"], ["FEZ", "SPDR EURO STOXX 50", "Global Equities", "Eurozone", "etf"], ["VGK", "Vanguard FTSE Europe", "Global Equities", "Europe Broad", "etf"], ["EWU", "iShares MSCI United Kingdom", "Global Equities", "UK", "etf"], ["EWG", "iShares MSCI Germany", "Global Equities", "Germany", "etf"], ["EWQ", "iShares MSCI France", "Global Equities", "France", "etf"], ["EWL", "iShares MSCI Switzerland", "Global Equities", "Switzerland", "etf"], ["EWJ", "iShares MSCI Japan", "Global Equities", "Japan", "etf"], ["EWY", "iShares MSCI South Korea", "Global Equities", "South Korea", "etf"], ["EWT", "iShares MSCI Taiwan", "Global Equities", "Taiwan", "etf"], ["EWZ", "iShares MSCI Brazil", "Global Equities", "Brazil", "etf"], ["ILF", "iShares Latin America 40", "Global Equities", "LatAm", "etf"], ["SGOV", "iShares 0-3M Treasury", "Fixed Income", "Cash / T-Bills", "etf"], ["SHY", "iShares 1-3Y Treasury", "Fixed Income", "UST Short", "etf"], ["IEI", "iShares 3-7Y Treasury", "Fixed Income", "UST Belly", "etf"], ["IEF", "iShares 7-10Y Treasury", "Fixed Income", "UST Intermediate", "etf"], ["TLH", "iShares 10-20Y Treasury", "Fixed Income", "UST 10-20Y", "etf"], ["TLT", "iShares 20+Y Treasury", "Fixed Income", "UST Long", "etf"], ["SCHP", "Schwab U.S. TIPS", "Fixed Income", "Inflation-Linked", "etf"], ["VTIP", "Vanguard Short-Term TIPS", "Fixed Income", "Short TIPS", "etf"], ["AGGG.L", "iShares Global Agg Bond (Unhedged)", "Fixed Income", "Global Agg Unhedged", "etf"], ["AGGU.L", "iShares Global Agg Bond (USD Hedged)", "Fixed Income", "Global Agg Hedged", "etf"], ["AGG", "iShares Core U.S. Aggregate", "Fixed Income", "US Aggregate", "etf"], ["MBB", "iShares Agency MBS", "Fixed Income", "Securitized MBS", "etf"], ["LQDW", "iShares LQD Premium Income+", "Fixed Income", "IG BuyWrite / Income", "etf"], ["VTC", "Vanguard Total Corporate Bond", "Fixed Income", "IG Broad Corp", "etf"], ["VCSH", "Vanguard Short-Term Corp Bond", "Fixed Income", "IG Short (1-5Y)", "etf"], ["VCIT", "Vanguard Interm-Term Corp Bond", "Fixed Income", "IG Interm (5-10Y)", "etf"], ["VCLT", "Vanguard Long-Term Corp Bond", "Fixed Income", "IG Long (10+Y)", "etf"], ["LQD", "iShares iBoxx $ IG Corp", "Fixed Income", "IG Broad", "etf"], ["LQDH", "iShares Rate Hedged IG Corp", "Fixed Income", "IG Rate-Hedged", "etf"], ["FLOT", "iShares Floating Rate Bond", "Fixed Income", "IG Floating", "etf"], ["JAAA", "Janus Henderson AAA CLO", "Fixed Income", "CLO AAA", "etf"], ["JA", "Janus Henderson AA-A CLO", "Fixed Income", "CLO AA-A", "etf"], ["JBBB", "Janus Henderson B-BBB CLO", "Fixed Income", "CLO Mezz", "etf"], ["QLTA", "iShares Aaa - A Rated Corp Bond", "Fixed Income", "IG Rating: AAA-A", "etf"], ["LQDB", "iShares BBB Rated Corp Bond", "Fixed Income", "IG Rating: BBB", "etf"], ["HYBB", "iShares BB Rated Corp Bond", "Fixed Income", "HY Rating: BB", "etf"], ["XB", "BondBloxx B-Rated USD HY", "Fixed Income", "HY Rating: B", "etf"], ["XCCC", "BondBloxx CCC-Rated USD HY", "Fixed Income", "HY Rating: CCC", "etf"], ["HYG", "iShares iBoxx $ High Yield", "Fixed Income", "HY Broad", "etf"], ["USHY", "iShares Broad USD High Yield", "Fixed Income", "HY Broad USD", "etf"], ["HYGW", "iShares HY Corp Bond BuyWrite", "Fixed Income", "HY BuyWrite / Income", "etf"], ["SHYG", "iShares 0-5Y High Yield", "Fixed Income", "HY Short", "etf"], ["FALN", "iShares Fallen Angels USD", "Fixed Income", "HY Fallen Angels", "etf"], ["HYGH", "iShares Rate Hedged HY", "Fixed Income", "HY Rate-Hedged", "etf"], ["BKLN", "Invesco Senior Loan", "Fixed Income", "Leveraged Loans", "etf"], ["PFF", "iShares Preferred & Income", "Fixed Income", "Preferreds", "etf"], ["ICVT", "iShares Convertible Bond", "Fixed Income", "Convertibles", "etf"], ["BIZD", "VanEck BDC Income", "Fixed Income", "Private Credit / BDC", "etf"], ["BNDX", "Vanguard Total Intl Bond", "Fixed Income", "DM Agg Hedged", "etf"], ["EMB", "iShares J.P. Morgan USD EM", "Fixed Income", "EM Sovereign USD", "etf"], ["CEMB", "iShares J.P. Morgan EM Corp", "Fixed Income", "EM Corporate USD", "etf"], ["EMLC", "VanEck J.P. Morgan EM Local", "Fixed Income", "EM Local Ccy", "etf"], ["EMHY", "iShares J.P. Morgan EM HY", "Fixed Income", "EM High Yield", "etf"], ["PDBC", "Invesco Optimum Yield Commodity", "Commodities & Alts", "Optimum Yield K-1 Free", "etf"], ["COMT", "iShares GSCI Dynamic Roll Commodity", "Commodities & Alts", "GSCI Dynamic Roll", "etf"], ["HGER", "Harbor Commodity All-Weather", "Commodities & Alts", "All-Weather Quant", "etf"], ["BCI", "abrdn Bloomberg All Commodity", "Commodities & Alts", "Broad Commodity", "etf"], ["CERY", "SPDR Enhanced Roll Commodity", "Commodities & Alts", "Commodity Roll", "etf"], ["USO", "United States Oil Fund", "Commodities & Alts", "WTI Crude", "etf"], ["BNO", "United States Brent Oil Fund", "Commodities & Alts", "Brent Crude", "etf"], ["UNG", "United States Natural Gas", "Commodities & Alts", "Natural Gas", "etf"], ["GLDM", "SPDR Gold MiniShares", "Commodities & Alts", "Gold", "etf"], ["SIVR", "abrdn Physical Silver", "Commodities & Alts", "Silver", "etf"], ["REET", "iShares Global REIT", "Commodities & Alts", "Global Real Estate", "etf"], ["IBIT", "iShares Bitcoin Trust", "Commodities & Alts", "Digital Assets", "etf"], ["VXX", "iPath S&P 500 VIX ST Futures", "Commodities & Alts", "Volatility", "etf"], ["DE10Y", "Germany 10Y Bund Yield (BBk)", "Indicators", "Rates (%)", "yield_bps"], ["ZT=F", "US 2Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZF=F", "US 5Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZN=F", "US 10Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZB=F", "US 30Y T-Bond Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["US3M", "US 3M T-Bill Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["US2Y", "US 2Y Treasury Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["US5Y", "US 5Y Treasury Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["US10Y", "US 10Y Treasury Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["US30Y", "US 30Y Treasury Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["BAMLC0A1CAAA", "US AAA Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A2CAA", "US AA Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A3CA", "US Single-A Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A0CM", "US IG Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A4CBBB", "US BBB Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLEMCBPIOAS", "EM Corp Plus OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A1HYBB", "US BB High Yield OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A0HYM2", "US High Yield OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A2HYB", "US Single-B HY OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A3HYC", "US CCC & Lower HY OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["CNY=X", "USD / CNY", "Indicators", "FX", "fx"], ["USDCNH=X", "USD / CNH", "Indicators", "FX", "fx"], ["GOVT", "iShares U.S. Treasury Bond", "Fixed Income", "Treasuries & TIPS", "etf"], ["USIG", "iShares Broad USD IG Corp", "Fixed Income", "Investment Grade", "etf"]]
FRED_META = [{"id": "SOFR", "label": "Secured Overnight Financing Rate", "val": "4.17%", "chg": "+2bp (5D)", "asOf": "2026-12-17", "tone": "sub", "cur": 4.17, "min1y": 3.5, "max1y": 4.2, "med1y": 3.65, "ranges": {"YTD": {"min": 3.5, "max": 4.2, "med": 3.65, "pct": 96}, "1Y": {"min": 3.5, "max": 4.2, "med": 3.65, "pct": 96}, "3Y": {"min": 3.5, "max": 5.4, "med": 4.31, "pct": 35}, "5Y": {"min": 0.04, "max": 5.4, "med": 4.3, "pct": 77}}}, {"id": "DGS2", "label": "US 2Y Treasury Yield", "val": "4.81%", "chg": "+7bp (5D)", "asOf": "2026-12-18", "tone": "gain", "cur": 4.81, "min1y": 3.38, "max1y": 4.92, "med1y": 4.13, "ranges": {"YTD": {"min": 3.38, "max": 4.92, "med": 4.14, "pct": 93}, "1Y": {"min": 3.38, "max": 4.92, "med": 4.13, "pct": 93}, "3Y": {"min": 3.38, "max": 5.04, "med": 4.07, "pct": 86}, "5Y": {"min": 0.65, "max": 5.19, "med": 4.12, "pct": 92}}}, {"id": "DGS5", "label": "US 5Y Treasury Yield", "val": "4.82%", "chg": "+9bp (5D)", "asOf": "2026-12-18", "tone": "gain", "cur": 4.82, "min1y": 3.51, "max1y": 5.09, "med1y": 4.26, "ranges": {"YTD": {"min": 3.51, "max": 5.09, "med": 4.27, "pct": 83}, "1Y": {"min": 3.51, "max": 5.09, "med": 4.26, "pct": 83}, "3Y": {"min": 3.41, "max": 5.09, "med": 4.07, "pct": 84}, "5Y": {"min": 1.17, "max": 5.09, "med": 3.97, "pct": 93}}}, {"id": "DGS10", "label": "US 10Y Treasury Yield", "val": "4.98%", "chg": "+10bp (5D)", "asOf": "2026-12-18", "tone": "gain", "cur": 4.98, "min1y": 3.97, "max1y": 5.31, "med1y": 4.53, "ranges": {"YTD": {"min": 3.97, "max": 5.31, "med": 4.55, "pct": 75}, "1Y": {"min": 3.97, "max": 5.31, "med": 4.53, "pct": 75}, "3Y": {"min": 3.63, "max": 5.31, "med": 4.31, "pct": 81}, "5Y": {"min": 1.41, "max": 5.31, "med": 4.18, "pct": 92}}}, {"id": "DGS30", "label": "US 30Y Treasury Yield", "val": "5.37%", "chg": "+11bp (5D)", "asOf": "2026-12-18", "tone": "gain", "cur": 5.37, "min1y": 4.64, "max1y": 5.67, "med1y": 5.03, "ranges": {"YTD": {"min": 4.64, "max": 5.67, "med": 5.04, "pct": 71}, "1Y": {"min": 4.64, "max": 5.67, "med": 5.03, "pct": 71}, "3Y": {"min": 3.94, "max": 5.67, "med": 4.76, "pct": 83}, "5Y": {"min": 1.82, "max": 5.67, "med": 4.48, "pct": 92}}}, {"id": "T10YIE", "label": "10Y Breakeven", "val": "2.14%", "chg": "+5bp (5D)", "asOf": "2026-12-18", "tone": "sub", "cur": 2.14, "min1y": 2.07, "max1y": 2.5, "med1y": 2.32, "ranges": {"YTD": {"min": 2.07, "max": 2.5, "med": 2.32, "pct": 16}, "1Y": {"min": 2.07, "max": 2.5, "med": 2.32, "pct": 16}, "3Y": {"min": 2.02, "max": 2.5, "med": 2.31, "pct": 25}, "5Y": {"min": 2.02, "max": 3.02, "med": 2.32, "pct": 12}}}, {"id": "BAMLC0A0CM", "label": "US IG Corp OAS", "val": "99 bps", "chg": "+2bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 99, "min1y": 73, "max1y": 103, "med1y": 80, "pct1y": 87, "ranges": {"YTD": {"min": 73, "max": 103, "med": 80, "pct": 87}, "1Y": {"min": 73, "max": 103, "med": 80, "pct": 87}, "3Y": {"min": 73, "max": 121, "med": 84, "pct": 54}, "5Y": {"min": 73, "max": 121, "med": 84, "pct": 54}}}, {"id": "BAMLH0A0HYM2", "label": "US High Yield OAS", "val": "371 bps", "chg": "-5bp (5D)", "asOf": "2026-12-17", "tone": "warn", "cur": 371, "min1y": 260, "max1y": 391, "med1y": 284, "pct1y": 85, "ranges": {"YTD": {"min": 260, "max": 391, "med": 284, "pct": 85}, "1Y": {"min": 260, "max": 391, "med": 284, "pct": 85}, "3Y": {"min": 259, "max": 461, "med": 302, "pct": 55}, "5Y": {"min": 259, "max": 461, "med": 302, "pct": 55}}}, {"id": "BAMLC0A1CAAA", "label": "US AAA Corp OAS", "val": "48 bps", "chg": "0bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 48, "min1y": 31, "max1y": 51, "med1y": 39, "pct1y": 85, "ranges": {"YTD": {"min": 31, "max": 51, "med": 39, "pct": 85}, "1Y": {"min": 31, "max": 51, "med": 39, "pct": 85}, "3Y": {"min": 27, "max": 59, "med": 37, "pct": 66}, "5Y": {"min": 27, "max": 59, "med": 37, "pct": 66}}}, {"id": "BAMLC0A2CAA", "label": "US AA Corp OAS", "val": "70 bps", "chg": "+1bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 70, "min1y": 44, "max1y": 74, "med1y": 54, "pct1y": 87, "ranges": {"YTD": {"min": 44, "max": 74, "med": 55, "pct": 87}, "1Y": {"min": 44, "max": 74, "med": 54, "pct": 87}, "3Y": {"min": 41, "max": 74, "med": 50, "pct": 88}, "5Y": {"min": 41, "max": 74, "med": 50, "pct": 88}}}, {"id": "BAMLC0A3CA", "label": "US Single-A OAS", "val": "82 bps", "chg": "+2bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 82, "min1y": 59, "max1y": 86, "med1y": 67, "pct1y": 85, "ranges": {"YTD": {"min": 59, "max": 86, "med": 67, "pct": 85}, "1Y": {"min": 59, "max": 86, "med": 67, "pct": 85}, "3Y": {"min": 59, "max": 102, "med": 70, "pct": 53}, "5Y": {"min": 59, "max": 102, "med": 70, "pct": 53}}}, {"id": "BAMLC0A4CBBB", "label": "US BBB Corp OAS", "val": "125 bps", "chg": "+4bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 125, "min1y": 92, "max1y": 129, "med1y": 100, "pct1y": 89, "ranges": {"YTD": {"min": 92, "max": 129, "med": 100, "pct": 89}, "1Y": {"min": 92, "max": 129, "med": 100, "pct": 89}, "3Y": {"min": 92, "max": 149, "med": 106, "pct": 58}, "5Y": {"min": 92, "max": 149, "med": 106, "pct": 58}}}, {"id": "BAMLH0A1HYBB", "label": "US BB HY OAS", "val": "222 bps", "chg": "-5bp (5D)", "asOf": "2026-12-17", "tone": "warn", "cur": 222, "min1y": 150, "max1y": 241, "med1y": 172, "pct1y": 79, "ranges": {"YTD": {"min": 150, "max": 241, "med": 171, "pct": 79}, "1Y": {"min": 150, "max": 241, "med": 172, "pct": 79}, "3Y": {"min": 150, "max": 306, "med": 182, "pct": 46}, "5Y": {"min": 150, "max": 306, "med": 182, "pct": 46}}}, {"id": "BAMLH0A2HYB", "label": "US Single-B OAS", "val": "416 bps", "chg": "-1bp (5D)", "asOf": "2026-12-17", "tone": "warn", "cur": 416, "min1y": 270, "max1y": 437, "med1y": 305, "pct1y": 87, "ranges": {"YTD": {"min": 270, "max": 437, "med": 306, "pct": 87}, "1Y": {"min": 270, "max": 437, "med": 305, "pct": 87}, "3Y": {"min": 254, "max": 486, "med": 304, "pct": 70}, "5Y": {"min": 254, "max": 486, "med": 304, "pct": 70}}}, {"id": "BAMLH0A3HYC", "label": "US CCC & Lower OAS", "val": "1,354 bps", "chg": "-27bp (5D)", "asOf": "2026-12-17", "tone": "loss", "cur": 1354, "min1y": 838, "max1y": 1417, "med1y": 973, "pct1y": 89, "ranges": {"YTD": {"min": 838, "max": 1417, "med": 974, "pct": 89}, "1Y": {"min": 838, "max": 1417, "med": 973, "pct": 89}, "3Y": {"min": 690, "max": 1417, "med": 909, "pct": 91}, "5Y": {"min": 690, "max": 1417, "med": 909, "pct": 91}}}, {"id": "BAMLEMCBPIOAS", "label": "EM Corp Plus OAS", "val": "197 bps", "chg": "+3bp (5D)", "asOf": "2026-12-17", "tone": "info", "cur": 197, "min1y": 131, "max1y": 203, "med1y": 151, "pct1y": 92, "ranges": {"YTD": {"min": 131, "max": 203, "med": 151, "pct": 92}, "1Y": {"min": 131, "max": 203, "med": 151, "pct": 92}, "3Y": {"min": 131, "max": 251, "med": 170, "pct": 55}, "5Y": {"min": 131, "max": 251, "med": 170, "pct": 55}}}]


MARKET_CACHE_FILE = "market_history_cache.json"
MARKET_HIST_CACHE = {"yahoo": {}, "ust": {}, "de10y": [], "sofr": []}
import threading as _threading
_CACHE_LOCK = _threading.Lock()

def _load_market_hist_cache():
    base_c = {"yahoo": {}, "ust": {}, "de10y": [], "sofr": []}
    if not os.path.exists(MARKET_CACHE_FILE):
        return base_c
    try:
        with open(MARKET_CACHE_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for k in base_c:
                if k in raw and isinstance(raw[k], type(base_c[k])):
                    base_c[k] = raw[k]
    except Exception:
        pass
    return base_c

def _save_market_hist_cache(cdict):
    try:
        with open(MARKET_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cdict, f, separators=(",", ":"))
    except Exception:
        pass

def minus_months(dt, m):
    y = dt.year + (dt.month - m - 1) // 12
    mo = (dt.month - m - 1) % 12 + 1
    d = min(dt.day, calendar.monthrange(y, mo)[1])
    return datetime.date(y, mo, d)

def fetch_one(meta):
    sym, name, group, subcat, kind = meta
    if sym in ("US3M", "US2Y", "US5Y", "US10Y", "US30Y", "DE10Y") or kind == "spread_bps":
        return None
    cached_rows = MARKET_HIST_CACHE.get("yahoo", {}).get(sym) or []
    use_inc = len(cached_rows) >= 260
    try:
        y_range = "1mo" if use_inc else "2y"
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={y_range}&interval=1d"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode())["chart"]["result"][0]
        ts = data.get("timestamp") or []
        closes = data["indicators"]["quote"][0]["close"]
        adj = data["indicators"].get("adjclose", [{}])[0].get("adjclose", closes)
        gmtoff = data.get("meta", {}).get("gmtoffset", -18000) or 0
        ex_tz = datetime.timezone(datetime.timedelta(seconds=gmtoff))
        fresh_dedup = {}
        for t, c, a in zip(ts, closes, adj):
            if c is not None:
                dt = datetime.datetime.fromtimestamp(t, tz=ex_tz).date().isoformat()
                fresh_dedup[dt] = (float(c), float(a) if a is not None else float(c))
        rmp = data.get("meta", {}).get("regularMarketPrice")
        rmt = data.get("meta", {}).get("regularMarketTime")
        if rmp is not None and rmt is not None:
            reg_dt = datetime.datetime.fromtimestamp(rmt, tz=ex_tz).date().isoformat()
            if not fresh_dedup or reg_dt >= max(fresh_dedup.keys()):
                fresh_dedup[reg_dt] = (float(rmp), float(rmp))
        if use_inc and fresh_dedup:
            dedup = {r[0]: (float(r[1]), float(r[2])) for r in cached_rows}
            # Reconcile dividend/split adjclose factor on earliest overlapping date
            overlap = sorted(set(dedup.keys()) & set(fresh_dedup.keys()))
            if overlap:
                od = overlap[0]
                old_a, new_a = dedup[od][1], fresh_dedup[od][1]
                if old_a and new_a and abs(new_a / old_a - 1.0) > 0.002:
                    ratio = new_a / old_a
                    dedup = {k: (v[0], v[1] * ratio) for k, v in dedup.items()}
            dedup.update(fresh_dedup)
        else:
            dedup = fresh_dedup
        if len(dedup) == 0:
            return None
        if len(dedup) < 5:
            last_d = sorted(dedup.keys())[-1]
            last_c = dedup[last_d][0]
            prev_c = data["meta"].get("chartPreviousClose")
            p1d = (round((last_c - prev_c) * 100.0, 1) if kind == "yield_bps" else round(last_c - prev_c, 2) if kind == "level_pts" else round((last_c / prev_c - 1.0) * 100.0, 2)) if prev_c else None
            return {
                "symbol": sym, "name": name, "group": group, "subcat": subcat, "kind": kind,
                "lastDate": last_d, "price": round(last_c, 4 if last_c < 10 else 2),
                "hi52": None, "lo52": None,
                "perf": {"1D": p1d, "WTD": None, "1W": None, "MTD": None, "1M": None, "3M": None, "6M": None, "YTD": None, "1Y": None},
                "spark": [], "intraday": [], "prevClose": round(float(prev_c), 4) if prev_c is not None else None
            }
        series = [(d, dedup[d][0], dedup[d][1]) for d in sorted(dedup.keys())][-520:]
        with _CACHE_LOCK:
            MARKET_HIST_CACHE["yahoo"][sym] = [[d, round(c, 5), round(a, 5)] for d, c, a in series]
        last_d, last_c, last_a = series[-1]
        last_dt = datetime.date.fromisoformat(last_d)
        use_adj = (kind == "etf")
        cur = last_a if use_adj else last_c
        def ref(t_str):
            best = None
            for d, c, a in series:
                if d <= t_str: best = a if use_adj else c
                else: break
            return best
        monday = last_dt - datetime.timedelta(days=last_dt.weekday())
        refs = {
            "1D": series[-2][2 if use_adj else 1],
            "WTD": ref((monday - datetime.timedelta(days=1)).isoformat()),
            "1W": ref((last_dt - datetime.timedelta(days=7)).isoformat()),
            "MTD": ref((last_dt.replace(day=1) - datetime.timedelta(days=1)).isoformat()),
            "1M": ref(minus_months(last_dt, 1).isoformat()),
            "3M": ref(minus_months(last_dt, 3).isoformat()),
            "6M": ref(minus_months(last_dt, 6).isoformat()),
            "YTD": ref(f"{last_dt.year-1}-12-31"),
            "1Y": ref(minus_months(last_dt, 12).isoformat()),
        }
        perf = {}
        for k, rv in refs.items():
            if not rv: perf[k] = None
            elif kind == "yield_bps": perf[k] = round((cur - rv) * 100.0, 1)
            elif kind == "level_pts": perf[k] = round(cur - rv, 2)
            else: perf[k] = round((cur / rv - 1.0) * 100.0, 2)
        tail = [x[1] for x in series[-252:]]
        intraday, prev_close = [], data["meta"].get("chartPreviousClose")
        try:
            u2 = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=5m"
            with urllib.request.urlopen(urllib.request.Request(u2, headers=HEADERS), timeout=8) as r2:
                d2 = json.loads(r2.read().decode())["chart"]["result"][0]
            intraday = [round(float(v), 4) for v in (d2["indicators"]["quote"][0]["close"] or []) if v is not None]
            if d2["meta"].get("chartPreviousClose") is not None:
                prev_close = float(d2["meta"]["chartPreviousClose"])
        except Exception:
            pass
        return {
            "symbol": sym, "name": name, "group": group, "subcat": subcat, "kind": kind,
            "lastDate": last_d, "price": round(last_c, 4 if last_c < 10 else 2),
            "hi52": round(max(tail), 4 if max(tail) < 10 else 2),
            "lo52": round(min(tail), 4 if min(tail) < 10 else 2),
            "perf": perf, "spark": [round(x[2 if use_adj else 1], 4) for x in series[-260:]],
            "intraday": intraday, "prevClose": round(float(prev_close), 4) if prev_close is not None else None
        }
    except Exception:
        return None

UST_TENORS = [
    ("US3M",  "3 Mo",  "US 3M T-Bill Yield (UST)"),
    ("US2Y",  "2 Yr",  "US 2Y Treasury Yield (UST)"),
    ("US5Y",  "5 Yr",  "US 5Y Treasury Yield (UST)"),
    ("US10Y", "10 Yr", "US 10Y Treasury Yield (UST)"),
    ("US30Y", "30 Yr", "US 30Y Treasury Yield (UST)"),
]

def fetch_us_treasury_curve(prior_map):
    import csv, io
    out_map = {}
    try:
        yr = datetime.date.today().year
        cached_ust = MARKET_HIST_CACHE.get("ust") or {}
        raw_rows = {d: dict(r) for d, r in cached_ust.items() if d >= f"{yr - 1}-01-01"}
        has_prev_yr = any(d.startswith(f"{yr - 1}-") for d in raw_rows)
        years_to_fetch = (yr,) if has_prev_yr else (yr - 1, yr)
        for y in years_to_fetch:
            for u in (
                f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv",
                f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives/par-yield-curve-rates-{y}.csv",
            ):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=12) as r:
                        txt = r.read().decode("utf-8", errors="ignore")
                    added = 0
                    for row in csv.DictReader(io.StringIO(txt)):
                        d_str = (row.get("Date") or "").strip()
                        if d_str:
                            dt = datetime.datetime.strptime(d_str, "%m/%d/%Y").date().isoformat()
                            raw_rows[dt] = row
                            added += 1
                    if added > 0:
                        break
                except Exception:
                    pass
        if len(raw_rows) < 5:
            return out_map
        ust_keep_cols = ("3 Mo", "2 Yr", "5 Yr", "10 Yr", "30 Yr")
        with _CACHE_LOCK:
            MARKET_HIST_CACHE["ust"] = {
                d: {c: raw_rows[d][c] for c in ust_keep_cols if raw_rows[d].get(c)}
                for d in sorted(raw_rows.keys())[-520:]
            }
        sorted_dates = sorted(raw_rows.keys())
        for sym, col, name in UST_TENORS:
            series = []
            for d in sorted_dates:
                v_str = (raw_rows[d].get(col) or "").strip()
                if v_str:
                    series.append((d, float(v_str)))
            if len(series) < 5:
                continue
            last_d, last_v = series[-1]
            prev_v = series[-2][1]
            last_dt = datetime.date.fromisoformat(last_d)
            def ref(t_str):
                best = None
                for d, v in series:
                    if d <= t_str: best = v
                    else: break
                return best
            monday = last_dt - datetime.timedelta(days=last_dt.weekday())
            refs = {
                "1D": prev_v,
                "WTD": ref((monday - datetime.timedelta(days=1)).isoformat()),
                "1W": ref((last_dt - datetime.timedelta(days=7)).isoformat()),
                "MTD": ref((last_dt.replace(day=1) - datetime.timedelta(days=1)).isoformat()),
                "1M": ref(minus_months(last_dt, 1).isoformat()),
                "3M": ref(minus_months(last_dt, 3).isoformat()),
                "6M": ref(minus_months(last_dt, 6).isoformat()),
                "YTD": ref(f"{last_dt.year-1}-12-31"),
                "1Y": ref(minus_months(last_dt, 12).isoformat()),
            }
            perf = {k: (round((last_v - rv) * 100.0, 1) if rv is not None else None) for k, rv in refs.items()}
            tail = [v for _, v in series[-252:]]
            intra_pts, pc_val = [], round(prev_v, 3)
            y_proxy = {"US3M": "^IRX", "US5Y": "^FVX", "US10Y": "^TNX", "US30Y": "^TYX"}.get(sym)
            if y_proxy:
                try:
                    yu = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(y_proxy)}?range=1d&interval=5m"
                    with urllib.request.urlopen(urllib.request.Request(yu, headers=HEADERS), timeout=7) as yr2:
                        yd = json.loads(yr2.read().decode())["chart"]["result"][0]
                    intra_pts = [round(float(v), 4) for v in (yd["indicators"]["quote"][0].get("close") or []) if v is not None]
                    if yd.get("meta", {}).get("chartPreviousClose") is not None:
                        pc_val = round(float(yd["meta"]["chartPreviousClose"]), 4)
                except Exception:
                    pass
            out_map[sym] = {
                "symbol": sym, "name": name, "group": "Indicators",
                "subcat": "Rates (%)", "kind": "yield_bps", "lastDate": last_d,
                "price": round(last_v, 3), "hi52": round(max(tail), 3), "lo52": round(min(tail), 3),
                "perf": perf, "spark": [round(v, 3) for _, v in series[-260:]],
                "intraday": intra_pts, "prevClose": pc_val
            }
    except Exception:
        pass
    for sym, _, _ in UST_TENORS:
        if sym not in out_map and sym in prior_map:
            out_map[sym] = prior_map[sym]
    return out_map

def fetch_de10y_bundesbank(prior_item=None):
    try:
        cached_de = MARKET_HIST_CACHE.get("de10y") or []
        n_obs = 20 if len(cached_de) >= 260 else 400
        u = f"https://api.statistiken.bundesbank.de/rest/data/BBSSY/D.REN.EUR.A630.000000WT1010.A?format=sdmx_csv&lastNObservations={n_obs}"
        with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=12) as r:
            txt = r.read().decode("utf-8", errors="ignore")
        merged = {d: float(v) for d, v in cached_de}
        for ln in txt.splitlines()[1:]:
            if not ln.strip(): continue
            cols = ln.split(";")
            if len(cols) < 9: continue
            d_str, v_str = cols[7].strip(), cols[8].strip().replace(",", ".")
            if not d_str or not v_str or v_str == ".": continue
            try: merged[d_str] = float(v_str)
            except ValueError: continue
        series = sorted(merged.items(), key=lambda x: x[0])[-420:]
        if len(series) < 5:
            return prior_item
        with _CACHE_LOCK:
            MARKET_HIST_CACHE["de10y"] = [[d, round(v, 4)] for d, v in series]
        last_d, last_v = series[-1]
        prev_v = series[-2][1]
        last_dt = datetime.date.fromisoformat(last_d)
        def ref(t_str):
            best = None
            for d, v in series:
                if d <= t_str: best = v
                else: break
            return best
        monday = last_dt - datetime.timedelta(days=last_dt.weekday())
        refs = {
            "1D": prev_v,
            "WTD": ref((monday - datetime.timedelta(days=1)).isoformat()),
            "1W": ref((last_dt - datetime.timedelta(days=7)).isoformat()),
            "MTD": ref((last_dt.replace(day=1) - datetime.timedelta(days=1)).isoformat()),
            "1M": ref(minus_months(last_dt, 1).isoformat()),
            "3M": ref(minus_months(last_dt, 3).isoformat()),
            "6M": ref(minus_months(last_dt, 6).isoformat()),
            "YTD": ref(f"{last_dt.year-1}-12-31"),
            "1Y": ref(minus_months(last_dt, 12).isoformat()),
        }
        perf = {k: (round((last_v - rv) * 100.0, 1) if rv is not None else None) for k, rv in refs.items()}
        tail = [v for _, v in series[-252:]]
        return {
            "symbol": "DE10Y", "name": "Germany 10Y Bund Yield (BBk)", "group": "Indicators",
            "subcat": "Rates (%)", "kind": "yield_bps", "lastDate": last_d,
            "price": round(last_v, 3), "hi52": round(max(tail), 3), "lo52": round(min(tail), 3),
            "perf": perf, "spark": [round(v, 3) for _, v in series[-260:]],
            "intraday": [], "prevClose": round(prev_v, 3)
        }
    except Exception:
        return prior_item

def _calc_fred_chg_map(obs):
    from datetime import date as _date, timedelta as _td
    if not obs or len(obs) < 2:
        return {}
    last_d_s, last_v = obs[-1]
    try:
        ld = _date.fromisoformat(last_d_s)
    except Exception:
        return {}
    def _val_on_or_before(target_str):
        ref = None
        for d, v in obs[:-1]:
            if d <= target_str:
                ref = v
            else:
                break
        return ref
    def _val_before(target_str):
        ref = None
        for d, v in obs[:-1]:
            if d < target_str:
                ref = v
            else:
                break
        return ref
    wtd_mon = (ld - _td(days=ld.weekday())).isoformat()
    mtd_first = ld.replace(day=1).isoformat()
    ytd_first = f"{ld.year}-01-01"
    refs = {
        "1D":  obs[-2][1],
        "WTD": _val_before(wtd_mon),
        "1W":  _val_on_or_before((ld - _td(days=7)).isoformat()),
        "MTD": _val_before(mtd_first),
        "1M":  _val_on_or_before((ld - _td(days=30)).isoformat()),
        "3M":  _val_on_or_before((ld - _td(days=91)).isoformat()),
        "6M":  _val_on_or_before((ld - _td(days=182)).isoformat()),
        "YTD": _val_before(ytd_first),
        "1Y":  _val_on_or_before((ld - _td(days=365)).isoformat()),
    }
    out = {}
    for k, rv in refs.items():
        if rv is not None:
            out[k] = round((last_v - rv) * 100.0)
    return out

FRED_OBS_CACHE = {}
FRED_CACHE_FILE = "fred_history_cache.json"

def _load_fred_disk_cache():
    if not os.path.exists(FRED_CACHE_FILE):
        return {}
    try:
        with open(FRED_CACHE_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return {k: [(d, float(v)) for d, v in arr] for k, arr in raw.items() if isinstance(arr, list) and arr}
    except Exception:
        return {}

def _save_fred_disk_cache(cache_dict):
    try:
        with open(FRED_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache_dict, f, separators=(",", ":"))
    except Exception:
        pass
FRED_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
FRED_HEADERS = {
    "User-Agent": FRED_UA,
    "Accept": "text/csv,text/plain,*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://fred.stlouisfed.org/",
}

def _get_fred_api_key():
    k = (os.environ.get("FRED_API_KEY") or "").strip()
    if k:
        return k
    if os.path.exists("fred_api_key.txt"):
        try:
            k = open("fred_api_key.txt", "r", encoding="utf-8").read().strip().splitlines()[0].strip()
            if k and not k.startswith("#"):
                return k
        except Exception:
            pass
    return ""

def _fetch_fred_api_one(sid, cosd, api_key):
    url = f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={api_key}&file_type=json&observation_start={cosd}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=FRED_HEADERS), timeout=12) as r:
        js = json.loads(r.read().decode("utf-8", errors="ignore"))
    obs = []
    for row in js.get("observations", []):
        d = row.get("date")
        v = row.get("value")
        if d and v not in (None, "", "."):
            try:
                obs.append((d, float(v)))
            except ValueError:
                pass
    return sid, obs

def _fred_http_get(url, transport="curl", timeout_s=15):
    if transport == "curl":
        import subprocess as _sp
        proxies = urllib.request.getproxies()
        px = proxies.get("https") or proxies.get("http")
        cmd = [
            "curl.exe" if os.name == "nt" else "curl",
            "-sSL", "--fail", "--max-time", str(timeout_s),
        ]
        if os.name == "nt":
            cmd.append("--ssl-no-revoke")
        if px:
            cmd.extend(["-x", px])
        cmd.extend([
            "-A", FRED_UA,
            "-H", "Accept: text/csv,text/plain,*/*",
            "-H", "Referer: https://fred.stlouisfed.org/",
            url,
        ])
        kw = {"capture_output": True, "text": True, "encoding": "utf-8", "errors": "ignore", "timeout": timeout_s + 3}
        if os.name == "nt":
            kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
        res = _sp.run(cmd, **kw)
        if res.returncode != 0 or not res.stdout.strip():
            raise RuntimeError((res.stderr or f"curl rc={res.returncode}").strip()[:120])
        return res.stdout
    with urllib.request.urlopen(urllib.request.Request(url, headers=FRED_HEADERS), timeout=timeout_s) as r:
        return r.read().decode("utf-8", errors="ignore")


def _parse_fred_multi_csv(txt, expected_ids):
    import csv as _csv, io as _io
    out = {sid: [] for sid in expected_ids}
    reader = _csv.reader(_io.StringIO(txt))
    header = next(reader, None)
    if not header or len(header) < 2:
        return {}
    col_map = {}
    for idx, col in enumerate(header[1:], start=1):
        c_clean = col.strip()
        if c_clean in out:
            col_map[idx] = c_clean
    if not col_map:
        return {}
    for row in reader:
        if not row:
            continue
        dt = row[0].strip()
        if not dt or len(dt) < 8:
            continue
        for idx, sid in col_map.items():
            if idx < len(row):
                v_s = row[idx].strip()
                if v_s and v_s != ".":
                    try:
                        out[sid].append((dt, float(v_s)))
                    except ValueError:
                        pass
    return {k: v for k, v in out.items() if v}

def _build_fred_card_from_obs(meta, obs, now):
    import statistics
    from datetime import timedelta
    sid = meta["id"]
    is_rate = sid in ("SOFR", "DGS2", "DGS5", "DGS10", "DGS30", "T10Y2Y", "T10YIE")
    c_5y  = (now - timedelta(days=365*5 + 5)).strftime("%Y-%m-%d")
    c_3y  = (now - timedelta(days=365*3 + 2)).strftime("%Y-%m-%d")
    c_1y  = (now - timedelta(days=366)).strftime("%Y-%m-%d")
    c_ytd = f"{now.year}-01-01"
    def calc_rg(obs_list, cutoff_dt):
        sub = [v for dt, v in obs_list if dt >= cutoff_dt] or [v for _, v in obs_list[-5:]]
        cur = obs_list[-1][1]
        vmin, vmax, vmed = min(sub), max(sub), statistics.median(sub)
        if is_rate:
            pct = round((cur - vmin) / (vmax - vmin) * 100) if vmax > vmin else 50
            return {"min": round(vmin, 2), "max": round(vmax, 2), "med": round(vmed, 2), "pct": pct}
        mn, mx, md, c = round(vmin * 100), round(vmax * 100), round(vmed * 100), round(cur * 100)
        pct = round((c - mn) / (mx - mn) * 100) if mx > mn else 50
        return {"min": mn, "max": mx, "med": md, "pct": pct}
    last_d, last_v = obs[-1]
    prev_v = obs[-6][1] if len(obs) >= 6 else obs[0][1]
    diff_bp = round((last_v - prev_v) * 100.0)
    chg_str = f"{'+' if diff_bp > 0 else ''}{diff_bp}bp (5D)"
    ranges = {
        "YTD": calc_rg(obs, c_ytd),
        "1Y":  calc_rg(obs, c_1y),
        "3Y":  calc_rg(obs, c_3y),
        "5Y":  calc_rg(obs, c_5y),
    }
    r1 = ranges["1Y"]
    chg_map = _calc_fred_chg_map(obs)
    if is_rate:
        val_str = f"{last_v:+.2f}%" if sid == "T10Y2Y" else f"{last_v:.2f}%"
        return {
            **meta, "val": val_str, "chg": chg_str, "chgMap": chg_map,
            "spark": [round(v, 2) for _, v in obs[-260:]], "asOf": last_d,
            "cur": round(last_v, 2), "min1y": r1["min"], "max1y": r1["max"],
            "med1y": r1["med"], "ranges": ranges,
        }
    cur_bp = round(last_v * 100.0)
    return {
        **meta, "val": f"{cur_bp:,} bps", "chg": chg_str, "chgMap": chg_map,
        "spark": [round(v * 100.0) for _, v in obs[-260:]], "asOf": last_d,
        "cur": cur_bp, "min1y": r1["min"], "max1y": r1["max"],
        "med1y": r1["med"], "pct1y": r1["pct"], "ranges": ranges,
    }

def _parse_fred_csv_text(txt):
    lines = [ln.strip() for ln in txt.splitlines()[1:] if ln.strip()]
    obs = []
    for ln in lines:
        parts = ln.split(",", 1)
        if len(parts) == 2 and parts[1] not in ("", "."):
            try:
                obs.append((parts[0], float(parts[1])))
            except ValueError:
                pass
    return obs

def fetch_fred_one(meta, transport="curl", retries=2, timeout_s=12, disk_obs=None):
    import statistics, time
    from datetime import datetime, timedelta
    sid = meta["id"]
    now = datetime.now()
    c_5y  = (now - timedelta(days=365*5 + 5)).strftime("%Y-%m-%d")
    c_3y  = (now - timedelta(days=365*3 + 2)).strftime("%Y-%m-%d")
    c_1y  = (now - timedelta(days=366)).strftime("%Y-%m-%d")
    c_ytd = f"{now.year}-01-01"
    # Incremental fetch: if local cache already holds >=260 days, only request last 14 days from FRED!
    has_full_cache = bool(disk_obs and len(disk_obs) >= 260)
    if has_full_cache:
        last_cached_dt = datetime.strptime(disk_obs[-1][0], "%Y-%m-%d")
        inc_cosd = (last_cached_dt - timedelta(days=14)).strftime("%Y-%m-%d")
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={inc_cosd}"
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={c_5y}"
    is_rate = sid in ("SOFR", "DGS2", "DGS5", "DGS10", "DGS30", "T10Y2Y", "T10YIE")
    def calc_rg(obs_list, cutoff_dt):
        sub = [v for dt, v in obs_list if dt >= cutoff_dt]
        if not sub:
            sub = [v for _, v in obs_list[-5:]]
        cur = obs_list[-1][1]
        vmin, vmax, vmed = min(sub), max(sub), statistics.median(sub)
        if is_rate:
            pct = round((cur - vmin) / (vmax - vmin) * 100) if vmax > vmin else 50
            return {"min": round(vmin, 2), "max": round(vmax, 2), "med": round(vmed, 2), "pct": pct}
        mn, mx, md, c = round(vmin * 100), round(vmax * 100), round(vmed * 100), round(cur * 100)
        pct = round((c - mn) / (mx - mn) * 100) if mx > mn else 50
        return {"min": mn, "max": mx, "med": md, "pct": pct}
    for attempt in range(retries):
        try:
            txt = _fred_http_get(url, transport=transport, timeout_s=timeout_s)
            new_obs = _parse_fred_csv_text(txt)
            if not new_obs and not has_full_cache:
                time.sleep(0.5)
                continue
            if has_full_cache:
                merged = dict(disk_obs)
                for d, v in new_obs:
                    merged[d] = v
                obs = sorted((d, v) for d, v in merged.items() if d >= c_5y)
            else:
                obs = new_obs
            FRED_OBS_CACHE[sid] = obs
            last_d, last_v = obs[-1]
            prev_v = obs[-6][1] if len(obs) >= 6 else obs[0][1]
            diff_bp = round((last_v - prev_v) * 100.0)
            sign = "+" if diff_bp > 0 else ""
            chg_str = f"{sign}{diff_bp}bp (5D)"
            ranges = {
                "YTD": calc_rg(obs, c_ytd),
                "1Y":  calc_rg(obs, c_1y),
                "3Y":  calc_rg(obs, c_3y),
                "5Y":  calc_rg(obs, c_5y),
            }
            r1 = ranges["1Y"]
            chg_map = _calc_fred_chg_map(obs)
            if is_rate:
                val_str = f"{last_v:+.2f}%" if sid == "T10Y2Y" else f"{last_v:.2f}%"
                spark_arr = [round(v, 2) for _, v in obs[-260:]]
                return {
                    **meta, "val": val_str, "chg": chg_str, "chgMap": chg_map, "spark": spark_arr, "asOf": last_d,
                    "cur": round(last_v, 2), "min1y": r1["min"], "max1y": r1["max"],
                    "med1y": r1["med"], "ranges": ranges,
                }
            else:
                cur_bp = round(last_v * 100.0)
                spark_arr = [round(v * 100.0) for _, v in obs[-260:]]
                return {
                    **meta, "val": f"{cur_bp:,} bps", "chg": chg_str, "chgMap": chg_map, "spark": spark_arr, "asOf": last_d,
                    "cur": cur_bp, "min1y": r1["min"], "max1y": r1["max"],
                    "med1y": r1["med"], "pct1y": r1["pct"], "ranges": ranges,
                }
        except Exception:
            time.sleep(0.5)
    # Fallback to local disk cache if network failed
    if disk_obs and len(disk_obs) >= 2:
        obs = disk_obs
        FRED_OBS_CACHE[sid] = obs
        last_d, last_v = obs[-1]
        prev_v = obs[-6][1] if len(obs) >= 6 else obs[0][1]
        diff_bp = round((last_v - prev_v) * 100.0)
        chg_str = f"{'+' if diff_bp > 0 else ''}{diff_bp}bp (5D)"
        ranges = {"YTD": calc_rg(obs, c_ytd), "1Y": calc_rg(obs, c_1y), "3Y": calc_rg(obs, c_3y), "5Y": calc_rg(obs, c_5y)}
        r1 = ranges["1Y"]
        chg_map = _calc_fred_chg_map(obs)
        if is_rate:
            val_str = f"{last_v:+.2f}%" if sid == "T10Y2Y" else f"{last_v:.2f}%"
            return {**meta, "val": val_str, "chg": chg_str, "chgMap": chg_map, "spark": [round(v, 2) for _, v in obs[-260:]], "asOf": last_d, "cur": round(last_v, 2), "min1y": r1["min"], "max1y": r1["max"], "med1y": r1["med"], "ranges": ranges}
        cur_bp = round(last_v * 100.0)
        return {**meta, "val": f"{cur_bp:,} bps", "chg": chg_str, "chgMap": chg_map, "spark": [round(v * 100.0) for _, v in obs[-260:]], "asOf": last_d, "cur": cur_bp, "min1y": r1["min"], "max1y": r1["max"], "med1y": r1["med"], "pct1y": r1["pct"], "ranges": ranges}
    return meta


def fetch_rates_and_credits(meta_list):
    import csv, io, statistics
    from datetime import datetime as _dt, timedelta as _td
    now = _dt.now()
    yr = now.year
    c_1y = (now - _td(days=366)).strftime("%Y-%m-%d")
    c_ytd = f"{yr}-01-01"
    ust_cols = {"DGS2": "2 Yr", "DGS5": "5 Yr", "DGS10": "10 Yr", "DGS30": "30 Yr"}

    def _build_rate(meta, obs):
        last_d, last_v = obs[-1]
        prev_v = obs[-6][1] if len(obs) >= 6 else obs[0][1]
        diff_bp = round((last_v - prev_v) * 100.0)
        sign = "+" if diff_bp > 0 else ""
        chg_str = f"{sign}{diff_bp}bp (5D)"
        def _rg(cutoff):
            sub = [v for d, v in obs if d >= cutoff] or [v for _, v in obs[-5:]]
            vmin, vmax, vmed = min(sub), max(sub), statistics.median(sub)
            pct = round((last_v - vmin) / (vmax - vmin) * 100) if vmax > vmin else 50
            return {"min": round(vmin, 2), "max": round(vmax, 2), "med": round(vmed, 2), "pct": pct}
        ranges = dict(meta.get("ranges") or {})
        ranges["YTD"] = _rg(c_ytd)
        ranges["1Y"] = _rg(c_1y)
        r1 = ranges["1Y"]
        return {
            **meta, "val": f"{last_v:.2f}%", "chg": chg_str, "chgMap": _calc_fred_chg_map(obs),
            "spark": [round(v, 2) for _, v in obs[-260:]], "asOf": last_d,
            "cur": round(last_v, 2), "min1y": r1["min"], "max1y": r1["max"],
            "med1y": r1["med"], "ranges": ranges,
        }

    # 1) US Treasury Daily Par Yield Curve CSV (reuse already-refreshed cache if populated!)
    ust_rows = {d: dict(r) for d, r in (MARKET_HIST_CACHE.get("ust") or {}).items()}
    ust_years_needed = () if len(ust_rows) >= 200 else (yr - 1, yr)
    for y in ust_years_needed:
        for u in (
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv",
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives/par-yield-curve-rates-{y}.csv",
        ):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=12) as r:
                    txt = r.read().decode("utf-8", errors="ignore")
                added = 0
                for row in csv.DictReader(io.StringIO(txt)):
                    d_str = (row.get("Date") or "").strip()
                    if d_str:
                        dt = _dt.strptime(d_str, "%m/%d/%Y").date().isoformat()
                        ust_rows[dt] = row
                        added += 1
                if added > 0:
                    break
            except Exception:
                pass
    ust_dates = sorted(ust_rows.keys())

    # 2) NY Fed Markets Data API for SOFR (official primary source, incremental cache)
    cached_sofr = MARKET_HIST_CACHE.get("sofr") or []
    sofr_merged = {d: float(v) for d, v in cached_sofr}
    sofr_n = 15 if len(sofr_merged) >= 200 else 260
    try:
        s_url = f"https://markets.newyorkfed.org/api/rates/secured/sofr/last/{sofr_n}.json"
        with urllib.request.urlopen(urllib.request.Request(s_url, headers=HEADERS), timeout=12) as r:
            js = json.loads(r.read().decode("utf-8", errors="ignore"))
        for item in js.get("refRates", []):
            dt = item.get("effectiveDate")
            val = item.get("percentRate")
            if dt and val is not None:
                sofr_merged[dt] = float(val)
    except Exception:
        pass
    sofr_obs = sorted(sofr_merged.items(), key=lambda x: x[0])[-280:]
    if sofr_obs:
        with _CACHE_LOCK:
            MARKET_HIST_CACHE["sofr"] = [[d, round(v, 4)] for d, v in sofr_obs]

    direct_map = {}
    fred_todo = []
    for meta in meta_list:
        sid = meta["id"]
        if sid in ust_cols and ust_dates:
            col = ust_cols[sid]
            obs = [(d, float(ust_rows[d][col])) for d in ust_dates if (ust_rows[d].get(col) or "").strip()]
            if obs:
                direct_map[sid] = _build_rate(meta, obs)
                continue
        elif sid == "SOFR" and sofr_obs:
            direct_map[sid] = _build_rate(meta, sofr_obs)
            continue
        fred_todo.append(meta)

    if fred_todo:
        disk_cache = _load_fred_disk_cache()
        c_5y_s = (now - _td(days=365*5 + 5)).strftime("%Y-%m-%d")
        ids_list = [m["id"] for m in fred_todo]
        cosd_list = []
        inc_cnt = 0
        for sid in ids_list:
            d_obs = disk_cache.get(sid) or []
            if len(d_obs) >= 260:
                inc_cnt += 1
                lc = _dt.strptime(d_obs[-1][0], "%Y-%m-%d")
                cosd_list.append((lc - _td(days=14)).strftime("%Y-%m-%d"))
            else:
                cosd_list.append(c_5y_s)
        parsed_batch = {}
        batch_errs = []
        api_key = _get_fred_api_key()
        if api_key:
            mode_lbl = f"incremental {inc_cnt}/{len(ids_list)}" if inc_cnt else f"5Y seed ({len(ids_list)} series)"
            print(f"        FRED Official API (api.stlouisfed.org · {mode_lbl})...", flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                futs = [ex.submit(_fetch_fred_api_one, sid, cosd, api_key) for sid, cosd in zip(ids_list, cosd_list)]
                for fu in futs:
                    try:
                        s_id, s_obs = fu.result()
                        if s_obs:
                            parsed_batch[s_id] = s_obs
                    except Exception as ae:
                        batch_errs.append(f"api: {str(ae)[:70]}")
            if parsed_batch:
                print(f"        FRED Official API OK ({len(parsed_batch)}/{len(ids_list)} series)", flush=True)
        if not parsed_batch:
            batch_url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={','.join(ids_list)}&cosd={','.join(cosd_list)}"
            mode_lbl = f"incremental {inc_cnt}/{len(ids_list)}" if inc_cnt else f"1-shot 5Y batch ({len(ids_list)} series)"
            print(f"        FRED CSV batch ({mode_lbl})...", flush=True)
            for tr in (("curl", "urllib") if os.name == "nt" else ("urllib", "curl")):
                try:
                    b_txt = _fred_http_get(batch_url, transport=tr, timeout_s=15)
                    parsed_batch = _parse_fred_multi_csv(b_txt, ids_list)
                    if parsed_batch:
                        print(f"        FRED CSV batch OK via {tr} ({len(parsed_batch)}/{len(ids_list)} series)", flush=True)
                        break
                    batch_errs.append(f"{tr}: empty/invalid CSV")
                except Exception as be:
                    err_s = str(be)[:80]
                    batch_errs.append(f"{tr}: {err_s}")
                    if any(tok in err_s.lower() for tok in ("timed out", "28)", "reset", "10054", "56)")):
                        break
        if parsed_batch:
            for m in fred_todo:
                sid = m["id"]
                new_obs = parsed_batch.get(sid) or []
                d_obs = disk_cache.get(sid) or []
                if d_obs and len(d_obs) >= 260:
                    merged = dict(d_obs)
                    for d, v in new_obs:
                        merged[d] = v
                    obs = sorted((d, v) for d, v in merged.items() if d >= c_5y_s)
                else:
                    obs = new_obs or d_obs
                if obs:
                    FRED_OBS_CACHE[sid] = obs
                    disk_cache[sid] = obs
                    direct_map[sid] = _build_fred_card_from_obs(m, obs, now)
            _save_fred_disk_cache(disk_cache)
        else:
            print(f"        [WARN] FRED batch unreachable ({' | '.join(batch_errs)}) — using local cache ({inc_cnt}/{len(ids_list)})", flush=True)
            for m in fred_todo:
                d_obs = disk_cache.get(m["id"])
                if d_obs and len(d_obs) >= 2:
                    FRED_OBS_CACHE[m["id"]] = d_obs
                    direct_map[m["id"]] = _build_fred_card_from_obs(m, d_obs, now)

    return [direct_map.get(m["id"], m) for m in meta_list]

def build_commentary_data(payload, fred_out, prior=None):
    import html as _html, xml.etree.ElementTree as _ET
    from datetime import datetime as _dt
    from email.utils import parsedate_to_datetime as _pdt

    items_by_sym = {x["symbol"]: x for x in payload.get("items", [])}
    fred_by_id = {x["id"]: x for x in fred_out}
    as_of = payload.get("asOf") or _dt.now().strftime("%Y-%m-%d")

    def fp(sym, h="1D"):
        it = items_by_sym.get(sym)
        if not it:
            return None, None
        px = it.get("price") if it.get("price") is not None else it.get("last")
        val = (it.get("perf") or {}).get(h)
        return px, val

    def fnum(v, dec=2, pre="", suf=""):
        return "—" if v is None else f"{pre}{v:,.{dec}f}{suf}"

    def fpct(v):
        return "—" if v is None else f"{'+' if v > 0 else ''}{v:.2f}%"

    def fbp(v):
        return "—" if v is None else f"{'+' if v > 0 else ''}{v:.1f}bp"

    spx_p, spx_1d = fp("^GSPC")
    ndx_p, ndx_1d = fp("^NDX")
    vix_p, _ = fp("^VIX")
    us10_p, us10_1d = fp("US10Y")
    dxy_p, dxy_1d = fp("DX-Y.NYB")
    gold_p, gold_1d = fp("GC=F")
    wti_p, wti_1d = fp("CL=F")
    _, hsi_1d = fp("^HSI")
    _, n225_1d = fp("^N225")
    _, vug_1d = fp("VUG")
    _, vtv_1d = fp("VTV")

    if spx_1d is not None and spx_1d >= 0.4 and (vix_p is None or vix_p < 20):
        regime = "RISK-ON"
    elif spx_1d is not None and spx_1d <= -0.5:
        regime = "RISK-OFF"
    else:
        regime = "MIXED / ROTATION"

    # 1. 5 Institutional Buckets: CB, MACRO, POLICY, CORP, GEO
    #    Dynamic Elastic Quota: soft floor 1 high-signal item/bucket + score-based fill up to 10 items (max 4/bucket)
    feeds = [
        ("GNews", "https://news.google.com/rss/search?q=(Fed+OR+FOMC+OR+Warsh+OR+ECB+OR+Lagarde+OR+BOJ+OR+Ueda+OR+PBOC+OR+BOE)+(rate+OR+speech+OR+meeting+OR+hike+OR+cut)+when:7d&hl=en-US&gl=US&ceid=US:en", "CB"),
        ("GNews", "https://news.google.com/rss/search?q=(%22Fed+president%22+OR+%22Fed+governor%22+OR+Waller+OR+Williams+OR+Jefferson+OR+Bowman+OR+Kashkari+OR+Goolsbee+OR+Logan+OR+Hammack+OR+Schnabel+OR+Himino)+rates+OR+inflation+when:7d&hl=en-US&gl=US&ceid=US:en", "CB"),
        ("GNews", "https://news.google.com/rss/search?q=(CPI+OR+PCE+OR+inflation+OR+GDP+OR+payrolls+OR+%22jobless+claims%22+OR+PMI)+economy+when:7d&hl=en-US&gl=US&ceid=US:en", "MACRO"),
        ("GNews", "https://news.google.com/rss/search?q=(Trump+OR+Bessent+OR+Lutnick+OR+Politburo+OR+%22Central+Economic+Work+Conference%22+OR+hearing+OR+tariff)+(economy+OR+trade+OR+chips+OR+stimulus+OR+markets)+when:7d&hl=en-US&gl=US&ceid=US:en", "POLICY"),
        ("GNews", "https://news.google.com/rss/search?q=(Nvidia+OR+Apple+OR+Microsoft+OR+Amazon+OR+Alphabet+OR+Meta+OR+Tesla+OR+Oracle+OR+TSMC+OR+Broadcom+OR+Micron+OR+FedEx+OR+Nike+OR+JPMorgan+OR+Goldman)+(earnings+OR+guidance+OR+revenue+OR+CEO+OR+%22Jensen+Huang%22+OR+%22Jamie+Dimon%22)+when:7d&hl=en-US&gl=US&ceid=US:en", "CORP"),
        ("GNews", "https://news.google.com/rss/search?q=(oil+OR+OPEC+OR+%22Middle+East%22+OR+Iran+OR+Russia+OR+Ukraine+OR+China+OR+gold+OR+credit+OR+Treasury+auction)+(markets+OR+prices+OR+yields+OR+dollar)+when:7d&hl=en-US&gl=US&ceid=US:en", "GEO"),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", None),
    ]
    tier1_outlets = {"Reuters", "Bloomberg", "Wall Street Journal", "The Wall Street Journal", "WSJ", "Barron's", "Barrons", "MarketWatch", "CNBC", "AP News", "Associated Press"}
    tier2_outlets = {"MarketWatch", "Barron's", "Yahoo Finance", "Investing.com", "South China Morning Post", "Nikkei Asia", "Politico"}
    trusted_outlets = tier1_outlets | tier2_outlets
    fluff_kw = re.compile(r"\b(wedding|dating|horoscope|celebrity|recipe|movie|box office|nfl|nba|soccer|lottery|gift guide|picking game|quiz|year that was|best stocks to buy)\b", re.I)
    bellwether_kw = re.compile(r"\b(nvidia|apple|microsoft|amazon|alphabet|google|meta|tesla|oracle|tsmc|broadcom|micron|amd|intel|jpmorgan|goldman|morgan stanley|bofa|fedex|nike|walmart|exxon|berkshire|jensen huang|jamie dimon|tim cook|sam altman|elon musk)\b", re.I)
    high_impact_kw = re.compile(r"\b(fed|fomc|warsh|williams|waller|ecb|lagarde|boj|ueda|pboc|boe|cpi|pce|gdp|payroll|inflation|tariff|trump|lutnick|bessent|hearing|politburo|opec|middle east|oil|treasury|credit|yield|dollar|nvidia|earnings|guidance)\b", re.I)
    now_ts = _dt.now().timestamp()

    def classify_bucket(t, hint=None):
        if re.search(r"\b(fed|federal reserve|fomc|warsh|williams|waller|jefferson|bowman|kashkari|goolsbee|logan|hammack|musalem|bostic|daly|barkin|collins|schmid|miran|ecb|lagarde|schnabel|nagel|boj|ueda|himino|takata|tamura|pboc|pan gongsheng|boe|bailey|rba|bullock|central bank|policymaker|fed governor|fed president|fed official|hawkish|dovish|rate decision|rate hike|rate cut|lpr)\b", t, re.I):
            return ("CB", "sky")
        if re.search(r"\b(hearing|testif|politburo|central economic work conference|cewc|trump|bessent|lutnick|tariff|trade war|white house|congress|senate|treasury secretary|commerce secretary|sanction|stimulus|fiscal)\b", t, re.I):
            return ("POLICY", "amber")
        if re.search(r"\b(earnings|quarterly|q1|q2|q3|q4|revenue|eps|guidance|profit|jensen huang|jamie dimon|tim cook|sam altman|elon musk|nvidia|oracle|micron|fedex|nike|tsmc|apple|microsoft|amazon|meta|tesla|broadcom|jpmorgan|goldman)\b", t, re.I):
            return ("CORP", "emerald")
        if re.search(r"\b(cpi|pce|inflation|gdp|payroll|jobs|unemployment|claims|retail sales|pmi|ism|housing|consumer confidence|economy|recession)\b", t, re.I):
            return ("MACRO", "rose")
        if re.search(r"\b(oil|crude|opec|middle east|iran|israel|russia|ukraine|war|geopolit|gold|copper|credit|spread|default|private credit|treasury auction|dollar|yen|euro|bond yield)\b", t, re.I):
            return ("GEO", "purple")
        tone_map = {"CB": "sky", "MACRO": "rose", "POLICY": "amber", "CORP": "emerald", "GEO": "purple"}
        if hint in tone_map:
            return (hint, tone_map[hint])
        return ("GEO", "purple")

    all_candidates = []
    seen = set()
    req_hdrs = {**HEADERS, "Accept-Encoding": "identity"}

    def _fetch_rss(feed_tuple):
        src, url, hint = feed_tuple
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=req_hdrs), timeout=8) as r:
                return (src, hint, _ET.fromstring(r.read()))
        except Exception:
            return (src, hint, None)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(feeds) or 4) as _rss_ex:
        _rss_results = list(_rss_ex.map(_fetch_rss, feeds))

    for src, hint, root in _rss_results:
        if root is None:
            continue
        try:
            for it in root.findall(".//item")[:14]:
                title = _html.unescape((it.findtext("title") or "").strip())
                link = (it.findtext("link") or "").strip()
                pub = (it.findtext("pubDate") or "").strip()
                if not title or fluff_kw.search(title):
                    continue
                d_src = src
                raw_outlet = src
                if src == "GNews" and " - " in title:
                    t_part, s_part = title.rsplit(" - ", 1)
                    sp = s_part.strip()
                    if sp not in trusted_outlets:
                        continue
                    title = t_part.strip()
                    raw_outlet = sp
                    d_src = (sp.replace("The Wall Street Journal", "WSJ")
                               .replace("Wall Street Journal", "WSJ")
                               .replace("Associated Press", "AP")
                               .replace("South China Morning Post", "SCMP"))
                if d_src in ("FT", "Financial Times") or raw_outlet in ("FT", "Financial Times") or "ft.com" in (link or "").lower():
                    continue
                ts = 0
                dt_label = ""
                age_hours = 96.0
                if pub:
                    try:
                        dto = _pdt(pub)
                        ts = dto.timestamp()
                        age_hours = max(0.0, (now_ts - ts) / 3600.0)
                        if age_hours > 8 * 24:
                            continue
                        dt_label = dto.strftime("%b %d")
                    except Exception:
                        pass
                norm = re.sub(r"[^a-z0-9]+", "", title.lower())[:40]
                if norm in seen:
                    continue
                seen.add(norm)
                tag, tone = classify_bucket(title, hint)

                # Institutional signal score (recency + outlet tier + market impact)
                score = 0.0
                if age_hours <= 24:
                    score += 4.0
                elif age_hours <= 48:
                    score += 3.0
                elif age_hours <= 96:
                    score += 2.0
                else:
                    score += 1.0
                score += 2.5 if raw_outlet in tier1_outlets else 1.2
                if high_impact_kw.search(title):
                    score += 2.2
                if tag == "CORP":
                    score += 2.0 if bellwether_kw.search(title) else -2.5

                all_candidates.append({
                    "tag": tag, "tone": tone, "title": title,
                    "source": d_src, "date": dt_label, "url": link,
                    "_ts": ts, "_score": score
                })
        except Exception:
            pass

    # Dynamic Elastic Selection:
    # Step 1: Soft floor of 1 high-signal item (score >= 4.5) per bucket
    buckets = ("CB", "MACRO", "POLICY", "CORP", "GEO")
    picked = []
    used_norms = set()
    bucket_counts = {b: 0 for b in buckets}

    for b in buckets:
        b_items = [x for x in all_candidates if x["tag"] == b and x["_score"] >= 4.5]
        b_items.sort(key=lambda x: (x["_score"], x["_ts"]), reverse=True)
        if b_items:
            top = b_items[0]
            norm = re.sub(r"[^a-z0-9]+", "", top["title"].lower())[:36]
            used_norms.add(norm)
            bucket_counts[b] += 1
            picked.append(top)

    # Step 2: Dynamically fill remaining slots up to 10 by highest institutional score (cap 4 per bucket)
    all_candidates.sort(key=lambda x: (x["_score"], x["_ts"]), reverse=True)
    for item in all_candidates:
        if len(picked) >= 10:
            break
        norm = re.sub(r"[^a-z0-9]+", "", item["title"].lower())[:36]
        if norm in used_norms or item["_score"] < 4.0:
            continue
        if bucket_counts.get(item["tag"], 0) >= 5:
            continue
        used_norms.add(norm)
        bucket_counts[item["tag"]] = bucket_counts.get(item["tag"], 0) + 1
        picked.append(item)

    # Sort final list by recency & score for clean reading
    picked.sort(key=lambda x: (x["_ts"], x["_score"]), reverse=True)
    picked_clean = [{k: v for k, v in x.items() if not k.startswith("_")} for x in picked]
    if not picked_clean and prior and prior.get("dynamics"):
        picked_clean = prior["dynamics"]

    # 2. Fetch Live Economic Calendar (FairEconomy / ForexFactory)
    events = []
    today_str = _dt.now().strftime("%Y-%m-%d")
    try:
        with urllib.request.urlopen(urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers=req_hdrs), timeout=10) as r:
            cal = json.loads(r.read().decode("utf-8"))
        major_ccy = {"USD", "EUR", "GBP", "JPY", "CNY", "AUD", "CAD"}
        cand = []
        for ev in cal:
            ccy = ev.get("country", "")
            imp = ev.get("impact", "")
            dt_iso = ev.get("date", "")
            if ccy not in major_ccy or imp not in ("High", "Medium") or not dt_iso:
                continue
            d_part = dt_iso[:10]
            if d_part < today_str:
                continue
            cand.append((0 if imp == "High" else 1, d_part, dt_iso, ev))
        highs = [c for c in cand if c[0] == 0]
        meds = [c for c in cand if c[0] == 1]
        chosen = sorted(highs, key=lambda x: x[2])[:5]
        if len(chosen) < 5:
            chosen.extend(sorted(meds, key=lambda x: x[2])[:(5 - len(chosen))])
        chosen.sort(key=lambda x: x[2])
        for _, d_part, _, ev in chosen:
            try:
                badge = "TODAY" if d_part == today_str else _dt.strptime(d_part, "%Y-%m-%d").strftime("%b %d").upper()
            except Exception:
                badge = d_part[5:]
            fc = (ev.get("forecast") or "").strip()
            pr = (ev.get("previous") or "").strip()
            parts = ([f"Est: {fc}"] if fc else []) + ([f"Prev: {pr}"] if pr else [])
            detail = " · ".join(parts) if parts else f"{ev.get('impact','')} impact release"
            events.append({
                "tag": ev.get("country", "MKT"),
                "tone": "loss" if ev.get("impact") == "High" else "sky",
                "title": ev.get("title", ""),
                "detail": detail,
                "dateBadge": badge,
            })
    except Exception:
        pass
    if not events and prior and prior.get("events"):
        events = prior["events"]

    # 3. Synthesize Quick Commentary: Market Pulse + Key Drivers & Catalysts
    sec_labels = {
        "XLK": "Tech", "XLF": "Financials", "XLV": "Health Care", "XLE": "Energy",
        "XLI": "Industrials", "XLY": "Cons. Disc.", "XLP": "Staples", "XLU": "Utilities",
        "XLB": "Materials", "XLRE": "Real Estate", "XLC": "Comm. Svcs.", "SOXX": "Semis", "SMH": "Semis"
    }
    sectors = [x for x in payload.get("items", []) if x.get("group") == "US Sectors" and (x.get("perf") or {}).get("1D") is not None]
    sectors.sort(key=lambda x: x["perf"]["1D"], reverse=True)
    lead_sec = f"{sec_labels.get(sectors[0]['symbol'], sectors[0]['symbol'])} ({sectors[0]['symbol']} {fpct(sectors[0]['perf']['1D'])})" if sectors else "—"
    lag_sec = f"{sec_labels.get(sectors[-1]['symbol'], sectors[-1]['symbol'])} ({sectors[-1]['symbol']} {fpct(sectors[-1]['perf']['1D'])})" if sectors else "—"
    ig = fred_by_id.get("BAMLC0A0CM", {})
    hy = fred_by_id.get("BAMLH0A0HYM2", {})

    p_pulse = (
        f"S&P 500 stands at {fnum(spx_p)} ({fpct(spx_1d)} 1D) and Nasdaq 100 at {fnum(ndx_p)} ({fpct(ndx_1d)}), "
        f"with US 10Y at {fnum(us10_p, 2, '', '%')} ({fbp(us10_1d)}), VIX at {fnum(vix_p)}, and Asia trading firm "
        f"(HSI {fpct(hsi_1d)}, Nikkei {fpct(n225_1d)}). DXY sits at {fnum(dxy_p)} ({fpct(dxy_1d)}), Gold at {fnum(gold_p, 1, '$')} ({fpct(gold_1d)}), "
        f"WTI at {fnum(wti_p, 2, '$')} ({fpct(wti_1d)}), and credit spreads at US IG {ig.get('val','—')} / US HY {hy.get('val','—')}."
    )

    driver_parts = []
    if spx_1d is not None and us10_1d is not None:
        if spx_1d >= 0.4 and us10_1d <= 1.0:
            driver_parts.append(f"Stabilizing long-end yields ({fbp(us10_1d)}) and calmer vol (VIX {fnum(vix_p)}) are easing discount-rate pressure and supporting risk appetite.")
        elif spx_1d >= 0.4 and us10_1d > 1.0:
            driver_parts.append(f"Equities are rallying alongside firmer yields ({fbp(us10_1d)}), pointing to growth-optimism rather than rate-cut pricing as the main tailwind.")
        elif spx_1d <= -0.4 and us10_1d >= 2.0:
            driver_parts.append(f"Rising Treasury yields ({fbp(us10_1d)}) are tightening financial conditions and weighing on equity multiples.")
        elif spx_1d <= -0.4 and us10_1d < 0:
            driver_parts.append(f"Risk-off flight-to-safety flows are bidding Treasuries ({fbp(us10_1d)}) as growth and macro concerns dominate.")
        else:
            driver_parts.append(f"Cross-asset action reflects selective rotation with yields steady ({fbp(us10_1d)}) and investors awaiting clearer macro catalysts.")

    if vug_1d is not None and vtv_1d is not None:
        gv_spread = vug_1d - vtv_1d
        if gv_spread >= 0.25:
            driver_parts.append(f"Growth is outperforming Value ({fpct(gv_spread)} spread), led by {lead_sec} while {lag_sec} lags.")
        elif gv_spread <= -0.25:
            driver_parts.append(f"Value/cyclicals are outperforming Growth ({fpct(-gv_spread)} spread), led by {lead_sec} while {lag_sec} trails.")
        else:
            driver_parts.append(f"Leadership is balanced across styles, paced by {lead_sec} versus {lag_sec}.")

    themes = []
    all_hl = " ".join(d.get("title", "") for d in picked_clean).lower()
    if any(k in all_hl for k in ("fed", "ecb", "boj", "pboc", "rate", "cpi", "pce", "inflation")):
        themes.append("central-bank policy & inflation trajectory")
    if any(k in all_hl for k in ("trump", "tariff", "lutnick", "bessent", "politburo", "hearing")):
        themes.append("trade/policy officials & hearings")
    if any(k in all_hl for k in ("nvidia", "earnings", "guidance", "chip", "ai")):
        themes.append("bellwether earnings & AI demand")
    if any(k in all_hl for k in ("oil", "middle east", "opec", "dollar")):
        themes.append("FX & commodity/geopolitical risk")

    high_evs = [f"{e['tag']} {e['title']} ({e['dateBadge']})" for e in events if e.get("tone") == "loss"][:2]
    if themes and high_evs:
        driver_parts.append(f"Key narrative drivers center on {', '.join(themes[:2])}, with positioning focused ahead of {' and '.join(high_evs)}.")
    elif high_evs:
        driver_parts.append(f"Near-term positioning is anchored around {' and '.join(high_evs)}.")

    rut_p, rut_1d = fp("^RUT", "1D")
    stoxx_p, stoxx_1d = fp("^STOXX50E", "1D")
    us2_p, us2_1d = fp("US2Y", "1D")
    us30_p, us30_1d = fp("US30Y", "1D")
    de10_p, de10_1d = fp("DE10Y", "1D")
    lqd_p, lqd_1d = fp("LQD", "1D")
    hyg_p, hyg_1d = fp("HYG", "1D")
    dxy_1w = fp("DX-Y.NYB", "1W")[1]
    eur_p, eur_1d = fp("EURUSD=X", "1D")
    jpy_p, jpy_1d = fp("USDJPY=X", "1D")
    gold_1w = fp("GC=F", "1W")[1]
    slv_p, slv_1d = fp("SI=F", "1D")
    cop_p, cop_1d = fp("HG=F", "1D")
    wti_1w = fp("CL=F", "1W")[1]
    brt_p, brt_1d = fp("BZ=F", "1D")
    brt_1w = fp("BZ=F", "1W")[1]
    ng_p, ng_1d = fp("NG=F", "1D")
    xle_p, xle_1d = fp("XLE", "1D")
    vix_1d = fp("^VIX", "1D")[1]

    if vug_1d is not None and vtv_1d is not None:
        gv_sp = vug_1d - vtv_1d
        if gv_sp >= 0.15:
            st_txt = f"Growth leads Value ({fpct(gv_sp)} spread; VUG {fpct(vug_1d)} vs. VTV {fpct(vtv_1d)})"
        elif gv_sp <= -0.15:
            st_txt = f"Value leads Growth ({fpct(-gv_sp)} spread; VTV {fpct(vtv_1d)} vs. VUG {fpct(vug_1d)})"
        else:
            st_txt = "Growth and Value are trading broadly in line"
    else:
        st_txt = "US equity factor dispersion remains contained"

    curve_txt = ""
    if us10_p is not None and us2_p is not None:
        s210 = round((us10_p - us2_p) * 100)
        curve_txt = f"; 2s10s {'+' if s210 >= 0 else ''}{s210}bp"

    gld_verb = "advances" if (gold_1d is not None and gold_1d >= 0.25) else ("eases" if (gold_1d is not None and gold_1d <= -0.25) else "holds steady")

    lead_sym = f"{sectors[0]['symbol']} ({fpct(sectors[0]['perf']['1D'])})" if sectors else "—"
    lag_sym  = f"{sectors[-1]['symbol']} ({fpct(sectors[-1]['perf']['1D'])})" if len(sectors) > 1 else "—"
    if vug_1d is not None and vtv_1d is not None:
        gv_sp = vug_1d - vtv_1d
        st_short = f"Growth beats Value ({fpct(gv_sp)})" if gv_sp >= 0.15 else (f"Value beats Growth ({fpct(-gv_sp)})" if gv_sp <= -0.15 else "Growth/Value in line")
    else:
        st_short = "Style dispersion muted"

    ev_short = f", ahead of {' & '.join(high_evs)}" if high_evs else ""
    reg_lbl = "Risk-on session" if regime == "RISK-ON" else ("Risk-off session" if regime == "RISK-OFF" else "Mixed session")
    p_pulse_short = f"{reg_lbl}: S&P 500 {fpct(spx_1d)} ({fnum(spx_p, 0)}), Nasdaq {fpct(ndx_1d)}, VIX {fnum(vix_p)}, US 10Y {fnum(us10_p, 2, '', '%')} ({fbp(us10_1d)}){ev_short}."

    asset_bullets = [
        {
            "asset": "EQUITIES",
            "tone": "emerald",
            "text": f"{st_short}; {lead_sym} leads while {lag_sym} lags; Euro Stoxx {fpct(stoxx_1d)}, HSI {fpct(hsi_1d)}, Nikkei {fpct(n225_1d)}."
        },
        {
            "asset": "BONDS",
            "tone": "sky",
            "text": f"2Y {fnum(us2_p, 2, '', '%')} ({fbp(us2_1d)}), 10Y {fnum(us10_p, 2, '', '%')} ({fbp(us10_1d)}){curve_txt}; DE10Y {fnum(de10_p, 2, '', '%')} ({fbp(de10_1d)}); IG {ig.get('val','—')} / HY {hy.get('val','—')}."
        },
        {
            "asset": "GOLD",
            "tone": "amber",
            "text": f"{fpct(gold_1d)} ({fnum(gold_p, 1, '$')}) with 10Y {fbp(us10_1d)}; Silver {fpct(slv_1d)} & Copper {fpct(cop_1d)}."
        },
        {
            "asset": "OIL",
            "tone": "rose",
            "text": f"WTI {fnum(wti_p, 2, '$')} ({fpct(wti_1d)}, {fpct(wti_1w)} 1W) vs. Brent {fnum(brt_p, 2, '$')} ({fpct(brt_1d)}); NatGas {fpct(ng_1d)}."
        },
        {
            "asset": "FX",
            "tone": "purple",
            "text": f"DXY {fnum(dxy_p)} ({fpct(dxy_1d)}); EUR/USD {fpct(eur_1d)} ({fnum(eur_p, 4)}), USD/JPY {fpct(jpy_1d)} ({fnum(jpy_p, 2)})."
        }
    ]

    return {
        "updatedAt": as_of,
        "regimeBadge": regime,
        "quickCommentary": [
            {"title": "Market Pulse", "body": p_pulse_short},
            {"title": "Key Drivers & Catalysts", "body": "", "bullets": asset_bullets},
        ],
        "quickSource": f"Live Yahoo + FRED + RSS Synthesis · {as_of}",
        "dynamics": picked_clean,
        "dynamicsSource": "Dynamic Quota (10 items): CB · MACRO · POLICY · CORP · GEO",
        "events": events,
        "eventsSource": "ForexFactory / FairEconomy Calendar",
    }

html_text = open(HTML_FILE, "r", encoding="utf-8").read() if os.path.exists(HTML_FILE) else None
prior_items = {}
if html_text:
    m = re.search(r"/\* __INITIAL_DATA_START__ \*/\s*const INITIAL_DATA = (\{.*?\});\s*/\* __INITIAL_DATA_END__ \*/", html_text, flags=re.S)
    if m:
        try:
            prior_items = {x["symbol"]: x for x in json.loads(m.group(1)).get("items", [])}
        except Exception:
            pass

if "--serve" not in sys.argv:
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        results = list(ex.map(fetch_one, ITEMS))

    out = []
    ust_fresh = fetch_us_treasury_curve(prior_items)
    de10y_fresh = fetch_de10y_bundesbank(prior_items.get("DE10Y"))
    for meta, res in zip(ITEMS, results):
        if meta[0] in ust_fresh:
            out.append(ust_fresh[meta[0]])
        elif meta[0] == "DE10Y" and de10y_fresh is not None:
            out.append(de10y_fresh)
        elif meta[4] == "spread_bps":
            try:
                url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={meta[0]}"
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=20) as r:
                    lines = r.read().decode("utf-8", errors="ignore").splitlines()[1:]
                pts = [(ln.split(",", 1)[0], round(float(ln.split(",", 1)[1]) * 100.0, 1)) for ln in lines[-560:] if "," in ln and ln.split(",", 1)[1] not in ("", ".")]
                if pts:
                    last_d, last_bp = pts[-1]
                    prev_bp = pts[-2][1] if len(pts) >= 2 else last_bp
                    ld = datetime.date.fromisoformat(last_d)
                    def _dbp(tdt):
                        c = [i for i, (d, _) in enumerate(pts[:-1]) if d <= tdt]
                        return round(last_bp - pts[c[-1]][1], 1) if c else None
                    mon = ld - datetime.timedelta(days=ld.weekday())
                    out.append({
                        "symbol": meta[0], "name": meta[1], "group": meta[2], "subcat": meta[3], "kind": "spread_bps",
                        "lastDate": last_d, "price": round(last_bp, 1),
                        "hi52": round(max(v for _, v in pts[-252:]), 1), "lo52": round(min(v for _, v in pts[-252:]), 1),
                        "perf": {
                            "1D": round(last_bp - prev_bp, 1),
                            "WTD": _dbp((mon - datetime.timedelta(days=1)).isoformat()),
                            "1W": _dbp((ld - datetime.timedelta(days=7)).isoformat()),
                            "MTD": _dbp((ld.replace(day=1) - datetime.timedelta(days=1)).isoformat()),
                            "1M": _dbp((ld - datetime.timedelta(days=30)).isoformat()),
                            "3M": _dbp((ld - datetime.timedelta(days=91)).isoformat()),
                            "6M": _dbp((ld - datetime.timedelta(days=182)).isoformat()),
                            "YTD": _dbp(f"{ld.year - 1}-12-31"),
                            "1Y": _dbp((ld - datetime.timedelta(days=365)).isoformat()),
                        },
                        "spark": [v for _, v in pts[-260:]], "intraday": [], "prevClose": round(prev_bp, 1)
                    })
                elif meta[0] in prior_items:
                    out.append(prior_items[meta[0]])
            except Exception:
                if meta[0] in prior_items:
                    out.append(prior_items[meta[0]])
        elif res is not None:
            old = prior_items.get(meta[0], {})
            if "perf_local" in old:
                res["perf_local"] = old["perf_local"]
            if "ccy" in old:
                res["ccy"] = old["ccy"]
            out.append(res)
        elif meta[0] in prior_items:
            out.append(prior_items[meta[0]])

    fred_out = fetch_rates_and_credits(FRED_META)

    as_of = max((x["lastDate"] for x in out), default=datetime.date.today().isoformat())
    payload = {"asOf": as_of, "items": out}
    with open("market_data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print(f"Updated {len(out)} instruments as of {as_of} -> market_data.json")


def _fetch_spread_item(meta):
    sym, name, group, subcat, _ = meta
    try:
        cached = FRED_OBS_CACHE.get(sym)
        if not cached:
            return None
        pts = [(d, round(v * 100.0, 1)) for d, v in cached[-560:]]
        if not pts:
            return None
        last_d, last_bp = pts[-1]
        prev_bp = pts[-2][1] if len(pts) >= 2 else last_bp
        ld = datetime.date.fromisoformat(last_d)
        def _dbp(tdt):
            c = [i for i, (d, _) in enumerate(pts[:-1]) if d <= tdt]
            return round(last_bp - pts[c[-1]][1], 1) if c else None
        mon = ld - datetime.timedelta(days=ld.weekday())
        return {
            "symbol": sym, "name": name, "group": group, "subcat": subcat, "kind": "spread_bps",
            "lastDate": last_d, "price": round(last_bp, 1),
            "hi52": round(max(v for _, v in pts[-252:]), 1), "lo52": round(min(v for _, v in pts[-252:]), 1),
            "perf": {
                "1D": round(last_bp - prev_bp, 1),
                "WTD": _dbp((mon - datetime.timedelta(days=1)).isoformat()),
                "1W": _dbp((ld - datetime.timedelta(days=7)).isoformat()),
                "MTD": _dbp((ld.replace(day=1) - datetime.timedelta(days=1)).isoformat()),
                "1M": _dbp((ld - datetime.timedelta(days=30)).isoformat()),
                "3M": _dbp((ld - datetime.timedelta(days=91)).isoformat()),
                "6M": _dbp((ld - datetime.timedelta(days=182)).isoformat()),
                "YTD": _dbp(f"{ld.year - 1}-12-31"),
                "1Y": _dbp((ld - datetime.timedelta(days=365)).isoformat()),
            },
            "spark": [v for _, v in pts[-260:]], "intraday": [], "prevClose": round(prev_bp, 1)
        }
    except Exception:
        return None


def run_refresh():
    import time as _time
    t0 = _time.time()
    print(f"[{_time.strftime('%H:%M:%S')}] Refreshing live data (Python fast mode)...", flush=True)
    ht = open(HTML_FILE, "r", encoding="utf-8").read() if os.path.exists(HTML_FILE) else None
    cur_prior = dict(prior_items)
    if ht:
        m = re.search(r"/\* __INITIAL_DATA_START__ \*/\s*const INITIAL_DATA = (\{.*?\});\s*/\* __INITIAL_DATA_END__ \*/", ht, flags=re.S)
        if m:
            try:
                cur_prior = {x["symbol"]: x for x in json.loads(m.group(1)).get("items", [])}
            except Exception:
                pass

    loaded_mc = _load_market_hist_cache()
    MARKET_HIST_CACHE.clear()
    MARKET_HIST_CACHE.update(loaded_mc)
    y_cached_cnt = sum(1 for v in MARKET_HIST_CACHE.get("yahoo", {}).values() if len(v) >= 260)
    y_mode_lbl = f"incremental 1mo · {y_cached_cnt} cached" if y_cached_cnt else "initial 2Y seed"
    print(f"  [1/4] Fetching Yahoo Finance ({y_mode_lbl}), US Treasury & DE10Y...", flush=True)
    spread_metas = [m for m in ITEMS if m[4] == "spread_bps"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        f_yahoo = ex.submit(lambda: list(ex.map(fetch_one, ITEMS)))
        f_ust   = ex.submit(fetch_us_treasury_curve, cur_prior)
        f_de10  = ex.submit(fetch_de10y_bundesbank, cur_prior.get("DE10Y"))
        res_list = f_yahoo.result()
        u_fresh  = f_ust.result()
        d_fresh  = f_de10.result()

    print("  [2/4] Fetching NY Fed SOFR & FRED Credit Spreads...", flush=True)
    FRED_OBS_CACHE.clear()
    cur_fred_meta = FRED_META
    if ht:
        mf = re.search(r"/\* __FRED_DATA_START__ \*/\s*const FRED_FIXED_INCOME = (\[.*?\]);\s*/\* __FRED_DATA_END__ \*/", ht, flags=re.S)
        if mf:
            try:
                cur_fred_meta = json.loads(mf.group(1))
            except Exception:
                pass
    f_out = fetch_rates_and_credits(cur_fred_meta)
    synced_cnt = sum(1 for x in f_out if x.get("chgMap") and x.get("spark"))
    print(f"        FRED & Rates synced: {synced_cnt}/{len(f_out)} (cached OAS: {len(FRED_OBS_CACHE)})", flush=True)
    _save_market_hist_cache(MARKET_HIST_CACHE)
    spread_res = [_fetch_spread_item(m) for m in spread_metas]
    spread_map = {r["symbol"]: r for r in spread_res if r is not None}

    fresh_out = []
    for m_item, r_item in zip(ITEMS, res_list):
        sym = m_item[0]
        if sym in u_fresh:
            fresh_out.append(u_fresh[sym])
        elif sym == "DE10Y" and d_fresh is not None:
            fresh_out.append(d_fresh)
        elif sym in spread_map:
            fresh_out.append(spread_map[sym])
        elif r_item is not None:
            old = cur_prior.get(sym, {})
            if "perf_local" in old:
                r_item["perf_local"] = old["perf_local"]
            if "ccy" in old:
                r_item["ccy"] = old["ccy"]
            fresh_out.append(r_item)
        elif sym in cur_prior:
            fresh_out.append(cur_prior[sym])

    ao = max((x["lastDate"] for x in fresh_out), default=datetime.date.today().isoformat())
    pl = {"asOf": ao, "items": fresh_out}
    with open("market_data.json", "w", encoding="utf-8") as f:
        json.dump(pl, f, ensure_ascii=False)

    print("  [3/4] Fetching live RSS headlines & economic calendar...", flush=True)
    prior_comm = None
    if ht:
        mc = re.search(r"/\* __COMMENTARY_DATA_START__ \*/\s*const COMMENTARY_DATA = (\{.*?\});\s*/\* __COMMENTARY_DATA_END__ \*/", ht, flags=re.S)
        if mc:
            try:
                prior_comm = json.loads(mc.group(1))
            except Exception:
                pass
    c_out = build_commentary_data(pl, f_out, prior_comm)

    print("  [4/4] Writing updated HTML...", flush=True)
    if ht:
        nh = re.sub(
            r"/\* __INITIAL_DATA_START__ \*/.*?/\* __INITIAL_DATA_END__ \*/",
            lambda _: f"/* __INITIAL_DATA_START__ */\n    const INITIAL_DATA = {json.dumps(pl, ensure_ascii=False)};\n    /* __INITIAL_DATA_END__ */",
            ht, count=1, flags=re.S
        )
        nh = re.sub(
            r"/\* __FRED_DATA_START__ \*/.*?/\* __FRED_DATA_END__ \*/",
            lambda _: f"/* __FRED_DATA_START__ */\n    const FRED_FIXED_INCOME = {json.dumps(f_out, ensure_ascii=False)};\n    /* __FRED_DATA_END__ */",
            nh, count=1, flags=re.S
        )
        nh = re.sub(
            r"/\* __COMMENTARY_DATA_START__ \*/.*?/\* __COMMENTARY_DATA_END__ \*/",
            lambda _: f"/* __COMMENTARY_DATA_START__ */\n    const COMMENTARY_DATA = {json.dumps(c_out, ensure_ascii=False)};\n    /* __COMMENTARY_DATA_END__ */",
            nh, count=1, flags=re.S
        )
        with open(HTML_FILE, "w", encoding="utf-8") as f:
            f.write(nh)
    print(f"[{_time.strftime('%H:%M:%S')}] Refresh complete in {_time.time()-t0:.1f}s ({len(fresh_out)} instruments, as of {ao}).", flush=True)
    return pl, f_out, c_out


if __name__ == "__main__":
    run_refresh()
