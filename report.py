"""Build a stand-alone report from experiment CSVs. No server required."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def read(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def build():
    template = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retention Lift Lab</title>
<style>
body{font:16px/1.55 system-ui;margin:0;background:#f6f4f1;color:#192943}main{max-width:920px;margin:auto;padding:40px 5%}
h1,h2{font-family:Georgia,serif;line-height:1.1;font-weight:500}h1{font-size:clamp(34px,5vw,56px);margin:14px 0}
p{max-width:72ch}header{border-bottom:2px solid}small{letter-spacing:.12em;text-transform:uppercase;font-size:12px}
section{background:white;padding:22px;border:1px solid #dedcd5;border-radius:12px;margin-top:16px}
nav{display:flex;flex-wrap:wrap;gap:5px}button{border-radius:6px;border:1px solid #b3bed2;background:white;font:inherit;padding:7px 14px;color:inherit;cursor:pointer}
button[aria-pressed=true]{color:white;background:#283f75}#effect{font-weight:650;font-size:21px}
.line{display:grid;grid-template-columns:90px 1fr 75px;gap:10px;align-items:center;margin:16px 0}
.track{position:relative;height:28px;background:#eff2f8}.ci,.point,.truth,.zero{position:absolute;top:13px;height:2px;background:#253955}
.point{width:12px;height:12px;border-radius:50%;margin-left:-6px;top:8px;background:#174fb3}.truth{top:6px;height:16px;width:3px;background:#ca561d}.zero{width:1px;top:0;height:100%;background:#a8b4c7}
b{text-align:right;font-variant-numeric:tabular-nums}aside{color:#4f5969;font-size:14px}
table{width:100%;border-collapse:collapse}th,td{text-align:right;border-bottom:1px solid #ddd;padding:9px 4px}td:first-child,th:first-child{text-align:left}
@media(max-width:550px){main{padding:20px 12px}section{padding:12px}.line{font-size:14px;grid-template-columns:64px 1fr 61px;gap:5px}button{padding:7px 9px}table{font-size:13px}}
</style><main><header><small>Retention Lift Lab / Synthetic experiment</small><h1>Who benefits from an offer?</h1>
<p>A customer at high risk of leaving may be unlikely to respond. Compare targeting rules learned from 12,000 observations and tested in a separate randomized simulation of 30,000 customers.</p></header>
<section><h2>Offer budget</h2><nav id="budget" aria-label="Share of customers contacted"></nav>
<div aria-live="polite"><p id="effect"></p><div id="chart"></div><aside>Incremental customers retained per 100 eligible, relative to no offers. Blue dots show estimates and horizontal lines show 95% intervals. Orange ticks show simulator truth. Oracle uses unavailable information.</aside><p id="detail"></p></div></section>
<section><h2>Where estimation breaks down</h2><p>Each row summarizes 100 simulated cohorts. Compare which models include the true nonlinear terms.</p><nav id="overlap" aria-label="Selection strength"></nav>
<table><thead><tr><th>Rich models</th><th>Bias (pp)</th><th>RMSE (pp)</th><th>Coverage</th></tr></thead><tbody></tbody></table>
<p>Stronger selection leaves fewer comparable untreated customers. Clipping limits extreme weights but can introduce bias. Coverage uses simulator-only errors.</p></section></main>
<script>
const policies=POLICIES, stress=STRESS, el=s=>document.querySelector(s);
function controls(id, choices, start, action){
 const buttons=choices.map(([key,label])=>{const b=document.createElement('button');b.textContent=label;el(id).appendChild(b);
 b.onclick=()=>{for(const a of buttons)a.setAttribute('aria-pressed',a===b);action(key)};return b});buttons[start].click();
}
const fmt=v=>(+v).toFixed(2),pos=x=>(+x+2)*100/10;
controls('#budget',[5,10,20,30,40,50].map(x=>[x,x+'%']),2,k=>{
 const rows=policies.filter(x=>+x.budget_pct===k), u=rows.find(x=>x.policy==='uplift');
 el('#effect').textContent=fmt(u.vs_risk_pp)+' percentage points more retention with uplift than risk targeting';
 el('#detail').textContent='Both policies make '+Number(u.offers).toLocaleString('en-US')+' offers. The paired 95% interval for their difference is '+fmt(u.diff_low)+' to '+fmt(u.diff_high)+' percentage points.';
 el('#chart').innerHTML=rows.map(x=>'<div class="line"><span>'+x.policy+'</span><div class="track"><div class="zero" style="left:20%"></div><div class="ci" style="left:'+pos(x.low)+'%;width:'+(pos(x.high)-pos(x.low))+'%"></div><div class="point" style="left:'+pos(x.lift_pp)+'%"></div><div class="truth" style="left:'+pos(x.simulator_pp)+'%"></div></div><b>'+fmt(x.lift_pp)+'</b></div>').join('');
});
controls('#overlap',[[1,'Standard selection'],[2,'Strong selection']],0,v=>{
 el('tbody').innerHTML=stress.filter(x=>+x.selection_strength===v).map(x=>'<tr><td>'+x.rich_models+'</td><td>'+fmt(x.bias_pp)+'</td><td>'+fmt(x.rmse_pp)+'</td><td>'+Math.round(+x.coverage_pct)+'%</td></tr>').join('');
});
</script></html>"""
    (ROOT/"index.html").write_text(template.replace("POLICIES",json.dumps(read("policies.csv"))).replace("STRESS",json.dumps(read("stress.csv"))))


if __name__=="__main__":
    build()
