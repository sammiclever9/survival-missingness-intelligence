"""Survival & Missingness Intelligence: audited retrospective analysis, aggregate export."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import pyreadr
from scipy.stats import norm, chi2, t as student_t
from statsmodels.duration.hazard_regression import PHReg
from statsmodels.duration.survfunc import SurvfuncRight

ROOT = Path(__file__).resolve().parents[1]
REV = "645743ffb18180d16cdba7cb83cb71c4d4cfd448"
URL = f"https://raw.githubusercontent.com/therneau/survival/{REV}/data/cancer.rda"
SHA = "31f15835cfc5cb7c3b1ba0556acc4c9a34f4ab318cb2a28ba47b2a6045cd773f"
COL = ["inst","time","status","age","sex","ph.ecog","ph.karno","pat.karno","meal.cal","wt.loss"]
TERMS = ["Age / 10 years", "Female vs male (source coding)", "ECOG / 1 point", "Meal calories / 250 kcal"]
METHODS = ["Complete cases", "Imputed: MAR", "Missing × 0.8", "Missing × 1.2"]
M, SEED = 40, 20261231

def cohort(path):
    """Download once, fail closed if upstream bytes or essential codes differ."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        with urlopen(URL, timeout=45) as reply:
            data = reply.read()
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("Unexpected upstream bytes; review before proceeding")
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Cached input hash differs from pinned upstream file")
    df = pyreadr.read_r(str(path), use_objects=["lung"])["lung"].reset_index(drop=True)
    assert list(df.columns) == COL and len(df) == 228
    assert not df[["time","status","age","sex"]].isna().any().any()
    assert (df.time > 0).all() and set(df.status)=={1,2} and set(df.sex)=={1,2}
    assert df["ph.ecog"].dropna().isin([0,1,2,3,4]).all()
    assert (df["meal.cal"].dropna()>0).all()
    df["event"]=(df.status == 2).astype(int)
    return df

def life_table(times, events):
    """Right-censored single-state KM; ties count everyone observed at that time at risk."""
    times=np.asarray(times);events=np.asarray(events,int);s=1.;g=0.;h=0.;records=[]
    for tt in np.unique(times):
        n=np.sum(times>=tt);d=np.sum((times==tt)&(events==1));c=np.sum(times==tt)-d
        s *= 1-d/n;h += d/n
        if d and n>d: g += d/(n*(n-d))
        if 0<s<1:
            y=np.log(-np.log(s));se=np.sqrt(g)/abs(np.log(s));z=norm.ppf(.975)
            lo,hi=np.exp(-np.exp(y+z*se)),np.exp(-np.exp(y-z*se))
        else: lo=hi=s
        records.append((tt,n,d,c,s,lo,hi,h))
    return pd.DataFrame(records,columns="day risk deaths censored surv lo hi H".split())

def at(tab, tt):
    i=np.searchsorted(tab.day,tt,side="right")-1
    return [1.,1.,1.] if i<0 else [float(tab[k].iloc[i]) for k in ("surv","lo","hi")]

def median_day(tab):
    p=tab.loc[tab.surv<=.5,"day"]
    return None if p.empty else int(p.iloc[0])

def summarize(df):
    tab=life_table(df.time,df.event)
    sf=SurvfuncRight(np.asarray(df.time),np.asarray(df.event))
    assert np.allclose(tab.loc[tab.deaths>0,"surv"],sf.surv_prob)
    return {"n":len(df),"events":int(df.event.sum()),"censored":int((1-df.event).sum()),
            "median_days":median_day(tab),"median_followup_reverse_km_days":median_day(life_table(df.time,1-df.event)),
            "landmarks":[dict(day=k,at_risk=int((df.time>=k).sum()),survival=s,lower=l,upper=u)
                         for k in (0,90,180,270,365,540) for s,l,u in [at(tab,k)]],
            # A coarsened grid keeps the released curve aggregate; exact landmarks above.
            "grid":[[int(k),*[round(p,6) for p in at(tab,k)]] for k in range(0,541,15)]}

def features(df, meal):
    return np.column_stack([(df.age-60)/10,(df.sex==2).astype(int),
                            df["ph.ecog"],(np.asarray(meal)-900)/250])

def fit(df,meal):
    x=features(df,meal)
    model=PHReg(df.time.to_numpy(),x,status=df.event.to_numpy(),ties="efron")
    return model.fit(disp=False)

def imputed_meals(df, reps=M, seed=SEED):
    """Single incomplete covariate: posterior-draw predictive mean matching (type 1, k=5)."""
    rng=np.random.default_rng(seed)
    tab=life_table(df.time,df.event)
    H=np.interp(df.time,tab.day,tab.H)
    X=np.column_stack([np.ones(len(df)),(df.age-60)/10,df.sex==2,df["ph.ecog"],df.event,H])
    y=df["meal.cal"].to_numpy().copy();obs=~np.isnan(y)
    x=X[obs];b=np.linalg.lstsq(x,y[obs],rcond=None)[0]
    cov=np.linalg.inv(x.T@x);err=y[obs]-x@b;dof=obs.sum()-x.shape[1]
    ref=x@b
    for _ in range(reps):
        sigma_sq=(err@err)/rng.chisquare(dof)
        bdraw=rng.multivariate_normal(b,sigma_sq*cov)
        dist=np.abs((X[~obs]@bdraw)[:,None]-ref[None,:])
        donors=np.argsort(dist,axis=1,kind="stable")[:,:5]
        selected=donors[np.arange(len(donors)),rng.integers(5,size=len(donors))]
        out=y.copy();out[~obs]=y[obs][selected];yield out

def pool(fits):
    """Rubin pooling on the log-hazard scale; conventional large-complete-sample MI df."""
    q=np.stack([f.params for f in fits]);u=np.stack([np.diag(f.cov_params()) for f in fits]).mean(axis=0)
    if len(fits)==1:
        return q[0],np.sqrt(u),np.full(len(u),norm.ppf(.975)),np.zeros(len(u))
    b=q.var(axis=0,ddof=1);extra=(1+1/len(fits))*b;v=u+extra
    df=(len(fits)-1)*(1+u/np.maximum(extra,1e-20))**2
    return q.mean(axis=0),np.sqrt(v),student_t.ppf(.975,df),extra/v

def apparent_c(times,events,score):
    """Comparable pair: earlier observed death and strictly later follow-up; risk-score ties = 1/2."""
    t=np.asarray(times);e=np.asarray(events);pairs=(e[:,None]==1)&(t[:,None]<t[None,:])
    dif=score[:,None]-score[None,:]
    return float(np.mean((dif[pairs]>0)+.5*(dif[pairs]==0)))

def split_ph(df,cc,cut=180.):
    """Piecewise check: nested Cox fits on identical split records, interactions after day 180."""
    x=features(df,df["meal.cal"]);et=df.event.to_numpy();tm=df.time.to_numpy()
    later=tm>cut
    stop=np.r_[np.minimum(tm,cut),tm[later]];start=np.r_[np.zeros(len(df)),np.full(later.sum(),np.nextafter(cut,np.inf))]
    events=np.r_[et*(tm<=cut),et[later]]
    xx=np.vstack((x,x[later])); ext=np.vstack((np.zeros_like(x),x[later]))
    null=PHReg(stop,xx,entry=start,status=events,ties="efron").fit(disp=False)
    full=PHReg(stop,np.column_stack((xx,ext)),entry=start,status=events,ties="efron").fit(disp=False)
    assert abs(null.llf-cc.llf)<1e-5, "split set does not reproduce unsplit likelihood"
    lr=2*(full.llf-null.llf)
    return {"complete_case_apparent_c":apparent_c(tm,et,x@cc.params),
            "ph_cut_days":cut,"lr":float(lr),"df":len(TERMS),"p":float(chi2.sf(lr,len(TERMS))),
            "early_events":int(np.sum((tm<=cut)*et)),"late_events":int(np.sum((tm>cut)*et))}

def main(cache):
    d=cohort(cache);elig=d.dropna(subset=["ph.ecog"]).reset_index(drop=True)
    cc=elig.dropna(subset=["meal.cal"]);is_miss=elig["meal.cal"].isna().to_numpy()
    f0=fit(cc,cc["meal.cal"]);fits={METHODS[0]:[f0],**{k:[] for k in METHODS[1:]}}
    for y in imputed_meals(elig):
        for k,factor in zip(METHODS[1:],[1,.8,1.2]):
            yi=y.copy();yi[is_miss]*=factor;fits[k].append(fit(elig,yi))
    groups={"Full cohort":d,"Meal calories recorded":d[d["meal.cal"].notna()],
            "Meal calories missing":d[d["meal.cal"].isna()]}
    models=[]
    for k,ff in fits.items():
        q,se,z,frac=pool(ff);sub=cc if k==METHODS[0] else elig
        for j,term in enumerate(TERMS):
            models.append(dict(method=k,term=term,n=len(sub),events=int(sub.event.sum()),
                               hr=float(np.exp(q[j])),lower=float(np.exp(q[j]-z[j]*se[j])),
                               upper=float(np.exp(q[j]+z[j]*se[j])),log_se=float(se[j]),
                               between_variance_share=float(frac[j])))
    report={"methods":METHODS,"terms":TERMS,"groups":{k:summarize(v) for k,v in groups.items()},
            "missing":{k:int(v) for k,v in d[COL].isna().sum().items()},
            "eligibility":{"total":len(d),"eligible":len(elig),"complete":len(cc),
                           "imputed_meal":int(is_miss.sum()),"excluded_ecog":len(d)-len(elig)},
            "source":{"package":"survival","revision":REV,"sha256":SHA,"url":URL},
            "models":models,"diagnostics":split_ph(cc,f0),"imputations":M,"seed":SEED}
    out=ROOT/"outputs";out.mkdir(exist_ok=True)
    (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    pd.DataFrame(models).to_csv(out/"adjusted_associations.csv",index=False,float_format="%.8f")
    pd.DataFrame([dict(group=k,**row) for k,g in report["groups"].items() for row in g["landmarks"]]).to_csv(
        out/"survival_landmarks.csv",index=False,float_format="%.8f")
    print("Cohort:",report["eligibility"],"Diagnostics:",report["diagnostics"])
    print(pd.DataFrame(models).loc[lambda t:t.term==TERMS[-1],["method","n","events","hr","lower","upper"]].to_string(index=False))
    print("Full cohort:",report["groups"]["Full cohort"]["landmarks"])

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,default=ROOT/".cache"/"cancer.rda")
    main(cli.parse_args().cache)
