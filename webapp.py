"""MyCSD Events website: agenda list + month calendar. stdlib only."""
import sqlite3, json, os, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from titles import prepare

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.db")
PORT = 8060

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MyCSD Hunting</title>
<meta name="description" content="Calendar of events and webinars from the MyCSD Telegram channel.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' fill='%23341f5e'/%3E%3Cg fill='%23fff'%3E%3Crect x='7' y='18' width='5' height='7' rx='1.5'/%3E%3Crect x='20' y='14' width='5' height='11' rx='1.5'/%3E%3C/g%3E%3Crect x='13.5' y='7' width='5' height='18' rx='1.5' fill='%23ffab3d'/%3E%3C/svg%3E">
<script>
/* set the theme before first paint */
(function(){var t;try{t=localStorage.getItem('tema')}catch(e){}
document.documentElement.dataset.theme=t||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')})();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gabarito:wght@500;600;700&family=Hanken+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/* Aubergine header with a 14-day "skyline" (one block per event), then ticket cards grouped by day.
   Marigold means "today" or "selected" and nothing else. */
:root{
 --bg:#f5f3f9; --surface:#ffffff; --ink:#1e1433; --muted:#645a78; --line:#e2dcec; --wash:#ece7f5;
 --hero:#341f5e; --hero-2:#432b73; --hero-ink:#ffffff; --hero-muted:#c9bce4;
 --btn:#4a2d86; --btn-ink:#ffffff; --btn-hover:#341f5e; --link:#4a2d86;
 --sun:#ffab3d; --sun-ink:#2a1600;
 --online:#5634b0; --online-bg:#ece6fb; --fizikal:#0b6b53; --fizikal-bg:#dcf2ea; --hybrid:#a82757; --hybrid-bg:#fbe4ec;
 --shadow:0 1px 2px rgba(40,22,80,.05),0 6px 20px -10px rgba(40,22,80,.14);
 --shadow-up:0 2px 4px rgba(40,22,80,.06),0 14px 30px -12px rgba(40,22,80,.24);
 --display:"Gabarito","Hanken Grotesk",system-ui,sans-serif;
 --sans:"Hanken Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
 --th:76px; color-scheme:light;
}
:root[data-theme=dark]{
 --bg:#130d1e; --surface:#1e162d; --ink:#f0ebf8; --muted:#a99dbf; --line:#33284a; --wash:#2a2040;
 --hero:#25174a; --hero-2:#34235f; --hero-muted:#b9abd8;
 --btn:#c6b2ff; --btn-ink:#1e1040; --btn-hover:#ddd0ff; --link:#c6b2ff;
 --online:#c0abff; --online-bg:#31245a; --fizikal:#7bdcb8; --fizikal-bg:#173a34; --hybrid:#ff9dbd; --hybrid-bg:#47203a;
 --shadow:none; --shadow-up:0 12px 28px -12px rgba(0,0,0,.6); color-scheme:dark;
}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 16px/1.5 var(--sans)}
button,input{font:inherit;color:inherit}
button{cursor:pointer}
h1,h2,h3,p{margin:0}
ul{list-style:none;margin:0;padding:0}
a{color:var(--link)}
:focus-visible{outline:3px solid var(--sun);outline-offset:2px}
svg{width:1em;height:1em;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}

/* header */
.hero{background:var(--hero);color:var(--hero-ink)}
.bar{display:flex;align-items:center;gap:10px;padding-top:18px}
.brand{display:flex;align-items:center;gap:10px;margin-right:auto;font:600 1.1rem var(--display)}
.mark{display:flex;align-items:flex-end;gap:3px;height:20px}
.mark i{width:5px;border-radius:1.5px;background:#fff}
.mark i:nth-child(1){height:8px}.mark i:nth-child(2){height:20px;background:var(--sun)}.mark i:nth-child(3){height:13px}
.ghost{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:40px;min-width:40px;padding:0 14px;border:0;border-radius:10px;background:var(--hero-2);color:#fff;font-size:.9rem;font-weight:600;text-decoration:none;transition:background .15s}
.ghost:hover{background:#57409a}
.ghost.sq{padding:0}
.ghost svg{font-size:1.1rem}
.intro{display:grid;grid-template-columns:1fr auto;gap:16px 48px;align-items:end;padding-top:44px}
h1{font:700 clamp(2rem,5vw,3.25rem)/1.04 var(--display);letter-spacing:-.02em;text-wrap:balance;max-width:15ch}
.lead{color:var(--hero-muted);max-width:40ch;text-wrap:pretty}
.lead b{color:#fff;font-weight:600}

/* 14-day strip */
.strip{display:grid;grid-template-columns:repeat(14,minmax(0,1fr));gap:6px;padding:32px 0 14px}
.sd{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:2px;min-height:148px;padding:10px 4px;border:0;border-radius:12px;background:transparent;color:#fff;transition:background .15s}
.sd:hover{background:var(--hero-2)}
.stack{display:flex;flex-direction:column-reverse;gap:3px;width:100%;max-width:36px;margin-bottom:8px}
.stack i{height:10px;border-radius:3px;background:#8f80b3}
.stack .online,.key .online{background:#b59cff}
.stack .fizikal,.key .fizikal{background:#62d2aa}
.stack .hybrid,.key .hybrid{background:#ff8fb2}
.stack em{font:600 .72rem var(--sans);color:var(--hero-muted);text-align:center}
.sd .n{font:600 1.25rem/1.2 var(--display)}
.sd .w{font-size:.78rem;color:var(--hero-muted)}
.sd.none .n{color:var(--hero-muted);font-weight:500}
.sd.today .n{background:var(--sun);color:var(--sun-ink);border-radius:8px;padding:0 8px}
.sd[aria-pressed=true]{background:var(--sun)}
.sd[aria-pressed=true] .n,.sd[aria-pressed=true] .w,.sd[aria-pressed=true] .stack em{color:var(--sun-ink);background:none}
.sd[aria-pressed=true] .stack i{background:var(--hero)}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;padding-bottom:24px;font-size:.82rem;color:var(--hero-muted)}
.key span{display:inline-flex;align-items:center;gap:7px}
.key i{width:10px;height:10px;border-radius:3px;background:#8f80b3}

/* toolbar */
.tools{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
.tools .wrap{display:flex;gap:12px;align-items:center;padding-top:14px;padding-bottom:14px}
.search{position:relative;flex:1 1 220px;min-width:0}
.search svg{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:var(--muted);pointer-events:none}
.search input{width:100%;height:46px;padding:0 14px 0 40px;background:var(--surface);border:1px solid var(--line);border-radius:12px}
.search input::placeholder{color:var(--muted);opacity:1}
.search input:focus{outline:3px solid var(--sun);outline-offset:0}
.chips{display:flex;gap:6px;align-items:center}
.chips .gap{width:1px;height:22px;background:var(--line);margin:0 4px;flex:none}
.chip{min-height:40px;padding:0 14px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--ink);font-size:.92rem;font-weight:500;white-space:nowrap;transition:background .15s,border-color .15s}
.chip:hover{border-color:var(--btn)}
.chip[aria-pressed=true]{background:var(--btn);border-color:var(--btn);color:var(--btn-ink);font-weight:600}
.seg{display:flex;padding:3px;background:var(--wash);border-radius:12px}
.seg button{position:relative;display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:0 14px;border:0;border-radius:9px;background:none;color:var(--muted);font-size:.92rem;font-weight:600}
.seg button:hover{color:var(--ink)}
.seg button[aria-pressed=true]{background:var(--surface);color:var(--ink);box-shadow:0 1px 3px rgba(40,22,80,.16)}

[data-theme=dark] .seg button[aria-pressed=true]{background:#4b3b78}
main{padding-top:24px!important;padding-bottom:80px!important;min-height:60vh}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;min-height:40px;margin-bottom:12px;color:var(--muted);font-size:.95rem}
.text-btn{padding:6px 0;border:0;background:none;color:var(--link);font-weight:600;text-decoration:underline;text-underline-offset:3px}
.switch{display:inline-flex;align-items:center;gap:10px;margin-left:auto;cursor:pointer}
.switch input{appearance:none;width:40px;height:24px;margin:0;border-radius:99px;background:var(--muted);position:relative;cursor:pointer;transition:background .15s}
.switch input::after{content:"";position:absolute;left:3px;top:3px;width:18px;height:18px;border-radius:50%;background:var(--surface);transition:transform .15s}
.switch input:checked{background:var(--btn)}
.switch input:checked::after{transform:translateX(16px)}

/* running now */
.live{margin-bottom:40px}
.h2{font:600 1.35rem/1.2 var(--display);margin-bottom:14px}
.lives{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(290px,100%),1fr));gap:12px}
.lc{display:flex;flex-direction:column;gap:12px;padding:18px;background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow)}
.lc h3{font:600 1.05rem/1.3 var(--sans);overflow-wrap:anywhere}
.lc .foot{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin-top:auto}
.until{flex:1;font-size:.86rem;color:var(--muted)}
.prog{height:6px;margin-top:8px;border-radius:9px;background:var(--wash);overflow:hidden}
.prog i{display:block;height:100%;border-radius:9px;background:var(--btn)}
.more{margin-top:10px}

/* agenda */
.day{display:grid;grid-template-columns:132px minmax(0,1fr);gap:0 28px;padding-bottom:32px}
.rail{position:sticky;top:calc(var(--th) + 16px);align-self:start;display:grid;grid-template-columns:auto 1fr;gap:0 10px;align-items:center;font:inherit}
.rail .num{font:700 3rem/1 var(--display);letter-spacing:-.03em;min-width:1.15em}
.rail .mw{line-height:1.25;font-size:.92rem;color:var(--muted)}
.rail .mw b{display:block;color:var(--ink);font-weight:600}
.tag{grid-column:1/-1;justify-self:start;margin-top:8px;padding:2px 10px;border-radius:99px;font-size:.82rem;font-weight:600;background:var(--wash);color:var(--ink)}
.tag.now{background:var(--sun);color:var(--sun-ink)}
.evs{display:grid;gap:10px}
.ev{display:grid;grid-template-columns:minmax(0,1fr) auto;background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);transition:box-shadow .2s,transform .2s}
.ev:hover{box-shadow:var(--shadow-up);transform:translateY(-1px)}
.body{padding:16px 20px 18px}
.t{display:flex;align-items:center;gap:7px;margin-bottom:4px;font-size:.9rem;font-weight:600;color:var(--muted);font-variant-numeric:tabular-nums}
.ev h3{font:600 1.12rem/1.32 var(--sans);letter-spacing:-.005em;text-wrap:pretty;overflow-wrap:anywhere}
.facts{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-top:10px;font-size:.88rem;color:var(--muted)}
.lc .facts{margin:0}
.fm{display:inline-flex;align-items:center;gap:6px;padding:3px 10px 3px 8px;border-radius:8px;font-weight:600}
.fm.online{background:var(--online-bg);color:var(--online)}
.fm.fizikal{background:var(--fizikal-bg);color:var(--fizikal)}
.fm.hybrid{background:var(--hybrid-bg);color:var(--hybrid)}
.price{font-weight:600;color:var(--ink)}
/* ticket stub */
.stub{display:flex;align-items:center;padding:16px 20px;border-left:2px dashed var(--line)}
.reg{display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:0 16px;border-radius:10px;background:var(--btn);color:var(--btn-ink);font-size:.94rem;font-weight:600;text-decoration:none;white-space:nowrap;transition:background .15s}
.reg:hover{background:var(--btn-hover)}
.past .ev{box-shadow:none;background:transparent}
.past .ev h3,.past .num{color:var(--muted)}
.past .reg{background:var(--wash);color:var(--ink)}
.past-h{margin:16px 0 24px;padding-top:28px;border-top:1px solid var(--line)}
.empty{padding:48px 24px;text-align:center;color:var(--muted);border:2px dashed var(--line);border-radius:16px}
.empty b{display:block;margin-bottom:4px;color:var(--ink);font:600 1.15rem var(--display)}
.sk{height:104px;margin-bottom:10px;border-radius:16px;background:var(--wash);animation:pulse 1.4s ease-in-out infinite}
@keyframes pulse{50%{opacity:.5}}

/* calendar */
.cal{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:28px;align-items:start}
.calhead{display:flex;align-items:center;gap:8px;margin-bottom:14px}
.calhead h2{flex:1;font:600 1.6rem/1.2 var(--display)}
.nav{display:inline-flex;align-items:center;justify-content:center;min-width:42px;min-height:42px;padding:0 12px;border:1px solid var(--line);border-radius:10px;background:var(--surface);font-size:.92rem;font-weight:600}
.nav:hover{border-color:var(--btn)}
.grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}
.dow{padding:0 8px 2px;font-size:.84rem;font-weight:600;color:var(--muted)}
.cell{display:flex;flex-direction:column;gap:3px;min-width:0;min-height:108px;padding:7px;border:1px solid var(--line);border-radius:12px;background:var(--surface);text-align:left;transition:border-color .15s}
.cell:hover{border-color:var(--btn)}
.cell.out{background:transparent;border-color:transparent;color:var(--muted)}
.cell.out .e{opacity:.65}
.cell.sel{border-color:var(--btn);box-shadow:inset 0 0 0 1px var(--btn)}
.cell .n{align-self:flex-start;min-width:26px;padding:0 5px;border-radius:7px;font:600 1rem/26px var(--display);text-align:center}
.cell.today .n{background:var(--sun);color:var(--sun-ink)}
.cell .dots{display:contents}
.cell .e{padding:2px 6px;border-radius:5px;background:var(--wash);font-size:.76rem;font-weight:500;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cell .e.online{background:var(--online-bg);color:var(--online)}
.cell .e.fizikal{background:var(--fizikal-bg);color:var(--fizikal)}
.cell .e.hybrid{background:var(--hybrid-bg);color:var(--hybrid)}
.cell .m{padding-left:6px;font-size:.76rem;color:var(--muted)}
.panel{scrollbar-width:thin;scrollbar-color:var(--line) transparent;position:sticky;top:calc(var(--th) + 16px);max-height:calc(100vh - var(--th) - 32px);overflow:auto;padding:2px}
.panel .h2{margin:8px 0 16px}
.panel .ev{grid-template-columns:minmax(0,1fr)}
.panel .stub{border-left:0;border-top:2px dashed var(--line);padding:12px 20px}
.panel .ev:hover{transform:none}

@media (max-width:1000px){
 .tools .wrap{flex-wrap:wrap;gap:10px 12px}
 .chips{order:3;flex:0 0 calc(100% + 48px);overflow-x:auto;scrollbar-width:none;margin:0 -24px;padding:3px 24px}
 .chips::-webkit-scrollbar{display:none}
 .chip{flex:none}
 .cal{grid-template-columns:minmax(0,1fr)}
 .panel{position:static;max-height:none;overflow:visible}
}
@media (max-width:820px){
 .intro{grid-template-columns:minmax(0,1fr);padding-top:32px}
 .lead{max-width:52ch}
 .strip{grid-template-columns:repeat(14,52px);overflow-x:auto;scrollbar-width:none;margin:0 -24px;padding:24px 24px 12px;gap:4px}
 .strip::-webkit-scrollbar{display:none}
 .day{grid-template-columns:minmax(0,1fr);gap:12px}
 .rail{position:static;grid-template-columns:auto auto 1fr}
 .rail .num{font-size:2.5rem;min-width:0}
 .tag{grid-column:auto;margin:0 0 0 4px}
}
@media (max-width:600px){
 .wrap{padding-left:16px;padding-right:16px}
 .strip{margin:0 -16px;padding-left:16px;padding-right:16px}
 .chips{flex-basis:calc(100% + 32px);margin:0 -16px;padding-left:16px;padding-right:16px}
 .tools .wrap{padding-top:10px;padding-bottom:8px}
 .seg button{padding:0 12px}
 .seg button span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
 .seg svg{font-size:1.2rem}
 .ev{grid-template-columns:minmax(0,1fr)}
 .body{padding:14px 16px 16px}
 .stub,.panel .stub{border-left:0;border-top:2px dashed var(--line);padding:12px 16px}
 .stub .reg{flex:1;justify-content:center}
 .switch{flex:1 0 100%;justify-content:space-between}
 .calhead h2{font-size:1.3rem;white-space:nowrap}
 .grid{gap:3px}
 .dow{padding:0;text-align:center}
 .cell{min-height:58px;padding:5px 2px;align-items:center;border-radius:10px}
 .cell .n{align-self:center}
 .cell .dots{display:flex;gap:3px}
 .cell .e{width:7px;height:7px;padding:0;border-radius:50%;font-size:0;background:var(--muted)}
 .cell .e.online{background:var(--online)}.cell .e.fizikal{background:var(--fizikal)}.cell .e.hybrid{background:var(--hybrid)}
 .cell .m{display:none}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
</style></head><body>
<svg hidden>
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24"><path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/></symbol>
<symbol id="i-cal" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-online" viewBox="0 0 24 24"><rect x="3" y="6" width="12" height="12" rx="3"/><path d="m15 11 6-3v8l-6-3"/></symbol>
<symbol id="i-fizikal" viewBox="0 0 24 24"><path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></symbol>
<symbol id="i-hybrid" viewBox="0 0 24 24"><path d="M4 8h14l-3-3M20 16H6l3 3"/></symbol>
<symbol id="i-out" viewBox="0 0 24 24"><path d="M7 17 17 7M9 7h8v8"/></symbol>
<symbol id="i-send" viewBox="0 0 24 24"><path d="M21 4 3 11l6 2.5M21 4l-3 15-9-5.5M21 4 9 13.5V20l3.5-4"/></symbol>
<symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6 19 19M5 19l1.4-1.4M17.6 6.4 19 5"/></symbol>
<symbol id="i-moon" viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></symbol>
</svg>

<header class="hero"><div class="wrap">
<div class="bar">
<div class="brand"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span>MyCSD Hunting</div>
<a class="ghost" href="https://t.me/mycsd" target="_blank" rel="noopener noreferrer"><svg aria-hidden="true"><use href="#i-send"/></svg>Telegram</a>
<button class="ghost sq" id="theme"><svg aria-hidden="true"><use id="theme-i" href="#i-moon"/></svg></button>
</div>
<div class="intro">
<h1>MyCSD events, sorted by date</h1>
<p class="lead" id="summary">Events and webinars from the MyCSD Telegram channel. Updates itself when something new is posted.</p>
</div>
<div class="strip" id="strip" role="group" aria-label="Next 14 days, pick a day to filter"></div>
<div class="key"><span><i class="online"></i>Online</span><span><i class="fizikal"></i>In person</span><span><i class="hybrid"></i>Hybrid</span><span><i></i>Not stated</span></div>
</div></header>

<div class="tools" id="tools"><div class="wrap">
<div class="search"><svg aria-hidden="true"><use href="#i-search"/></svg><input id="s" type="search" placeholder="Search event titles" aria-label="Search event titles" autocomplete="off"></div>
<div class="chips" id="chips" role="group" aria-label="Filters">
<button class="chip" data-g="price" data-v="FREE" aria-pressed="false">Free</button>
<button class="chip" data-g="price" data-v="PAID" aria-pressed="false">Paid</button>
<span class="gap"></span>
<button class="chip" data-g="format" data-v="online" aria-pressed="false">Online</button>
<button class="chip" data-g="format" data-v="fizikal" aria-pressed="false">In person</button>
<button class="chip" data-g="format" data-v="hybrid" aria-pressed="false">Hybrid</button>
</div>
<div class="seg" role="group" aria-label="View">
<button id="v-list" aria-pressed="true"><svg aria-hidden="true"><use href="#i-list"/></svg><span>List</span></button>
<button id="v-cal" aria-pressed="false"><svg aria-hidden="true"><use href="#i-cal"/></svg><span>Calendar</span></button></div>
</div></div>

<main class="wrap">
<div class="meta"><span id="status" aria-live="polite">Loading events&hellip;</span>
<button class="text-btn" id="reset" hidden>Clear filters</button>
<label class="switch" id="pastlbl">Show past events<input type="checkbox" role="switch" id="past"></label></div>
<div id="agenda"><div class="sk"></div><div class="sk"></div><div class="sk"></div></div>
<section id="calbox" class="cal" hidden>
<div>
<div class="calhead"><h2 id="mt"></h2><button class="nav" id="now">Today</button><button class="nav" id="prev" aria-label="Previous month">&#8592;</button><button class="nav" id="next" aria-label="Next month">&#8594;</button></div>
<div class="grid" id="grid"></div>
</div>
<div class="panel"><h3 class="h2" id="pick"></h3><div id="dayagenda"></div></div>
</section>
</main>

<script>
const $=id=>document.getElementById(id);
const MON=['January','February','March','April','May','June','July','August','September','October','November','December'];
const MS=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const DAY=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const DS=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
const DOW=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
const pad=n=>String(n).padStart(2,'0');
const iso=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const dt=s=>new Date(s+'T00:00:00');
const TODAY=iso(new Date());
const diff=s=>Math.round((dt(s)-dt(TODAY))/864e5);
const esc=s=>(s==null?'':String(s)).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const short=s=>{const d=dt(s);return d.getDate()+' '+MS[d.getMonth()]};
const icon=n=>'<svg aria-hidden="true"><use href="#i-'+n+'"/></svg>';
const FMT={online:'Online',fizikal:'In person',hybrid:'Hybrid'};
const LIVE_MAX=6;
const num=(n,w)=>n+' '+w+(n===1?'':'s');
let ALL=[],loaded=false,view='list',cur=new Date(),sel=TODAY,day='',allLive=false;cur.setDate(1);
const picked={price:'',format:''};

function endOf(e){return e.date_end||e.date_start}
function sortKey(e){ // rough clock order; unknown times go last
 const m=(e.time||'').match(/(\d{1,2})[.:](\d{2})/);if(!m)return 9999;
 let h=+m[1];if(/pm|malam|petang/i.test(e.time)&&h<12)h+=12;return h*60+ +m[2];
}
const byTime=(a,b)=>sortKey(a)-sortKey(b);
function filtered(){
 const q=$('s').value.trim().toLowerCase(),p=picked.price,f=picked.format;
 return ALL.filter(e=>(!q||e.title.toLowerCase().includes(q))
  &&(!p||(p==='FREE'?e.price==='FREE':!!e.price&&e.price!=='FREE'))
  &&(!f||e.event_format===f));
}
function facts(e){
 const fm=FMT[e.event_format]?'<span class="fm '+e.event_format+'">'+icon(e.event_format)+FMT[e.event_format]+'</span>':'';
 const price=!e.price?'':'<span class="price">'+(e.price==='FREE'?'Free':e.price==='PAID?'?'Paid':esc(e.price.replace(/\.00$/,'')))+'</span>';
 return fm+price;
}
const reg=e=>e.link?'<a class="reg" href="'+esc(e.link)+'" target="_blank" rel="noopener noreferrer" aria-label="Register: '+esc(e.title)+'">Register'+icon('out')+'</a>':'';
function row(e){
 const span=(e.date_end&&e.date_end!==e.date_start)?'<span>'+short(e.date_start)+' to '+short(e.date_end)+'</span>':'';
 const f=facts(e)+span,r=reg(e);
 return '<li class="ev"><div class="body">'+(e.time?'<p class="t">'+icon('clock')+esc(e.time)+'</p>':'')
  +'<h3>'+esc(e.title)+'</h3>'+(f?'<p class="facts">'+f+'</p>':'')+'</div>'
  +(r?'<div class="stub">'+r+'</div>':'')+'</li>';
}
function liveCard(e){
 const total=dt(endOf(e))-dt(e.date_start),done=Math.min(100,Math.max(4,(dt(TODAY)-dt(e.date_start))/total*100)),n=diff(endOf(e));
 return '<li class="lc"><h3>'+esc(e.title)+'</h3><p class="facts">'+facts(e)+'</p>'
  +'<div class="foot"><div class="until">'+(n===0?'Last day':'Ends '+short(endOf(e))+', '+num(n,'day')+' left')
  +'<div class="prog" aria-hidden="true"><i style="width:'+done.toFixed(0)+'%"></i></div></div>'+reg(e)+'</div></li>';
}
function dayBlocks(list,past){ // group events by start date
 const by={},yr=new Date().getFullYear();list.forEach(e=>(by[e.date_start]=by[e.date_start]||[]).push(e));
 return Object.keys(by).sort((a,b)=>past?b.localeCompare(a):a.localeCompare(b)).map(k=>{
  const d=dt(k),n=diff(k);
  const tag=n===0?'<span class="tag now">Today</span>':n===1?'<span class="tag">Tomorrow</span>':(n>1&&n<=7?'<span class="tag">In '+n+' days</span>':'');
  return '<section class="day"><h2 class="rail"><span class="num">'+d.getDate()+'</span><span class="mw"><b>'+MON[d.getMonth()]+'</b>'
   +DAY[d.getDay()]+(d.getFullYear()!==yr?' '+d.getFullYear():'')+'</span>'+tag+'</h2><ul class="evs">'+by[k].sort(byTime).map(row).join('')+'</ul></section>';
 }).join('');
}
const empty=(a,b)=>'<div class="empty"><b>'+a+'</b>'+b+'</div>';
function renderAgenda(){
 const list=filtered();
 if(day){
  const on=list.filter(e=>e.date_start===day),d=dt(day),name=DAY[d.getDay()]+', '+d.getDate()+' '+MON[d.getMonth()];
  $('agenda').innerHTML=on.length?dayBlocks(on,false):empty('No events start on '+short(day),'Pick another day or clear the filters.');
  $('status').textContent=num(on.length,'event')+' starting '+name;
  return;
 }
 const showPast=$('past').checked;
 const live=list.filter(e=>e.date_start<TODAY&&endOf(e)>=TODAY).sort((a,b)=>endOf(a).localeCompare(endOf(b)));
 const up=list.filter(e=>e.date_start>=TODAY);
 const done=list.filter(e=>endOf(e)<TODAY);
 let h='';
 if(live.length){
  h+='<section class="live"><h2 class="h2">Happening now</h2><ul class="lives">'+(allLive?live:live.slice(0,LIVE_MAX)).map(liveCard).join('')+'</ul>'
   +(live.length>LIVE_MAX&&!allLive?'<button class="text-btn more" data-more>Show all '+live.length+' events</button>':'')+'</section>';
 }
 h+=dayBlocks(up,false);
 if(!live.length&&!up.length)h+=empty('No matching events','Try another search or clear the filters.');
 if(showPast&&done.length)h+='<div class="past"><h2 class="h2 past-h">Past events ('+done.length+')</h2>'+dayBlocks(done,true)+'</div>';
 $('agenda').innerHTML=h;
 $('status').textContent=num(live.length+up.length,'upcoming event')+(showPast?', '+done.length+' past':'');
}
function renderCal(){
 const list=filtered(),y=cur.getFullYear(),m=cur.getMonth();
 $('mt').textContent=MON[m]+' '+y;
 const off=(new Date(y,m,1).getDay()+6)%7;
 let h=DOW.map(x=>'<div class="dow">'+x+'</div>').join('');
 for(let i=0;i<42;i++){
  const d=new Date(y,m,1-off+i),k=iso(d);
  if(i>=28&&i%7===0&&d.getMonth()!==m)break;
  const evs=list.filter(e=>e.date_start===k).sort(byTime);
  h+='<button class="cell'+(d.getMonth()!==m?' out':'')+(k===TODAY?' today':'')+(k===sel?' sel':'')+'" data-d="'+k+'" aria-pressed="'+(k===sel)+'" aria-label="'+d.getDate()+' '+MON[d.getMonth()]+', '+num(evs.length,'event')+' starting"><span class="n">'+d.getDate()+'</span><span class="dots">'
   +evs.slice(0,2).map(e=>'<span class="e '+esc(e.event_format)+'">'+esc(e.title)+'</span>').join('')
   +(evs.length>2?'<span class="m">+'+(evs.length-2)+' more</span>':'')+'</span></button>';
 }
 $('grid').innerHTML=h;
 const d=dt(sel),items=list.filter(e=>e.date_start<=sel&&endOf(e)>=sel).sort(byTime);
 $('pick').textContent=DAY[d.getDay()]+', '+d.getDate()+' '+MON[d.getMonth()];
 $('dayagenda').innerHTML=items.length?'<ul class="evs">'+items.map(row).join('')+'</ul>':empty('No events','Pick another date in the calendar.');
 const n=list.filter(e=>e.date_start.slice(0,7)===iso(cur).slice(0,7)).length;
 $('status').textContent=num(n,'event')+' starting in '+MON[m];
}
function renderStrip(){
 const list=filtered(),t=dt(TODAY),on=view==='list'?day:sel,order=['fizikal','online','hybrid'];let h='';
 for(let i=0;i<14;i++){
  const d=new Date(t.getFullYear(),t.getMonth(),t.getDate()+i),k=iso(d);
  const evs=list.filter(e=>e.date_start===k).sort((a,b)=>order.indexOf(a.event_format)-order.indexOf(b.event_format));
  const top=evs.length>6?5:6;
  h+='<button class="sd'+(i===0?' today':'')+(evs.length?'':' none')+'" data-d="'+k+'" aria-pressed="'+(k===on)+'" aria-label="'+DAY[d.getDay()]+' '+d.getDate()+' '+MON[d.getMonth()]+', '+num(evs.length,'event')+' starting">'
   +'<span class="stack">'+evs.slice(0,top).map(e=>'<i class="'+esc(e.event_format)+'"></i>').join('')+(evs.length>top?'<em>+'+(evs.length-top)+'</em>':'')+'</span>'
   +'<span class="n">'+d.getDate()+'</span><span class="w">'+DS[d.getDay()]+'</span></button>';
 }
 const s=$('strip'),x=s.scrollLeft;s.innerHTML=h;s.scrollLeft=x;
}
function render(){
 if(!loaded)return;
 renderStrip();
 if(view==='list')renderAgenda();else renderCal();
 $('pastlbl').hidden=view!=='list'||!!day;
 $('reset').hidden=!($('s').value.trim()||picked.price||picked.format||(view==='list'&&day));
 document.querySelectorAll('.chip').forEach(c=>c.setAttribute('aria-pressed',picked[c.dataset.g]===c.dataset.v));
}
function summary(){
 const up=ALL.filter(e=>endOf(e)>=TODAY),wk=up.filter(e=>diff(e.date_start)>=0&&diff(e.date_start)<=7).length;
 $('summary').innerHTML='<b>'+num(up.length,'upcoming event')+'</b>, '+up.filter(e=>e.price==='FREE').length+' free and '+wk+' starting within 7 days. Pulled from the MyCSD Telegram channel and updated when something new is posted.';
}
// re-rendering replaces the clicked button, so put keyboard focus back on it
function renderKeep(box,k){render();const b=$(box).querySelector('[data-d="'+k+'"]');if(b)b.focus({preventScroll:true})}
function setView(v){view=v;
 $('v-list').setAttribute('aria-pressed',v==='list');$('v-cal').setAttribute('aria-pressed',v==='cal');
 $('agenda').hidden=v!=='list';$('calbox').hidden=v!=='cal';
 history.replaceState(null,'',v==='cal'?'#kalendar':location.pathname);render();}
function goTo(k){sel=k;const d=dt(k);cur=new Date(d.getFullYear(),d.getMonth(),1)}
$('v-list').onclick=()=>setView('list');$('v-cal').onclick=()=>{if(day)goTo(day);setView('cal')};
$('chips').addEventListener('click',e=>{const c=e.target.closest('.chip');if(!c)return;const g=c.dataset.g,v=c.dataset.v;picked[g]=picked[g]===v?'':v;render()});
$('past').addEventListener('change',render);
$('s').addEventListener('input',render);
$('reset').onclick=()=>{$('s').value='';picked.price=picked.format=day='';render();$('s').focus({preventScroll:true})};
$('prev').onclick=()=>{cur=new Date(cur.getFullYear(),cur.getMonth()-1,1);render()};
$('next').onclick=()=>{cur=new Date(cur.getFullYear(),cur.getMonth()+1,1);render()};
$('now').onclick=()=>{goTo(TODAY);render()};
$('grid').addEventListener('click',e=>{const c=e.target.closest('.cell');if(c){sel=c.dataset.d;renderKeep('grid',sel)}});
$('strip').addEventListener('click',e=>{const c=e.target.closest('.sd');if(!c)return;const k=c.dataset.d;if(view==='cal')goTo(k);else day=day===k?'':k;renderKeep('strip',k)});
$('agenda').addEventListener('click',e=>{if(e.target.closest('[data-more]')){allLive=true;render()}else if(e.target.closest('[data-retry]'))load()});

function paintTheme(){const dark=document.documentElement.dataset.theme==='dark';
 $('theme-i').setAttribute('href',dark?'#i-sun':'#i-moon');$('theme').setAttribute('aria-label',dark?'Switch to light theme':'Switch to dark theme');}
$('theme').onclick=()=>{const r=document.documentElement,t=r.dataset.theme==='dark'?'light':'dark';r.dataset.theme=t;try{localStorage.setItem('tema',t)}catch(e){}paintTheme()};
paintTheme();
new ResizeObserver(()=>document.documentElement.style.setProperty('--th',$('tools').offsetHeight+'px')).observe($('tools'));

function load(){
 fetch('/api/events').then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{ALL=j.events;loaded=true;summary();setView(view)})
 .catch(()=>{$('status').textContent='';$('calbox').hidden=true;$('agenda').hidden=false;
  $('agenda').innerHTML='<div class="empty"><b>Could not load the events</b>Check your internet connection. <button class="text-btn" data-retry>Try again</button></div>'});
}
if(location.hash==='#kalendar')setView('cal');
load();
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
