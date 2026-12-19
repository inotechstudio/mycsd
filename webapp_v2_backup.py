
"""MyCSD Events website: calendar + filters. stdlib only."""
import sqlite3, json, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.db")
PORT = 8060

PAGE = r"""<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MyCSD Events</title>
<style>
:root{--bg:#0a0e1a;--card:#131a2b;--card2:#1a2338;--line:#26324d;--txt:#eaf0fb;--mut:#8e9bb8;
--blue:#3b9cff;--green:#2dd4a0;--purple:#a77bff;--pink:#ff5fa2;--amber:#ffb84a;--acc:#6c8cff;--r:16px}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--txt);font-family:Inter,"Segoe UI",system-ui,-apple-system,Roboto,sans-serif;line-height:1.45;min-height:100vh}
button,input,select{font:inherit}
/* HERO */
.hero{position:relative;overflow:hidden;padding:56px 20px 78px;text-align:center;isolation:isolate;
background:linear-gradient(120deg,#1b1160,#0d3b7a,#6a1b9a,#0f6e7a,#1b1160);background-size:300% 300%;animation:flow 18s ease infinite}
.hero::before,.hero::after{content:"";position:absolute;border-radius:50%;filter:blur(60px);opacity:.55;z-index:-1;animation:float 14s ease-in-out infinite}
.hero::before{width:380px;height:380px;background:var(--pink);left:-80px;top:-120px}
.hero::after{width:420px;height:420px;background:var(--blue);right:-100px;bottom:-200px;animation-delay:-7s}
.hero i{position:absolute;z-index:-1;width:6px;height:6px;border-radius:50%;background:#fff;opacity:.5;animation:rise 9s linear infinite}
.hero h1{margin:0;font-size:clamp(2rem,6vw,3.6rem);font-weight:800;letter-spacing:-.02em;
background:linear-gradient(90deg,#fff,#c9d8ff 50%,#ffd1ea);-webkit-background-clip:text;background-clip:text;color:transparent;animation:fadeup .9s both}
.hero p{margin:10px auto 0;color:#cbd6f2;max-width:520px;animation:fadeup .9s .15s both}
.stats{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin-top:26px;animation:fadeup .9s .3s both}
.stat{background:rgba(255,255,255,.1);backdrop-filter:blur(10px);border:1px solid rgba(255,255,255,.18);border-radius:14px;padding:10px 20px;min-width:104px}
.stat b{display:block;font-size:1.8rem;line-height:1.1}.stat span{font-size:.75rem;color:#d4def6;text-transform:uppercase;letter-spacing:.08em}
@keyframes flow{0%{background-position:0 50%}50%{background-position:100% 50%}100%{background-position:0 50%}}
@keyframes float{0%,100%{transform:translate(0,0)}50%{transform:translate(60px,40px)}}
@keyframes rise{from{transform:translateY(40px);opacity:0}20%{opacity:.6}to{transform:translateY(-320px);opacity:0}}
@keyframes fadeup{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(255,95,162,.55)}50%{box-shadow:0 0 0 8px rgba(255,95,162,0)}}
/* CONTROLS */
.bar{position:sticky;top:10px;z-index:10;max-width:1040px;margin:-34px auto 0;padding:12px;border-radius:var(--r);
background:rgba(19,26,43,.82);backdrop-filter:blur(14px);border:1px solid var(--line);box-shadow:0 12px 40px rgba(0,0,0,.45);
display:flex;flex-wrap:wrap;gap:8px;align-items:center;width:calc(100% - 24px)}
.bar input,.bar select{background:#0c1220;border:1px solid var(--line);color:var(--txt);padding:9px 12px;border-radius:10px;transition:border-color .2s,box-shadow .2s;color-scheme:dark}
.bar input:focus,.bar select:focus{outline:0;border-color:var(--acc);box-shadow:0 0 0 3px rgba(108,140,255,.25)}
#s{flex:1;min-width:150px}
.btn{background:var(--card2);color:#c4d0ea;border:1px solid var(--line);padding:9px 14px;border-radius:10px;cursor:pointer;transition:.2s}
.btn:hover{background:#25314e;transform:translateY(-1px)}
.tabs{display:flex;background:#0c1220;border:1px solid var(--line);border-radius:10px;padding:3px}
.tabs button{background:none;border:0;color:var(--mut);padding:6px 14px;border-radius:8px;cursor:pointer;transition:.2s}
.tabs button.on{background:linear-gradient(135deg,var(--acc),var(--purple));color:#fff;box-shadow:0 4px 14px rgba(108,140,255,.4)}
main{max-width:1040px;margin:0 auto;padding:18px 12px 60px}
#count{color:var(--mut);font-size:.88rem;margin:6px 4px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.chipx{background:rgba(108,140,255,.16);color:#b8c8ff;border-radius:99px;padding:3px 10px;font-size:.78rem;cursor:pointer;border:0}
.chipx:hover{background:rgba(108,140,255,.3)}
/* CALENDAR */
.cal{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:14px;animation:fadeup .6s both}
.calhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;gap:8px}
.calhead h2{margin:0;font-size:1.25rem;flex:1;text-align:center}
.nav{width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:var(--card2);color:var(--txt);cursor:pointer;font-size:1.1rem;transition:.2s}
.nav:hover{background:var(--acc);transform:scale(1.08)}
.calscroll{overflow-x:auto}
.grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;min-width:700px}
.dow{text-align:center;font-size:.72rem;color:var(--mut);text-transform:uppercase;letter-spacing:.08em;padding:4px 0}
.day{min-height:96px;background:var(--card2);border:1px solid transparent;border-radius:12px;padding:6px;cursor:pointer;display:flex;flex-direction:column;gap:3px;transition:transform .18s,border-color .18s,background .18s;overflow:hidden;position:relative}
.day:hover{transform:translateY(-2px);border-color:var(--acc);background:#202b45}
.day.out{opacity:.35}
.day.sel{border-color:var(--pink);background:#2a2040}
.day.today{border-color:var(--amber)}
.day .n{font-size:.8rem;font-weight:700;color:#b9c5e0;display:flex;justify-content:space-between}
.day.today .n span:first-child{background:var(--amber);color:#1a1200;border-radius:99px;padding:0 7px}
.day .n em{font-style:normal;font-size:.65rem;color:var(--mut)}
.chip{font-size:.68rem;padding:2px 6px;border-radius:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;border-left:3px solid var(--acc);background:rgba(108,140,255,.15);color:#dbe4ff}
.chip.online{border-color:var(--blue);background:rgba(59,156,255,.16)}
.chip.fizikal{border-color:var(--green);background:rgba(45,212,160,.15)}
.chip.hybrid{border-color:var(--purple);background:rgba(167,123,255,.17)}
.more{font-size:.66rem;color:var(--mut)}
/* CARDS */
#list{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:14px}
.ev{position:relative;background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:var(--r);padding:16px;display:flex;flex-direction:column;gap:10px;
animation:fadeup .5s both;transition:transform .25s,box-shadow .25s,border-color .25s;overflow:hidden}
.ev::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--acc)}
.ev.online::before{background:var(--blue)}.ev.fizikal::before{background:var(--green)}.ev.hybrid::before{background:var(--purple)}
.ev:hover{transform:translateY(-6px);box-shadow:0 18px 40px rgba(0,0,0,.5);border-color:#3a4a72}
.ev.now{border-color:var(--pink);box-shadow:0 0 0 1px rgba(255,95,162,.4),0 10px 30px rgba(255,95,162,.12)}
.ev h3{margin:0;font-size:1.02rem;line-height:1.3}
.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.badge{font-size:.72rem;font-weight:700;padding:3px 10px;border-radius:99px;text-transform:uppercase;letter-spacing:.04em}
.b-online{background:rgba(59,156,255,.18);color:#7cc0ff}.b-fizikal{background:rgba(45,212,160,.18);color:#5ee8bd}.b-hybrid{background:rgba(167,123,255,.2);color:#c4a6ff}
.b-free{background:linear-gradient(135deg,#12b886,#2dd4a0);color:#03251b}.b-pay{background:rgba(255,184,74,.18);color:var(--amber)}
.dchip{font-size:.78rem;background:#0c1220;border:1px solid var(--line);color:#c4d0ea;padding:3px 10px;border-radius:8px}
.cd{font-size:.72rem;font-weight:800;padding:3px 10px;border-radius:99px;background:var(--pink);color:#fff;animation:pulse 1.8s infinite}
.cd.tmr{background:var(--amber);color:#2a1a00;animation:none}.cd.soon{background:rgba(108,140,255,.2);color:#b8c8ff;animation:none;font-weight:600}
.cd.past{background:#2a3350;color:var(--mut);animation:none;font-weight:600}
.go{margin-top:auto;align-self:flex-start;color:#fff;text-decoration:none;font-size:.85rem;font-weight:600;padding:7px 14px;border-radius:10px;background:linear-gradient(135deg,var(--acc),var(--purple));transition:.2s}
.go:hover{transform:translateX(3px);box-shadow:0 6px 18px rgba(108,140,255,.45)}
.empty{text-align:center;color:var(--mut);padding:60px 10px;grid-column:1/-1}
.hide{display:none!important}
.dayhead{grid-column:1/-1;margin:10px 2px 0;font-weight:700;color:#c4d0ea;font-size:.95rem}
@media(max-width:640px){.hero{padding:40px 16px 70px}.bar{top:6px}#list{grid-template-columns:1fr}.day{min-height:84px}.tabs{order:-1}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style></head><body>
<section class="hero" id="hero">
<h1>🎓 MyCSD Events</h1>
<p>Jadual program &amp; webinar terkini — cari, tapis dan daftar dengan mudah.</p>
<div class="stats">
<div class="stat"><b id="st-total">0</b><span>Event</span></div>
<div class="stat"><b id="st-free">0</b><span>Free</span></div>
<div class="stat"><b id="st-soon">0</b><span>7 hari</span></div>
</div></section>
<div class="bar">
<div class="tabs"><button id="t-cal" class="on" onclick="view('cal')">📅 Kalendar</button><button id="t-list" onclick="view('list')">☰ Senarai</button></div>
<input id="q" type="date" onchange="pickDate(this.value)" title="Tarikh">
<input id="s" placeholder="Cari nama program..." oninput="deb()">
<select id="p" onchange="load()"><option value="">Semua harga</option><option value="FREE">Free</option><option value="RM">Berbayar</option></select>
<select id="f" onchange="load()"><option value="">Semua format</option><option value="online">Online</option><option value="fizikal">Fizikal</option><option value="hybrid">Hybrid</option></select>
<button class="btn" onclick="clr()">Reset</button>
</div>
<main>
<div id="count"></div>
<section id="calbox" class="cal">
<div class="calhead"><button class="nav" onclick="mv(-1)" aria-label="Bulan lepas">‹</button><h2 id="mt"></h2><button class="nav" onclick="mv(1)" aria-label="Bulan depan">›</button></div>
<div class="calscroll"><div class="grid" id="grid"></div></div>
</section>
<div id="list" class="hide"></div>
</main>
<script>
const $=id=>document.getElementById(id);
const MONTHS=['Januari','Februari','Mac','April','Mei','Jun','Julai','Ogos','September','Oktober','November','Disember'];
const DOW=['Isn','Sel','Rab','Kha','Jum','Sab','Ahd'];
let ALL=[],SEL=[],cur=new Date(),mode='cal',tm;
cur.setDate(1);
const pad=n=>String(n).padStart(2,'0');
const iso=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const TODAY=iso(new Date());
const dn=s=>Math.round((new Date(s+'T00:00:00')-new Date(TODAY+'T00:00:00'))/864e5);
function esc(s){return (s==null?'':String(s)).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function firstLink(l){const m=(l||'').split(/[,\s]+/).map(x=>x.replace(/\*+$/,'')).filter(x=>/^https?:\/\//i.test(x));return m[0]||''}
function qs(withDate){const u=new URL('/api/events',location.origin);
 const d=$('q').value,s=$('s').value,p=$('p').value,f=$('f').value;
 if(withDate&&d)u.searchParams.set('date',d);if(s)u.searchParams.set('q',s);
 if(p)u.searchParams.set('price',p);if(f)u.searchParams.set('format',f);return u}
async function load(){
 const d=$('q').value;
 const [a,b]=await Promise.all([fetch(qs(false)).then(r=>r.json()),d?fetch(qs(true)).then(r=>r.json()):null]);
 ALL=a.events;SEL=b?b.events:ALL;
 render();
}
function deb(){clearTimeout(tm);tm=setTimeout(load,220)}
function pickDate(v){$('q').value=v;if(v){const d=new Date(v+'T00:00:00');cur=new Date(d.getFullYear(),d.getMonth(),1)}load()}
function mv(n){cur=new Date(cur.getFullYear(),cur.getMonth()+n,1);renderCal()}
function view(m){mode=m;$('t-cal').classList.toggle('on',m=='cal');$('t-list').classList.toggle('on',m=='list');
 $('calbox').classList.toggle('hide',m!='cal');$('list').classList.toggle('hide',m!='list')}
function clr(){['q','s','p','f'].forEach(i=>$(i).value='');load()}
function cd(e){
 const a=dn(e.date_start),b=e.date_end?dn(e.date_end):a;
 if(a<=0&&b>=0)return a==0||b==0&&a<0?'<span class="cd">'+(a==0?'🔴 HARI INI':'🔴 SEDANG BERLANGSUNG')+'</span>':'<span class="cd">🔴 SEDANG BERLANGSUNG</span>';
 if(a==1)return '<span class="cd tmr">⏳ ESOK</span>';
 if(a>1&&a<=7)return '<span class="cd soon">⏳ '+a+' hari lagi</span>';
 if(b<0)return '<span class="cd past">Tamat</span>';return '';
}
function fmtD(s){if(!s)return'';const d=new Date(s+'T00:00:00');return d.getDate()+' '+MONTHS[d.getMonth()].slice(0,3)+' '+d.getFullYear()}
function render(){
 const d=$('q').value;
 $('count').innerHTML=SEL.length+' event ditemui'+(d?' pada <b>'+fmtD(d)+'</b> <button class="chipx" onclick="pickDate(\'\')">✕ buang tarikh</button>':'');
 $('st-total').textContent=ALL.length;
 $('st-free').textContent=ALL.filter(e=>e.price==='FREE').length;
 $('st-soon').textContent=ALL.filter(e=>{const a=dn(e.date_start),b=e.date_end?dn(e.date_end):a;return b>=0&&a<=7}).length;
 renderCal();renderList();
}
function renderCal(){
 const y=cur.getFullYear(),m=cur.getMonth();
 $('mt').textContent=MONTHS[m]+' '+y;
 const off=(new Date(y,m,1).getDay()+6)%7,start=new Date(y,m,1-off);
 const sel=$('q').value;let h=DOW.map(x=>'<div class="dow">'+x+'</div>').join('');
 for(let i=0;i<42;i++){
  const dt=new Date(start.getFullYear(),start.getMonth(),start.getDate()+i),k=iso(dt);
  if(i>=35&&dt.getMonth()!=m)break;
  const evs=ALL.filter(e=>e.date_start<=k&&(e.date_end||e.date_start)>=k);
  const cls='day'+(dt.getMonth()!=m?' out':'')+(k==TODAY?' today':'')+(k==sel?' sel':'');
  h+='<div class="'+cls+'" onclick="pickDate(\''+(k==sel?'':k)+'\')" title="'+evs.length+' event"><div class="n"><span>'+dt.getDate()+'</span>'+(evs.length?'<em>'+evs.length+'</em>':'')+'</div>'
   +evs.slice(0,3).map(e=>'<div class="chip '+esc(e.event_format)+'">'+esc(e.title)+'</div>').join('')
   +(evs.length>3?'<div class="more">+'+(evs.length-3)+' lagi</div>':'')+'</div>';
 }
 $('grid').innerHTML=h;
}
function card(e,i){
 const a=dn(e.date_start),b=e.date_end?dn(e.date_end):a,live=a<=0&&b>=0;
 const fm=e.event_format?'<span class="badge b-'+esc(e.event_format)+'">'+esc(e.event_format)+'</span>':'';
 const pr=e.price==='FREE'?'<span class="badge b-free">FREE</span>':(e.price?'<span class="badge b-pay">'+esc(e.price)+'</span>':'');
 const dt=[e.date_start,e.date_end].filter(Boolean).map(fmtD).join(' → ')||'tarikh?';
 const l=firstLink(e.links);
 return '<article class="ev '+esc(e.event_format)+(live||a==1?' now':'')+'" style="animation-delay:'+Math.min(i,20)*40+'ms">'
  +'<div class="row">'+cd(e)+fm+pr+'</div><h3>'+esc(e.title)+'</h3>'
  +'<div class="row"><span class="dchip">📅 '+esc(dt)+'</span>'+(e.time?'<span class="dchip">⏰ '+esc(e.time)+'</span>':'')+'</div>'
  +(l?'<a class="go" href="'+esc(l)+'" target="_blank" rel="noopener noreferrer">🔗 Daftar / Info →</a>':'')+'</article>';
}
function renderList(){
 $('list').innerHTML=SEL.length?SEL.map(card).join(''):'<div class="empty">😶 Tiada event dijumpai. Cuba tukar tapisan.</div>';
}
// hero sparkles
(function(){const h=$('hero');for(let i=0;i<14;i++){const s=document.createElement('i');
 s.style.left=Math.random()*100+'%';s.style.bottom=Math.random()*40+'%';s.style.animationDelay=(-Math.random()*9)+'s';
 s.style.animationDuration=(6+Math.random()*7)+'s';h.appendChild(s)}})();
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
