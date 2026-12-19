
"""Parse MyCSD channel post text into event records."""
import re, unicodedata

BULAN = {"jan":"01","feb":"02","mac":"03","mar":"03","apr":"04","mei":"05","may":"05",
         "jun":"06","jul":"07","julai":"07","ogo":"08","aug":"08","august":"08",
         "sep":"09","okt":"10","oct":"10","nov":"11","dis":"12","dec":"12",
         "january":"01","february":"02","april":"04","june":"06","july":"07",
         "september":"09","october":"10","november":"11","december":"12"}

def clean(t):
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"[*_`\[\]]", "", t)
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", t)
    return t

def _d(d, m):
    try:
        return f"{int(d):02d}-{m}-{''}"
    except Exception:
        return None

def find_dates(t):
    """Return list of (day, month, year) tuples found."""
    t = clean(t)
    out = []
    # 12 Jan 2027 / 12 Januari 2027
    for m in re.finditer(r"(\d{1,2})\s*([A-Za-z]{3,9})\.?\s*(\d{4})?", t):
        mo = BULAN.get(m.group(2).lower()[:3]) or BULAN.get(m.group(2).lower())
        if mo:
            yr = m.group(3) or "2026"
            out.append((int(m.group(1)), int(mo), int(yr)))
    # 19.12.2026 / 19/12/2026 / 19-12-26
    for m in re.finditer(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})", t):
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= d <= 31 and 1 <= mo <= 12:
            y = y + 2000 if y < 100 else y
            out.append((d, mo, y))
    # Dedupe preserving order
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x); res.append(x)
    return res

def find_price(t):
    t = clean(t)
    if re.search(r"\bfree\b|percuma|tiada yuran|yuran.*\bfree\b", t, re.I):
        return "FREE"
    m = re.search(r"RM\s*(\d+(?:\.\d{1,2})?)", t, re.I)
    if m:
        return f"RM{m.group(1)}"
    if re.search(r"yuran|fee", t, re.I):
        return "PAID?"  # mentions fee but no amount parsed
    return None

def find_format(t):
    t = clean(t).lower()
    if re.search(r"microsoft teams|zoom|google meet|online|webinar|e-form|google forms", t):
        return "online"
    if re.search(r"hybrid", t):
        return "hybrid"
    if re.search(r"dewan|auditorium|hotel|lokasi|venue|kampus|bilik|sekolah", t):
        return "fizikal"
    return None

def find_links(t):
    return re.findall(r"https?://\S+", t)

def find_time(t):
    t = clean(t)
    m = re.search(r"(\d{1,2})[.:](\d{2})\s*(am|pm|pagi|malam|petang)?\s*[-–to]+\s*(\d{1,2})[.:](\d{2})", t, re.I)
    return m.group(0) if m else None

def parse_event(text):
    dates = find_dates(text)
    title = clean(text).strip().split("\n")[0][:120]
    title = re.sub(r"\s+", " ", title).strip(" 📢🚀✨🐾")
    # skip promo/announcement posts
    if not dates and not find_price(text):
        return None
    return {
        "title": title,
        "date_start": f"{dates[0][2]:04d}-{dates[0][1]:02d}-{dates[0][0]:02d}" if dates else None,
        "date_end": f"{dates[-1][2]:04d}-{dates[-1][1]:02d}-{dates[-1][0]:02d}" if len(dates) > 1 else None,
        "price": find_price(text),
        "event_format": find_format(text),
        "time": find_time(text),
        "links": find_links(text)[:3],
        "raw": text,
    }
