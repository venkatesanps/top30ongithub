#!/usr/bin/env python3
"""visual-course: many stepped-explainer lessons plus cheat-sheet posters as one course site.

  course.py new COURSE.json              write a starter course spec
  course.py lint COURSE.json             check the course and every lesson (exit 1 on errors)
  course.py build COURSE.json -o DIR     DIR/index.html (course shell), DIR/lessons/*.html,
                                         DIR/reference/* (poster files copied as they are)

The shell has a chapter sidebar with progress, Tutorials and Reference tabs, search over
lessons, steps and sheets, a light/dark toggle, and #/lesson-id/step links. Each lesson is a
stepped-explainer page in an iframe; it reports its step to the shell with postMessage.
Progress lives in the viewer's browser only. Standard library; no network, no framework.
"""
import argparse
import html
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In the plugin the lesson engine is the sibling skill; the Claude app zip carries a copy next to this file.
EXPLAINER = next((p for p in (HERE.parent.parent / "stepped-explainer" / "scripts" / "explainer.py", HERE / "explainer.py")
                  if p.exists()), HERE.parent.parent / "stepped-explainer" / "scripts" / "explainer.py")


def load_explainer():
    if not EXPLAINER.exists():
        sys.exit(f"needs the stepped-explainer skill next to this one ({EXPLAINER})")
    spec = importlib.util.spec_from_file_location("explainer", EXPLAINER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


STARTER = {
    "title": "Data in Motion, Visualized",
    "subtitle": "How data moves from apps to the warehouse, one animated lesson at a time.",
    "chapters": [{"title": "Pipelines", "icon": "flow", "lessons": ["lessons/row-trip.json"]}],
    "reference": {"title": "Cheat sheets", "dir": "posters"},
    "footer": "Made with top30ongithub visual-course",
}
ICONS = {
    "flow": "M4 6h6v4H4zM14 14h6v4h-6zM10 8h4v8",
    "book": "M3 5c3-1 6-1 9 1 3-2 6-2 9-1v14c-3-1-6-1-9 1-3-2-6-2-9-1zM12 6v14",
    "layers": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5M3 17l9 5 9-5",
    "db": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    "gear": "M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6M12 2v3M12 19v3M2 12h3M19 12h3",
    "chart": "M4 20h16M6 20v-6M11 20V9M16 20v-9",
    "search": "M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14M15 15l6 6",
    "cpu": "M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
    "lock": "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4",
}
POSTER_EXT = (".svg", ".png", ".jpg", ".jpeg", ".webp")


def lesson_id(path):
    return re.sub(r"[^a-z0-9-]+", "-", Path(path).stem.lower()).strip("-")


def collect(course_path):
    """Return (course, base, lessons list of dicts, problems)."""
    course_path = Path(course_path)
    try:
        course = json.loads(course_path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"can't read {course_path}: {e}")
    base = course_path.resolve().parent
    lessons, problems = [], []
    seen = {}
    for ci, ch in enumerate(course.get("chapters", []), 1):
        for lp in ch.get("lessons", []):
            f = base / lp
            lid = lesson_id(lp)
            if lid in seen:
                problems.append(("error", f"lesson id {lid!r} used twice ({seen[lid]} and {lp})"))
            seen[lid] = lp
            if not f.exists():
                problems.append(("error", f"chapter {ci}: lesson file {lp} not found"))
                continue
            try:
                spec = json.loads(f.read_text())
            except json.JSONDecodeError as e:
                problems.append(("error", f"{lp}: not valid JSON: {e}"))
                continue
            lessons.append({"id": lid, "file": lp, "chapter": ci, "chapter_title": ch.get("title", ""), "spec": spec})
    return course, base, lessons, problems


def stitch(course, lessons):
    """Fill in course, chapter and lesson numbering in every lesson spec."""
    total = len(lessons)
    for i, l in enumerate(lessons):
        s = l["spec"]
        s["course"] = course.get("title", s.get("course", ""))
        s["chapter"] = {"n": l["chapter"], "title": l["chapter_title"]}
        s.setdefault("lesson", {})
        s["lesson"]["n"] = i + 1
        s["lesson"]["of"] = total
        s["lesson"].pop("next", None)
        if i + 1 < total:
            s["lesson"]["next"] = {"title": lessons[i + 1]["spec"]["lesson"].get("title", ""), "href": f"{lessons[i + 1]['id']}.html?embed"}
        for tr in s.get("translations", {}).values():
            tr.setdefault("course", s["course"])
            tr.setdefault("chapter", l["chapter_title"])
            if i + 1 < total:
                tr.setdefault("next", s["lesson"]["next"]["title"])


def lint(course_path):
    ex = load_explainer()
    course, base, lessons, problems = collect(course_path)
    for k in ("title", "subtitle"):
        if not course.get(k):
            problems.append(("error" if k == "title" else "warning", f"course has no {k}"))
    chs = course.get("chapters", [])
    if not chs:
        problems.append(("error", "no chapters"))
    for ci, ch in enumerate(chs, 1):
        if not ch.get("title"):
            problems.append(("error", f"chapter {ci} has no title"))
        n = len(ch.get("lessons", []))
        if n == 0:
            problems.append(("error", f"chapter {ci} has no lessons"))
        elif n > 12:
            problems.append(("warning", f"chapter {ci} has {n} lessons; split it"))
        if ch.get("icon") and ch["icon"] not in ICONS:
            problems.append(("warning", f"chapter {ci}: unknown icon {ch['icon']!r} ({', '.join(sorted(ICONS))})"))
    stitch(course, lessons)
    titles = {}
    for l in lessons:
        errs, warns = ex.lint(l["spec"])
        problems += [("error", f"{l['file']}: {e}") for e in errs]
        problems += [("warning", f"{l['file']}: {w}") for w in warns]
        les = l["spec"].get("lesson", {})
        if not les.get("goals"):
            problems.append(("warning", f"{l['file']}: no lesson.goals; the 'You'll learn' list keeps learners oriented"))
        t = les.get("title", "").lower()
        if t in titles:
            problems.append(("warning", f"{l['file']}: same title as {titles[t]}"))
        titles[t] = l["file"]
        if not any(st.get("kind") for st in l["spec"].get("steps", [])):
            problems.append(("info", f"{l['file']}: no step kinds (concept, how, example...); tags help readers see the arc"))
    ref = course.get("reference")
    if ref:
        d = base / ref.get("dir", "")
        files = [p for p in sorted(d.glob("*")) if p.suffix.lower() in POSTER_EXT] if d.is_dir() else []
        if not files:
            problems.append(("error", f"reference.dir {ref.get('dir')!r} has no poster files ({', '.join(POSTER_EXT)})"))
    return course, base, lessons, problems


def poster_items(base, ref):
    d = base / ref.get("dir", "")
    files = [p for p in sorted(d.glob("*")) if p.suffix.lower() in POSTER_EXT]
    by_stem = {}
    for p in files:
        by_stem.setdefault(p.stem, []).append(p)
    items = []
    for stem, ps in by_stem.items():
        svg = next((p for p in ps if p.suffix == ".svg"), None)
        show = next((p for p in ps if p.suffix != ".svg"), None) or svg
        title = stem
        if svg:
            m = re.search(r"<title>(.*?)</title>", svg.read_text(errors="ignore")[:3000], re.S)
            if m:
                title = html.unescape(m.group(1)).strip()
        items.append({"stem": stem, "title": title, "files": ps, "thumb": show.name, "open": (svg or show).name})
    return items


SHELL = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__SUB__">
<style>
:root{--paper:#f6f3ef;--panel:#ffffff;--ink:#22201d;--muted:#6a645c;--line:#e2dcd3;--accent:#b5541c;--soft:#f6e6da;--good:#2f7d4f;color-scheme:light}
:root[data-theme=dark]{--paper:#171513;--panel:#211e1b;--ink:#efe9e2;--muted:#a89f94;--line:#3a342e;--accent:#e98a4f;--soft:#3a271b;--good:#6cc08b;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#171513;--panel:#211e1b;--ink:#efe9e2;--muted:#a89f94;--line:#3a342e;--accent:#e98a4f;--soft:#3a271b;--good:#6cc08b;color-scheme:dark}}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;display:grid;grid-template-rows:auto 1fr}
svg.i{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
header{display:flex;align-items:center;gap:12px;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--panel)}
.brand{display:flex;flex-direction:column;line-height:1.15;margin-right:8px}.brand b{font-size:17px}.brand span{font-size:12px;color:var(--muted)}
.tabs{display:flex;gap:6px}
.tabs button,.tool{font:inherit;color:var(--ink);background:none;border:1px solid transparent;border-radius:10px;padding:7px 12px;display:flex;gap:7px;align-items:center;cursor:pointer;min-height:40px}
.tabs button[aria-selected=true]{background:var(--soft);border-color:var(--accent);color:var(--accent);font-weight:600}
.search{margin-left:auto;position:relative;display:flex;align-items:center}
.search input{font:inherit;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:8px 12px 8px 34px;width:min(280px,40vw);min-height:40px}
.search svg{position:absolute;left:10px;color:var(--muted)}
.results{position:absolute;top:46px;right:0;width:min(420px,90vw);max-height:60vh;overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.18);z-index:5;padding:6px}
.results a{display:block;padding:8px 10px;border-radius:8px;color:var(--ink);text-decoration:none}.results a:hover,.results a:focus{background:var(--soft)}
.results small{display:block;color:var(--muted)}
.tool{border-color:var(--line);padding:7px 10px}
.app{display:grid;grid-template-columns:290px 1fr;min-height:0}
nav.side{border-right:1px solid var(--line);overflow:auto;padding:14px 12px;background:var(--panel)}
.side h2{font-size:15px;margin:0 6px 10px;display:flex;justify-content:space-between}.side h2 span{color:var(--muted);font-weight:400;font-size:13px}
details.ch{margin-bottom:4px}details.ch summary{list-style:none;display:flex;gap:8px;align-items:center;padding:8px 8px;border-radius:9px;cursor:pointer;font-weight:600}
details.ch summary::-webkit-details-marker{display:none}details.ch summary:hover{background:var(--soft)}
details.ch summary .n{margin-left:auto;color:var(--muted);font-weight:400;font-size:13px}
.ch ol{list-style:none;margin:2px 0 8px 17px;padding:0 0 0 10px;border-left:1px solid var(--line)}
.ch li a{display:flex;gap:8px;align-items:flex-start;padding:6px 8px;border-radius:8px;color:var(--muted);text-decoration:none;font-size:14px}
.ch li a i{flex:none;width:12px;height:12px;border-radius:50%;border:1.5px solid var(--line);margin-top:4px}
.ch li a.done i{background:var(--good);border-color:var(--good)}.ch li a.part i{border-color:var(--accent)}
.ch li a[aria-current=page]{background:var(--soft);color:var(--ink);font-weight:600}.ch li a[aria-current=page] i{border-color:var(--accent)}
.prog{margin:12px 6px 0;padding:10px;border:1px solid var(--line);border-radius:10px;font-size:13px;display:grid;gap:6px}
.bar{height:6px;border-radius:3px;background:var(--line);overflow:hidden}.bar i{display:block;height:100%;background:var(--accent);width:0}
main{min-height:0;display:grid}
.lnav{display:grid;grid-template-columns:1fr 1fr;gap:6px}.lnav button{font:600 13px system-ui,sans-serif;border-radius:9px;border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:7px 8px;min-height:38px;cursor:pointer}
.lnav button.go{background:var(--accent);border-color:var(--accent);color:#fff}#lmeta{color:var(--muted)}
iframe{border:0;width:100%;height:100%;background:var(--paper)}
.foot{display:flex;align-items:center;gap:10px;padding:8px 16px;border-top:1px solid var(--line);background:var(--panel);font-size:13px;color:var(--muted)}
.foot b{color:var(--ink);font-size:14px}.foot .sp{margin-left:auto}
.foot button{font:600 14px system-ui,sans-serif;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:8px 14px;min-height:40px;cursor:pointer}
.foot button.go{background:var(--accent);border-color:var(--accent);color:#fff}
button:disabled{opacity:.4;cursor:default}
#ref{overflow:auto;padding:20px;display:none}
#ref h1{margin:0 0 4px;font-size:24px}#ref p{margin:0 0 16px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.sheet{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden;text-decoration:none;color:var(--ink);display:grid}
.sheet img{width:100%;aspect-ratio:3/4;object-fit:cover;object-position:top;background:#fff;border-bottom:1px solid var(--line)}
.sheet span{padding:10px 12px;font-weight:600;font-size:14px}
body.reftab #ref{display:block}body.reftab .app{display:none}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.menu{display:none}
@media (max-width:820px){.app{grid-template-columns:1fr}nav.side{display:none;position:fixed;inset:60px 0 0 0;z-index:4}body.navopen nav.side{display:block}.menu{display:flex}.brand span{display:none}.tabs button span{display:none}}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
</style>
</head>
<body>
<header>
  <button class="tool menu" id="menu" aria-label="Lessons"><svg class="i" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg></button>
  <div class="brand"><b>__TITLE__</b><span>__SUB__</span></div>
  <div class="tabs" role="tablist">
    <button role="tab" id="t-tut" aria-selected="true"><svg class="i" viewBox="0 0 24 24"><path d="__ICON_BOOK__"/></svg><span>Tutorials</span></button>
    __REFTAB__
  </div>
  <div class="search"><svg class="i" viewBox="0 0 24 24"><path d="__ICON_SEARCH__"/></svg>
    <label class="sr" for="q">Search</label><input id="q" type="search" placeholder="Search lessons and sheets" autocomplete="off">
    <div class="results" id="results" hidden></div></div>
  <button class="tool" id="theme" aria-label="Switch light and dark"><svg class="i" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>
</header>
<div class="app">
  <nav class="side" aria-label="Course"><h2>Course <span id="count"></span></h2><div id="tree"></div>
    <div class="prog"><div style="display:flex;justify-content:space-between"><b>Progress</b><span id="progn"></span></div><div class="bar"><i id="progbar"></i></div>
      <span id="lmeta"></span><b id="ltitle" class="sr"></b>
      <div class="lnav"><button id="prevl">&larr; Previous lesson</button><button id="nextl" class="go">Next lesson &rarr;</button></div></div></nav>
  <main><iframe id="frame" title="Lesson"></iframe></main>
</div>
<section id="ref" aria-label="Reference">__REF__</section>
<script>
{
const C=__DATA__, $=id=>document.getElementById(id), root=document.documentElement;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const KEY="course:"+C.key; let prog={}; try{prog=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(prog))}catch(e){}};
try{const t=localStorage.getItem("explainer-theme");if(t)root.dataset.theme=t;}catch(e){}
const L=C.lessons, byId=Object.fromEntries(L.map((l,i)=>[l.id,i]));
let cur=0;
function tree(){
  $("tree").innerHTML=C.chapters.map((ch,ci)=>{const ls=L.filter(l=>l.ch===ci);const done=ls.filter(l=>(prog[l.id]||0)>=l.steps).length;
    return `<details class="ch" ${ls.some(l=>byId[l.id]===cur)?"open":""}><summary><svg class="i" viewBox="0 0 24 24"><path d="${ch.icon}"/></svg>${String(ci+1).padStart(2,"0")}. ${esc(ch.title)}<span class="n">${done}/${ls.length}</span></summary><ol>`+
    ls.map(l=>{const p=prog[l.id]||0;const cls=p>=l.steps?"done":p>0?"part":"";return `<li><a href="#/${l.id}/1" class="${cls}" ${byId[l.id]===cur&&!document.body.classList.contains("reftab")?'aria-current="page"':""}><i></i>${esc(l.title)}</a></li>`}).join("")+`</ol></details>`}).join("");
  const done=L.filter(l=>(prog[l.id]||0)>=l.steps).length; $("progn").textContent=`${done} / ${L.length}`; $("progbar").style.width=(100*done/Math.max(1,L.length))+"%";
  $("count").textContent=`${L.length} lessons`;
}
function open(id,step,push){
  const i=byId[id]; if(i===undefined){return open(L[0].id,1)}
  cur=i; const l=L[i]; step=Math.max(1,Math.min(l.steps,step||1));
  document.body.classList.remove("reftab","navopen"); $("t-tut").setAttribute("aria-selected","true"); const rt=$("t-ref"); if(rt)rt.setAttribute("aria-selected","false");
  const want=`lessons/${l.id}.html?embed#step-${step}`; const f=$("frame");
  if(!f.dataset.id||f.dataset.id!==l.id){f.src=want;f.dataset.id=l.id}else if(f.contentWindow){try{f.contentWindow.location.hash="step-"+step}catch(e){f.src=want}}
  $("lmeta").textContent=`Lesson ${i+1} of ${L.length} · ${l.minutes} min`; $("ltitle").textContent=l.title; document.title=`${l.title} · ${C.title}`;
  $("prevl").disabled=i===0; $("nextl").disabled=i===L.length-1;
  const h=`#/${l.id}/${step}`; if(location.hash!==h)history[push?"pushState":"replaceState"](null,"",h);
  tree();
}
function route(){const m=location.hash.match(/^#\/([a-z0-9-]+)(?:\/(\d+))?/);
  if(location.hash==="#/reference"&&$("t-ref"))return showRef();
  if(m)open(m[1],+(m[2]||1));else open(L[0].id,1);}
function showRef(){document.body.classList.add("reftab");$("t-tut").setAttribute("aria-selected","false");$("t-ref").setAttribute("aria-selected","true");
  if(location.hash!=="#/reference")history.pushState(null,"","#/reference");tree();}
window.addEventListener("message",e=>{const d=e.data||{}; if(e.source!==$("frame").contentWindow)return;
  const l=L[cur]; if(d.type==="explainer-step"){prog[l.id]=Math.max(prog[l.id]||0,d.step);save();const h=`#/${l.id}/${d.step}`;if(location.hash!==h)history.replaceState(null,"",h);tree();}
  if(d.type==="explainer-next"&&cur<L.length-1)open(L[cur+1].id,1,true);});
window.addEventListener("hashchange",route); window.addEventListener("popstate",route);
$("prevl").onclick=()=>open(L[cur-1].id,1,true); $("nextl").onclick=()=>open(L[cur+1].id,1,true);
$("t-tut").onclick=()=>open(L[cur].id,1,true); if($("t-ref"))$("t-ref").onclick=showRef;
$("menu").onclick=()=>document.body.classList.toggle("navopen");
$("theme").onclick=()=>{const dark=root.dataset.theme?root.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme=dark?"light":"dark";try{localStorage.setItem("explainer-theme",root.dataset.theme)}catch(e){}
  const f=$("frame");try{f.contentDocument.documentElement.dataset.theme=root.dataset.theme}catch(e){f.src=f.src}};
const q=$("q"), res=$("results");
q.addEventListener("input",()=>{const t=q.value.trim().toLowerCase(); if(t.length<2){res.hidden=true;return}
  const hits=C.index.filter(x=>x.text.toLowerCase().includes(t)).slice(0,12);
  res.innerHTML=hits.length?hits.map(x=>`<a href="${esc(x.href)}">${esc(x.text)}<small>${esc(x.where)}</small></a>`).join(""):`<a>No match</a>`; res.hidden=false;});
res.addEventListener("click",e=>{if(e.target.closest("a")){res.hidden=true;q.value=""}});
document.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();q.focus()}if(e.key==="Escape")res.hidden=true;});
route();
}
</script>
</body>
</html>
"""


def build(course_path, out):
    ex = load_explainer()
    course, base, lessons, problems = lint(course_path)
    errs = [m for s, m in problems if s == "error"]
    if errs:
        sys.exit("lint errors; fix these first:\n  " + "\n  ".join(errs))
    out = Path(out)
    (out / "lessons").mkdir(parents=True, exist_ok=True)
    index = []
    for l in lessons:
        (out / "lessons" / f"{l['id']}.html").write_text(ex.build(l["spec"]))
        les = l["spec"]["lesson"]
        index.append({"text": les["title"], "where": f"Lesson · {l['chapter_title']}", "href": f"#/{l['id']}/1"})
        for k, st in enumerate(l["spec"]["steps"], 1):
            index.append({"text": st["title"], "where": f"Step {k} · {les['title']}", "href": f"#/{l['id']}/{k}"})
    ref_html, ref_tab = "", ""
    ref = course.get("reference")
    if ref:
        items = poster_items(base, ref)
        (out / "reference").mkdir(exist_ok=True)
        for it in items:
            for p in it["files"]:
                shutil.copyfile(p, out / "reference" / p.name)
            index.append({"text": it["title"], "where": "Cheat sheet", "href": f"reference/{it['open']}"})
        cards = "".join(f'<a class="sheet" href="reference/{html.escape(it["open"])}" target="_blank" rel="noopener">'
                        f'<img src="reference/{html.escape(it["thumb"])}" alt="{html.escape(it["title"])}" loading="lazy">'
                        f'<span>{html.escape(it["title"])}</span></a>' for it in items)
        ref_html = (f'<h1>{html.escape(ref.get("title", "Reference"))}</h1>'
                    f'<p>{html.escape(ref.get("subtitle", "One-page sheets to keep next to the lessons. Click one to open it full size."))}</p>'
                    f'<div class="grid">{cards}</div>')
        ref_tab = (f'<button role="tab" id="t-ref" aria-selected="false"><svg class="i" viewBox="0 0 24 24"><path d="{ICONS["layers"]}"/></svg>'
                   f'<span>{html.escape(ref.get("title", "Reference"))}</span></button>')
    data = {
        "title": course["title"], "key": re.sub(r"[^a-z0-9]+", "-", course["title"].lower()),
        "chapters": [{"title": ch["title"], "icon": ICONS.get(ch.get("icon", "book"), ICONS["book"])} for ch in course["chapters"]],
        "lessons": [{"id": l["id"], "title": l["spec"]["lesson"]["title"], "ch": l["chapter"] - 1,
                     "steps": len(l["spec"]["steps"]), "minutes": l["spec"]["lesson"].get("minutes", 0)} for l in lessons],
        "index": index,
    }
    page = SHELL
    for k, v in {"__TITLE__": html.escape(course["title"]), "__SUB__": html.escape(course.get("subtitle", "")),
                 "__ICON_BOOK__": ICONS["book"], "__ICON_SEARCH__": ICONS["search"], "__REFTAB__": ref_tab, "__REF__": ref_html,
                 "__DATA__": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}.items():
        page = page.replace(k, v)
    (out / "index.html").write_text(page)
    return out, len(lessons), problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new")
    s.add_argument("course")
    s = sub.add_parser("lint")
    s.add_argument("course")
    s.add_argument("--strict", action="store_true")
    s = sub.add_parser("build")
    s.add_argument("course")
    s.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "new":
        p = Path(a.course)
        if p.exists():
            sys.exit(f"{p} exists; not overwriting")
        p.write_text(json.dumps(STARTER, indent=2) + "\n")
        print(f"wrote {p}; add lessons (explainer.py new lessons/x.json) and run course.py lint {p}")
        return 0
    if a.cmd == "lint":
        _, _, lessons, problems = lint(a.course)
        for sev, m in problems:
            print(f"{sev:7} {m}")
        e = sum(1 for s, _ in problems if s == "error")
        w = sum(1 for s, _ in problems if s == "warning")
        print(f"{len(lessons)} lessons: {e} errors, {w} warnings")
        return 1 if e or (a.strict and w) else 0
    out, n, problems = build(a.course, a.out)
    w = sum(1 for s, _ in problems if s == "warning")
    print(f"wrote {out}/index.html and {n} lessons" + (f" ({w} lint warnings)" if w else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
