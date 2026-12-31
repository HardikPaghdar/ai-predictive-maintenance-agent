"""Synthetic pump sensor analysis and review planning. Not a real maintenance or safety controller."""
from functools import lru_cache
from datetime import datetime, timezone, timedelta
import csv,io
import numpy as np
from common import required,identifier,whole,decimal_value,train_logistic,sigmoid,tier,pct,result

BASE=np.array([55.,1.5,8.])
SIGMA=np.array([6.,.45,1.25])
SIGNALS=[("Temperature","°C",0,180),("Vibration RMS","mm/s",0,50),("Motor current","A",0,100)]
FEATURES=["Recent temperature","Recent vibration","Recent current","Temperature trend","Vibration trend","Service interval"]
SAMPLE=[[55,1.5,8.0],[56,1.6,8.2],[57,1.7,8.1],[58,1.8,8.4],[60,2.0,8.6],[62,2.2,8.9],[65,2.5,9.2],[67,2.8,9.6],[70,3.0,10.0],[73,3.3,10.4],[76,3.6,10.8],[79,3.9,11.2]]
CLEAN=[[54+i%3,round(1.4+(i%3)*.1,1),round(7.9+(i%3)*.1,1)] for i in range(12)]

def features(a,hours):
    last=a[-3:].mean(axis=0)
    t=np.arange(len(a),dtype=float);t-=t.mean()
    slopes=(t@(a-a.mean(axis=0)))/(t@t)
    f=np.array([*( (last-BASE)/(2*SIGMA) ),slopes[0]/1.4,slopes[1]/.18,hours/600])
    return np.clip(f,-4,5),last,slopes

@lru_cache(maxsize=1)
def model():
    rng=np.random.default_rng(3101)
    x=[];y=[]
    for _ in range(2600):
        n=int(rng.integers(6,25));hours=int(rng.integers(0,2000))
        offset=rng.normal([2,.15,.3],[8,.7,1.5])
        slopes=rng.normal([.15,.015,.01],[.65,.11,.09])
        a=np.maximum(0,BASE+offset+np.arange(n)[:,None]*slopes+rng.normal(0,[1.3,.07,.17],size=(n,3)))
        f,_,_=features(a,hours)
        p=sigmoid(-3.5+f@np.array([.85,1.15,.45,.65,.9,.48]))
        x.append(f);y.append(int(rng.random()<p))
    return train_logistic(x,y)

def parse(d):
    asset=identifier(required(d,"asset"))
    hours=whole(d.get("service_hours"),"Service hours",0,20000)
    values=[]
    try:
        for line in csv.reader(io.StringIO(required(d,"telemetry")),strict=True):
            if not line or not any(s.strip() for s in line):continue
            if len(line)!=3:raise ValueError("Each row must have temperature, vibration, current")
            values.append([decimal_value(v.strip(),label,lo,hi) for v,(label,unit,lo,hi) in zip(line,SIGNALS)])
            if len(values)>48:raise ValueError("Maximum 48 hourly readings")
    except csv.Error as exc:raise ValueError("Malformed CSV") from exc
    if len(values)<6:raise ValueError("Provide at least 6 hourly readings")
    return asset,hours,np.array(values)

def run(d):
    asset,hours,a=parse(d)
    f,recent,slopes=features(a,hours)
    m=model();score,contrib=m.predict(f);level=tier(score)
    z=(recent-BASE)/SIGMA
    flagged=[s[0] for i,s in enumerate(SIGNALS) if abs(z[i])>=2]
    signal_rows=[];series=[]
    for i,(label,unit,_,_) in enumerate(SIGNALS):
        signal_rows.append([label,f"{a[-1,i]:.2f} {unit}",f"{recent[i]:.2f}",f"{BASE[i]:.2f}",f"{z[i]:+.1f}σ",f"{slopes[i]:+.2f}/h","Outside demo band" if label in flagged else "Within demo band"])
        series.append({"label":label,"unit":unit,"values":a[:,i].tolist(),"baseline":float(BASE[i])})
    ranked=sorted(zip(FEATURES,contrib),key=lambda pair:-pair[1])
    drivers=[{"label":k,"contribution":round(float(v),3)} for k,v in ranked]
    proposed={"High":"Priority reviewer queue","Moderate":"Planned reviewer queue","Low":"Routine monitoring queue"}[level]
    review_date=(datetime.now(timezone.utc).date()+timedelta(days={"High":1,"Moderate":7,"Low":30}[level])).isoformat()
    tasks=[{"title":f"{asset}: {proposed} · proposed demo review {review_date}","owner":"Maintenance reviewer","state":"Pending review"},
           {"title":"Verify telemetry source and calibration before any real decision","owner":"Maintenance reviewer","state":"Pending review"}]
    if flagged:tasks.insert(1,{"title":"Review flagged channels: "+", ".join(flagged),"owner":"Maintenance reviewer","state":"Pending review"})
    return result("Asset health assessment","Estimate from a model fitted only on generated pump telemetry. A human must review the simulated maintenance plan; this is not a safety assessment.",
        [["7-day demo risk",pct(score)],["Health indicator",f"{100*(1-score):.1f}/100"],["Flagged channels",str(len(flagged))]],
        [["Asset",asset],["Telemetry window",f"{len(a)} hourly readings"],["Hours since service",str(hours)],["Risk tier",level],["Suggested review",proposed],["Proposed demo review (UTC)",review_date],["Top model signal",ranked[0][0]]],
        ["Validate telemetry","Estimate demo risk & compare baseline","Propose reviewer queue"],f"{level} demo risk",["Record maintenance review plan"],
        {"kind":"method","label":"Fitted logistic regression + synthetic baseline","detail":"Trained on seeded simulated 7-day outcomes. Scores and demo bands are not calibrated for real equipment.","validation":m.validation},
        table={"title":"Sensor comparison","headers":["Signal","Latest","Last 3 mean","Demo baseline","Deviation","Trend","Flag"],"rows":signal_rows},
        trends={"title":"Hourly telemetry trends","series":series},
        tasks=tasks,risk_score=round(score,5),risk_tier=level,drivers=drivers,flagged_channels=flagged,proposed_demo_review_date=review_date,health_indicator=round(100*(1-score),2))

def transition(r,action):
    if action!="Record maintenance review plan":raise ValueError("Unsupported action")
    r.update(title="Maintenance review recorded",status="Review plan recorded (demo)",summary="The proposed review queue was recorded in local history. No work order or machine operation was issued.",actions=[])
    r["tasks"]=[dict(t,state="Recorded (demo)") for t in r["tasks"]]
    return r
