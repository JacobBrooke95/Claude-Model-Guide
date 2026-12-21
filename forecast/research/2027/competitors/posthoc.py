"""Post hoc checks (NOT pre-registered): any-tier holiday counts; trend-adjusted R1/E1 with a local baseline."""
import csv, json
from datetime import date, timedelta
D=date.fromisoformat; END=date(2026,12,21); START=date(2023,3,14)
m=list(csv.DictReader(open('merged_competitor_releases.csv')))
anth=sorted({D(r['date']) for r in csv.DictReader(open('../../../../forecast/data/anthropic_releases.csv'))})
lt=list(csv.DictReader(open('leadership_timeline.csv')))
out={}
for y in (2023,2024,2025,2026):
    a,b=date(y,12,18),date(y+1,1,5)
    out[f'holiday_any_tier_{y}']=[(r['date'],r['lab'],r['model'],r['tier']) for r in m if a<=D(r['date'])<=b]
# local-baseline rate ratio: expected uses outcome rate in [t-180,t+180] excluding (t,t+W]
def local(events,outcomes,W,H=180):
    obs=exp=0
    for t in events:
        if t<START: continue
        expo=min(W,(END-t).days)
        if expo<=0: continue
        lo,hi=max(START,t-timedelta(H)),min(END,t+timedelta(H))
        n=sum(1 for d in outcomes if lo<=d<=hi and not (t<d<=t+timedelta(expo)))
        span=(hi-lo).days-expo
        obs+=sum(1 for d in outcomes if t<d<=t+timedelta(expo)); exp+=n/span*expo
    return obs,round(exp,2),round(obs/exp,2) if exp else None
cm=sorted({D(r['date']) for r in m if r['is_major']=='1'})
E1=[D(r['start_date']) for r in lt if r['lab']!='Anthropic']
for W in (7,30,60):
    out[f'R1_local_{W}']=local(anth,cm,W); out[f'E1_local_{W}']=local(E1,anth,W)
# E1 split of 60d window
o30=sum(1 for t in E1 if t>=START for d in anth if t<d<=t+timedelta(30))
o60=sum(1 for t in E1 if t>=START for d in anth if t<d<=t+timedelta(60))
out['E1_days31_60_observed']=o60-o30
json.dump(out,open('posthoc.json','w'),indent=1,default=str); print(json.dumps(out,indent=0,default=str))
