"""Title cleanup for display: drops countdown/greeting banners, tidies caps, de-dupes reminder posts."""
import re, unicodedata

BANNER = re.compile(r"(?i)\b(hari ini|esok|today|tomorrow|more days?|days? left|day left|last call|last chance|reminder|peringatan|meet our|meet the|tinggal|hanya \d|only \d|dibuka|ditutup|tutup|closing|jangan lepas|final call|countdown|speaker reveal|to go|hari lagi)\b")
GENERIC = re.compile(r"(?i)^(hey|hai|hi|hello|assalamualaikum|salam|announcement|pengumuman|attention|notice|calling all|berikut|greetings|dear|sekiranya|untuk maklumat|if you)\b")
SKIPLINE = re.compile(r"(?i)^(sekiranya|untuk maklumat|masa|yuran|tarikh|date|masa|time|tempat|venue|platform|daftar|register|link|pautan|panel|speaker|penceramah|fee|lokasi|we are|kami|jom sertai|join us)\b")
LOW = {"and","of","the","for","to","in","on","at","a","an","with","dan","untuk","di","ke","yang","dalam","bagi","atau","dengan","oleh","pada","vs","is","not","you","your","it","its"}
ACR = {"AI","IT","USM","UUM","UM","UKM","UPM","UTM","UITM","OKU","CV","PR","SDG","SDGS","NGO","STEM","MBTI","DIY","KPI","ESG","UX","UI","CEO","HR","MC","VR","AR","IoT","IOT","UNESCO","IBOS","NYDP","UKEC","JPA","MBA","SPM","STPM","PBL","EQ","IQ","TVET","MIDA","MARA","DEWAN","FKIP"}
ACR.discard("DEWAN"); ACR.discard("FKIP")

def strip_emoji(t):
    t = unicodedata.normalize("NFKC", t or "")
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B50\u3016\u3017\u301A\u301B\u3010\u3011\u300C\u300D\u300E\u300F\u3014\u3015]", "", t)
    return "".join(c for c in t if unicodedata.category(c) not in ("So", "Cf", "Cs", "Co", "Cn"))

def smart_case(t):
    letters = [c for c in t if c.isalpha()]
    if len(letters) < 6 or sum(c.isupper() for c in letters) / len(letters) < .8:
        return t
    out = []
    for i, w in enumerate(t.split()):
        core = re.sub(r"[^\w&]", "", w)
        up = core.upper()
        if up == "MYCSD": out.append(re.sub("(?i)mycsd", "MyCSD", w))
        elif up in ACR: out.append(w)
        elif core.lower() in LOW and i: out.append(w.lower())
        elif any(c.isdigit() for c in core): out.append(w)
        else: out.append(w[:1].upper() + w[1:].lower())
    return " ".join(out)

def tidy(t):
    t = strip_emoji(t)
    t = re.sub(r"[*_`\[\]|]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" \t-–—•:!‼.“”\"'")
    t = re.sub(r"^[^\w“\"(]+|[^\w?!.)”\"]+$", "", t)
    return t

def needs_rederive(t):
    return sum(c.isalpha() for c in t) < 6 or bool(GENERIC.search(t)) or (bool(BANNER.search(t)) and len(t) < 45)

def from_raw(raw):
    cands = []
    for l in strip_emoji(raw or "").split("\n"):
        s = tidy(l)
        if sum(c.isalpha() for c in s) < 8 or len(s) > 140: continue
        if SKIPLINE.search(s) or GENERIC.search(s) or re.search(r"https?://", s): continue
        if BANNER.search(s) and len(s) < 45: continue
        cands.append(s)
    return cands[0] if cands else ""

def display_title(stored, raw):
    t = tidy(stored)
    if needs_rederive(t):
        t = from_raw(raw) or t
    return smart_case(t)[:140] or "(tanpa tajuk)"

def dedupe_key(title, date_start):
    return (re.sub(r"[^a-z0-9]", "", title.lower()), date_start)

def first_link(links):
    m = re.findall(r"https?://[^\s,'\"\]\[)]+", links or "")
    return m[0].rstrip("*.") if m else ""

def prepare(rows):
    """rows: dicts with title, raw, date_start, links, ... -> cleaned, de-duplicated list."""
    for r in rows:
        if r.get("date_end") and r["date_end"] <= r["date_start"]:
            r["date_end"] = None
        r["_banner"] = needs_rederive(tidy(r["title"]))
        r["link"] = first_link(r.get("links"))
    real_links = {(r["link"], r["date_start"]) for r in rows if not r["_banner"] and r["link"]}
    real_links_any = {r["link"] for r in rows if not r["_banner"] and r["link"]}
    out, seen = [], {}
    for r in rows:
        if r["_banner"] and r["link"] and (r["link"] in real_links_any):
            continue  # reminder of an event that has its own post
        r["title"] = display_title(r["title"], r.get("raw"))
        if re.match(r"(?i)^(berikut|greetings|dear|sekiranya|\d{1,2} \w+ \d{4}$)", r["title"]): continue
        k = dedupe_key(r["title"], r["date_start"])
        if k in seen:
            keep = seen[k]
            for f in ("link", "time", "price", "event_format", "date_end"):
                if not keep.get(f) and r.get(f): keep[f] = r[f]
            continue
        seen[k] = r; out.append(r)
    return out
