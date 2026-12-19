"""MyCSD Events website: agenda list + month calendar. stdlib only."""
import sqlite3, json, os, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from titles import prepare

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.db")
PORT = 8060

PAGE = r"""<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MyCSD Events</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Public+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
/* Layout idea: a plain agenda. Date column on the left, one hairline row per event, no cards. */
:root{
 --bg:#f4f6f7; --surface:#ffffff; --ink:#16202a; --muted:#596673; --line:#dbe0e5;
 --accent:#0a6c74; --accent-ink:#ffffff; --free:#17713c; --live:#b0361c; --wash:#e9f0f1;
 --sans:"Public Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
 --mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
 color-scheme:light;
}
@media (prefers-color-scheme:dark){:root{
 --bg:#0f1417; --surface:#161d21; --ink:#e5eaee; --muted:#93a0aa; --line:#27323a;
 --accent:#4cc1ca; --accent-ink:#06191b; --free:#62cf8c; --live:#ff8d70; --wash:#1b262b; color-scheme:dark;}}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:400 16px/1.5 var(--sans)}
button,input,select{font:inherit;color:inherit}
a{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:900px;margin:0 auto;padding:0 20px}

header{padding:36px 0 20px}
h1{margin:0;font-size:1.75rem;font-weight:700;letter-spacing:-.01em;text-wrap:balance}
.lead{margin:6px 0 0;color:var(--muted);max-width:60ch}
.summary{margin:14px 0 0;font:400 .85rem var(--mono);color:var(--muted);display:flex;flex-wrap:wrap;gap:4px 18px}
.summary b{color:var(--ink);font-weight:500}

.tools{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 0}
.tools .wrap{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center}
.field{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:7px 10px;min-height:38px}
.field:focus{outline:2px solid var(--accent);outline-offset:0;border-color:var(--accent)}
#s{flex:1 1 200px;min-width:0}
.check{display:flex;gap:7px;align-items:center;font-size:.9rem;color:var(--muted);cursor:pointer}
.seg{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden;margin-left:auto}
.seg button{background:var(--surface);border:0;padding:7px 14px;min-height:38px;cursor:pointer;color:var(--muted)}
.seg button+button{border-left:1px solid var(--line)}
.seg button[aria-pressed=true]{background:var(--accent);color:var(--accent-ink);font-weight:600}
.link-btn{background:none;border:0;padding:0;color:var(--accent);text-decoration:underline;cursor:pointer}

main{padding:8px 0 64px}
.status{margin:14px 0 4px;color:var(--muted);font-size:.9rem}

/* agenda */
.day{display:grid;grid-template-columns:120px 1fr;gap:0 20px;padding:18px 0;border-bottom:1px solid var(--line)}
.dlabel{padding-top:2px}
.dlabel b{display:block;font-size:1.05rem;font-weight:700}
.dlabel span{font-size:.82rem;color:var(--muted)}
.dlabel .tag{color:var(--accent);font-weight:600}
.day.live .dlabel .tag{color:var(--live)}
ul{list-style:none;margin:0;padding:0}
.ev{display:grid;grid-template-columns:150px 1fr auto;gap:2px 16px;padding:10px 0;align-items:baseline}
.ev+.ev{border-top:1px dashed var(--line)}
.ev:first-child{padding-top:0}
.t{font:400 .82rem var(--mono);color:var(--muted);font-variant-numeric:tabular-nums}
.ev h3{margin:0;font-size:1rem;font-weight:600;line-height:1.35;text-wrap:balance}
.facts{margin:2px 0 0;font-size:.85rem;color:var(--muted);display:flex;flex-wrap:wrap;gap:0 14px}
.facts .free{color:var(--free);font-weight:600}
.facts .pm{font-family:var(--mono);font-size:.82rem}
.reg{align-self:center;font-size:.88rem;font-weight:600;text-decoration:none;border:1px solid var(--accent);border-radius:6px;padding:5px 12px;white-space:nowrap}
.reg:hover{background:var(--accent);color:var(--accent-ink)}
.ev.past h3{color:var(--muted);font-weight:400}
.sep{margin:28px 0 0;padding-top:14px;border-top:2px solid var(--ink);font-size:.82rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.empty{padding:48px 0;color:var(--muted)}

/* calendar */
.cal{margin-top:16px}
.calhead{display:flex;align-items:center;gap:10px;margin-bottom:10px}
.calhead h2{margin:0;font-size:1.15rem;flex:1}
.nav{background:var(--surface);border:1px solid var(--line);border-radius:6px;min-width:38px;min-height:38px;cursor:pointer}
.nav:hover{border-color:var(--accent)}
.scroll{overflow-x:auto}
.grid{display:grid;grid-template-columns:repeat(7,minmax(92px,1fr));border-top:1px solid var(--line);border-left:1px solid var(--line);background:var(--surface)}
.dow{padding:6px 8px;font-size:.75rem;color:var(--muted);border-right:1px solid var(--line);border-bottom:1px solid var(--line);background:var(--bg)}
.cell{min-height:92px;padding:5px 6px;border:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line);background:var(--surface);text-align:left;cursor:pointer;display:flex;flex-direction:column;gap:2px;align-items:stretch}
.cell:hover{background:var(--wash)}
.cell.out{background:var(--bg);color:var(--muted)}
.cell.sel{outline:2px solid var(--accent);outline-offset:-2px;background:var(--wash)}
.cell .n{font:500 .8rem var(--mono)}
.cell.today .n{color:var(--accent-ink);background:var(--accent);align-self:flex-start;padding:0 6px;border-radius:3px}
.cell .e{font-size:.72rem;line-height:1.25;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-left:6px;border-left:2px solid var(--accent)}
.cell .e.fizikal{border-color:var(--free)}
.cell .e.hybrid{border-color:var(--live)}
.cell .m{font-size:.7rem;color:var(--muted);padding-left:8px}
.pick{margin:22px 0 0;font-size:1.05rem;font-weight:700}

@media (max-width:640px){
 header{padding-top:24px}
 .day{grid-template-columns:1fr;gap:6px}
 .dlabel b,.dlabel span{display:inline}
 .dlabel span{margin-left:8px}
 .ev{grid-template-columns:1fr auto}
 .t{grid-column:1/-1}
 .seg{margin-left:0}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
</style></head><body>
<header><div class="wrap">
<h1>MyCSD Events</h1>
<p class="lead">Program dan webinar yang disiarkan di saluran Telegram MyCSD, disusun mengikut tarikh. Senarai dikemas kini sendiri bila ada siaran baru.</p>
<p class="summary" id="summary"></p>
</div></header>

<div class="tools"><div class="wrap">
<input class="field" id="s" type="search" placeholder="Cari tajuk program" aria-label="Cari tajuk program" autocomplete="off">
<select class="field" id="p" aria-label="Harga"><option value="">Semua harga</option><option value="FREE">Percuma</option><option value="RM">Berbayar</option></select>
<select class="field" id="f" aria-label="Format"><option value="">Semua format</option><option value="online">Online</option><option value="fizikal">Fizikal</option><option value="hybrid">Hybrid</option></select>
<label class="check" id="pastlbl"><input type="checkbox" id="past"> Tunjuk yang sudah tamat</label>
<div class="seg" role="group" aria-label="Paparan">
<button id="v-list" aria-pressed="true">Senarai</button><button id="v-cal" aria-pressed="false">Kalendar</button></div>
</div></div>

<main class="wrap">
<div class="status" id="status" aria-live="polite"></div>
<div id="agenda"></div>
<section id="calbox" class="cal" hidden>
<div class="calhead"><button class="nav" id="prev" aria-label="Bulan lepas">&#8249;</button><h2 id="mt"></h2><button class="nav" id="next" aria-label="Bulan depan">&#8250;</button></div>
<div class="scroll"><div class="grid" id="grid"></div></div>
<h3 class="pick" id="pick"></h3>
<div id="dayagenda"></div>
</section>
</main>

<script>
const $=id=>document.getElementById(id);
const MON=['Januari','Februari','Mac','April','Mei','Jun','Julai','Ogos','September','Oktober','November','Disember'];
const MS=['Jan','Feb','Mac','Apr','Mei','Jun','Jul','Ogo','Sep','Okt','Nov','Dis'];
const DAY=['Ahad','Isnin','Selasa','Rabu','Khamis','Jumaat','Sabtu'];
const DOW=['Isn','Sel','Rab','Kha','Jum','Sab','Ahd'];
const pad=n=>String(n).padStart(2,'0');
const iso=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const dt=s=>new Date(s+'T00:00:00');
const TODAY=iso(new Date());
const diff=s=>Math.round((dt(s)-dt(TODAY))/864e5);
const esc=s=>(s==null?'':String(s)).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const short=s=>{const d=dt(s);return d.getDate()+' '+MS[d.getMonth()]};
const FMT={online:'Online',fizikal:'Fizikal',hybrid:'Hybrid'};
let ALL=[],view='list',cur=new Date(),sel=TODAY;cur.setDate(1);

function endOf(e){return e.date_end||e.date_start}
function sortKey(e){ // rough clock order; unknown times go last
 const m=(e.time||'').match(/(\d{1,2})[.:](\d{2})/);if(!m)return 9999;
 let h=+m[1];if(/pm|malam|petang/i.test(e.time)&&h<12)h+=12;return h*60+ +m[2];
}
function filtered(){
 const q=$('s').value.trim().toLowerCase(),p=$('p').value,f=$('f').value;
 return ALL.filter(e=>(!q||e.title.toLowerCase().includes(q))
  &&(!p||(p==='FREE'?e.price==='FREE':/^RM/.test(e.price||'')))
  &&(!f||e.event_format===f));
}
function row(e,past){
 const price=e.price==='FREE'?'<span class="free">Percuma</span>':(e.price?'<span class="pm">'+esc(e.price.replace(/^RM(\d+)\.00$/,'RM$1'))+'</span>':'');
 const fm=e.event_format?'<span>'+FMT[e.event_format]+'</span>':'';
 const span=(e.date_end&&e.date_end!==e.date_start)?'<span>'+short(e.date_start)+' hingga '+short(e.date_end)+'</span>':'';
 return '<li class="ev'+(past?' past':'')+'"><span class="t">'+esc(e.time||'')+'</span>'
  +'<div><h3>'+esc(e.title)+'</h3><p class="facts" style="margin:2px 0 0">'+[fm,price,span].filter(Boolean).join('')+'</p></div>'
  +(e.link?'<a class="reg" href="'+esc(e.link)+'" target="_blank" rel="noopener noreferrer">Daftar</a>':'<span></span>')+'</li>';
}
function block(label,sub,tag,items,past,cls){
 return '<section class="day '+(cls||'')+'"><div class="dlabel"><b>'+label+'</b><span>'+sub+(tag?' <span class="tag">'+tag+'</span>':'')+'</span></div><ul>'+items.map(e=>row(e,past)).join('')+'</ul></section>';
}
function dayBlocks(list,past){ // group events by start date
 const by={};list.forEach(e=>(by[e.date_start]=by[e.date_start]||[]).push(e));
 return Object.keys(by).sort((a,b)=>past?b.localeCompare(a):a.localeCompare(b)).map(k=>{
  const d=dt(k),n=diff(k);
  const tag=n===0?'Hari ini':n===1?'Esok':(n>1&&n<=7?n+' hari lagi':'');
  return block(d.getDate()+' '+MS[d.getMonth()],DAY[d.getDay()]+(past?' '+d.getFullYear():''),tag,by[k].sort((a,b)=>sortKey(a)-sortKey(b)),past,'');
 }).join('');
}
function renderAgenda(){
 const list=filtered(),showPast=$('past').checked;
 const live=list.filter(e=>e.date_start<TODAY&&endOf(e)>=TODAY);
 const up=list.filter(e=>e.date_start>=TODAY);
 const done=list.filter(e=>endOf(e)<TODAY);
 let h='';
 if(live.length)h+=block('Sedang berlangsung','belum tamat','',live.sort((a,b)=>endOf(a).localeCompare(endOf(b))),false,'live');
 h+=dayBlocks(up,false);
 if(!live.length&&!up.length)h+='<div class="empty">Tiada program akan datang yang sepadan dengan tapisan ini.</div>';
 if(showPast&&done.length)h+='<h2 class="sep">Sudah tamat ('+done.length+')</h2>'+dayBlocks(done,true);
 $('agenda').innerHTML=h;
 $('status').textContent=(live.length+up.length)+' program akan datang'+(showPast?', '+done.length+' sudah tamat':'')+'.';
}
function renderCal(){
 const list=filtered(),y=cur.getFullYear(),m=cur.getMonth();
 $('mt').textContent=MON[m]+' '+y;
 const off=(new Date(y,m,1).getDay()+6)%7,start=new Date(y,m,1-off);
 let h=DOW.map(x=>'<div class="dow">'+x+'</div>').join('');
 for(let i=0;i<42;i++){
  const d=new Date(start.getFullYear(),start.getMonth(),start.getDate()+i),k=iso(d);
  if(i>=35&&d.getMonth()!==m)break;
  const evs=list.filter(e=>e.date_start===k);
  h+='<button class="cell'+(d.getMonth()!==m?' out':'')+(k===TODAY?' today':'')+(k===sel?' sel':'')+'" data-d="'+k+'" aria-label="'+d.getDate()+' '+MON[d.getMonth()]+', '+evs.length+' program bermula"><span class="n">'+d.getDate()+'</span>'
   +evs.slice(0,2).map(e=>'<span class="e '+esc(e.event_format)+'">'+esc(e.title)+'</span>').join('')
   +(evs.length>2?'<span class="m">+'+(evs.length-2)+' lagi</span>':'')+'</button>';
 }
 $('grid').innerHTML=h;
 const d=dt(sel),items=list.filter(e=>e.date_start<=sel&&endOf(e)>=sel).sort((a,b)=>sortKey(a)-sortKey(b));
 $('pick').textContent=DAY[d.getDay()]+', '+d.getDate()+' '+MON[d.getMonth()]+' '+d.getFullYear();
 $('dayagenda').innerHTML=items.length?'<ul>'+items.map(e=>row(e,false)).join('')+'</ul>':'<div class="empty">Tiada program pada tarikh ini.</div>';
 $('status').textContent='';
}
function render(){
 const f=filtered(),up=ALL.filter(e=>endOf(e)>=TODAY);
 $('summary').innerHTML='<span><b>'+up.length+'</b> program akan datang</span><span><b>'+up.filter(e=>e.price==='FREE').length+'</b> percuma</span><span><b>'+up.filter(e=>diff(e.date_start)>=0&&diff(e.date_start)<=7).length+'</b> dalam 7 hari</span>';
 if(view==='list')renderAgenda();else renderCal();
}
function setView(v){view=v;
 $('v-list').setAttribute('aria-pressed',v==='list');$('v-cal').setAttribute('aria-pressed',v==='cal');
 $('agenda').hidden=v!=='list';$('calbox').hidden=v!=='cal';$('pastlbl').hidden=v!=='list';render();}
$('v-list').onclick=()=>setView('list');$('v-cal').onclick=()=>setView('cal');
['p','f','past'].forEach(i=>$(i).addEventListener('change',render));
$('s').addEventListener('input',render);
$('prev').onclick=()=>{cur=new Date(cur.getFullYear(),cur.getMonth()-1,1);render()};
$('next').onclick=()=>{cur=new Date(cur.getFullYear(),cur.getMonth()+1,1);render()};
$('grid').addEventListener('click',e=>{const c=e.target.closest('.cell');if(c){sel=c.dataset.d;render()}});
if(location.hash==='#kalendar')setView('cal');
fetch('/api/events').then(r=>r.json()).then(j=>{ALL=j.events;render()}).catch(()=>{$('status').textContent='Senarai tidak dapat dimuatkan. Muat semula halaman ini.'});
</script></body></html>"""


def load_events():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(
        "SELECT title,raw,date_start,date_end,price,event_format,time,links FROM events "
        "WHERE date_start IS NOT NULL ORDER BY date_start ASC, id ASC")]
    con.close()
    keep = ("title", "date_start", "date_end", "price", "event_format", "time", "link")
    return [{k: r.get(k) for k in keep} for r in prepare(rows)]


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
            self._send(200, json.dumps({"events": load_events()}).encode(), "application/json")
        elif u.path == "/":
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")


if __name__ == "__main__":
    print(f"MyCSD events on :{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
