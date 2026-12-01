#!/usr/bin/env python3
"""Build the Job Hunt HQ tracker page (Pipeline + Playbook tabs) from applications.csv.

Usage:
  python career/applications/build_tracker.py [applications.csv] [out.html]
      [--title "Job Hunt HQ"] [--eyebrow "Finance · Director search · London"]

Defaults: reads applications.csv next to this script and writes tracker.html
next to it. Standard library only.

The page is published as a claude.ai Artifact by the `update-tracker` skill
(.claude/skills/update-tracker/SKILL.md).

Status of each row:
- the `status` column if it is filled in (Lead, Applied, Interviewing,
  Offer, Closed, Passed);
- otherwise inferred from `resume_built`: "yes..." -> Applied (a built
  resume counts as applied), "no (pending..." / "no (ask before..." -> Lead
  (waiting on the user's decision), other "no..." -> Passed, empty -> Lead.
The `next_step`, `contacts` and `updated` columns are optional.
"""
import argparse
import csv
import datetime
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATUSES = ["Interviewing", "Offer", "Applied", "Lead", "Closed", "Passed"]


def score(raw):
    raw = (raw or "").strip()
    m = re.fullmatch(r"(\d+)\s*/\s*10", raw)
    if m:
        return int(m.group(1)) * 10
    if re.fullmatch(r"\d{1,3}", raw):
        return int(raw)
    return None


def infer_status(row):
    explicit = (row.get("status") or "").strip().capitalize()
    if explicit in STATUSES:
        return explicit
    built = (row.get("resume_built") or "").strip().lower()
    if built.startswith("yes"):
        return "Applied"
    if built.startswith("no") and ("pending" in built[:40] or "ask before" in built[:40]):
        return "Lead"  # still waiting on the user's build/pass decision
    if built.startswith("no") or built.startswith("not requested"):
        return "Passed"
    return "Lead"


def load_rows(src):
    data = []
    with open(src, newline="", encoding="utf8") as f:
        for r in csv.DictReader(f):
            company = (r.get("company") or "").strip()
            if not company:
                continue
            note = (r.get("resume_built") or "").strip()
            data.append({
                "company": company,
                "role": (r.get("role") or "").strip(),
                "fit": score(r.get("fit_score")),
                "built": note.lower().startswith("yes"),
                "status": infer_status(r),
                "next": (r.get("next_step") or "").strip(),
                "contacts": (r.get("contacts") or "").strip(),
                "updated": (r.get("updated") or "").strip(),
                "note": note[:240],
            })
    return data


def build(src, out, title, eyebrow):
    data = load_rows(src)
    order = {s: i for i, s in enumerate(STATUSES)}
    idx = {id(d): i for i, d in enumerate(data)}
    # Live statuses first, then highest fit, then newest row (the CSV is appended to).
    data.sort(key=lambda d: (order[d["status"]], -(d["fit"] if d["fit"] is not None else -1), -idx[id(d)]))
    today = datetime.date.today()
    payload = json.dumps({"rows": data, "updated": f"{today.day} {today:%b %Y}"}).replace("</", "<\\/")

    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    html = (PAGE.replace("__PAYLOAD__", payload)
                .replace("__TITLE__", esc(title))
                .replace("__EYEBROW__", esc(eyebrow)))
    Path(out).write_text(html, encoding="utf8")
    return data


PAGE = r"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="generator" content="job-hunt-starter by DoubleD-O - https://github.com/DoubleD-O/job-hunt-starter">
<!-- Built with job-hunt-starter, originally created by DoubleD-O: https://github.com/DoubleD-O -->
<style>
:root{--ink:#18212b;--mut:#6b7684;--line:#dfe3e8;--bg:#f4f6f8;--card:#fff;--head:#eceff3;--hov:#fafbfc;--navy:#2b4a82;--green:#1f7a4d;--amber:#a05a00;--red:#a03232;--violet:#5b3fa0;--t-green:#dff2e7;--t-navy:#e3eaf7;--t-amber:#fbefd9;--t-violet:#ece6f7;--t-red:#f7e1e1;--t-grey:#e6eaef}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ink:#e6eaef;--mut:#9aa5b1;--line:#2c3540;--bg:#12171d;--card:#1a2129;--head:#202833;--hov:#202833;--navy:#8fb0ec;--green:#6fd19c;--amber:#f0b25c;--red:#f08a8a;--violet:#bba5f0;--t-green:#16332a;--t-navy:#1d2a44;--t-amber:#3a2c14;--t-violet:#2a2340;--t-red:#3b1e1e;--t-grey:#26303b}}
:root[data-theme="dark"]{--ink:#e6eaef;--mut:#9aa5b1;--line:#2c3540;--bg:#12171d;--card:#1a2129;--head:#202833;--hov:#202833;--navy:#8fb0ec;--green:#6fd19c;--amber:#f0b25c;--red:#f08a8a;--violet:#bba5f0;--t-green:#16332a;--t-navy:#1d2a44;--t-amber:#3a2c14;--t-violet:#2a2340;--t-red:#3b1e1e;--t-grey:#26303b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:28px 16px 60px}
.eyebrow{font:11px/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.12em;color:var(--navy);text-transform:uppercase}
h1{font-size:40px;line-height:1.1;margin:14px 0 10px;font-weight:700;letter-spacing:-.02em}
.lede{color:var(--mut);max-width:560px;font-size:16px;line-height:1.5;margin:0 0 22px}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);background:var(--card);border:1px solid var(--line);border-radius:12px;margin-bottom:22px}
.kpi{padding:16px 18px;border-right:1px solid var(--line)}.kpi:last-child{border-right:0}
.kpi b{display:block;font-size:28px;font-weight:600}.kpi span{color:var(--mut);font-size:13px}
.tabs{display:flex;gap:26px;border-bottom:1px solid var(--line);margin-bottom:18px}
.tab{padding:10px 0;font-weight:600;color:var(--mut);cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px}
.tab.on{color:var(--ink);border-color:var(--navy)}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}
.pill{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:7px 14px;font-size:13px;font-weight:600;cursor:pointer;color:var(--ink)}
.pill i{font:normal 11px ui-monospace,Menlo,monospace;color:var(--mut);margin-left:6px}
.pill.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}.pill.on i{color:var(--bg);opacity:.7}
.bar{display:flex;gap:10px;margin-bottom:8px}
.bar input{flex:1;min-width:0;color:var(--ink);padding:11px 14px;border:1px solid var(--line);border-radius:8px;font-size:14px;background:var(--card)}
.btn{background:var(--navy);color:var(--bg);border:0;border-radius:8px;padding:0 18px;font-weight:600;font-size:14px;cursor:pointer}
.src{color:var(--mut);font-size:12.5px;margin:0 0 12px}
.tw{overflow-x:auto}table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
th{font:11px ui-monospace,Menlo,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);text-align:left;padding:11px 14px;background:var(--head)}
td{padding:14px;border-top:1px solid var(--line);vertical-align:top;font-size:14px}
tr.row{cursor:pointer}tr.row:hover td{background:var(--hov)}
.co{font-weight:600}.rl{color:var(--mut);font-size:12.5px;margin-top:3px;line-height:1.35}
.fit{display:inline-block;min-width:44px;text-align:center;padding:3px 8px;border-radius:6px;font:12px ui-monospace,Menlo,monospace;background:var(--t-grey);color:var(--mut)}
.f90{background:var(--t-green);color:var(--green)}.f70{background:var(--t-navy);color:var(--navy)}.f60{background:var(--t-amber);color:var(--amber)}
.st{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:999px;font-size:12.5px;font-weight:600}
.st:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.s-Interviewing{background:var(--t-amber);color:var(--amber)}.s-Applied{background:var(--t-navy);color:var(--navy)}
.s-Lead{background:var(--t-violet);color:var(--violet)}.s-Passed{background:var(--t-grey);color:var(--mut)}.s-Closed{background:var(--t-red);color:var(--red)}.s-Offer{background:var(--t-green);color:var(--green)}
.mut{color:var(--mut)}
.more{display:block;margin:14px auto;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 18px;cursor:pointer;font-weight:600}
.pb{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:22px 26px;line-height:1.55}
.pb h3{margin:22px 0 6px;font-size:16px}.pb h3:first-child{margin-top:0}.pb ol,.pb ul{margin:6px 0 0;padding-left:20px}.pb li{margin:4px 0}
.modal{position:fixed;inset:0;background:rgba(24,33,43,.45);display:none;align-items:center;justify-content:center;padding:16px}
.modal.on{display:flex}.box{background:var(--card);border-radius:12px;padding:22px;width:100%;max-width:460px}
.box h4{margin:0 0 12px;font-size:16px}.box label{display:block;font-size:12px;color:var(--mut);margin:10px 0 4px}
.box input,.box select{width:100%;background:var(--bg);color:var(--ink);padding:9px 10px;border:1px solid var(--line);border-radius:8px;font-size:14px}
.acts{display:flex;justify-content:flex-end;gap:8px;margin-top:16px}.ghost{background:var(--card);color:var(--ink);border:1px solid var(--line)}
@media(max-width:720px){.kpis{grid-template-columns:repeat(2,1fr)}.kpi{border-bottom:1px solid var(--line)}h1{font-size:30px}.hide-m{display:none}}
</style>
<div class="wrap">
<div class="eyebrow">__EYEBROW__</div>
<h1>__TITLE__</h1>
<p class="lede">Every role in play with its fit score, resume version and next move, plus the playbook that turns a pasted JD into a scored, tailored application.</p>
<div class="kpis" id="kpis"></div>
<div class="tabs"><div class="tab on" data-t="pipe">Pipeline</div><div class="tab" data-t="play">Playbook</div></div>
<div id="pipe">
<div class="pills" id="pills"></div>
<div class="bar"><input id="q" placeholder="Search company, role, contact"><button class="btn" id="add">Add role</button></div>
<p class="src" id="src"></p>
<div class="tw"><table><thead><tr><th>Company · Role</th><th>Fit</th><th>Status</th><th class="hide-m">Next step</th><th class="hide-m">Contacts</th><th class="hide-m">Updated</th></tr></thead><tbody id="tb"></tbody></table></div>
<button class="more" id="more">Show more</button>
</div>
<div id="play" style="display:none"><div class="pb">
<h3>From a pasted JD to a tailored application</h3>
<ol>
<li><b>Check for a repost.</b> Search applications.csv and the resume mapping first. If the role was already scored or built, point to the existing resume and do not log it again.</li>
<li><b>Analyse the JD.</b> Company, function, seniority, MUST_HAVE vs preferred, repeated keywords. Map each requirement to evidence in the career files.</li>
<li><b>Score 0–100 and argue against it.</b> Check the functional seat, named requirements with no evidence, adjacency inflation and level mismatch. Use the challenged number.</li>
<li><b>Log it.</b> One row per role in applications.csv: company, role, fit, scale, resume status.</li>
<li><b>Build.</b> 70+ builds automatically. Below 70, ask first and build on an explicit yes. Reuse the closest base resume and retarget only the header, summary, competencies and a few bullets.</li>
<li><b>Verify and file.</b> Render and check every page, then note in the resume mapping which claims were deliberately not made.</li>
</ol>
<h3>Fit bands</h3>
<ul><li>90–100 exceptional · 80–89 strong · 70–79 good · 60–69 stretch · below 60 weak. Scores are directional.</li></ul>
<h3>Wording rules</h3>
<ul>
<li>Never invent employers, titles, dates, metrics, tools or industries. Use [METRIC NEEDED] when a number would help.</li>
<li>Use your own scope words, not stronger synonyms. Standing wording cautions live in career/candidate-profile.md.</li>
<li>Known gaps stay visible: see career/gaps.md.</li>
</ul>
<h3>Statuses</h3>
<ul><li>Lead (scored, not applied) · Applied (resume built counts as applied) · Interviewing · Offer · Closed · Passed. Click any row to change status, next step or contacts. Changes made on this page are saved in your browser only; to make them permanent, ask Claude to update applications.csv.</li></ul>
</div></div>
</div>
<div class="modal" id="md"><div class="box"><h4 id="mt">Update role</h4>
<div id="newf"><label>Company</label><input id="mc"><label>Role</label><input id="mr"><label>Fit (0–100)</label><input id="mf" type="number"></div>
<label>Status</label><select id="ms"><option>Lead</option><option>Applied</option><option>Interviewing</option><option>Offer</option><option>Closed</option><option>Passed</option></select>
<label>Next step</label><input id="mn"><label>Contacts</label><input id="mk">
<div class="acts"><button class="btn ghost" id="mx">Cancel</button><button class="btn" id="mo">Save</button></div></div></div>
<script>
const D=__PAYLOAD__;
let store={};try{store=JSON.parse(localStorage.getItem('hq_state')||'{}')||{}}catch(e){}
const save=()=>{try{localStorage.setItem('hq_state',JSON.stringify(store))}catch(e){}};
store.ov=store.ov||{};store.add=store.add||[];
const key=r=>r.company+'|'+r.role;
function all(){
  const rs=D.rows.map(r=>Object.assign({},r,store.ov[key(r)]||{}));
  store.add.forEach(a=>rs.unshift(a));
  const order={Interviewing:0,Offer:1,Applied:2,Lead:3,Closed:4,Passed:5};
  return rs.map((r,i)=>[r,i]).sort((a,b)=>order[a[0].status]-order[b[0].status]||(b[0].fit??-1)-(a[0].fit??-1)||a[1]-b[1]).map(x=>x[0]);
}
const LIVE=['Lead','Applied','Interviewing','Offer'];
let mode='Live',q='',limit=25,editing=null;
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function fitc(f){return f==null?'':f>=90?'f90':f>=70?'f70':f>=60?'f60':''}
function kpis(rs){
  const live=rs.filter(r=>LIVE.includes(r.status)&&r.fit!=null).map(r=>r.fit).sort((a,b)=>a-b);
  const med=live.length?(live.length%2?live[(live.length-1)/2]:Math.round((live[live.length/2-1]+live[live.length/2])/2)):0;
  const c=s=>rs.filter(r=>r.status===s).length;
  document.getElementById('kpis').innerHTML=[[rs.length,'Roles scored'],[rs.filter(r=>r.built).length,'Resume built'],[c('Applied')+c('Interviewing')+c('Offer')+c('Closed'),'Applied'],[c('Interviewing'),'Interviewing'],[med,'Median fit of live roles']]
   .map(x=>'<div class="kpi"><b>'+x[0]+'</b><span>'+x[1]+'</span></div>').join('');
}
function pills(rs){
  const c=s=>rs.filter(r=>r.status===s).length;
  const P=[['Live',rs.filter(r=>LIVE.includes(r.status)).length],['All',rs.length],['Lead',c('Lead')],['Resume built',rs.filter(r=>r.built).length],['Applied',c('Applied')],['Interviewing',c('Interviewing')],['Offer',c('Offer')],['Closed',c('Closed')],['Passed',c('Passed')]];
  document.getElementById('pills').innerHTML=P.map(p=>'<button class="pill'+(p[0]===mode?' on':'')+'" data-m="'+p[0]+'">'+p[0]+'<i>'+p[1]+'</i></button>').join('');
}
function pass(r){
  if(mode==='Live'&&!LIVE.includes(r.status))return false;
  if(mode==='Resume built'&&!r.built)return false;
  if(!['Live','All','Resume built'].includes(mode)&&r.status!==mode)return false;
  const t=q.toLowerCase();
  return !t||(r.company+' '+r.role+' '+(r.contacts||'')).toLowerCase().includes(t);
}
function render(){
  const rs=all();kpis(rs);pills(rs);
  const v=rs.filter(pass);
  document.getElementById('src').textContent='Imported from applications.csv on '+D.updated+'. Every role with a built resume counts as applied. Click a row to update it.';
  document.getElementById('tb').innerHTML=v.slice(0,limit).map(r=>'<tr class="row" data-k="'+esc(key(r))+'"><td><div class="co">'+esc(r.company)+'</div><div class="rl">'+esc(r.role)+'</div></td><td>'+(r.fit==null?'<span class="fit">–</span>':'<span class="fit '+fitc(r.fit)+'">'+r.fit+'</span>')+'</td><td><span class="st s-'+r.status+'">'+r.status+'</span></td><td class="hide-m">'+esc(r.next)+'</td><td class="hide-m">'+esc(r.contacts)+'</td><td class="hide-m">'+(esc(r.updated)||'<span class="mut">–</span>')+'</td></tr>').join('')||'<tr><td colspan="6" class="mut">No roles match.</td></tr>';
  const m=document.getElementById('more');m.style.display=v.length>limit?'block':'none';m.textContent='Show more ('+(v.length-limit)+' left)';
}
document.getElementById('pills').onclick=e=>{const b=e.target.closest('.pill');if(b){mode=b.dataset.m;limit=25;render();}};
document.getElementById('q').oninput=e=>{q=e.target.value;limit=25;render();};
document.getElementById('more').onclick=()=>{limit+=50;render();};
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x===t));document.getElementById('pipe').style.display=t.dataset.t==='pipe'?'':'none';document.getElementById('play').style.display=t.dataset.t==='play'?'':'none';});
const md=document.getElementById('md');
function openM(r){editing=r;document.getElementById('newf').style.display=r?'none':'block';document.getElementById('mt').textContent=r?r.company+' · '+r.role.slice(0,60):'Add role';
  ms.value=r?r.status:'Lead';mn.value=r?r.next:'';mk.value=r?r.contacts:'';md.classList.add('on');}
const ms=document.getElementById('ms'),mn=document.getElementById('mn'),mk=document.getElementById('mk');
document.getElementById('add').onclick=()=>openM(null);
document.getElementById('mx').onclick=()=>md.classList.remove('on');
document.getElementById('tb').onclick=e=>{const tr=e.target.closest('tr.row');if(!tr)return;const r=all().find(x=>key(x)===tr.dataset.k);if(r)openM(r);};
document.getElementById('mo').onclick=()=>{
  const d=new Date().toLocaleDateString('en-GB',{day:'numeric',month:'short'});
  if(editing){store.ov[key(editing)]={status:ms.value,next:mn.value,contacts:mk.value,updated:d};}
  else{const c=document.getElementById('mc').value.trim(),r=document.getElementById('mr').value.trim();if(!c||!r)return;
    const f=document.getElementById('mf').value;store.add.push({company:c,role:r,fit:f===''?null:+f,built:false,status:ms.value,next:mn.value,contacts:mk.value,updated:d,note:''});}
  save();md.classList.remove('on');render();};
render();
</script>"""


def main():
    p = argparse.ArgumentParser(description="Build the Job Hunt HQ tracker page from applications.csv.")
    p.add_argument("src", nargs="?", default=str(HERE / "applications.csv"))
    p.add_argument("out", nargs="?", default=str(HERE / "tracker.html"))
    p.add_argument("--title", default="Job Hunt HQ")
    p.add_argument("--eyebrow", default="Job search pipeline")
    a = p.parse_args()
    data = build(a.src, a.out, a.title, a.eyebrow)
    print("built", len(data), "roles", dict(Counter(d["status"] for d in data)), "->", a.out)


if __name__ == "__main__":
    main()
