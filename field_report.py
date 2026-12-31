"""Create the primary offline report from aggregate results."""
import json
from pathlib import Path

retail = Path("retail.json").exists()
d = json.loads(Path("retail.json" if retail else "campaign.json").read_text())
if retail:
    title = "How much stock covers next week?"
    source = "UCI Online Retail · UK · 2010–2011"
    headline = "Eight-week median"
    caption = "Lowest validation error among four forecasts"
    context = "100 products selected on early sales. Twelve validation weeks determined the forecast. The last 16 weeks were reserved for evaluation."
    panels = []
    for k,label in [("test","Holdout"),("validation","Validation")]:
        panels.append([label, "Weighted absolute percentage error", list(d[k].items()), "%",
                       "Lower is better. Divide absolute unit errors summed across products and weeks by total observed units."])
    panels.append(["Stock levels","Share of observed units covered",
                   [[str(round(float(q)*100))+"th percentile",a] for q,(a,b) in d["levels"].items()], "%",
                   "Each target uses the previous 12 weeks. Average excess units per product-week at each target are "+
                   ", ".join(f"{b:.1f}" for a,b in d["levels"].values())+". No inventory carryover assumed."])
    limit = "Invoices measure sales. Without stock records, unmet demand, lead times and actual savings remain unknown."
    result = f"Holdout improvement over last week: {d['test']['Last week']-d['test'][d['selected']]:.2f} percentage points. Approximate 95% block bootstrap interval: {d['improvement_ci'][0]:.2f} to {d['improvement_ci'][1]:.2f}."
else:
    title = "Who comes back after an email?"
    source = "Hillstrom · Randomized retail experiment · 2008"
    headline = f"+{d['visits'][0]:.2f} percentage points"
    caption = "Two-week visit lift for either email versus no email"
    context = "64,000 customers in three randomized arms. Targeting policies were trained on 40,000 customers and compared on 24,000 held out."
    panels = []
    for i,label in enumerate(["Visits","Purchases"]):
        v=d[["visits","purchases"][i]]
        panels.append([label,"Two-week "+label.lower()+" by assigned group",[[name,100*r[i]] for name,r in
                      zip(["No email","Men’s email","Women’s email"],d["arm_rates"])], "%",
                      f"Pooled email lift: {v[0]:.2f} percentage points (95% interval {v[1]:.2f} to {v[2]:.2f})."])
    panels.append(["Targeting","Estimated visit lift at 20% reach",[[name,r[0]] for name,r in d["policies"].items()]," pp",
                   "Lift is relative to no email across all eligible customers. The 20% cap allows 4,800 recipients in the test set."])
    result = "Incremental targeting minus visit propensity: "+("%.2f pp (paired 95%% interval %.2f to %.2f)." % tuple(d['paired']))
    limit = "The interval includes zero. There is no clear winner between the two targeting models. Visits are a short-term outcome."
template = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
body{font:16px/1.5 system-ui;margin:5vh auto;padding:0 5%;max-width:870px;color:#183936;background:#f7f6f2}
h1,strong{font:normal clamp(32px,5vw,54px)/1.1 Georgia;letter-spacing:-1px;display:block;margin:20px 0 8px}
strong{font-size:clamp(24px,4vw,38px);color:#167562}small{color:#4a6464}
section{background:white;border:1px solid #d5dedb;padding:clamp(15px,3vw,32px);border-radius:16px;margin:24px 0}
button{cursor:pointer;border:0;padding:9px 12px;background:#e7efed;border-radius:6px;margin:2px;font-size:14px;color:#214d44}
button[aria-pressed=true]{background:#174840;color:white}i{display:block;height:12px;background:#218674;border-radius:3px;margin-top:5px}b{float:right}div{margin:15px 0}h2{font-size:19px}
</style><small>__SOURCE__</small><h1>__TITLE__</h1><p>__CONTEXT__</p><strong>__HEAD__</strong>__CAP__
<section><nav></nav><article aria-live="polite"></article></section><p>__RESULT__</p><p>__LIMIT__</p>
<script>
const panels=__DATA__;
panels.forEach(([name,title,rows,unit,note],index)=>{
 const b=document.createElement('button');b.textContent=name;document.querySelector('nav').append(b);
 b.onclick=()=>{
  document.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
  const max=Math.max(...rows.map(r=>r[1]));
  document.querySelector('article').innerHTML='<h2>'+title+'</h2>'+rows.map(([k,n])=>'<div><b>'+n.toFixed(2)+unit+'</b>'+k+'<i style="width:'+100*n/max+'%"></i></div>').join('')+'<small>'+note+'</small>';
 };if(!index)b.click();
});
</script></html>"""
for k,v in dict(TITLE=title,SOURCE=source,CONTEXT=context,HEAD=headline,CAP=caption,RESULT=result,LIMIT=limit,DATA=json.dumps(panels)).items():
    template=template.replace("__"+k+"__",v)
Path("network.html" if retail else "index.html").write_text(template+"\n")
