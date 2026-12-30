#!/usr/bin/env python3
"""One-shot patcher for Global Markets Monitor:
1. Switches .github/workflows/refresh_markets.yml to 4 daily HKT checkpoints (07:30, 12:30, 17:00, 22:30 HKT).
2. Upgrades Upcoming Key Events in update_market_data.py to auto-fetch cross-week DATA/CB/SPEAKER
   (FairEconomy thisweek + nextweek), US Treasury AUCTION (Fiscal Data API), and bellwether EARNINGS (Nasdaq API).
3. Adds clickable source links ([Outlet](URL)) for cited news in Market Notes (both rule-based & Gemini AI mode)
   and renders them as clickable <a> links in index.html.

Usage:
    Place this file in your GMM repository folder (next to index.html and update_market_data.py), then run:
        python3 apply_gmm_upgrades.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
WF_PATH = ROOT / ".github" / "workflows" / "refresh_markets.yml"
PY_PATH = ROOT / "update_market_data.py"
HTML_PATH = ROOT / "index.html"

WORKFLOW_YML = """name: Refresh Global Markets Monitor

on:
  schedule:
    # 4 key market checkpoints (HKT = UTC+8):
    # 07:30 HKT (Mon-Sat, post-US close / pre-morning desk)
    - cron: '30 23 * * 0-5'
    # 12:30 HKT (Mon-Fri, APAC midday)
    - cron: '30 4 * * 1-5'
    # 17:00 HKT (Mon-Fri, HK close / Europe open)
    - cron: '0 9 * * 1-5'
    # 22:30 HKT (Mon-Fri, 1h post-US open)
    - cron: '30 14 * * 1-5'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  refresh:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python 3
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Refresh live market data & Market Notes
        env:
          FRED_API_KEY: ${{ secrets.FRED_API_KEY }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: python3 update_market_data.py index.html

      - name: Commit & push updated dashboard
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add index.html && (git add -f market_history_cache.json fred_history_cache.json 2>/dev/null || true)
          git diff --staged --quiet || git commit -m "chore: refresh market data & notes $(date -u +'%Y-%m-%d %H:%M UTC')"
          git push
"""


def patch_workflow():
    WF_PATH.parent.mkdir(parents=True, exist_ok=True)
    WF_PATH.write_text(WORKFLOW_YML, encoding="utf-8")
    print(f"[OK] Updated {WF_PATH}")


def patch_python():
    if not PY_PATH.exists():
        print(f"[SKIP] {PY_PATH} not found")
        return
    txt = PY_PATH.read_text(encoding="utf-8")

    # 1. Preserve URL in fetch_specialist_desk_rss()
    old_item = '''                src_el = item.find("source")
                src = (src_el.text or "").strip() if src_el is not None else ""
                if not title or blocked.search(src) or blocked.search(title) or noise.search(title):
                    continue
                clean_title = re.sub(r"\\s+-\\s+[^-]+$", "", title).strip()
                key = clean_title.lower()[:45]
                if key in seen:
                    continue
                seen.add(key)
                rank = 0 if any(p.lower() in src.lower() for p in preferred_outlets) else 1
                items.append((rank, clean_title, src))'''
    new_item = '''                src_el = item.find("source")
                src = (src_el.text or "").strip() if src_el is not None else ""
                link_url = (item.findtext("link") or "").strip()
                if not title or blocked.search(src) or blocked.search(title) or noise.search(title):
                    continue
                clean_title = re.sub(r"\\s+-\\s+[^-]+$", "", title).strip()
                key = clean_title.lower()[:45]
                if key in seen:
                    continue
                seen.add(key)
                rank = 0 if any(p.lower() in src.lower() for p in preferred_outlets) else 1
                items.append((rank, clean_title, src, link_url))'''
    if old_item in txt:
        txt = txt.replace(old_item, new_item, 1)

    txt = txt.replace(
        'out[cat] = [{"title": t, "source": s} for _, t, s in items[:4]]',
        'out[cat] = [{"title": t, "source": s, "url": u} for _, t, s, u in items[:4]]',
        1,
    )

    # 2. Cross-week FairEconomy (thisweek + nextweek) + US Treasury AUCTION + Nasdaq bellwether EARNINGS
    old_cal = '''    try:
        with urllib.request.urlopen(urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers=req_hdrs), timeout=10) as r:
            cal = json.loads(r.read().decode("utf-8"))'''
    new_cal = '''    try:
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
                pass'''
    if old_cal in txt:
        txt = txt.replace(old_cal, new_cal, 1)

    # Inject US Treasury Auctions & Bellwether Earnings right after FairEconomy block
    cal_anchor = "    # Preserve curated non-expired Bloomberg ECO events from prior"
    auto_extra_events = '''    # Auto-fetch upcoming US Treasury Note/Bond Auctions (Official US Treasury Fiscal Data API, no key)
    try:
        _au_url = (
            f"https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
            f"?filter=record_date:gte:{today_hkt.isoformat()}&sort=record_date&page[size]=40"
        )
        with urllib.request.urlopen(urllib.request.Request(_au_url, headers=req_hdrs), timeout=10) as _ar:
            _au_rows = json.loads(_ar.read().decode("utf-8")).get("data") or []
        for _row in _au_rows:
            _stype = (_row.get("security_type") or "").strip()
            _sterm = (_row.get("security_term") or "").strip()
            _adate = (_row.get("record_date") or _row.get("issue_date") or "").strip()[:10]
            if _stype not in ("Note", "Bond") or not _adate or _adate < today_hkt.isoformat():
                continue
            try:
                _dobj = _dt.strptime(_adate, "%Y-%m-%d").date()
            except Exception:
                continue
            if (_dobj - today_hkt).days > 14:
                continue
            _amt = _row.get("offering_amt")
            _amt_s = f"${float(_amt)/1e9:.0f}B" if _amt and str(_amt).replace(".", "", 1).isdigit() else "—"
            live_data_events.append({
                "dateGroup": _dobj.strftime("%a %b %d").upper(),
                "time": "01:00",
                "ctry": "US",
                "imp": 2,
                "tag": "AUCTION",
                "tone": "purple",
                "title": f"US Treasury {_sterm} {_stype} Auction",
                "note": "US Treasury official auction schedule",
                "surv": _amt_s,
                "prior": "—",
                "dateBadge": _dobj.strftime("%b %d").upper(),
                "_sort": f"{_adate} 01:00",
            })
    except Exception:
        pass

    # Auto-fetch bellwether mega-cap Earnings (Nasdaq public calendar, next 7 weekdays)
    _bell_syms = {"NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "TSLA", "JPM", "GS", "MS", "BAC", "TSM", "AVGO", "ORCL", "NFLX", "WMT"}
    try:
        for _off in range(0, 10):
            _ed = today_hkt + _td(days=_off)
            if _ed.weekday() >= 5:
                continue
            _eu = f"https://api.nasdaq.com/api/calendar/earnings?date={_ed.isoformat()}"
            try:
                with urllib.request.urlopen(urllib.request.Request(_eu, headers={**req_hdrs, "Accept": "application/json"}), timeout=6) as _er:
                    _erows = ((json.loads(_er.read().decode("utf-8")).get("data") or {}).get("rows")) or []
                for _erow in _erows:
                    _sym = (_erow.get("symbol") or "").strip().upper()
                    if _sym not in _bell_syms:
                        continue
                    _eps = (_erow.get("epsForecast") or "").strip() or "—"
                    live_data_events.append({
                        "dateGroup": _ed.strftime("%a %b %d").upper(),
                        "time": "05:00",
                        "ctry": "US",
                        "imp": 3 if _sym in ("NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "JPM") else 2,
                        "tag": "EARNINGS",
                        "tone": "emerald",
                        "title": f"{_sym} Quarterly Earnings",
                        "note": (_erow.get("name") or _sym)[:48],
                        "surv": _eps,
                        "prior": (_erow.get("lastYearEPS") or "—").strip() or "—",
                        "dateBadge": _ed.strftime("%b %d").upper(),
                        "_sort": f"{_ed.isoformat()} 05:00",
                    })
            except Exception:
                continue
    except Exception:
        pass

    '''
    if cal_anchor in txt and "api.fiscaldata.treasury.gov" not in txt:
        txt = txt.replace(cal_anchor, auto_extra_events + cal_anchor, 1)

    # 3. Format cited sources as markdown links ([Outlet](URL)) in rule-based notes & Gemini prompt
    old_top_hl = 'return f"\\"{d[\'title\']}\\" ({d.get(\'source\', \'\')})"'
    new_top_hl = 'return f"\\"{d[\'title\']}\\" ([{d.get(\'source\', \'\')}]({d[\'url\']}))" if d.get("url") else f"\\"{d[\'title\']}\\" ({d.get(\'source\', \'\')})"'
    if old_top_hl in txt:
        txt = txt.replace(old_top_hl, new_top_hl, 1)

    old_fmt_spec = 'return "; ".join([f\'"{x["title"]}" ({x["source"]})\' for x in arr])'
    new_fmt_spec = 'return "; ".join([f\'"{x["title"]}" ([{x["source"]}]({x["url"]}))\' if x.get("url") else f\'"{x["title"]}" ({x["source"]})\' for x in arr])'
    if old_fmt_spec in txt:
        txt = txt.replace(old_fmt_spec, new_fmt_spec, 1)

    # Fix prior_commentary -> (prior or {}) if present
    txt = txt.replace("prior_commentary.get(", "(prior or {}).get(")

    # Pass URLs into Gemini prompt_payload and instruct Gemini to cite ([Outlet](URL))
    txt = txt.replace(
        '"headlines": [f"[{d[\'tag\']}] {d[\'title\']} ({d[\'source\']})" for d in picked_clean[:8]],',
        '"headlines": [f"[{d[\'tag\']}] {d[\'title\']} | {d[\'source\']} | {d.get(\'url\',\'\')}" for d in picked_clean[:8]],',
        1,
    )
    for _k in ("HF", "PRIVATE", "FLOWS"):
        txt = txt.replace(
            f'"{_k}": [f"{{x[\'title\']}} ({{x[\'source\']}})" for x in _spec_rss.get("{_k}", [])],',
            f'"{_k}": [f"{{x[\'title\']}} | {{x[\'source\']}} | {{x.get(\'url\',\'\')}}" for x in _spec_rss.get("{_k}", [])],',
            1,
        )

    old_preserve = '"Preserve EVERY exact number, ticker, and date verbatim from the draft/headlines; never invent figures or cite FT. "'
    new_preserve = '"Preserve EVERY exact number, ticker, and date verbatim from the draft/headlines; whenever citing a news story, format the outlet as a markdown link ([Outlet](exact_url)) using the provided URL; never invent figures or URLs and never cite FT. "'
    if old_preserve in txt:
        txt = txt.replace(old_preserve, new_preserve, 1)

    txt = txt.replace("Auto-Synthesized (2H Refresh)", "Auto-Synthesized (4x/Day HKT)")
    txt = txt.replace("Auto-Refreshed (2H AI Desk Note)", "Auto-Refreshed (4x/Day AI Desk Note)")
    txt = txt.replace(
        "Live FairEconomy Macro Data + Curated CB/Auction/Earnings",
        "Auto FairEconomy (2W) + US Treasury Auctions + Bellwether Earnings",
    )

    PY_PATH.write_text(txt, encoding="utf-8")
    print(f"[OK] Updated {PY_PATH}")


def patch_html():
    if not HTML_PATH.exists():
        print(f"[SKIP] {HTML_PATH} not found")
        return
    txt = HTML_PATH.read_text(encoding="utf-8")

    # Add linkifyNote helper right before quickCommentaryBody rendering
    target = '      document.getElementById("quickCommentaryBody").innerHTML = (c.quickCommentary || []).map(p => {'
    helper = '''      const linkifyNote = (s) => String(s || "").replace(
        /\\[([^\\]]+)\\]\\((https?:\\/\\/[^\\s)]+)\\)/g,
        '<a href="$2" target="_blank" rel="noopener noreferrer" class="underline decoration-sky-500/60 hover:c-info">$1 ↗</a>'
      );
'''
    if target in txt and "const linkifyNote =" not in txt:
        txt = txt.replace(target, helper + target, 1)

    txt = txt.replace(
        '<span class="theme-text-sub">${b.text}</span>',
        '<span class="theme-text-sub">${linkifyNote(b.text)}</span>',
        1,
    )
    txt = txt.replace(
        'Allocator Takeaway:</span>${p.takeaway}',
        'Allocator Takeaway:</span>${linkifyNote(p.takeaway)}',
        1,
    )
    HTML_PATH.write_text(txt, encoding="utf-8")
    print(f"[OK] Updated {HTML_PATH}")


if __name__ == "__main__":
    patch_workflow()
    patch_python()
    patch_html()
    print("\\nDone! Next, run: python3 update_market_data.py index.html")