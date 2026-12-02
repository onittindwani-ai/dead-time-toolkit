"""A single self contained HTML report: inline CSS and JS, no network, no fonts to download.

Design notes (owner's rule for anything a viewer runs on their own device):
  * Palette 60/30/10: 60 warm neutrals (cream, oat, sand), 30 coffee browns
    (espresso, mocha, latte) for text and structure, 10 accent (sage for good,
    terracotta for attention).
  * Soft glass cards over a warm blurred background, hairline borders.
  * Feedback: a short "reading" state that turns into a tick, a copy button with
    a spinner then a tick, hover lift, focus rings, count up numbers.
  * prefers-reduced-motion turns every animation off. The page is fully
    readable with scripts switched off.
"""
from __future__ import annotations

import html
from typing import Any, Dict, List

from .metrics import fmt_duration

PALETTE = {
    "cream": "#F5EDE0", "oat": "#EADFCB", "sand": "#DCCBB0",
    "espresso": "#2E1F17", "mocha": "#5A3E2E", "latte": "#7A5C46",
    "sage": "#3F6B4B", "terracotta": "#9C4222", "glass": "#FBF6EE",
}
# Pairs (text colour, background colour) that carry words. Tested for WCAG AA (4.5 : 1).
TEXT_PAIRS = [
    ("espresso", "cream"), ("espresso", "glass"), ("espresso", "oat"),
    ("mocha", "cream"), ("mocha", "glass"), ("latte", "cream"), ("latte", "glass"),
    ("sage", "glass"), ("terracotta", "glass"), ("cream", "mocha"), ("cream", "espresso"),
]

CSS = """
:root{--cream:%(cream)s;--oat:%(oat)s;--sand:%(sand)s;--espresso:%(espresso)s;--mocha:%(mocha)s;--latte:%(latte)s;--sage:%(sage)s;--terracotta:%(terracotta)s;--glass:%(glass)s;
--serif:Georgia,"Iowan Old Style","Palatino Linotype",serif;--sans:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
*{box-sizing:border-box}
html{background:var(--cream)}
body{margin:0;font:16px/1.55 var(--sans);color:var(--espresso);background:radial-gradient(1200px 600px at 10%% -10%%,var(--oat),transparent 60%%),radial-gradient(900px 500px at 100%% 0%%,var(--sand),transparent 55%%),var(--cream);min-height:100vh}
.blob{position:fixed;z-index:0;border-radius:50%%;filter:blur(70px);opacity:.35;pointer-events:none}
.b1{width:360px;height:360px;background:var(--sand);left:-80px;top:40vh;animation:drift 26s ease-in-out infinite alternate}
.b2{width:300px;height:300px;background:var(--oat);right:-60px;top:10vh;animation:drift 32s ease-in-out infinite alternate-reverse}
@keyframes drift{to{transform:translate(40px,-30px)}}
main{position:relative;z-index:1;max-width:1040px;margin:0 auto;padding:32px 16px 64px}
h1,h2{font-family:var(--serif);font-weight:600;letter-spacing:-.01em;margin:0}
h1{font-size:clamp(1.7rem,4vw,2.5rem);line-height:1.15}
h2{font-size:1.3rem;margin-bottom:12px}
p{margin:0 0 10px}
.sub{color:var(--latte)}
.chip{display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;background:var(--glass);border:1px solid var(--sand);color:var(--mocha);font-size:.9rem;margin:12px 0 4px}
.chip .dot{width:14px;height:14px;border-radius:50%%;border:2px solid var(--latte);border-top-color:transparent;animation:spin .8s linear infinite}
.chip.done .dot{animation:none;border:0;background:var(--sage);position:relative}
.chip.done .dot:after{content:"";position:absolute;left:4px;top:2px;width:4px;height:8px;border:solid var(--glass);border-width:0 2px 2px 0;transform:rotate(45deg)}
.shimmer{background:linear-gradient(100deg,var(--glass) 30%%,var(--oat) 50%%,var(--glass) 70%%);background-size:200%% 100%%;animation:sh 1.1s linear infinite}
@keyframes sh{to{background-position:-200%% 0}}
@keyframes spin{to{transform:rotate(360deg)}}
.card{background:rgba(251,246,238,.72);-webkit-backdrop-filter:blur(14px) saturate(1.1);backdrop-filter:blur(14px) saturate(1.1);border:1px solid rgba(220,203,176,.9);border-radius:18px;padding:20px;box-shadow:0 1px 2px rgba(46,31,23,.06),0 12px 28px -12px rgba(46,31,23,.18);margin:16px 0;transition:transform .2s ease,box-shadow .2s ease}
.card:hover{transform:translateY(-2px);box-shadow:0 2px 4px rgba(46,31,23,.08),0 18px 34px -14px rgba(46,31,23,.24)}
.verdict{font-family:var(--serif);font-size:1.25rem;line-height:1.4}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.kpi .n{font-family:var(--serif);font-size:2rem;color:var(--mocha);line-height:1.1}
.kpi .l{color:var(--latte);font-size:.9rem}
.bar{display:flex;height:22px;border-radius:11px;overflow:hidden;background:var(--oat);border:1px solid var(--sand)}
.bar span{display:block;height:100%%}
.work{background:var(--sage)}.wait{background:var(--terracotta)}.needed{background:var(--latte)}.avoid{background:var(--terracotta)}.unc{background:var(--sand)}
.legend{display:flex;flex-wrap:wrap;gap:14px;margin-top:8px;font-size:.9rem;color:var(--mocha)}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.row{display:grid;grid-template-columns:minmax(120px,220px) 1fr 120px;gap:12px;align-items:center;margin:8px 0}
.row .name{color:var(--mocha);overflow-wrap:anywhere}
.row .val{color:var(--espresso);font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%%;font-size:.93rem}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--sand);vertical-align:top}
th{color:var(--mocha);font-weight:600;white-space:nowrap}
th button{all:unset;cursor:pointer;color:var(--mocha);font-weight:600;border-radius:6px;padding:2px 4px}
td.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.tag{display:inline-block;border-radius:999px;padding:1px 9px;font-size:.82rem;border:1px solid var(--sand);background:var(--glass)}
.tag.needed{color:var(--mocha)}.tag.avoidable{color:var(--terracotta);border-color:var(--terracotta)}.tag.unclassified{color:var(--latte)}
.tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px}
button.act,select{font:inherit;color:var(--cream);background:var(--mocha);border:0;border-radius:12px;padding:8px 14px;cursor:pointer;transition:transform .12s ease,background .2s ease;display:inline-flex;gap:8px;align-items:center}
select{color:var(--espresso);background:var(--glass);border:1px solid var(--sand)}
button.act:hover{background:var(--espresso);transform:translateY(-1px)}
button.act:active{transform:scale(.97)}
button.act.busy:before{content:"";width:14px;height:14px;border-radius:50%%;border:2px solid var(--cream);border-top-color:transparent;animation:spin .7s linear infinite}
button.act.ok:before{content:"";width:5px;height:10px;border:solid var(--cream);border-width:0 2px 2px 0;transform:rotate(45deg);margin:0 4px 3px}
:focus-visible{outline:3px solid var(--terracotta);outline-offset:2px}
.limits li{margin:4px 0;color:var(--mocha)}
footer{margin-top:28px;color:var(--latte);font-size:.88rem}
.js .reveal{opacity:0;transform:translateY(10px);animation:rise .5s ease forwards}
@keyframes rise{to{opacity:1;transform:none}}
.js .reveal:nth-of-type(2){animation-delay:.05s}.js .reveal:nth-of-type(3){animation-delay:.1s}.js .reveal:nth-of-type(4){animation-delay:.15s}.js .reveal:nth-of-type(5){animation-delay:.2s}.js .reveal:nth-of-type(6){animation-delay:.25s}
@media (max-width:640px){.row{grid-template-columns:1fr}.card{padding:16px}}
.shown .reveal{opacity:1!important;transform:none!important}
@media (prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}.js .reveal{opacity:1;transform:none}}
@media print{.blob,.tools{display:none}.card{box-shadow:none;backdrop-filter:none}}
""" % PALETTE

JS = """
(function(){
var d=document,root=d.documentElement;root.className+=' js';
var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
var forced=false;
setTimeout(function(){forced=true;root.className+=' shown';d.querySelectorAll('[data-count]').forEach(function(el){el.textContent=el.getAttribute('data-final');});},1400);
var chip=d.getElementById('status');
function ready(){chip.className='chip done';chip.lastChild.textContent='Report ready: '+chip.getAttribute('data-ready');}
if(chip){if(reduce){ready();}else{chip.className='chip';chip.lastChild.textContent='Reading your jobs';setTimeout(ready,650);}}
d.querySelectorAll('[data-count]').forEach(function(el){
 var target=parseFloat(el.getAttribute('data-count')),suffix=el.getAttribute('data-suffix')||'';
 if(reduce||isNaN(target)){return;}
 var t0=null;function step(ts){if(forced){return;}if(t0===null){t0=ts;}var p=Math.min(1,(ts-t0)/700);
  el.textContent=(target*(1-Math.pow(1-p,3))).toFixed(target%1?1:0)+suffix;if(p<1){requestAnimationFrame(step);}else{el.textContent=el.getAttribute('data-final');}}
 requestAnimationFrame(step);});
var copy=d.getElementById('copy');
if(copy){copy.addEventListener('click',function(){
 var text=d.getElementById('summary-text').innerText;copy.className='act busy';copy.lastChild.textContent='Copying';
 function fin(){setTimeout(function(){copy.className='act ok';copy.lastChild.textContent='Copied';setTimeout(function(){copy.className='act';copy.lastChild.textContent='Copy summary';},1600);},reduce?0:500);}
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(text).then(fin,fin);}else{var r=d.createRange();r.selectNodeContents(d.getElementById('summary-text'));var s=window.getSelection();s.removeAllRanges();s.addRange(r);try{d.execCommand('copy');}catch(e){}fin();}
});}
var table=d.getElementById('pauses'),filter=d.getElementById('filter');
if(table){var body=table.tBodies[0];
 function apply(){var v=filter?filter.value:'all';Array.prototype.forEach.call(body.rows,function(r){r.style.display=(v==='all'||r.getAttribute('data-class')===v)?'':'none';});}
 if(filter){filter.addEventListener('change',apply);}
 table.querySelectorAll('th button').forEach(function(b){b.addEventListener('click',function(){
  var i=parseInt(b.getAttribute('data-col'),10),num=b.getAttribute('data-num')==='1',dir=b.getAttribute('data-dir')==='asc'?-1:1;b.setAttribute('data-dir',dir===1?'asc':'desc');
  var rows=Array.prototype.slice.call(body.rows);
  rows.sort(function(a,c){var x=a.cells[i].getAttribute('data-v'),y=c.cells[i].getAttribute('data-v');
   if(num){return (parseFloat(x)-parseFloat(y))*dir;}return x.localeCompare(y)*dir;});
  rows.forEach(function(r){body.appendChild(r);});});});}
})();
"""


def _e(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _bar(parts: List[Dict[str, Any]]) -> str:
    total = sum(p["value"] for p in parts) or 1
    spans = "".join(
        '<span class="%s" style="width:%.2f%%" title="%s"></span>' % (p["cls"], 100.0 * p["value"] / total, _e(p["label"]))
        for p in parts if p["value"] > 0
    )
    return '<div class="bar" role="img" aria-label="%s">%s</div>' % (
        _e("; ".join("%s %s" % (p["label"], fmt_duration(p["value"])) for p in parts)), spans)


def render_html(summary: Dict[str, Any], title: str, source_name: str, quality: Dict[str, Any]) -> str:
    s = summary
    n = s["jobs_used"]
    kpis = [
        ("Jobs measured", n, "", str(n), "of %d read" % s["jobs_total"]),
        ("Typical lead time", None, "", fmt_duration(s["lead_median_s"]), "the customer's whole wait (median)"),
        ("Typical working time", None, "", fmt_duration(s["working_median_s"]), "someone actually working (median)"),
        ("Typical waiting time", None, "", fmt_duration(s["waiting_median_s"]), "in the pauses between people (median)"),
        ("Jobs where waiting is longer", s["jobs_waiting_longer_share"], "%", "%.1f%%" % s["jobs_waiting_longer_share"],
         "%d of %d jobs" % (s["jobs_waiting_longer"], n)),
    ]
    kpi_html = "".join(
        '<div class="card kpi"><div class="n" %s>%s</div><div class="l"><b>%s</b><br>%s</div></div>' % (
            ('data-count="%s" data-suffix="%s" data-final="%s"' % (v, suf, _e(final)) if v is not None else ""),
            _e(final), _e(label), _e(sub))
        for label, v, suf, final, sub in kpis
    )
    flow_bar = _bar([
        {"value": s["working_total_s"], "cls": "work", "label": "Working"},
        {"value": s["waiting_total_s"], "cls": "wait", "label": "Waiting"},
    ])
    flow = (
        '<div class="card reveal"><h2>Where the time goes</h2>%s'
        '<div class="legend"><span><i class="work"></i>Working %s</span><span><i class="wait"></i>Waiting %s (%.1f%% of lead time)</span></div></div>'
        % (flow_bar, _e(fmt_duration(s["working_total_s"])), _e(fmt_duration(s["waiting_total_s"])), s["waiting_share_of_lead"])
    )
    c = s["classes"]
    class_bar = _bar([
        {"value": c["needed"]["seconds"], "cls": "needed", "label": "Needed"},
        {"value": c["avoidable"]["seconds"], "cls": "avoid", "label": "Avoidable"},
        {"value": c["unclassified"]["seconds"], "cls": "unc", "label": "Unclassified"},
    ])
    classes = (
        '<div class="card reveal"><h2>Needed or avoidable?</h2>%s'
        '<div class="legend"><span><i class="needed"></i>Needed %s (%.1f%%)</span><span><i class="avoid"></i>Avoidable %s (%.1f%%)</span>'
        '<span><i class="unc"></i>Unclassified, a person decides %s (%.1f%%)</span></div>'
        '<p class="sub">Needed means an approval, an outside party or a legal step. Unclassified is never guessed: it waits for a human decision. '
        '%s of the waiting sits on a weekend or a holiday.</p></div>' % (
            class_bar, _e(fmt_duration(c["needed"]["seconds"])), c["needed"]["share_of_wait"],
            _e(fmt_duration(c["avoidable"]["seconds"])), c["avoidable"]["share_of_wait"],
            _e(fmt_duration(c["unclassified"]["seconds"])), c["unclassified"]["share_of_wait"],
            _e("%.1f%%" % s["nonworking_share_of_wait"]))
    )
    top = s["handoffs"][:8]
    biggest = max([h["total_s"] for h in top] or [1]) or 1
    rows = "".join(
        '<div class="row"><div class="name">%s to %s</div><div class="bar"><span class="wait" style="width:%.1f%%"></span></div>'
        '<div class="val">%s (%d)</div></div>' % (
            _e(h["from_role"]), _e(h["to_role"]), 100.0 * h["total_s"] / biggest, _e(fmt_duration(h["total_s"])), h["pauses"])
        for h in top
    ) or "<p>No pauses found.</p>"
    handoffs = '<div class="card reveal"><h2>Biggest handoffs</h2>%s<p class="sub">Total waiting between two roles, with the number of pauses in brackets.</p></div>' % rows

    trows = "".join(
        '<tr data-class="%s"><td data-v="%s">%s</td><td data-v="%s">%s to %s</td><td class="num" data-v="%d">%s</td>'
        '<td class="num" data-v="%d">%s</td><td data-v="%s"><span class="tag %s">%s</span>%s</td><td data-v="%s">%s</td></tr>' % (
            _e(p["class"]), _e(p["job_id"]), _e(p["job_id"]),
            _e(p["from_role"] + p["to_role"]), _e(p["from_role"]), _e(p["to_role"]),
            p["duration_s"], _e(fmt_duration(p["duration_s"])),
            p["nonworking_s"], _e(fmt_duration(p["nonworking_s"])) if p["nonworking_s"] else "none",
            _e(p["class"]), _e(p["class"]), _e(p["class"]), " (human decides)" if p["needs_human"] else "",
            _e(p["wait_reason"]), _e(p["wait_reason"] or "no reason given"))
        for p in s["top_pauses"]
    )
    pauses = (
        '<div class="card reveal"><h2>Biggest single pauses</h2><div class="tools"><label>Show <select id="filter" aria-label="Filter pauses by class">'
        '<option value="all">all</option><option value="needed">needed</option><option value="avoidable">avoidable</option>'
        '<option value="unclassified">unclassified</option></select></label></div><div class="scroll"><table id="pauses"><thead><tr>'
        '<th><button data-col="0" data-num="0">Job</button></th><th><button data-col="1" data-num="0">Handoff</button></th>'
        '<th><button data-col="2" data-num="1">Pause</button></th><th><button data-col="3" data-num="1">On weekend or holiday</button></th>'
        '<th><button data-col="4" data-num="0">Class</button></th><th><button data-col="5" data-num="0">Reason given</button></th></tr></thead>'
        '<tbody>%s</tbody></table></div></div>' % trows
    )
    open_rows = "".join(
        "<tr><td>%s</td><td>%s</td><td class=\"num\">%s</td><td>%s</td></tr>" % (
            _e(o["job_id"]), _e(o["last_role"]), _e(fmt_duration(o["age_s"])), _e(", ".join(o["problems"]) or "none"))
        for o in s["open_jobs"][:10]
    )
    open_card = ""
    if open_rows:
        open_card = (
            '<div class="card reveal"><h2>Jobs with missing or broken times</h2><p class="sub">These jobs are left out of the averages. '
            'Time since the last known activity, measured to %s.</p><div class="scroll"><table><thead><tr><th>Job</th><th>Last role seen</th>'
            '<th>Quiet for</th><th>Problem</th></tr></thead><tbody>%s</tbody></table></div></div>' % (_e(s["as_of"]), open_rows)
        )
    issue_items = "".join("<li>%s: %d</li>" % (_e(k), v) for k, v in sorted(quality.get("issue_counts", {}).items())) or "<li>none</li>"
    qual = (
        '<div class="card reveal"><h2>Data quality</h2><p>%d rows read, %d exact duplicates removed, %d rows skipped. '
        'Nothing is guessed: broken rows are left out and their jobs are marked incomplete.</p><ul class="limits">%s</ul></div>' % (
            quality.get("rows_read", 0), quality.get("duplicates_removed", 0), quality.get("dropped_rows", 0), issue_items)
    )
    start = "".join("<li>%s</li>" % _e(x) for x in s["start_here"])
    synthetic = ""
    if quality.get("synthetic"):
        synthetic = '<p class="sub"><b>Made up sample data.</b> These jobs are invented for practice. They say nothing about your business.</p>'
    limits = (
        '<div class="card reveal"><h2>Read this before you act</h2><ul class="limits">'
        "<li>This measures how jobs flow, not how people work. Never use it to rank or judge anyone.</li>"
        "<li>It shows where time goes. It does not prove that AI saved any time. Compare before and after only with care.</li>"
        "<li>The times come from your file. If the file is wrong, the report is wrong.</li>"
        "<li>It sends nothing anywhere. Everything stays on this device.</li></ul></div>"
    )
    summary_text = "%s %s" % (s["verdict"], " ".join(s["start_here"]))
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>%s</title><style>%s</style></head><body><div class=\"blob b1\"></div><div class=\"blob b2\"></div><main>"
        "<header><h1>%s</h1><p class=\"sub\">Read from %s. Made on this device, nothing was sent anywhere.</p>"
        '<div id="status" class="chip done" data-ready="%d jobs read"><span class="dot"></span><span>Report ready: %d jobs read</span></div></header>'
        '%s<section class="card reveal"><h2>The short version</h2><p class="verdict" id="summary-text">%s</p><ul>%s</ul>'
        '<div class="tools"><button id="copy" class="act" type="button">Copy summary</button></div></section>'
        '<section class="grid">%s</section>%s%s%s%s%s%s%s'
        '<footer>Dead Time Toolkit (https://github.com/onittindwani-ai/dead-time-toolkit), an independent kit, not made or endorsed by any AI company.</footer>'
        "</main><script>%s</script></body></html>"
    ) % (
        _e(title), CSS, _e(title), _e(source_name), n, n, synthetic,
        _e(s["verdict"]), start, kpi_html, flow, classes, handoffs, pauses, open_card, qual, limits, JS,
    )
