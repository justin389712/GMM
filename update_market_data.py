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
SNAPSHOT_FILE = "live_snapshot.json"
JSON_ONLY = "--json-only" in sys.argv[1:]
ITEMS = [["^GSPC", "S&P 500 Index", "Indicators", "Equities", "level_pct"], ["^DJI", "Dow Jones Industrial Average", "Indicators", "Equities", "level_pct"], ["^NDX", "Nasdaq-100 Index", "Indicators", "Equities", "level_pct"], ["^IXIC", "Nasdaq Composite Index", "Indicators", "Equities", "level_pct"], ["^RUT", "Russell 2000 Index", "Indicators", "Equities", "level_pct"], ["^SOX", "PHLX Semiconductor Index", "Indicators", "Equities", "level_pct"], ["^STOXX", "STOXX Europe 600", "Indicators", "Equities", "level_pct"], ["^STOXX50E", "EURO STOXX 50", "Indicators", "Equities", "level_pct"], ["^FTSE", "FTSE 100 (UK)", "Indicators", "Equities", "level_pct"], ["^GDAXI", "DAX 40 (Germany)", "Indicators", "Equities", "level_pct"], ["^FCHI", "CAC 40 (France)", "Indicators", "Equities", "level_pct"], ["^SSMI", "Swiss Market Index (SMI)", "Indicators", "Equities", "level_pct"], ["^IBEX", "IBEX 35 (Spain)", "Indicators", "Equities", "level_pct"], ["FTSEMIB.MI", "FTSE MIB (Italy)", "Indicators", "Equities", "level_pct"], ["^N225", "Nikkei 225 (Japan)", "Indicators", "Equities", "level_pct"], ["^HSI", "Hang Seng Index (HK)", "Indicators", "Equities", "level_pct"], ["^HSCE", "Hang Seng China Enterprises", "Indicators", "Equities", "level_pct"], ["HSTECH.HK", "Hang Seng TECH Index", "Indicators", "Equities", "level_pct"], ["000300.SS", "CSI 300 Index (China A)", "Indicators", "Equities", "level_pct"], ["000001.SS", "Shanghai Composite Index", "Indicators", "Equities", "level_pct"], ["399006.SZ", "ChiNext Index (Shenzhen)", "Indicators", "Equities", "level_pct"], ["^KS11", "KOSPI (South Korea)", "Indicators", "Equities", "level_pct"], ["^TWII", "Taiwan Weighted (TAIEX)", "Indicators", "Equities", "level_pct"], ["^NSEI", "Nifty 50 (India)", "Indicators", "Equities", "level_pct"], ["^AXJO", "S&P/ASX 200 (Australia)", "Indicators", "Equities", "level_pct"], ["^STI", "Straits Times Index (SG)", "Indicators", "Equities", "level_pct"], ["^GSPTSE", "S&P/TSX Composite (Canada)", "Indicators", "Equities", "level_pct"], ["^BVSP", "Bovespa Index (Brazil)", "Indicators", "Equities", "level_pct"], ["^MXX", "IPC Mexico Index", "Indicators", "Equities", "level_pct"], ["ES=F", "E-Mini S&P 500 Futures", "Indicators", "Equity Futures", "level_pct"], ["NQ=F", "E-Mini Nasdaq-100 Futures", "Indicators", "Equity Futures", "level_pct"], ["YM=F", "Mini Dow Jones Futures", "Indicators", "Equity Futures", "level_pct"], ["RTY=F", "E-Mini Russell 2000 Futures", "Indicators", "Equity Futures", "level_pct"], ["NKD=F", "Nikkei 225 USD Futures", "Indicators", "Equity Futures", "level_pct"], ["^VIX", "CBOE VIX Index", "Indicators", "Volatility", "level_pts"], ["^VXN", "CBOE Nasdaq-100 Vol (VXN)", "Indicators", "Volatility", "level_pts"], ["^VIX3M", "CBOE S&P 500 3M Vol (VIX3M)", "Indicators", "Volatility", "level_pts"], ["^SKEW", "CBOE SKEW Index", "Indicators", "Volatility", "level_pts"], ["^OVX", "CBOE Crude Oil Vol (OVX)", "Indicators", "Volatility", "level_pts"], ["^GVZ", "CBOE Gold Vol (GVZ)", "Indicators", "Volatility", "level_pts"], ["DX-Y.NYB", "US Dollar Index (DXY)", "Indicators", "FX", "level_pct"], ["EURUSD=X", "EUR / USD", "Indicators", "FX", "level_pct"], ["USDJPY=X", "USD / JPY", "Indicators", "FX", "level_pct"], ["GBPUSD=X", "GBP / USD", "Indicators", "FX", "level_pct"], ["USDCHF=X", "USD / CHF", "Indicators", "FX", "level_pct"], ["AUDUSD=X", "AUD / USD", "Indicators", "FX", "level_pct"], ["USDCAD=X", "USD / CAD", "Indicators", "FX", "level_pct"], ["NZDUSD=X", "NZD / USD", "Indicators", "FX", "level_pct"], ["EURJPY=X", "EUR / JPY", "Indicators", "FX", "level_pct"], ["EURGBP=X", "EUR / GBP", "Indicators", "FX", "level_pct"], ["HKD=X", "USD / HKD", "Indicators", "EM FX (Asia)", "level_pct"], ["SGD=X", "USD / SGD", "Indicators", "EM FX (Asia)", "level_pct"], ["TWD=X", "USD / TWD", "Indicators", "EM FX (Asia)", "level_pct"], ["KRW=X", "USD / KRW", "Indicators", "EM FX (Asia)", "level_pct"], ["INR=X", "USD / INR", "Indicators", "EM FX (Asia)", "level_pct"], ["MXN=X", "USD / MXN", "Indicators", "EM FX (LatAm)", "level_pct"], ["BRL=X", "USD / BRL", "Indicators", "EM FX (LatAm)", "level_pct"], ["6E=F", "Euro FX Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["6J=F", "Japanese Yen Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["6B=F", "British Pound Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["6A=F", "Australian Dollar Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["6C=F", "Canadian Dollar Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["6S=F", "Swiss Franc Futures (CME)", "Indicators", "FX Futures", "level_pct"], ["SI=F", "Silver Futures", "Indicators", "Commodities", "level_pct"], ["PL=F", "Platinum Futures", "Indicators", "Commodities", "level_pct"], ["PA=F", "Palladium Futures", "Indicators", "Commodities", "level_pct"], ["BZ=F", "Brent Crude Futures", "Indicators", "Commodities", "level_pct"], ["NG=F", "Natural Gas Futures", "Indicators", "Commodities", "level_pct"], ["RB=F", "RBOB Gasoline Futures", "Indicators", "Commodities", "level_pct"], ["HO=F", "Heating Oil Futures", "Indicators", "Commodities", "level_pct"], ["ZC=F", "Corn Futures", "Indicators", "Commodities", "level_pct"], ["ZW=F", "Wheat Futures", "Indicators", "Commodities", "level_pct"], ["ZS=F", "Soybean Futures", "Indicators", "Commodities", "level_pct"], ["KC=F", "Coffee Futures", "Indicators", "Commodities", "level_pct"], ["SB=F", "Sugar #11 Futures", "Indicators", "Commodities", "level_pct"], ["CC=F", "Cocoa Futures", "Indicators", "Commodities", "level_pct"], ["LE=F", "Live Cattle Futures", "Indicators", "Commodities", "level_pct"], ["HE=F", "Lean Hogs Futures", "Indicators", "Commodities", "level_pct"], ["GC=F", "Gold Futures", "Indicators", "Commodities", "level_pct"], ["CL=F", "WTI Crude Futures", "Indicators", "Commodities", "level_pct"], ["HG=F", "Copper Futures", "Indicators", "Commodities", "level_pct"], ["ALI=F", "Aluminum Futures", "Indicators", "Commodities", "level_pct"], ["BTC-USD", "Bitcoin Spot (USD)", "Indicators", "Digital", "level_pct"], ["ETH-USD", "Ethereum Spot (USD)", "Indicators", "Digital", "level_pct"], ["SOL-USD", "Solana Spot (USD)", "Indicators", "Digital", "level_pct"], ["QQQE", "Direxion Nasdaq-100 Equal Wt", "US Equities", "Nasdaq Equal Weight", "etf"], ["EWI", "iShares MSCI Italy", "Global Equities", "Italy", "etf"], ["EWP", "iShares MSCI Spain", "Global Equities", "Spain", "etf"], ["VPL", "Vanguard FTSE Pacific", "Global Equities", "Asia-Pacific", "etf"], ["INDA", "iShares MSCI India", "Global Equities", "India", "etf"], ["ASHR", "Xtrackers Harvest CSI 300 China A", "Global Equities", "China A-Shares", "etf"], ["CNXT", "VanEck ChiNext ETF", "Global Equities", "China ChiNext", "etf"], ["MCHI", "iShares MSCI China", "Global Equities", "China", "etf"], ["IUSG", "iShares Core S&P US Growth", "US Equities", "Broad Growth", "etf"], ["IUSV", "iShares Core S&P US Value", "US Equities", "Broad Value", "etf"], ["VOO", "Vanguard S&P 500", "US Equities", "Large Cap Core", "etf"], ["QQQ", "Invesco QQQ (Nasdaq 100)", "US Equities", "Large Cap Tech", "etf"], ["RSP", "Invesco S&P 500 Equal Weight", "US Equities", "Equal Weight", "etf"], ["DIA", "SPDR Dow Jones Industrial", "US Equities", "Blue Chip", "etf"], ["IJH", "iShares Core S&P Mid-Cap", "US Equities", "Mid Cap Core", "etf"], ["IWM", "iShares Russell 2000", "US Equities", "Small Cap Core", "etf"], ["VUG", "Vanguard Growth", "US Equities", "Large Growth", "etf"], ["VTV", "Vanguard Value", "US Equities", "Large Value", "etf"], ["VOT", "Vanguard Mid-Cap Growth", "US Equities", "Mid Growth", "etf"], ["VOE", "Vanguard Mid-Cap Value", "US Equities", "Mid Value", "etf"], ["VBK", "Vanguard Small-Cap Growth", "US Equities", "Small Growth", "etf"], ["VBR", "Vanguard Small-Cap Value", "US Equities", "Small Value", "etf"], ["MTUM", "iShares MSCI USA Momentum", "US Equities", "Factor: Momentum", "etf"], ["SPHQ", "Invesco S&P 500 Quality", "US Equities", "Factor: Quality", "etf"], ["USMV", "iShares MSCI USA Min Vol", "US Equities", "Factor: Min Vol", "etf"], ["VIG", "Vanguard Dividend Appreciation", "US Equities", "Factor: Div Growth", "etf"], ["XLK", "Technology Select Sector", "US Sectors", "Tech", "etf"], ["SOXX", "iShares Semiconductor", "US Sectors", "Semiconductors", "etf"], ["SMH", "VanEck Semiconductor", "US Sectors", "Semiconductors", "etf"], ["XLC", "Comm Services Select Sector", "US Sectors", "Comm Services", "etf"], ["XLY", "Cons Discretionary Select", "US Sectors", "Cons Disc", "etf"], ["XLF", "Financial Select Sector", "US Sectors", "Financials", "etf"], ["XLV", "Health Care Select Sector", "US Sectors", "Health Care", "etf"], ["XLI", "Industrial Select Sector", "US Sectors", "Industrials", "etf"], ["XLE", "Energy Select Sector", "US Sectors", "Energy", "etf"], ["XLP", "Cons Staples Select Sector", "US Sectors", "Cons Staples", "etf"], ["XLU", "Utilities Select Sector", "US Sectors", "Utilities", "etf"], ["XLB", "Materials Select Sector", "US Sectors", "Materials", "etf"], ["XLRE", "Real Estate Select Sector", "US Sectors", "Real Estate", "etf"], ["VT", "Vanguard Total World Stock", "Global Equities", "Global All-Cap", "etf"], ["URTH", "iShares MSCI World (DM)", "Global Equities", "Developed World", "etf"], ["VXUS", "Vanguard Total Intl ex-US", "Global Equities", "Intl All-Cap", "etf"], ["VEA", "Vanguard FTSE Developed", "Global Equities", "Developed ex-US", "etf"], ["VSS", "Vanguard FTSE ex-US Small", "Global Equities", "Intl Small-Cap", "etf"], ["IEMG", "iShares Core MSCI EM", "Global Equities", "Emerging Markets", "etf"], ["EFG", "iShares MSCI EAFE Growth", "Global Equities", "DM ex-US Growth", "etf"], ["EFV", "iShares MSCI EAFE Value", "Global Equities", "DM ex-US Value", "etf"], ["IQLT", "iShares MSCI Intl Quality", "Global Equities", "Intl Quality", "etf"], ["VYMI", "Vanguard Intl High Div Yield", "Global Equities", "Intl High Div", "etf"], ["FEZ", "SPDR EURO STOXX 50", "Global Equities", "Eurozone", "etf"], ["VGK", "Vanguard FTSE Europe", "Global Equities", "Europe Broad", "etf"], ["EWU", "iShares MSCI United Kingdom", "Global Equities", "UK", "etf"], ["EWG", "iShares MSCI Germany", "Global Equities", "Germany", "etf"], ["EWQ", "iShares MSCI France", "Global Equities", "France", "etf"], ["EWL", "iShares MSCI Switzerland", "Global Equities", "Switzerland", "etf"], ["EWJ", "iShares MSCI Japan", "Global Equities", "Japan", "etf"], ["EWY", "iShares MSCI South Korea", "Global Equities", "South Korea", "etf"], ["EWT", "iShares MSCI Taiwan", "Global Equities", "Taiwan", "etf"], ["EWZ", "iShares MSCI Brazil", "Global Equities", "Brazil", "etf"], ["ILF", "iShares Latin America 40", "Global Equities", "LatAm", "etf"], ["SGOV", "iShares 0-3M Treasury", "Fixed Income", "Cash / T-Bills", "etf"], ["SHY", "iShares 1-3Y Treasury", "Fixed Income", "UST Short", "etf"], ["IEI", "iShares 3-7Y Treasury", "Fixed Income", "UST Belly", "etf"], ["IEF", "iShares 7-10Y Treasury", "Fixed Income", "UST Intermediate", "etf"], ["TLH", "iShares 10-20Y Treasury", "Fixed Income", "UST 10-20Y", "etf"], ["TLT", "iShares 20+Y Treasury", "Fixed Income", "UST Long", "etf"], ["SCHP", "Schwab U.S. TIPS", "Fixed Income", "Inflation-Linked", "etf"], ["VTIP", "Vanguard Short-Term TIPS", "Fixed Income", "Short TIPS", "etf"], ["AGGG.L", "iShares Global Agg Bond (Unhedged)", "Fixed Income", "Global Agg Unhedged", "etf"], ["AGGU.L", "iShares Global Agg Bond (USD Hedged)", "Fixed Income", "Global Agg Hedged", "etf"], ["AGG", "iShares Core U.S. Aggregate", "Fixed Income", "US Aggregate", "etf"], ["MBB", "iShares Agency MBS", "Fixed Income", "Securitized MBS", "etf"], ["LQDW", "iShares LQD Premium Income+", "Fixed Income", "IG BuyWrite / Income", "etf"], ["VTC", "Vanguard Total Corporate Bond", "Fixed Income", "IG Broad Corp", "etf"], ["VCSH", "Vanguard Short-Term Corp Bond", "Fixed Income", "IG Short (1-5Y)", "etf"], ["VCIT", "Vanguard Interm-Term Corp Bond", "Fixed Income", "IG Interm (5-10Y)", "etf"], ["VCLT", "Vanguard Long-Term Corp Bond", "Fixed Income", "IG Long (10+Y)", "etf"], ["LQD", "iShares iBoxx $ IG Corp", "Fixed Income", "IG Broad", "etf"], ["LQDH", "iShares Rate Hedged IG Corp", "Fixed Income", "IG Rate-Hedged", "etf"], ["FLOT", "iShares Floating Rate Bond", "Fixed Income", "IG Floating", "etf"], ["JAAA", "Janus Henderson AAA CLO", "Fixed Income", "CLO AAA", "etf"], ["JA", "Janus Henderson AA-A CLO", "Fixed Income", "CLO AA-A", "etf"], ["JBBB", "Janus Henderson B-BBB CLO", "Fixed Income", "CLO Mezz", "etf"], ["QLTA", "iShares Aaa - A Rated Corp Bond", "Fixed Income", "IG Rating: AAA-A", "etf"], ["LQDB", "iShares BBB Rated Corp Bond", "Fixed Income", "IG Rating: BBB", "etf"], ["HYBB", "iShares BB Rated Corp Bond", "Fixed Income", "HY Rating: BB", "etf"], ["XB", "BondBloxx B-Rated USD HY", "Fixed Income", "HY Rating: B", "etf"], ["XCCC", "BondBloxx CCC-Rated USD HY", "Fixed Income", "HY Rating: CCC", "etf"], ["HYG", "iShares iBoxx $ High Yield", "Fixed Income", "HY Broad", "etf"], ["USHY", "iShares Broad USD High Yield", "Fixed Income", "HY Broad USD", "etf"], ["HYGW", "iShares HY Corp Bond BuyWrite", "Fixed Income", "HY BuyWrite / Income", "etf"], ["SHYG", "iShares 0-5Y High Yield", "Fixed Income", "HY Short", "etf"], ["FALN", "iShares Fallen Angels USD", "Fixed Income", "HY Fallen Angels", "etf"], ["HYGH", "iShares Rate Hedged HY", "Fixed Income", "HY Rate-Hedged", "etf"], ["BKLN", "Invesco Senior Loan", "Fixed Income", "Leveraged Loans", "etf"], ["PFF", "iShares Preferred & Income", "Fixed Income", "Preferreds", "etf"], ["ICVT", "iShares Convertible Bond", "Fixed Income", "Convertibles", "etf"], ["BIZD", "VanEck BDC Income", "Fixed Income", "Private Credit / BDC", "etf"], ["BNDX", "Vanguard Total Intl Bond", "Fixed Income", "DM Agg Hedged", "etf"], ["EMB", "iShares J.P. Morgan USD EM", "Fixed Income", "EM Sovereign USD", "etf"], ["CEMB", "iShares J.P. Morgan EM Corp", "Fixed Income", "EM Corporate USD", "etf"], ["EMLC", "VanEck J.P. Morgan EM Local", "Fixed Income", "EM Local Ccy", "etf"], ["EMHY", "iShares J.P. Morgan EM HY", "Fixed Income", "EM High Yield", "etf"], ["PDBC", "Invesco Optimum Yield Commodity", "Commodities & Alts", "Optimum Yield K-1 Free", "etf"], ["COMT", "iShares GSCI Dynamic Roll Commodity", "Commodities & Alts", "GSCI Dynamic Roll", "etf"], ["HGER", "Harbor Commodity All-Weather", "Commodities & Alts", "All-Weather Quant", "etf"], ["BCI", "abrdn Bloomberg All Commodity", "Commodities & Alts", "Broad Commodity", "etf"], ["CERY", "SPDR Enhanced Roll Commodity", "Commodities & Alts", "Commodity Roll", "etf"], ["USO", "United States Oil Fund", "Commodities & Alts", "WTI Crude", "etf"], ["BNO", "United States Brent Oil Fund", "Commodities & Alts", "Brent Crude", "etf"], ["UNG", "United States Natural Gas", "Commodities & Alts", "Natural Gas", "etf"], ["GLDM", "SPDR Gold MiniShares", "Commodities & Alts", "Gold", "etf"], ["SIVR", "abrdn Physical Silver", "Commodities & Alts", "Silver", "etf"], ["REET", "iShares Global REIT", "Commodities & Alts", "Global Real Estate", "etf"], ["IBIT", "iShares Bitcoin Trust", "Commodities & Alts", "Digital Assets", "etf"], ["VXX", "iPath S&P 500 VIX ST Futures", "Commodities & Alts", "Volatility", "etf"], ["DE10Y", "Germany 10Y Bund Yield (BBk)", "Indicators", "Rates (%)", "yield_bps"], ["ZT=F", "US 2Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZF=F", "US 5Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZN=F", "US 10Y T-Note Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZB=F", "US 30Y T-Bond Futures (CBOT)", "Indicators", "Rates Futures", "level_pct"], ["ZQ=F", "30-Day Fed Funds Futures", "Indicators", "Rates Futures", "level_pct"], ["SR3=F", "3M SOFR Futures (CME)", "Indicators", "Rates Futures", "level_pct"], ["US3M", "US 3M T-Bill Yield (^IRX)", "Indicators", "Rates (%)", "yield_bps"], ["US2Y", "US 2Y Treasury Yield (UST)", "Indicators", "Rates (%)", "yield_bps"], ["US5Y", "US 5Y Treasury Yield (^FVX)", "Indicators", "Rates (%)", "yield_bps"], ["US10Y", "US 10Y Treasury Yield (^TNX)", "Indicators", "Rates (%)", "yield_bps"], ["US30Y", "US 30Y Treasury Yield (^TYX)", "Indicators", "Rates (%)", "yield_bps"], ["BAMLC0A1CAAA", "US AAA Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A2CAA", "US AA Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A3CA", "US Single-A Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A0CM", "US IG Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLC0A4CBBB", "US BBB Corp OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLEMCBPIOAS", "EM Corp Plus OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A1HYBB", "US BB High Yield OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A0HYM2", "US High Yield OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A2HYB", "US Single-B HY OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["BAMLH0A3HYC", "US CCC & Lower HY OAS (ICE BofA)", "Indicators", "Credit OAS (bps)", "spread_bps"], ["CNY=X", "USD / CNY", "Indicators", "FX", "fx"], ["USDCNH=X", "USD / CNH", "Indicators", "FX", "fx"], ["GOVT", "iShares U.S. Treasury Bond", "Fixed Income", "Treasuries & TIPS", "etf"], ["USIG", "iShares Broad USD IG Corp", "Fixed Income", "Investment Grade", "etf"]]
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

def _downsample_pts(arr, max_pts):
    if not arr or len(arr) <= max_pts:
        return arr
    n = len(arr)
    out = [arr[0]]
    for i in range(1, max_pts - 1):
        idx = round(i * (n - 1) / (max_pts - 1))
        out.append(arr[idx])
    out.append(arr[-1])
    return out

def _fetch_intraday_5d(sym, timeout=8):
    """Fetch 5d/15m intraday bars in one call -> (pts_1d, pts_wtd, pts_1w, prev_close)."""
    u2 = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=5d&interval=15m"
    with urllib.request.urlopen(urllib.request.Request(u2, headers=HEADERS), timeout=timeout) as r2:
        d2 = json.loads(r2.read().decode())["chart"]["result"][0]
    ts = d2.get("timestamp") or []
    cl = (d2.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    tz_off = d2.get("meta", {}).get("gmtoffset", 0) or 0
    days = {}
    for t, c in zip(ts, cl):
        if t is None or c is None:
            continue
        d_str = datetime.datetime.utcfromtimestamp(t + tz_off).strftime("%Y-%m-%d")
        days.setdefault(d_str, []).append(round(float(c), 4))
    if not days:
        return [], [], [], None
    s_days = sorted(days.keys())
    last_d = s_days[-1]
    ld_dt = datetime.date.fromisoformat(last_d)
    mon_d = (ld_dt - datetime.timedelta(days=ld_dt.weekday())).isoformat()
    pts_1d = _downsample_pts(days[last_d], 48)
    pts_wtd = _downsample_pts([v for d in s_days if d >= mon_d for v in days[d]], 60)
    pts_1w = _downsample_pts([v for d in s_days for v in days[d]], 72)
    pc = days[s_days[-2]][-1] if len(s_days) >= 2 and days[s_days[-2]] else d2.get("meta", {}).get("chartPreviousClose")
    return pts_1d, pts_wtd, pts_1w, (round(float(pc), 4) if pc is not None else None)

def _fetch_intraday_session_profile(sym="^GSPC", is_yield=False, timeout=8):
    """Fetch 2d/5m bars in US Eastern Time to prevent post-hoc causal hallucinations on equities and rates."""
    try:
        from zoneinfo import ZoneInfo as _ZI
        et_tz = _ZI("America/New_York")
    except Exception:
        et_tz = datetime.timezone(datetime.timedelta(hours=-5))
    try:
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=2d&interval=5m"
        with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=timeout) as r:
            res = json.loads(r.read().decode())["chart"]["result"][0]
        ts = res.get("timestamp") or []
        q0 = (res.get("indicators", {}).get("quote") or [{}])[0]
        cl = q0.get("close") or []
        op = q0.get("open") or cl
        hi = q0.get("high") or cl
        lo = q0.get("low") or cl
        by_day = {}
        for t, o, h, l, c in zip(ts, op, hi, lo, cl):
            if t is None or c is None:
                continue
            dt_et = datetime.datetime.fromtimestamp(t, tz=et_tz)
            d_str = dt_et.strftime("%Y-%m-%d")
            hm = dt_et.strftime("%H:%M")
            by_day.setdefault(d_str, []).append((hm, float(o if o is not None else c), float(h if h is not None else c), float(l if l is not None else c), float(c)))
        if not by_day:
            return ""
        s_days = sorted(by_day.keys())
        last_d = s_days[-1]
        bars = by_day[last_d]
        if len(bars) < 3:
            return ""
        prev_c = by_day[s_days[-2]][-1][4] if len(s_days) >= 2 and by_day[s_days[-2]] else res.get("meta", {}).get("chartPreviousClose")
        open_hm, open_px = bars[0][0], bars[0][1]
        hi_bar = max(bars, key=lambda x: x[2])
        lo_bar = min(bars, key=lambda x: x[3])
        end_hm, end_px = bars[-1][0], bars[-1][4]
        pre2 = [b for b in bars if b[0] <= "13:55"]
        post2 = [b for b in bars if b[0] >= "14:00"]
        phase_txt = ""
        if prev_c and pre2 and post2:
            if is_yield:
                pre2_bp = (pre2[-1][4] - prev_c) * 100.0
                post2_bp = (end_px - pre2[-1][4]) * 100.0
                phase_txt = f"; move by 13:55 ET: {pre2_bp:+.1f}bp, move 14:00-{end_hm} ET: {post2_bp:+.1f}bp"
            else:
                pre2_chg = (pre2[-1][4] / prev_c - 1.0) * 100.0
                post2_chg = (end_px / pre2[-1][4] - 1.0) * 100.0
                phase_txt = f"; move by 13:55 ET: {pre2_chg:+.2f}%, move 14:00-{end_hm} ET: {post2_chg:+.2f}%"
        dec = 3 if is_yield else 2
        suf = "%" if is_yield else ""
        pc_txt = f"prev_close {prev_c:.{dec}f}{suf}, " if prev_c else ""
        return (
            f"{sym} {last_d} intraday (ET): {pc_txt}open {open_px:.{dec}f}{suf} ({open_hm}), "
            f"high {hi_bar[2]:.{dec}f}{suf} ({hi_bar[0]}), low {lo_bar[3]:.{dec}f}{suf} ({lo_bar[0]}), "
            f"latest/close {end_px:.{dec}f}{suf} ({end_hm}){phase_txt}."
        )
    except Exception:
        return ""

def _fetch_commodity_etf_anchors(timeout=8):
    """Fetch clean, rollover-free ETF returns (GLD, SLV, CPER) to guard against Yahoo continuous futures rollover glitches."""
    def _one(sym):
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=10d&interval=1d"
            with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=timeout) as r:
                res = json.loads(r.read().decode())["chart"]["result"][0]
            cl = [float(c) for c in ((res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []) if c is not None]
            if len(cl) < 2:
                return sym, None
            p_now, p_prev = cl[-1], cl[-2]
            d1 = (p_now / p_prev - 1.0) * 100.0
            w1 = ((p_now / cl[-6] - 1.0) * 100.0) if len(cl) >= 6 else ((p_now / cl[0] - 1.0) * 100.0)
            return sym, {"price": round(p_now, 2), "1D": round(d1, 2), "1W": round(w1, 2)}
        except Exception:
            return sym, None
    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for sym, val in ex.map(_one, ("GLD", "SLV", "CPER")):
            if val:
                out[sym] = val
    return out

def _fetch_free_lead_text(url, max_chars=700, timeout=6):
    """Fetch lead paragraphs from free, non-paywalled market recap pages (CNBC/Yahoo/AP/Nasdaq). Never touches paywalls."""
    if not url or not url.startswith(("http://", "https://")):
        return ""
    ul = url.lower()
    free_hosts = ("cnbc.com", "finance.yahoo.com", "apnews.com", "nasdaq.com", "investinglive.com")
    blocked_hosts = ("wsj.com", "barrons.com", "marketwatch.com", "washingtonpost.com", "caixin.com", "caixinglobal.com", "ft.com", "bloomberg.com", "reuters.com", "news.google.com")
    if any(b in ul for b in blocked_hosts) or not any(h in ul for h in free_hosts):
        return ""
    try:
        import html as _h
        req = urllib.request.Request(url, headers={**HEADERS, "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(180000).decode("utf-8", errors="ignore")
        raw = re.sub(r"<(script|style|noscript|nav|header|footer)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        paras = re.findall(r"<p[^>]*>(.*?)</p>", raw, flags=re.S | re.I)
        kept = []
        total = 0
        skip_kw = re.compile(r"(cookie|subscribe|sign in|all rights reserved|privacy policy|terms of use|got a confidential news tip)", re.I)
        for p in paras:
            txt = re.sub(r"<[^>]+>", " ", p)
            txt = _h.unescape(re.sub(r"\s+", " ", txt)).strip()
            if len(txt) < 55 or skip_kw.search(txt):
                continue
            kept.append(txt)
            total += len(txt)
            if total >= max_chars or len(kept) >= 4:
                break
        return " ".join(kept)[:max_chars].strip()
    except Exception:
        return ""

def _clean_email_html(raw_html: str) -> str:
    """Strip CSS, scripts, tracking links, zero-width chars, and newsletter footers."""
    import html as _h
    from html.parser import HTMLParser

    class _TextExtractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.skip = False
            self.parts = []
        def handle_starttag(self, tag, attrs):
            if tag in ("style", "script", "head", "title"):
                self.skip = True
            elif tag in ("p", "div", "br", "tr", "li", "h1", "h2", "h3", "td"):
                self.parts.append("\n")
        def handle_endtag(self, tag):
            if tag in ("style", "script", "head", "title"):
                self.skip = False
        def handle_data(self, data):
            if not self.skip:
                self.parts.append(data)

    p = _TextExtractor()
    try:
        p.feed(raw_html or "")
    except Exception:
        return ""
    text = _h.unescape("".join(p.parts))
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[\u200b-\u200f\u00ad\u034f\ufeff]+", "", text)
    skip_phrases = (
        "unsubscribe", "privacy policy", "cookie policy", "all rights reserved",
        "view in browser", "advertise with us", "manage your newsletters",
        "update your email preferences", "dow jones & company", "terms of use",
        "copyright ©", "read in app", "forward to a friend",
    )
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    kept = [ln for ln in lines if len(ln) >= 3 and not any(sp in ln.lower() for sp in skip_phrases)]
    return "\n".join(kept)


def _match_approved_newsletter_publisher(from_hdr: str, subject: str):
    """Strict 5-publisher allowlist: WSJ, Barron's, MarketWatch, Washington Post, Axios ONLY."""
    f_low = (from_hdr or "").lower()
    s_low = (subject or "").lower()
    if any(k in f_low for k in ("wsj.com", "wall street journal", "interactive.wsj.com")):
        return "WSJ"
    if any(k in f_low for k in ("barrons.com", "barron's", "barrons")):
        return "Barron's"
    if any(k in f_low for k in ("marketwatch.com", "marketwatch")):
        return "MarketWatch"
    if any(k in f_low for k in ("washingtonpost.com", "washpost", "washington post")):
        return "WashPost"
    if any(k in f_low for k in ("axios.com", "axios")):
        return "Axios"
    # Fallback check if forwarded from user's own address with publisher clearly in subject
    if "wsj" in s_low or "wall street journal" in s_low:
        return "WSJ"
    if "barron" in s_low:
        return "Barron's"
    if "marketwatch" in s_low:
        return "MarketWatch"
    if "washington post" in s_low or "washpost" in s_low:
        return "WashPost"
    if "axios" in s_low:
        return "Axios"
    return None


def _fetch_gmail_newsletters(max_hours=24, max_emails=18, max_chars_per_email=2200, max_total_chars=18000):
    """Read-only IMAP pull of past 24h WSJ/Barron's/MarketWatch/WashPost/Axios newsletters from GMM-Feed label.
    Never marks messages read, never persists raw email text to disk/JSON, gracefully returns [] if unconfigured."""
    user = os.environ.get("GMAIL_USER", "").strip()
    pw = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    label = (os.environ.get("GMAIL_LABEL", "") or "GMM-Feed").strip()
    if not user or not pw:
        return []
    import imaplib, email
    from email.header import decode_header
    from email.utils import parsedate_to_datetime as _epdt

    def _dec(hdr_val):
        if not hdr_val:
            return ""
        parts = []
        for chunk, enc in decode_header(hdr_val):
            if isinstance(chunk, bytes):
                parts.append(chunk.decode(enc or "utf-8", errors="ignore"))
            else:
                parts.append(str(chunk))
        return "".join(parts).strip()

    skip_subj = re.compile(
        r"\b(health|wellness|lifestyle|recipe|cooking|crossword|puzzle|horoscope|sports|nfl|nba|soccer|movie|tv show|books|travel|weather|personal finance|retire|social security|mortgage rates today|real estate listings)\b",
        re.I,
    )
    now_ts = datetime.datetime.now(datetime.timezone.utc).timestamp()
    since_str = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)).strftime("%d-%b-%Y")

    results = []
    total_chars = 0
    M = None
    try:
        M = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=15)
        M.login(user, pw)
        # Try exact label, quoted label, and fallback [Gmail]/All Mail if label missing
        sel_ok = False
        for mbox in (f'"{label}"', label):
            typ, _ = M.select(mbox, readonly=True)
            if typ == "OK":
                sel_ok = True
                break
        if not sel_ok:
            print(f"[WARN] Gmail label '{label}' not found; skipping newsletter pull.")
            return []
        typ, data = M.search(None, f'(SINCE "{since_str}")')
        if typ != "OK" or not data or not data[0]:
            return []
        msg_ids = data[0].split()[-max_emails:]
        for mid in reversed(msg_ids):
            if total_chars >= max_total_chars:
                break
            typ, msg_data = M.fetch(mid, "(RFC822)")
            if typ != "OK" or not msg_data or not msg_data[0]:
                continue
            raw_bytes = msg_data[0][1]
            if not isinstance(raw_bytes, (bytes, bytearray)):
                continue
            msg = email.message_from_bytes(raw_bytes)
            from_hdr = _dec(msg.get("From", ""))
            subj = _dec(msg.get("Subject", ""))
            pub = _match_approved_newsletter_publisher(from_hdr, subj)
            if not pub or skip_subj.search(subj):
                continue
            date_hdr = msg.get("Date", "")
            date_lbl = ""
            if date_hdr:
                try:
                    dt_e = _epdt(date_hdr)
                    if dt_e.tzinfo is None:
                        dt_e = dt_e.replace(tzinfo=datetime.timezone.utc)
                    age_h = (now_ts - dt_e.timestamp()) / 3600.0
                    if age_h > max_hours:
                        continue
                    date_lbl = dt_e.astimezone(datetime.timezone(datetime.timedelta(hours=8))).strftime("%b %d %H:%M HKT")
                except Exception:
                    pass
            html_body, plain_body = "", ""
            if msg.is_multipart():
                for part in msg.walk():
                    ctype = (part.get_content_type() or "").lower()
                    disp = (part.get("Content-Disposition") or "").lower()
                    if "attachment" in disp:
                        continue
                    payload_b = part.get_payload(decode=True)
                    if not payload_b:
                        continue
                    cs = part.get_content_charset() or "utf-8"
                    txt = payload_b.decode(cs, errors="ignore")
                    if ctype == "text/html" and not html_body:
                        html_body = txt
                    elif ctype == "text/plain" and not plain_body:
                        plain_body = txt
            else:
                payload_b = msg.get_payload(decode=True)
                if payload_b:
                    cs = msg.get_content_charset() or "utf-8"
                    txt = payload_b.decode(cs, errors="ignore")
                    if (msg.get_content_type() or "").lower() == "text/html":
                        html_body = txt
                    else:
                        plain_body = txt
            cleaned = _clean_email_html(html_body) if html_body else re.sub(r"https?://\S+", "", plain_body or "").strip()
            cleaned = cleaned[:max_chars_per_email].strip()
            if len(cleaned) < 80:
                continue
            results.append({
                "publisher": pub,
                "subject": subj[:160],
                "received": date_lbl,
                "body": cleaned,
            })
            total_chars += len(cleaned)
        print(f"        Gmail '{label}' newsletters ingested (in-memory only): {len(results)} emails ({total_chars:,} chars)")
        return results
    except Exception as _gerr:
        print(f"[WARN] Gmail newsletter fetch skipped: {_gerr}")
        return []
    finally:
        if M is not None:
            try:
                M.logout()
            except Exception:
                pass


YAHOO_YIELD_PROXY = {
    "US3M": "^IRX",
    "US5Y": "^FVX",
    "US10Y": "^TNX",
    "US30Y": "^TYX",
}

def fetch_one(meta):
    sym, name, group, subcat, kind = meta
    if sym in ("US2Y", "DE10Y") or kind == "spread_bps":
        return None
    fetch_sym = YAHOO_YIELD_PROXY.get(sym, sym)
    cached_rows = MARKET_HIST_CACHE.get("yahoo", {}).get(sym) or []
    use_inc = len(cached_rows) >= 260
    try:
        y_range = "1mo" if use_inc else "2y"
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(fetch_sym)}?range={y_range}&interval=1d&events=div,split"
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
            _px_dec_short = 3 if kind == "yield_bps" else (6 if last_c < 0.1 else (4 if last_c < 10 else 2))
            return {
                "symbol": sym, "name": name, "group": group, "subcat": subcat, "kind": kind,
                "lastDate": last_d, "price": round(last_c, _px_dec_short),
                "hi52": None, "lo52": None,
                "perf": {"1D": p1d, "WTD": None, "1W": None, "MTD": None, "1M": None, "3M": None, "6M": None, "YTD": None, "1Y": None},
                "spark": [], "intraday": [], "prevClose": round(float(prev_c), 6 if abs(float(prev_c)) < 0.1 else 4) if prev_c is not None else None
            }
        series = [(d, dedup[d][0], dedup[d][1]) for d in sorted(dedup.keys())][-520:]
        if kind == "etf" and len(series) >= 2:
            _ev_divs = ((data.get("events") or {}).get("dividends") or {})
            _div_by_dt = {datetime.datetime.fromtimestamp(int(_k), tz=ex_tz).date().isoformat(): float(_v.get("amount") or 0.0) for _k, _v in _ev_divs.items()}
            _ld, _lc, _la = series[-1]
            _pd, _pc, _pa = series[-2]
            _da = _div_by_dt.get(_ld, 0.0)
            if _da > 0 and _pc > _da and abs(_pa - _pc) < 1e-4 and abs(_la - _lc) < 1e-4:
                _fac = (_pc - _da) / _pc
                series = [(_d, _c, _a * _fac if _d < _ld else _a) for _d, _c, _a in series]
        with _CACHE_LOCK:
            MARKET_HIST_CACHE["yahoo"][sym] = [[d, round(c, 6 if abs(c) < 0.1 else 5), round(a, 6 if abs(a) < 0.1 else 5)] for d, c, a in series]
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
            if rv is None or (kind != "yield_bps" and not rv): perf[k] = None
            elif kind == "yield_bps": perf[k] = round((cur - rv) * 100.0, 1)
            elif kind == "level_pts": perf[k] = round(cur - rv, 2)
            else: perf[k] = round((cur / rv - 1.0) * 100.0, 2)
        tail = [x[1] for x in series[-252:]]
        intraday, intraday_wtd, intraday_1w = [], [], []
        prev_close = series[-2][1] if len(series) >= 2 else data["meta"].get("chartPreviousClose")
        try:
            intraday, intraday_wtd, intraday_1w, pc_5d = _fetch_intraday_5d(fetch_sym, timeout=8)
            if pc_5d is not None:
                prev_close = pc_5d
        except Exception:
            pass
        _px_dec = 3 if kind == "yield_bps" else (6 if abs(last_c) < 0.1 else (4 if abs(last_c) < 10 else 2))
        _spark_dec = 3 if kind == "yield_bps" else None
        return {
            "symbol": sym, "name": name, "group": group, "subcat": subcat, "kind": kind,
            "lastDate": last_d, "price": round(last_c, _px_dec),
            "hi52": round(max(tail), _px_dec),
            "lo52": round(min(tail), _px_dec),
            "perf": perf, "spark": [round(x[2 if use_adj else 1], _spark_dec if _spark_dec is not None else (6 if abs(x[2 if use_adj else 1]) < 0.1 else 4)) for x in series[-260:]],
            "intraday": intraday, "intradayWtd": intraday_wtd, "intraday1w": intraday_1w,
            "prevClose": round(float(prev_close), 6 if abs(float(prev_close)) < 0.1 else 4) if prev_close is not None else None
        }
    except Exception:
        return None

# US3M/US5Y/US10Y/US30Y use Yahoo Finance (^IRX/^FVX/^TNX/^TYX); only US2Y uses US Treasury official curve.
UST_TENORS = [
    ("US2Y",  "2 Yr",  "US 2Y Treasury Yield (UST)"),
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
            intra_pts, intra_wtd, intra_1w, pc_val = [], [], [], round(prev_v, 3)
            y_proxy = {"US3M": "^IRX", "US5Y": "^FVX", "US10Y": "^TNX", "US30Y": "^TYX"}.get(sym)
            if y_proxy:
                try:
                    intra_pts, intra_wtd, intra_1w, pc_5d = _fetch_intraday_5d(y_proxy, timeout=7)
                    if pc_5d is not None:
                        pc_val = round(float(pc_5d), 4)
                except Exception:
                    pass
            out_map[sym] = {
                "symbol": sym, "name": name, "group": "Indicators",
                "subcat": "Rates (%)", "kind": "yield_bps", "lastDate": last_d,
                "price": round(last_v, 3), "hi52": round(max(tail), 3), "lo52": round(min(tail), 3),
                "perf": perf, "spark": [round(v, 3) for _, v in series[-260:]],
                "intraday": intra_pts, "intradayWtd": intra_wtd, "intraday1w": intra_1w,
                "prevClose": pc_val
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
        if not parsed_batch:
            import time as _time_fred
            print(f"        FRED CSV single-series fallback ({len(ids_list)} series, paced)...", flush=True)
            for sid, cosd in zip(ids_list, cosd_list):
                try:
                    s_url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={cosd}"
                    s_txt = _fred_http_get(s_url, transport="urllib", timeout_s=12)
                    s_obs = _parse_fred_csv_text(s_txt)
                    if s_obs:
                        parsed_batch[sid] = s_obs
                except Exception as se:
                    batch_errs.append(f"{sid}: {str(se)[:45]}")
                _time_fred.sleep(0.25)
            if parsed_batch:
                print(f"        FRED CSV single-series OK ({len(parsed_batch)}/{len(ids_list)} series)", flush=True)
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


def fetch_specialist_desk_rss():
    """Fetch dedicated institutional RSS headlines for HF (Hedge Funds), PRIVATE (PE & Private Credit), and FLOWS (ETF & Mutual Fund Flows)."""
    import http.client
    import time as _time
    import xml.etree.ElementTree as ET
    ua = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
    blocked = re.compile(r"(financial times|\bft\.com\b|\bft\b|bloomberg|reuters|wallstreetcn|华尔街见闻)", re.I)
    noise = re.compile(r"\b(football|basketball|nfl|nba|soccer|blue man group|christmas cheer|wedding|movie|celebrity|horoscope|playoff|video|altcoin|xrp|sol|zec|hype|doge|immigrants|bitcoin|crypto|ethereum|performance history|historical data|fund profile|nav history)\b", re.I)
    preferred_outlets = {
        "WSJ", "Wall Street Journal", "The Wall Street Journal", "Barron's", "Barrons", "MarketWatch",
        "CNBC", "Yahoo Finance", "ETF.com", "Morningstar", "ETF Database", "VettaFi", "ICI",
        "Hedge Fund Alpha", "Hedgeweek", "The Hedge Fund Journal", "Institutional Investor", "Pensions & Investments",
        "PEI Private Equity", "Private Equity International", "Private Equity Wire", "Alternative Credit Investor",
        "Private Debt Investor", "PitchBook", "PitchBook News & Analysis", "Seeking Alpha",
    }
    raw_queries = {
        "HF": '("hedge fund" OR "hedge funds" OR "multi-strategy" OR "prime brokerage" OR "Citco" OR "PivotalPath" OR "Hedgeweek" OR "Bridgewater" OR "Point72" OR "Brevan Howard") (returns OR performance OR inflows OR outflows OR positioning OR short OR macro OR quant) -football -sports when:14d',
        "PRIVATE": '("private equity" OR "private credit" OR "venture capital" OR "growth equity" OR "direct lending" OR "PE exit" OR "PE secondaries") (fundraising OR deal OR buyout OR exit OR IPO OR funding OR valuation OR ABF OR BDC OR Blackstone OR Apollo OR KKR OR Ares OR Sequoia OR Andreessen) -football -playoff when:10d',
        "FLOWS": '("ETF flows" OR "ETF inflows" OR "ETF outflows" OR "mutual fund flows" OR "US fund flows" OR "money market funds") -bitcoin -crypto -ethereum when:14d',
    }
    out = {"HF": [], "PRIVATE": [], "FLOWS": []}
    for _idx, (cat, q) in enumerate(raw_queries.items()):
        if _idx > 0:
            _time.sleep(0.4)
        try:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=en-US&gl=US&ceid=US:en"
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Connection": "close"})
            raw = b""
            for _attempt in range(2):
                try:
                    with urllib.request.urlopen(req, timeout=12) as resp:
                        raw = resp.read()
                    break
                except http.client.IncompleteRead as ir:
                    raw = ir.partial or b""
                    if raw and b"</item>" in raw:
                        break
            if not raw:
                continue
            try:
                root = ET.fromstring(raw)
            except ET.ParseError:
                # Salvage complete <item> elements if truncated
                last_item = raw.rfind(b"</item>")
                if last_item != -1:
                    root = ET.fromstring(raw[:last_item + 7] + b"</channel></rss>")
                else:
                    continue
            seen = set()
            items = []
            from email.utils import parsedate_to_datetime as _spec_pdt
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                src_el = item.find("source")
                src = (src_el.text or "").strip() if src_el is not None else ""
                if not title or blocked.search(src) or blocked.search(title) or noise.search(title):
                    continue
                clean_title = re.sub(r"\s+-\s+[^-]+$", "", title).strip()
                key = clean_title.lower()[:45]
                if key in seen:
                    continue
                seen.add(key)
                link = (item.findtext("link") or "").strip()
                if link and not link.startswith(("http://", "https://")):
                    link = ""
                pub_s = (item.findtext("pubDate") or "").strip()
                dt_lbl, ts_v = "", 0.0
                if pub_s:
                    try:
                        _dto = _spec_pdt(pub_s)
                        dt_lbl = _dto.strftime("%b %d")
                        ts_v = _dto.timestamp()
                        if (_time.time() - ts_v) > 14 * 86400:
                            continue
                    except Exception:
                        pass
                rank = 0 if any(p.lower() in src.lower() for p in preferred_outlets) else 1
                items.append((rank, -ts_v, clean_title, src, link, dt_lbl, ts_v))
            items.sort(key=lambda x: (x[0], x[1]))
            # For PRIVATE, diversify across PE, Private Credit, and VC/Growth Equity
            if cat == "PRIVATE" and len(items) >= 2:
                pe_it = next((x for x in items if re.search(r"private equity|\bPE\b|buyout|fundraising|exit", x[2], re.I)), None)
                pc_it = next((x for x in items if re.search(r"private credit|direct lending|BDC|private debt|ABF", x[2], re.I) and x != pe_it), None)
                vc_it = next((x for x in items if re.search(r"venture capital|\bVC\b|growth equity|startup|series [a-f]|IPO|Sequoia|Andreessen|a16z|AI funding", x[2], re.I) and x not in (pe_it, pc_it)), None)
                picked_priv = [x for x in [pe_it, pc_it, vc_it] if x]
                ordered = picked_priv + [x for x in items if x not in picked_priv]
                items = ordered
            out[cat] = [{"title": t, "source": s, "url": u, "date": d, "ts": tv} for _, _, t, s, u, d, tv in items[:4]]
        except Exception:
            out[cat] = []
    return out


def build_commentary_data(payload, fred_out, prior=None, fw_data=None):
    import html as _html, xml.etree.ElementTree as _ET
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    from email.utils import parsedate_to_datetime as _pdt

    items_by_sym = {x["symbol"]: x for x in payload.get("items", [])}
    fred_by_id = {x["id"]: x for x in fred_out}
    as_of = payload.get("asOf") or _dt.now().strftime("%Y-%m-%d")
    hkt_now = _dt.now(_tz(_td(hours=8)))
    hkt_stamp = hkt_now.strftime("%Y-%m-%d %H:%M HKT")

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

    # 1. Headline News: 6 Briefing-Aligned Categories (MARKETS, MACRO, POLICY, CORP, HF, PRIVATE)
    #    Combines direct real-time RSS (WSJ, MarketWatch, CNBC Economy/Top) + 24h breaking FOMC/macro query + paid/CN bridges.
    #    Strictly excludes FT, Bloomberg, and Reuters direct links.
    feeds = [
        # Direct official Dow Jones RSS feeds (real-time, direct wsj.com / marketwatch.com URLs, no login needed for RSS)
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", "MARKETS"),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/socialeconomyfeed", "MACRO"),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/socialpoliticsfeed", "POLICY"),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSWorldNews", None),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/WSJcomUSBusiness", "CORP"),
        ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSWSJD", "CORP"),
        ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", None),
        # Direct CNBC real-time Economy & Top News RSS
        ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258", "MACRO"),
        ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", None),
        # Barron's discontinued official RSS in 2019; dedicated 24h site:barrons.com GNews feed is the cleanest live bridge
        ("GNews", "https://news.google.com/rss/search?q=when:24h+site:barrons.com&hl=en-US&gl=US&ceid=US:en", "MARKETS"),
        # Caixin Global (English) via dedicated site:caixinglobal.com RSS bridge
        ("GNews", "https://news.google.com/rss/search?q=when:3d+site:caixinglobal.com+(China+OR+PBOC+OR+economy+OR+markets+OR+tariff+OR+stimulus+OR+yuan+OR+bond+OR+AI+OR+bank)&hl=en-US&gl=US&ceid=US:en", "MACRO"),
        # Chinese paid/institutional feeds explicitly requested by user: Caixin (财新网) & WallstreetCN (华尔街见闻)
        ("GNews", "https://news.google.com/rss/search?q=when:3d+site:caixin.com+(%E5%A4%AE%E8%A1%8C+OR+%E7%BE%8E%E8%81%94%E5%82%A8+OR+%E5%AE%8F%E8%A7%82+OR+%E8%82%A1%E5%B8%82+OR+%E5%80%BA%E5%B8%82+OR+%E6%B1%87%E7%8E%87+OR+%E5%85%B3%E7%A8%8E+OR+%E9%80%9A%E8%83%80+OR+AI+OR+%E7%A7%81%E5%8B%9F+OR+%E5%9F%BA%E9%87%91)&hl=zh-CN&gl=CN&ceid=CN:zh-Hans", "MACRO"),
        ("GNews", "https://news.google.com/rss/search?q=(site:wallstreetcn.com+OR+%22%E5%8D%8E%E5%B0%94%E8%A1%97%E8%A7%81%E9%97%BB%22)+when:3d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans", "MARKETS"),
        # 24h breaking central-bank & macro query + targeted HF / PRIVATE / Washington Post / Yahoo coverage
        ("GNews", "https://news.google.com/rss/search?q=(site:wsj.com+OR+site:marketwatch.com+OR+site:barrons.com+OR+site:cnbc.com+OR+site:finance.yahoo.com)+(%22Federal+Reserve%22+OR+%22Fed+minutes%22+OR+FOMC+OR+Powell+OR+CPI+OR+PCE+OR+payrolls+OR+%22rate+cut%22+OR+%22rate+hike%22)+when:1d&hl=en-US&gl=US&ceid=US:en", "MACRO"),
        ("GNews", "https://news.google.com/rss/search?q=(site:wsj.com+OR+site:barrons.com+OR+site:marketwatch.com+OR+site:cnbc.com)+(%22hedge+fund%22+OR+%22hedge+funds%22+OR+Citadel+OR+Millennium+OR+Bridgewater+OR+Point72+OR+%22multi-strategy%22)+when:10d&hl=en-US&gl=US&ceid=US:en", "HF"),
        ("GNews", "https://news.google.com/rss/search?q=(site:wsj.com+OR+site:barrons.com+OR+site:marketwatch.com+OR+site:cnbc.com)+(%22private+equity%22+OR+%22private+credit%22+OR+%22venture+capital%22+OR+%22direct+lending%22+OR+Blackstone+OR+Apollo+OR+KKR+OR+Ares+OR+%22Blue+Owl%22)+when:10d&hl=en-US&gl=US&ceid=US:en", "PRIVATE"),
        ("GNews", "https://news.google.com/rss/search?q=(site:washingtonpost.com+OR+site:finance.yahoo.com)+(Fed+OR+FOMC+OR+minutes+OR+tariff+OR+Trump+OR+Treasury+OR+inflation+OR+earnings)+when:2d&hl=en-US&gl=US&ceid=US:en", None),
    ]
    def _normalize_outlet(sp):
        s = (sp or "").strip()
        sl = s.lower()
        if any(k in sl for k in ("wall street journal", "wsj")):
            return ("WSJ", 1)
        if "marketwatch" in sl:
            return ("MarketWatch", 1)
        if "barron" in sl:
            return ("Barron's", 1)
        if "washington post" in sl:
            return ("Washington Post", 1)
        if "caixinglobal" in sl or "caixin global" in sl:
            return ("Caixin Global", 1)
        if "财新" in s or "caixin" in sl:
            return ("财新网", 1)
        if "华尔街见闻" in s or "wallstreetcn" in sl:
            return ("华尔街见闻", 1)
        if "cnbc" in sl:
            return ("CNBC", 2)
        if "yahoo finance" in sl or sl == "yahoo":
            return ("Yahoo Finance", 2)
        if sl in ("ap", "ap news", "associated press") or "associated press" in sl:
            return ("AP", 2)
        return (None, 0)

    fluff_kw = re.compile(r"(?:^opinion\s*\||\b(wedding|dating|horoscope|celebrity|recipe|movie|box office|nfl|nba|soccer|college football|playoff|lottery|gift guide|picking game|quiz|year that was|best stocks to buy|retire|social security|mortgage rates today|dune|film review)\b)", re.I)
    bellwether_kw = re.compile(r"\b(nvidia|apple|microsoft|amazon|alphabet|google|meta|tesla|oracle|tsmc|broadcom|micron|amd|intel|jpmorgan|goldman|morgan stanley|bofa|fedex|nike|walmart|exxon|chevron|berkshire|jensen huang|jamie dimon|tim cook|sam altman|elon musk)\b", re.I)
    tier0_macro_kw = re.compile(r"(?:\b(fomc|fed minutes|federal reserve|meeting minutes|powell|warsh|rate decision|rate cut|rate hike|cpi|pce|nonfarm|payrolls|jobs report|gdp|ecb|boj|pboc)\b|美联储|纪要|议息|降息|加息|鲍威尔|央行|人行|欧央行|日央行|非农|通胀|PMI)", re.I)
    high_impact_kw = re.compile(r"(?:\b(fed|fomc|minutes|federal reserve|warsh|williams|waller|ecb|lagarde|boj|ueda|pboc|boe|cpi|pce|gdp|payroll|inflation|tariff|trump|bessent|hearing|oil|treasury|credit|yield|dollar|nvidia|earnings|private equity|private credit|hedge fund)\b|美联储|央行|美股|美债|国债|黄金|原油|汇率|人民币|关税|通胀|英伟达|财报|私募|对冲基金)", re.I)
    hf_kw = re.compile(r"(?:\b(hedge fund|hedge funds|multi-strategy|citadel|millennium|bridgewater|point72|brevan howard|two sigma|d\.e\. shaw|pershing square|baupost|prime brokerage|citco|pivotalpath|hedgeweek|quant fund|macro fund)\b|对冲基金|量化私募)", re.I)
    private_kw = re.compile(r"(?:\b(private equity|private credit|venture capital|growth equity|direct lending|buyout|secondaries|blackstone|apollo|kkr|carlyle|ares|blue owl|bcred|bdc|private debt|asset-based finance|pe exit|pe fund)\b|私募股权|私募信贷|创投|风投|黑石|阿波罗|并购基金)", re.I)
    now_ts = _dt.now().timestamp()

    def classify_bucket(t, hint=None):
        if hf_kw.search(t):
            return ("HF", "purple")
        if private_kw.search(t):
            return ("PRIVATE", "indigo")
        # Daily market wrap headlines stay in MARKETS even when mentioning Fed minutes
        if re.search(r"\b(stock market news|stock market today|stocks continue|wall street|s&p 500|nasdaq futures|dow falls|dow rises)\b", t, re.I):
            return ("MARKETS", "sky")
        # Tier-0 central bank / macro releases take precedence over POLICY (e.g. Fed Minutes mentioning tariffs/Trump)
        if tier0_macro_kw.search(t):
            return ("MACRO", "rose")
        if re.search(r"(?:\b(hearing|testif|trump|vance|rubio|bessent|lutnick|tariff|trade war|white house|congress|senate|house democrats|treasury secretary|sanction|stimulus|fiscal|antitrust|strike|cuba|iran|ukraine|russia|putin|zelensky|veto|lawmaker|military|diplomat|election|strait of hormuz|nato|pentagon)\b|关税|特朗普|白宫|财政|刺激|监管|制裁|国务院|发改委|证监会|政治局)", t, re.I):
            return ("POLICY", "amber")
        if re.search(r"(?:\b(fed|inflation|jobs|unemployment|claims|retail sales|pmi|ism|economy|recession|central bank)\b|宏观|就业|失业|零售|经济|衰退)", t, re.I):
            return ("MACRO", "rose")
        if re.search(r"(?:\b(earnings|quarterly|revenue|eps|guidance|profit|ceo|jensen huang|jamie dimon|tim cook|sam altman|elon musk|nvidia|oracle|micron|tsmc|apple|microsoft|amazon|meta|tesla|broadcom|jpmorgan|goldman|chevron)\b|财报|业绩|营收|英伟达|苹果|微软|亚马逊|特斯拉|阿里|腾讯|字节|华为|芯片)", t, re.I):
            return ("CORP", "emerald")
        if re.search(r"(?:\b(stock market|stocks|s&p 500|dow|nasdaq|treasury yield|bond|oil|crude|natural-gas|natural gas|gold|copper|dollar|yen|euro|death cross|rally|slip)\b|美股|A股|港股|股市|美债|国债|收益率|黄金|原油|汇率|人民币|美元|日元|大宗商品)", t, re.I):
            return ("MARKETS", "sky")
        tone_map = {"MARKETS": "sky", "MACRO": "rose", "POLICY": "amber", "CORP": "emerald"}
        if hint in tone_map:
            return (hint, tone_map[hint])
        return ("MARKETS", "sky")

    all_candidates = []
    seen = set()
    import http.client as _hc
    req_hdrs = {**HEADERS, "Accept-Encoding": "identity", "Connection": "close"}

    def _fetch_rss(feed_tuple):
        src, url, hint = feed_tuple
        raw = b""
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=req_hdrs), timeout=10) as r:
                raw = r.read()
        except _hc.IncompleteRead as ir:
            raw = ir.partial or b""
        except Exception:
            return (src, hint, None)
        if not raw:
            return (src, hint, None)
        try:
            return (src, hint, _ET.fromstring(raw))
        except _ET.ParseError:
            li = raw.rfind(b"</item>")
            if li != -1:
                try:
                    return (src, hint, _ET.fromstring(raw[:li + 7] + b"</channel></rss>"))
                except Exception:
                    return (src, hint, None)
            return (src, hint, None)

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(feeds) or 4)) as _rss_ex:
        _rss_results = list(_rss_ex.map(_fetch_rss, feeds))

    for src, hint, root in _rss_results:
        if root is None:
            continue
        try:
            for it in root.findall(".//item")[:20]:
                title = _html.unescape((it.findtext("title") or "").strip())
                link = (it.findtext("link") or "").strip()
                pub = (it.findtext("pubDate") or "").strip()
                raw_desc = (it.findtext("description") or "").strip()
                desc_clean = _html.unescape(re.sub(r"<[^>]+>", " ", raw_desc))
                desc_clean = re.sub(r"\s+", " ", desc_clean).strip()[:280]
                if not title or fluff_kw.search(title):
                    continue
                d_src = src
                tier = 1 if src in ("WSJ", "MarketWatch", "Barron's", "Washington Post", "Caixin Global", "财新网", "华尔街见闻") else 2
                if src == "GNews":
                    src_el = it.find("source")
                    sp = (src_el.text or "").strip() if src_el is not None else ""
                    if " - " in title:
                        t_part, s_part = title.rsplit(" - ", 1)
                        if not sp:
                            sp = s_part.strip()
                        title = t_part.strip()
                    norm_src, tier = _normalize_outlet(sp)
                    if not norm_src:
                        continue
                    d_src = norm_src
                    desc_clean = ""  # GNews description only repeats title/source HTML
                # Allow Chinese headlines strictly from verified 财新网 / 华尔街见闻 sources
                if re.search(r"[\u4e00-\u9fff]", title) and d_src not in ("财新网", "华尔街见闻"):
                    continue
                if (d_src in ("FT", "Financial Times", "Bloomberg", "Reuters")
                        or any(bad in (link or "").lower() for bad in ("ft.com", "bloomberg.com", "reuters.com"))):
                    continue
                ts = 0
                dt_label = ""
                age_hours = 96.0
                if pub:
                    try:
                        dto = _pdt(pub)
                        ts = dto.timestamp()
                        age_hours = max(0.0, (now_ts - ts) / 3600.0)
                        if age_hours > 10 * 24:
                            continue
                        dt_label = dto.strftime("%b %d")
                    except Exception:
                        pass
                norm = re.sub(r"[^\w]+", "", title.lower())[:40]
                if norm in seen:
                    continue
                seen.add(norm)
                if hint == "HF" and not hf_kw.search(title):
                    continue
                if hint == "PRIVATE" and not private_kw.search(title):
                    continue
                tag, tone = classify_bucket(title, hint)

                score = 0.0
                if age_hours <= 8:
                    score += 5.5
                elif age_hours <= 24:
                    score += 4.0
                elif age_hours <= 48:
                    score += 2.8
                elif age_hours <= 96:
                    score += 1.8
                else:
                    score += 0.8
                score += 2.5 if tier == 1 else 1.2
                if tier0_macro_kw.search(title):
                    score += 3.0
                    if re.search(r"\b(fomc|fed minutes|fed officials|federal reserve|powell|u\.s\. cpi|pce|nonfarm|payrolls)\b|美联储", title, re.I):
                        score += 2.5
                elif high_impact_kw.search(title):
                    score += 1.8
                if tag == "CORP":
                    score += 1.8 if bellwether_kw.search(title) else -2.0

                all_candidates.append({
                    "tag": tag, "tone": tone, "title": title,
                    "source": d_src, "date": dt_label, "url": link,
                    "_ts": ts, "_score": score, "_desc": desc_clean
                })
        except Exception:
            pass

    # Merge specialist HF & PRIVATE (PE/VC/PC) RSS into Headline News as separate HF and PRIVATE categories
    _spec_rss = fetch_specialist_desk_rss()
    for _alt_cat, _alt_tone in (("HF", "purple"), ("PRIVATE", "indigo")):
        for _ax in _spec_rss.get(_alt_cat, [])[:4]:
            _at = (_ax.get("title") or "").strip()
            if not _at:
                continue
            _anorm = re.sub(r"[^\w]+", "", _at.lower())[:40]
            if _anorm in seen:
                continue
            seen.add(_anorm)
            _ats = float(_ax.get("ts") or 0.0)
            _aage = max(0.0, (now_ts - _ats) / 3600.0) if _ats else 96.0
            _ascore = (4.2 if _aage <= 48 else 3.4) + (1.5 if _ax.get("source") in ("WSJ", "Barron's", "MarketWatch") else 0.8)
            all_candidates.append({
                "tag": _alt_cat, "tone": _alt_tone, "title": _at,
                "source": _ax.get("source", _alt_cat), "date": _ax.get("date", ""),
                "url": _ax.get("url", ""), "_ts": _ats, "_score": _ascore, "_desc": ""
            })

    buckets = ("MACRO", "MARKETS", "POLICY", "CORP", "HF", "PRIVATE")
    picked = []
    used_norms = set()
    bucket_counts = {b: 0 for b in buckets}

    # Guarantee top items per bucket (up to 2 for MACRO, HF, PRIVATE so breaking macro + both alts sleeves surface)
    for b in buckets:
        quota = 2 if b in ("MACRO", "HF", "PRIVATE") else 1
        b_items = [x for x in all_candidates if x["tag"] == b and x["_score"] >= 3.5]
        b_items.sort(key=lambda x: (x["_score"], x["_ts"]), reverse=True)
        for cand in b_items:
            if bucket_counts[b] >= quota:
                break
            norm = re.sub(r"[^\w]+", "", cand["title"].lower())[:36]
            if norm in used_norms:
                continue
            used_norms.add(norm)
            bucket_counts[b] += 1
            picked.append(cand)

    # Guarantee at least 1 top story each from 财新网 & 华尔街见闻 when available
    for cn_src in ("财新网", "华尔街见闻"):
        cn_items = [x for x in all_candidates if x.get("source") == cn_src]
        cn_items.sort(key=lambda x: (x["_score"], x["_ts"]), reverse=True)
        for cand in cn_items[:1]:
            norm = re.sub(r"[^\w]+", "", cand["title"].lower())[:36]
            if norm not in used_norms:
                used_norms.add(norm)
                bucket_counts[cand["tag"]] = bucket_counts.get(cand["tag"], 0) + 1
                picked.append(cand)

    all_candidates.sort(key=lambda x: (x["_score"], x["_ts"]), reverse=True)
    for item in all_candidates:
        if len(picked) >= 16:
            break
        norm = re.sub(r"[^\w]+", "", item["title"].lower())[:36]
        if norm in used_norms or item["_score"] < 3.5:
            continue
        if bucket_counts.get(item["tag"], 0) >= 5:
            continue
        used_norms.add(norm)
        bucket_counts[item["tag"]] = bucket_counts.get(item["tag"], 0) + 1
        picked.append(item)

    picked.sort(key=lambda x: (x["_ts"], x["_score"]), reverse=True)
    picked_clean = []
    for x in picked:
        row = {k: v for k, v in x.items() if not k.startswith("_")}
        _d = (x.get("_desc") or "").strip()
        if _d and _d.lower() != (row.get("title") or "").strip().lower():
            row["summary"] = _d[:220]
        else:
            row["summary"] = ""
        row["ts"] = int(x.get("_ts") or 0)
        picked_clean.append(row)
    if len(picked_clean) < 4 and prior and prior.get("dynamics"):
        picked_clean = prior["dynamics"]

    # 2. Upcoming Key Events: 6-Column Bloomberg ECO Calendar Schema (HKT)
    #    Merges live FairEconomy DATA releases with preserved CB/MTG, SPEAKER, AUCTION, EARNINGS events.
    ccy_to_ctry = {"USD": "US", "EUR": "EZ", "GBP": "UK", "JPY": "JP", "CNY": "CN", "AUD": "AU", "CAD": "CA"}
    today_hkt = hkt_now.date()
    live_data_events = []
    try:
        cal = []
        for _cal_url in (
            "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
            "https://nfs.faireconomy.media/ff_calendar_nextweek.json",
        ):
            try:
                with urllib.request.urlopen(urllib.request.Request(_cal_url, headers=req_hdrs), timeout=10) as r:
                    _part = json.loads(r.read().decode("utf-8"))
                    if isinstance(_part, list):
                        cal.extend(_part)
            except Exception:
                pass
        for ev in cal:
            ccy = ev.get("country", "")
            imp_str = ev.get("impact", "")
            dt_iso = ev.get("date", "")
            if ccy not in ccy_to_ctry or imp_str not in ("High", "Medium") or not dt_iso:
                continue
            try:
                dto_utc = _dt.fromisoformat(dt_iso.replace("Z", "+00:00"))
                dto_hkt = dto_utc.astimezone(_tz(_td(hours=8)))
            except Exception:
                continue
            if dto_hkt <= hkt_now:
                continue
            title_ev = (ev.get("title") or "").strip()
            if not title_ev:
                continue
            # Classify tag accurately (DATA vs CB/MTG vs SPEAKER vs AUCTION)
            tl = title_ev.lower()
            if any(k in tl for k in ("fomc", "rate decision", "minutes", "ecb press", "boj policy", "monetary policy")):
                ev_tag, ev_tone = "CB/MTG", "loss"
            elif any(k in tl for k in ("speaks", "speech", "testifies", "remarks")):
                ev_tag, ev_tone = "SPEAKER", "amber"
            elif "auction" in tl or "bond sale" in tl:
                ev_tag, ev_tone = "AUCTION", "purple"
            else:
                ev_tag, ev_tone = "DATA", ("sky" if imp_str == "High" else "sky")
            fc = (ev.get("forecast") or "").strip() or "—"
            pr = (ev.get("previous") or "").strip() or "—"
            live_data_events.append({
                "dateGroup": dto_hkt.strftime("%a %b %d").upper(),
                "time": dto_hkt.strftime("%H:%M"),
                "ctry": ccy_to_ctry[ccy],
                "imp": 3 if imp_str == "High" else 2,
                "tag": ev_tag,
                "tone": ev_tone,
                "title": title_ev,
                "note": f"{ev.get('impact','')} impact macro release",
                "surv": fc,
                "prior": pr,
                "dateBadge": dto_hkt.strftime("%b %d").upper(),
                "_sort": dto_hkt.strftime("%Y-%m-%d %H:%M"),
            })
    except Exception:
        pass

    # Preserve curated non-expired Bloomberg ECO events from prior (CB/MTG, SPEAKER, AUCTION, EARNINGS, etc.)
    def _parse_event_sort(ev_obj):
        if ev_obj.get("_sort"):
            return ev_obj["_sort"]
        db = (ev_obj.get("dateBadge") or "").strip()
        tm = (ev_obj.get("time") or "23:59").strip()
        if not re.match(r"^\d{2}:\d{2}$", tm):
            tm = "23:59"
        for yr_try in (today_hkt.year, today_hkt.year + 1):
            try:
                d_obj = _dt.strptime(f"{db} {yr_try}", "%b %d %Y").date()
                if (d_obj - today_hkt).days >= -3 and (d_obj - today_hkt).days <= 90:
                    return f"{d_obj.isoformat()} {tm}"
            except Exception:
                pass
        return f"9999-12-31 {tm}"

    now_sort_key = hkt_now.strftime("%Y-%m-%d %H:%M")
    merged_events = []
    seen_ev = set()
    seen_slot = set()
    prior_events = (prior or {}).get("events") or []

    def _ev_slot_key(ev_obj):
        tl = (ev_obj.get("title") or "").lower()
        topic = ""
        if "fomc" in tl or "minutes" in tl:
            topic = "fomc_minutes"
        elif "nonfarm" in tl or "payroll" in tl:
            topic = "nfp"
        elif "cpi" in tl:
            topic = "cpi"
        elif "pce" in tl:
            topic = "pce"
        elif "pmi" in tl:
            topic = "pmi"
        return (ev_obj.get("dateBadge", ""), ev_obj.get("time", ""), ev_obj.get("ctry", ""), topic) if topic else None

    # Keep curated prior events that already match the 6-column ECO schema and have NOT yet passed in HKT
    for ev in prior_events:
        if "ctry" not in ev or "dateGroup" not in ev:
            continue
        sk = _parse_event_sort(ev)
        if sk <= now_sort_key:
            continue
        key = (ev.get("dateBadge", ""), re.sub(r"[^a-z0-9]+", "", (ev.get("title") or "").lower())[:24])
        slot = _ev_slot_key(ev)
        if key not in seen_ev and (slot is None or slot not in seen_slot):
            seen_ev.add(key)
            if slot:
                seen_slot.add(slot)
            merged_events.append({**ev, "_sort": sk})

    for ev in live_data_events:
        if ev.get("_sort", "") <= now_sort_key:
            continue
        key = (ev.get("dateBadge", ""), re.sub(r"[^a-z0-9]+", "", (ev.get("title") or "").lower())[:24])
        slot = _ev_slot_key(ev)
        if key not in seen_ev and (slot is None or slot not in seen_slot):
            seen_ev.add(key)
            if slot:
                seen_slot.add(slot)
            merged_events.append(ev)

    merged_events.sort(key=lambda x: x.get("_sort", "9999-12-31 23:59"))
    events_clean = [{k: v for k, v in x.items() if not k.startswith("_")} for x in merged_events[:16]]
    if not events_clean and prior_events:
        events_clean = prior_events

    # 3. Market Notes: Actively rewrite all 8 institutional pillars + Allocator Takeaway every 2H run
    #    Uses live Yahoo (165 instruments), US Treasury/FRED/SOFR (16 series), CME FedWatch ZQ,
    #    fresh Headline News RSS, and upcoming ECO Calendar. Optional Gemini polish if GEMINI_API_KEY is set.
    ig = fred_by_id.get("BAMLC0A0CM", {})
    hy = fred_by_id.get("BAMLH0A0HYM2", {})
    em_oas = fred_by_id.get("BAMLEMCBPIOAS", {})
    sofr = fred_by_id.get("SOFR", {})
    bei10 = fred_by_id.get("T10YIE", {})

    dji_p, dji_1d = fp("^DJI")
    rut_p, rut_1d = fp("^RUT")
    stoxx_p, stoxx_1d = fp("^STOXX")
    sx5e_p, sx5e_1d = fp("^STOXX50E")
    ftse_p, ftse_1d = fp("^FTSE")
    n225_p, n225_1d = fp("^N225")
    hsi_p, hsi_1d = fp("^HSI")
    ks11_p, ks11_1d = fp("^KS11")
    _, spx_ytd = fp("^GSPC", "YTD")
    _, ndx_ytd = fp("^NDX", "YTD")
    _, rut_ytd = fp("^RUT", "YTD")
    _, rsp_1d = fp("RSP")
    _, ewj_1d = fp("EWJ")
    _, mchi_1d = fp("MCHI")
    _, ashr_1d = fp("ASHR")
    _, inda_1d = fp("INDA")

    us3m_p, _ = fp("US3M")
    us2_p, us2_1d = fp("US2Y")
    us5_p, us5_1d = fp("US5Y")
    us30_p, us30_1d = fp("US30Y")
    de10_p, de10_1d = fp("DE10Y")
    _, tlt_1d = fp("TLT")
    _, lqd_1d = fp("LQD")
    _, hyg_1d = fp("HYG")
    _, emb_1d = fp("EMB")

    eur_p, eur_1d = fp("EURUSD=X")
    jpy_p, jpy_1d = fp("USDJPY=X")
    cnh_p, cnh_1d = fp("USDCNH=X")
    slv_p, slv_1d = fp("SI=F")
    cop_p, cop_1d = fp("HG=F")
    brt_p, brt_1d = fp("BZ=F")
    ng_p, ng_1d = fp("NG=F")
    _, wti_1w = fp("CL=F", "1W")
    _, gold_1w = fp("GC=F", "1W")

    btc_p, btc_1d = fp("BTC-USD")
    _, btc_ytd = fp("BTC-USD", "YTD")
    _, vxx_1d = fp("VXX")
    _, hger_1d = fp("HGER")
    _, hger_ytd = fp("HGER", "YTD")
    _, mtum_1d = fp("MTUM")
    _, usmv_1d = fp("USMV")
    _, bizd_1d = fp("BIZD")
    _, bizd_ytd = fp("BIZD", "YTD")
    _, jaaa_1d = fp("JAAA")
    _, jbbb_1d = fp("JBBB")
    _, xlre_1d = fp("XLRE")
    _, reet_1d = fp("REET")
    _, reet_ytd = fp("REET", "YTD")

    # Sector & ETF breadth calculations
    us_sectors = [x for x in payload.get("items", []) if x.get("group") == "US Sectors" and (x.get("perf") or {}).get("1D") is not None]
    us_sectors.sort(key=lambda x: x["perf"]["1D"], reverse=True)
    lead_sec = f"{us_sectors[0]['symbol']} ({fpct(us_sectors[0]['perf']['1D'])})" if us_sectors else "—"
    lag_sec = f"{us_sectors[-1]['symbol']} ({fpct(us_sectors[-1]['perf']['1D'])})" if len(us_sectors) > 1 else "—"

    etf_items = [x for x in payload.get("items", []) if x.get("kind") == "etf" and (x.get("perf") or {}).get("1D") is not None]
    adv_cnt = sum(1 for x in etf_items if x["perf"]["1D"] > 0)
    dec_cnt = sum(1 for x in etf_items if x["perf"]["1D"] < 0)
    adv_pct = round(adv_cnt / len(etf_items) * 100) if etf_items else 0
    etf_sorted = sorted(etf_items, key=lambda x: x["perf"]["1D"], reverse=True)
    top_etf = f"{etf_sorted[0]['symbol']} ({fpct(etf_sorted[0]['perf']['1D'])})" if etf_sorted else "—"
    bot_etf = f"{etf_sorted[-1]['symbol']} ({fpct(etf_sorted[-1]['perf']['1D'])})" if len(etf_sorted) > 1 else "—"

    # Curve slopes
    s210_txt = f"{round((us10_p - us2_p) * 100):+d}bp" if (us10_p is not None and us2_p is not None) else "—"
    s3m10_txt = f"{round((us10_p - us3m_p) * 100):+d}bp" if (us10_p is not None and us3m_p is not None) else "—"

    # Style spread
    if vug_1d is not None and vtv_1d is not None:
        gv_sp = vug_1d - vtv_1d
        style_txt = (
            f"Growth leads Value ({fpct(gv_sp)} spread; VUG {fpct(vug_1d)} vs. VTV {fpct(vtv_1d)})"
            if gv_sp >= 0.15 else
            (f"Value outperforms Growth ({fpct(-gv_sp)} spread; VTV {fpct(vtv_1d)} vs. VUG {fpct(vug_1d)})"
             if gv_sp <= -0.15 else
             f"Growth and Value are broadly balanced (VUG {fpct(vug_1d)} vs. VTV {fpct(vtv_1d)})")
        )
    else:
        style_txt = "US style dispersion remains contained"

    # CME FedWatch summary
    fw_txt = ""
    if fw_data and isinstance(fw_data.get("meetings"), list) and fw_data["meetings"]:
        m0 = fw_data["meetings"][0]
        pk = fw_data.get("peakRate")
        pk_s = f"{float(str(pk).replace('%','')):.2f}%" if pk is not None else "—"
        fw_txt = f" CME FedWatch prices {m0.get('modalProb', 0):.0f}% odds of {m0.get('modalMove', '')} at the {m0.get('label', '')} FOMC meeting (implied peak {pk_s} in {fw_data.get('peakLabel', '')})."

    # Deterministic short-token source registry so LLMs NEVER touch or mangle long Google News URLs
    src_registry = {}
    url_to_tok = {}

    def _reg_src(src_name, url):
        label = (src_name or "Source").strip()
        u = (url or "").strip()
        if not (u and u.startswith(("http://", "https://")) and not re.search(r"\s", u)):
            return label
        if u in url_to_tok:
            return f"[{url_to_tok[u]}]"
        tok = f"SRC{len(src_registry) + 1}"
        src_registry[tok] = (label, u)
        url_to_tok[u] = tok
        return f"[{tok}]"

    def _hydrate_src_tokens(text):
        s = str(text or "")
        # Strip any raw URLs accidentally echoed by an LLM before hydrating verified tokens
        s = re.sub(r"\(\s*https?://[^\s)]+\s*\)", "", s)
        s = re.sub(r"https?://[^\s)<>\"]+", "", s)
        def _rep(m):
            tok = m.group(1)
            if tok in src_registry:
                lbl, u = src_registry[tok]
                return f"[{lbl} ↗]({u})"
            return ""
        s = re.sub(r"\[(SRC\d+)\]", _rep, s)
        # Clean up any empty parentheses or double spaces left behind
        s = re.sub(r"\(\s*\)", "", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        return s

    def _top_hl(tags):
        # Prioritize highest-impact (_score) item in requested tag order
        for t_pref in tags:
            cands = [d for d in picked if d.get("tag") == t_pref and d.get("title")]
            if cands:
                cands.sort(key=lambda x: (x.get("_score", 0.0), x.get("_ts", 0.0)), reverse=True)
                d = cands[0]
                return f"\"{d['title']}\" ({_reg_src(d.get('source', ''), d.get('url', ''))})"
        return ""

    hl_macro = _top_hl(("MACRO", "POLICY"))
    hl_mkt = _top_hl(("MARKETS", "CORP"))

    # Next high-impact ECO event
    next_ev = next((e for e in events_clean if e.get("imp", 0) >= 3), events_clean[0] if events_clean else None)
    next_ev_txt = f" Near-term focus centers on {next_ev['ctry']} {next_ev['title']} ({next_ev['dateBadge']} {next_ev['time']} HKT)." if next_ev else ""

    # 6 Institutional CIO Pillars (Plan A+: Executive Summary, Macro & Policy, Rates & Credits, Equities, Gold & Cmd, Fund Flows)
    # HF & Private Markets live in Headline News as separate HF / PRIVATE tabs. Allocator Takeaway removed.
    _, shy_1d = fp("SHY")
    _, ief_1d = fp("IEF")
    _, bkln_1d = fp("BKLN")
    _, mbb_1d = fp("MBB")
    _, pff_1d = fp("PFF")

    def _fmt_spec(cat, limit=2):
        arr = _spec_rss.get(cat, [])[:limit]
        return "; ".join([f'"{x["title"]}" ({_reg_src(x["source"], x.get("url", ""))})' for x in arr])

    _flow_news = _fmt_spec("FLOWS", 2)
    _flows_text = (
        f"{_flow_news}. "
        if _flow_news else
        "ETF and mutual fund flows remain selective across equity and fixed-income sleeves. "
    ) + f"Curated ETF tape breadth: {adv_pct}% advancing ({adv_cnt} up / {dec_cnt} down; leader {top_etf}, laggard {bot_etf})."

    # Guard against Yahoo continuous futures rollover glitches (GC=F, SI=F, HG=F) using clean ETF anchors (GLD, SLV, CPER)
    _etf_anchors = _fetch_commodity_etf_anchors()
    _gld = _etf_anchors.get("GLD")
    _slv = _etf_anchors.get("SLV")
    _cper = _etf_anchors.get("CPER")

    gold_label = f"Gold {fnum(gold_p, 1, '$')} ({fpct(gold_1d)}, {fpct(gold_1w)} 1W)"
    gold_short = f"Gold {fnum(gold_p, 1, '$')} ({fpct(gold_1d)})"
    if _gld and (gold_1d is None or abs(gold_1d - _gld["1D"]) > 0.6 or (gold_1d * _gld["1D"] < 0 and abs(_gld["1D"]) >= 0.2)):
        gold_label = f"Gold (GLD {fpct(_gld['1D'])}, {fpct(_gld['1W'])} 1W)"
        gold_short = f"Gold (GLD {fpct(_gld['1D'])})"

    slv_label = f"Silver {fnum(slv_p, 2, '$')} ({fpct(slv_1d)})"
    if _slv and (slv_1d is None or abs(slv_1d - _slv["1D"]) > 2.0 or abs(slv_1d) > 8.0):
        slv_label = f"Silver (SLV {fpct(_slv['1D'])})"

    cop_label = f"Copper {fnum(cop_p, 2, '$')} ({fpct(cop_1d)})"
    if _cper and (cop_1d is None or abs(cop_1d - _cper["1D"]) > 3.5 or abs(cop_1d) > 6.0):
        cop_label = f"Copper (CPER {fpct(_cper['1D'])})"

    # Relative performance of IG/HY vs Treasuries (IEF)
    ig_vs_tsy = f" ({fpct(lqd_1d - ief_1d)} vs. IEF)" if (lqd_1d is not None and ief_1d is not None) else ""
    hy_vs_tsy = f" ({fpct(hyg_1d - ief_1d)} vs. IEF)" if (hyg_1d is not None and ief_1d is not None) else ""

    # Streamlined News Architecture:
    # 1) EXECUTIVE SUMMARY (3-5 crisp CIO bullets synthesizing past-24h newsletters + RSS + live market/intraday guardrails)
    # 2) LIVE NEWS & NEWSLETTERS FEED (unified RSS-style stream with NEWSLETTER cards + categorized RSS items)
    # 3) UPCOMING KEY EVENTS (unchanged 6-col Bloomberg ECO calendar)
    exec_bullets = [
        f"**Cross-Asset Tone ({regime}):** S&P 500 {fpct(spx_1d)} ({fnum(spx_p, 1)}), US 10Y {fnum(us10_p, 2, '', '%')} ({fbp(us10_1d)}), DXY {fnum(dxy_p, 2)} ({fpct(dxy_1d)}), {gold_short}, and VIX {fnum(vix_p, 2)}.",
        f"**Rates & Credit Tape:** Treasury ETFs SHY {fpct(shy_1d)}, IEF {fpct(ief_1d)}, TLT {fpct(tlt_1d)}; credit proxies LQD {fpct(lqd_1d)}{ig_vs_tsy} and HYG {fpct(hyg_1d)}{hy_vs_tsy} (BKLN {fpct(bkln_1d)}, JAAA {fpct(jaaa_1d)}, EMB {fpct(emb_1d)}).",
        f"**Macro & Policy Focus:** {(hl_macro + '. ') if hl_macro else ''}{fw_txt.strip()}{next_ev_txt}".strip(),
        f"**Global Equities & Flows:** US {style_txt} ({lead_sec} leads, {lag_sec} lags); ex-US STOXX 600 {fpct(stoxx_1d)}, Nikkei {fpct(n225_1d)}, Hang Seng {fpct(hsi_1d)}.{(' Flows: ' + _flow_news + '.') if _flow_news else ''}",
    ]
    exec_bullets = [b for b in exec_bullets if b]

    quick_source = f"Updated 4x/Day (07:30·12:30·17:00·22:30 HKT) · Latest: {hkt_stamp} · Yahoo + All Headline RSS"
    newsletter_cards = []
    gmail_newsletters = []

    ds_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if ds_key or gem_key:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as _ip_ex:
            _f_spx = _ip_ex.submit(_fetch_intraday_session_profile, "^GSPC", False)
            _f_tnx = _ip_ex.submit(_fetch_intraday_session_profile, "^TNX", True)
            _f_gm = _ip_ex.submit(_fetch_gmail_newsletters)
            spx_profile = _f_spx.result()
            tnx_profile = _f_tnx.result()
            gmail_newsletters = _f_gm.result()

        # Rule-based fallback newsletter cards (distilled 2-sentence excerpt only; raw email never saved)
        for _gm in gmail_newsletters[:8]:
            _sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", _gm.get("body", "")) if len(s.strip()) >= 35][:2]
            _summ = " ".join(_sents)[:260].strip()
            if _summ:
                newsletter_cards.append({
                    "tag": "NEWSLETTER",
                    "tone": "teal",
                    "title": _gm.get("subject", "Daily Briefing"),
                    "summary": _summ,
                    "source": _gm.get("publisher", "Newsletter"),
                    "date": _gm.get("received", ""),
                    "url": "",
                    "ts": int(now_ts),
                })

        free_targets = [
            x for x in picked
            if x.get("tag") in ("MARKETS", "MACRO", "POLICY")
            and x.get("source") in ("CNBC", "Yahoo Finance", "AP")
            and x.get("url")
        ][:4]
        free_excerpts = []
        if free_targets:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as _fe_ex:
                _fe_texts = list(_fe_ex.map(lambda it: _fetch_free_lead_text(it.get("url", "")), free_targets))
            for it, body_txt in zip(free_targets, _fe_texts):
                if body_txt:
                    free_excerpts.append({
                        "tag": it["tag"],
                        "title": it["title"],
                        "src": _reg_src(it.get("source", ""), it.get("url", "")),
                        "lead": body_txt,
                    })

        hl_for_llm = []
        for x in picked:
            tok = _reg_src(x.get("source", ""), x.get("url", ""))
            line = f"[{x['tag']}] {x['title']} ({tok})"
            if x.get("_desc"):
                line += f" — {x['_desc']}"
            hl_for_llm.append(line)

        structured_data = {
            "asOf_HKT": hkt_stamp,
            "regime": regime,
            "spx_intraday_profile": spx_profile,
            "us10y_intraday_profile": tnx_profile,
            "market_snapshot": {
                "SP500": f"{fnum(spx_p, 2)} ({fpct(spx_1d)})",
                "Nasdaq100": f"{fnum(ndx_p, 2)} ({fpct(ndx_1d)})",
                "US2Y": f"{fnum(us2_p, 2, '', '%')} ({fbp(us2_1d)})",
                "US10Y": f"{fnum(us10_p, 2, '', '%')} ({fbp(us10_1d)})",
                "US30Y": f"{fnum(us30_p, 2, '', '%')} ({fbp(us30_1d)})",
                "Treasury_ETFs": f"SHY {fpct(shy_1d)}, IEF {fpct(ief_1d)}, TLT {fpct(tlt_1d)}",
                "Credit_ETFs": f"LQD {fpct(lqd_1d)}{ig_vs_tsy}, HYG {fpct(hyg_1d)}{hy_vs_tsy}, BKLN {fpct(bkln_1d)}, JAAA {fpct(jaaa_1d)}, EMB {fpct(emb_1d)}",
                "DXY": f"{fnum(dxy_p, 2)} ({fpct(dxy_1d)})",
                "Gold": gold_label,
                "WTI": f"{fnum(wti_p, 2, '$')} ({fpct(wti_1d)})",
                "VIX": fnum(vix_p, 2),
                "ExUS": f"STOXX600 {fpct(stoxx_1d)}, Nikkei {fpct(n225_1d)}, HangSeng {fpct(hsi_1d)}",
            },
            "fedwatch": fw_txt.strip(),
            "next_upcoming_event": next_ev_txt.strip(),
            "headlines": hl_for_llm,
            "free_market_wrap_excerpts": free_excerpts,
            "flow_headlines": [f"{x['title']} ({_reg_src(x['source'], x.get('url', ''))})" for x in _spec_rss.get("FLOWS", [])],
            "gmail_newsletters": gmail_newsletters,
        }

        ai_prompt = (
            "You are a senior institutional Multi-Asset CIO briefing editor. Based on the past-24h `gmail_newsletters` (WSJ, Barron's, MarketWatch, WashPost, Axios when present), RSS `headlines`, `free_market_wrap_excerpts`, and `market_snapshot`, output a crisp JSON object with TWO keys:\n"
            "1) `summary_bullets`: Array of 3 to 5 ultra-crisp Executive Summary bullets (1-2 tight sentences each) synthesizing the most important cross-asset moves, macro/central-bank shifts, geopolitical/tariff catalysts, rates/credit action, and fund flows.\n"
            "   - Start every bullet with a punchy **2–4 word bold anchor** (e.g., `**Hawkish Fed Minutes:**`, `**Rates & Credit:**`, `**Equities & Rotation:**`, `**Energy & Metals:**`).\n"
            "   - Deduplicate overlapping stories across publishers into a single bullet with multi-source attribution (e.g. `[WSJ · Barron's]` for newsletter facts, or `[SRCn]` for RSS links).\n"
            "2) `newsletter_digests`: If `gmail_newsletters` is non-empty, return up to 6 concise institutional digest cards (deduplicating redundant newsletters; strictly EXCLUDE health, wellness, lifestyle, sports, recipes, personal-finance advice, and ads). Each object: `{\"publisher\":\"WSJ\",\"title\":\"...\",\"summary\":\"2 concise sentences of key market/macro facts (no raw copy-paste)\",\"date\":\"...\"}`. If `gmail_newsletters` is empty, return `[]`.\n\n"
            "STRICT RULES:\n"
            "- CAUSAL, TIMELINE & CURVE DISCIPLINE: Check BOTH `spx_intraday_profile` AND `us10y_intraday_profile` plus US 2Y/10Y/30Y before linking any price move to a news event. NEVER write 'retreated after X' or 'Treasury yields were lower after X' if the move occurred before the release or was <2bp after 14:00 ET, or if 30Y moved higher while 2Y/10Y dipped.\n"
            "- NO ADVISORY FILLER: Zero CIO implications, zero portfolio advice, zero Allocator Takeaway.\n"
            "- EXACT GROUNDING: Preserve exact numbers/tickers/dates from inputs; never invent figures or cite FT/Bloomberg/Reuters; NEVER output raw URLs or markdown links.\n"
            "- Return STRICT JSON ONLY: {\"summary_bullets\":[...], \"newsletter_digests\":[...]}.\n\n"
            + json.dumps(structured_data, ensure_ascii=False)
        )

        def _apply_ai_result(parsed_obj, engine_name):
            nonlocal exec_bullets, newsletter_cards, quick_source
            sb = parsed_obj.get("summary_bullets")
            if not isinstance(sb, list) or not (2 <= len(sb) <= 6):
                return False
            clean_sb = [str(x).strip() for x in sb if str(x).strip()]
            if not clean_sb:
                return False
            exec_bullets = clean_sb
            nd = parsed_obj.get("newsletter_digests")
            if isinstance(nd, list) and nd:
                ai_cards = []
                for idx_c, c_obj in enumerate(nd[:6]):
                    if not isinstance(c_obj, dict) or not c_obj.get("title") or not c_obj.get("summary"):
                        continue
                    ai_cards.append({
                        "tag": "NEWSLETTER",
                        "tone": "teal",
                        "title": str(c_obj["title"]).strip()[:160],
                        "summary": str(c_obj["summary"]).strip()[:320],
                        "source": str(c_obj.get("publisher") or "Newsletter").strip(),
                        "date": str(c_obj.get("date") or "").strip(),
                        "url": "",
                        "ts": int(now_ts) - idx_c,
                    })
                if ai_cards:
                    newsletter_cards = ai_cards
            quick_source = (
                f"Updated 4x/Day (07:30·12:30·17:00·22:30 HKT) · Latest: {hkt_stamp} · {engine_name} Executive Summary ("
                + (f"Gmail {len(gmail_newsletters)} Newsletters + " if gmail_newsletters else "")
                + "RSS + Intraday Guard)"
            )
            return True

        ai_applied = False
        if ds_key:
            try:
                ds_url = "https://api.deepseek.com/chat/completions"
                ds_body = json.dumps({
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": "You are a senior institutional Multi-Asset CIO briefing editor. Output strict JSON only with `summary_bullets` and `newsletter_digests`. Respect intraday timelines strictly. Use ONLY [SRCn] or [Publisher] attribution, never raw URLs."},
                        {"role": "user", "content": ai_prompt},
                    ],
                    "temperature": 0.25,
                    "max_tokens": 1800,
                    "response_format": {"type": "json_object"},
                }).encode("utf-8")
                ds_req = urllib.request.Request(
                    ds_url,
                    data=ds_body,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {ds_key}"},
                    method="POST",
                )
                with urllib.request.urlopen(ds_req, timeout=45) as dr:
                    ds_resp = json.loads(dr.read().decode("utf-8"))
                parsed_ds = json.loads(ds_resp["choices"][0]["message"]["content"])
                ai_applied = _apply_ai_result(parsed_ds, "DeepSeek")
            except Exception as _ds_err:
                print(f"[WARN] DeepSeek summary skipped: {_ds_err}")
        if (not ai_applied) and gem_key:
            try:
                g_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={urllib.parse.quote(gem_key)}"
                g_body = json.dumps({
                    "contents": [{"parts": [{"text": ai_prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.25},
                }).encode("utf-8")
                g_req = urllib.request.Request(g_url, data=g_body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(g_req, timeout=30) as gr:
                    g_resp = json.loads(gr.read().decode("utf-8"))
                parsed_g = json.loads(g_resp["candidates"][0]["content"]["parts"][0]["text"])
                _apply_ai_result(parsed_g, "Gemini")
            except Exception as _gem_err:
                print(f"[WARN] Gemini summary skipped: {_gem_err}")

    exec_bullets = [_hydrate_src_tokens(x) for x in exec_bullets]
    quick_commentary = [{
        "title": "",
        "body": "",
        "bullets": [{
            "asset": "EXECUTIVE SUMMARY",
            "tone": "sky",
            "items": exec_bullets,
            "text": " ".join(exec_bullets),
        }],
        "takeaway": "",
    }]

    # Merge distilled Newsletter cards into the unified Live News & Newsletters feed (newest first)
    unified_feed = newsletter_cards + picked_clean

    return {
        "updatedAt": hkt_stamp,
        "regimeBadge": regime,
        "quickCommentary": quick_commentary,
        "quickSource": quick_source,
        "dynamics": unified_feed,
        "dynamicsSource": "Direct RSS (WSJ · MarketWatch · CNBC) + Paid/CN Sources (Barron's · Caixin / 财新网 · 华尔街见闻 · WashPost) + Yahoo/AP · No FT/Bloomberg/Reuters",
        "events": events_clean,
        "eventsSource": "Bloomberg ECO Format (HKT) · Live FairEconomy Macro Data + Curated CB/Auction/Earnings",
    }


def fetch_fedwatch_zq(prior_fw=None):
    """Refresh live CBOT 30-Day Fed Funds Futures (ZQ) implied 2027 FOMC rate path."""
    if not prior_fw or not isinstance(prior_fw.get("meetings"), list):
        return prior_fw
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    hkt_stamp = _dt.now(_tz(_td(hours=8))).strftime("%Y-%m-%d %H:%M HKT")
    updated_meetings = []
    any_ok = False
    base_mid = float(prior_fw.get("currentMid") or 4.125)
    for m in prior_fw["meetings"]:
        sym = m.get("contract")
        if not sym:
            updated_meetings.append(m)
            continue
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=5d&interval=1d"
            with urllib.request.urlopen(urllib.request.Request(u, headers=HEADERS), timeout=8) as r:
                res = json.loads(r.read().decode())["chart"]["result"][0]
            px = res.get("meta", {}).get("regularMarketPrice")
            if px is None:
                closes = [c for c in (res["indicators"]["quote"][0].get("close") or []) if c is not None]
                px = closes[-1] if closes else None
            if px is not None and 85.0 <= float(px) <= 100.0:
                imp = round(100.0 - float(px), 3)
                cum_bp = round((imp - base_mid) * 100.0, 1)
                nm = dict(m)
                nm["impliedRate"] = imp
                nm["cumBp"] = cum_bp
                updated_meetings.append(nm)
                any_ok = True
            else:
                updated_meetings.append(m)
        except Exception:
            updated_meetings.append(m)
    if not any_ok:
        return prior_fw
    out_fw = dict(prior_fw)
    out_fw["asOf"] = hkt_stamp
    out_fw["meetings"] = updated_meetings
    peak_m = max(updated_meetings, key=lambda x: x.get("impliedRate", 0))
    out_fw["peakRate"] = round(float(peak_m["impliedRate"]), 2)
    out_fw["peakLabel"] = peak_m.get("label", out_fw.get("peakLabel", ""))
    return out_fw

html_text = open(HTML_FILE, "r", encoding="utf-8").read() if os.path.exists(HTML_FILE) else None
prior_items = {}
if html_text:
    m = re.search(r"/\* __INITIAL_DATA_START__ \*/\s*const INITIAL_DATA = (\{.*?\});\s*/\* __INITIAL_DATA_END__ \*/", html_text, flags=re.S)
    if m:
        try:
            prior_items = {x["symbol"]: x for x in json.loads(m.group(1)).get("items", [])}
        except Exception:
            pass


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


def _load_prior_snapshot():
    if os.path.exists(SNAPSHOT_FILE):
        try:
            with open(SNAPSHOT_FILE, "r", encoding="utf-8") as _sf:
                data = json.load(_sf)
            if isinstance(data, dict) and isinstance(data.get("payload"), dict):
                return data
        except Exception:
            pass
    return None

def run_refresh():
    import time as _time
    t0 = _time.time()
    mode_tag = "decoupled JSON-only" if JSON_ONLY else "JSON + HTML"
    print(f"[{_time.strftime('%H:%M:%S')}] Refreshing live data ({mode_tag})...", flush=True)
    prior_snap = _load_prior_snapshot()
    ht = open(HTML_FILE, "r", encoding="utf-8").read() if os.path.exists(HTML_FILE) else None
    cur_prior = dict(prior_items)
    if prior_snap and isinstance(prior_snap["payload"].get("items"), list):
        cur_prior = {x["symbol"]: x for x in prior_snap["payload"]["items"]}
    elif ht:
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
    if prior_snap and isinstance(prior_snap.get("fred"), list) and prior_snap["fred"]:
        cur_fred_meta = prior_snap["fred"]
    elif ht:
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
    prior_comm = prior_snap.get("commentary") if (prior_snap and isinstance(prior_snap.get("commentary"), dict)) else None
    if prior_comm is None and ht:
        mc = re.search(r"/\* __COMMENTARY_DATA_START__ \*/\s*const COMMENTARY_DATA = (\{.*?\});\s*/\* __COMMENTARY_DATA_END__ \*/", ht, flags=re.S)
        if mc:
            try:
                prior_comm = json.loads(mc.group(1))
            except Exception:
                pass
    prior_fw = prior_snap.get("fedwatch") if (prior_snap and isinstance(prior_snap.get("fedwatch"), dict)) else None
    if prior_fw is None and ht:
        mfw = re.search(r"/\* __FEDWATCH_DATA_START__ \*/\s*const FEDWATCH_DATA = (\{.*?\});\s*/\* __FEDWATCH_DATA_END__ \*/", ht, flags=re.S)
        if mfw:
            try:
                prior_fw = json.loads(mfw.group(1))
            except Exception:
                pass
    fw_out = fetch_fedwatch_zq(prior_fw)
    c_out = build_commentary_data(pl, f_out, prior_comm, fw_out)

    print(f"  [4/4] Writing decoupled {SNAPSHOT_FILE}" + ("" if JSON_ONLY else f" & {HTML_FILE}") + "...", flush=True)
    snap_bundle = {
        "schemaVersion": 1,
        "generatedAt": c_out.get("updatedAt", ao),
        "payload": pl,
        "fred": f_out,
        "commentary": c_out,
        "fedwatch": fw_out,
    }
    _tmp_snap = SNAPSHOT_FILE + ".tmp"
    with open(_tmp_snap, "w", encoding="utf-8") as _sf:
        json.dump(snap_bundle, _sf, ensure_ascii=False)
    os.replace(_tmp_snap, SNAPSHOT_FILE)

    if (not JSON_ONLY) and ht:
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
        if fw_out:
            nh = re.sub(
                r"/\* __FEDWATCH_DATA_START__ \*/.*?/\* __FEDWATCH_DATA_END__ \*/",
                lambda _: f"/* __FEDWATCH_DATA_START__ */\n    const FEDWATCH_DATA = {json.dumps(fw_out, ensure_ascii=False)};\n    /* __FEDWATCH_DATA_END__ */",
                nh, count=1, flags=re.S
            )
        with open(HTML_FILE, "w", encoding="utf-8") as f:
            f.write(nh)
    print(f"[{_time.strftime('%H:%M:%S')}] Refresh complete in {_time.time()-t0:.1f}s ({len(fresh_out)} instruments, as of {ao}).", flush=True)
    return pl, f_out, c_out


if __name__ == "__main__":
    run_refresh()
