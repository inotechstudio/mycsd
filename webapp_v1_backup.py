
"""MyCSD Events website: calendar + filters. stdlib only."""
import sqlite3, json, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.db")
PORT = 8060

PAGE = """<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MyCSD Events</title>
<style>
:root{--bg:#0f1420;--card:#1a2233;--acc:#4f8cff;--txt:#e8ecf4;--mut:#8b96ab}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font-family:system-ui,sans-serif}
header{padding:16px 20px;background:var(--card);position:sticky;top:0;z-index:5;box-shadow:0 2px 8px rgba(0,0,0,.4)}
h1{margin:0 0 10px;font-size:1.25rem}
#controls{display:flex;flex-wrap:wrap;gap:8px}
#controls input,#controls select{background:#0d1320;border:1px solid #2c3a55;color:var(--txt);padding:8px 10px;border-radius:8px;font-size:.9rem}
#q{flex:1;min-width:160px}
main{padding:16px;max-width:900px;margin:0 auto}
#list{display:flex;flex-direction:column;gap:10px;margin-top:14px}
.ev{background:var(--card);border-radius:12px;padding:14px 16px;border-left:4px solid var(--acc)}
.ev h3{margin:0 0 6px;font-size:1rem;line-height:1.35}
.ev .meta{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
.tag{font-size:.75rem;padding:3px 9px;border-radius:99px;background:#24324d;color:#b9c6dd}
.tag.free{background:#1d3b2a;color:#7ce2a7}.tag.pay{background:#3b2d1d;color:#f0c88a}
.tag.online{background:#1d2b3b;color:#8ec5ff}.tag.fizikal{background:#33263d;color:#d8a8ff}
.ev a{color:var(--acc);font-size:.85rem;text-decoration:none}
.date{color:var(--mut);font-size:.85rem;font-weight:600}
#count{color:var(--mut);font-size:.85rem;margin-top:4px}
</style></head><body>
<header><h1>🎓 MyCSD Events</h1>
<div id="controls">
<input id="q" type="date">
<input id="s" placeholder="Cari nama program..." oninput="load()">
<select id="p" onchange="load()"><option value="">Semua harga</option><option value="FREE">Free</option><option value="RM">Berbayar</option></select>
<select id="f" onchange="load()"><option value="">Semua format</option><option value="online">Online</option><option value="fizikal">Fizikal</option><option value="hybrid">Hybrid</option></select>
<button onclick="clr()" style="background:#24324d;color:#b9c6dd;border:0;padding:8px 12px;border-radius:8px">Reset</button>
</div><div id="count"></div></header>
<main><div id="list"></div></main>
<script>
async function load(){
 const d=document.getElementById('q').value, s=document.getElementById('s').value,
       p=document.getElementById('p').value, f=document.getElementById('f').value;
 const u=new URL('/api/events',location.origin);
 if(d)u.searchParams.set('date',d);
 if(s)u.searchParams.set('q',s);
 if(p)u.searchParams.set('price',p);
 if(f)u.searchParams.set('format',f);
 const r=await fetch(u); const js=await r.json();
 document.getElementById('count').textContent=js.events.length+' event(s) ditemui';
 document.getElementById('list').innerHTML=js.events.map(e=>{
  const tags=[];
  if(e.price==='FREE')tags.push('<span class="tag free">FREE</span>');
  else if(e.price)tags.push('<span class="tag pay">'+e.price+'</span>');
  if(e.event_format)tags.push('<span class="tag '+e.event_format+'">'+e.event_format+'</span>');
  const dt=[e.date_start,e.date_end].filter(Boolean).join(' s/d ');
  const link=e.links?e.links.split(',')[0]:'';
  return '<div class="ev"><h3>'+esc(e.title)+'</h3><div class="meta"><span class="tag">'+esc(dt||'tarikh?')+'</span>'
   +(e.time?'<span class="tag">⏰ '+esc(e.time)+'</span>':'')+tags.join('')+'</div>'
   +(link?'<a href="'+esc(link)+'" target="_blank">🔗 Daftar / Info</a>':'')+'</div>';
 }).join('');
}
function esc(s){return (s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function clr(){document.getElementById('q').value='';document.getElementById('s').value='';
 document.getElementById('p').value='';document.getElementById('f').value='';load()}
load();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/events":
            q = parse_qs(u.query)
            sql, args = "SELECT title,date_start,date_end,price,event_format,time,links FROM events WHERE date_start IS NOT NULL", []
            if q.get("date"):   sql += " AND (date_start<=? AND COALESCE(date_end,date_start)>=?)"; args += [q["date"][0]]*2
            if q.get("q"):      sql += " AND title LIKE ?"; args.append(f"%{q['q'][0]}%")
            if q.get("format"): sql += " AND event_format=?"; args.append(q["format"][0])
            if q.get("price") == "FREE": sql += " AND price='FREE'"
            elif q.get("price") == "RM": sql += " AND price LIKE 'RM%'"
            sql += " ORDER BY date_start ASC LIMIT 500"
            con = sqlite3.connect(DB)
            rows = con.execute(sql, args).fetchall()
            con.close()
            evs = [{"title": r[0], "date_start": r[1], "date_end": r[2], "price": r[3],
                    "event_format": r[4], "time": r[5], "links": r[6]} for r in rows]
            self._send(200, json.dumps({"events": evs}).encode(), "application/json")
        elif u.path == "/":
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

if __name__ == "__main__":
    print(f"MyCSD events on :{PORT}")
    HTTPServer(("0.0.0.0", PORT), H).serve_forever()
