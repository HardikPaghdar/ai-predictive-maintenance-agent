"""Shared validation, deterministic logistic training and result helpers."""
from functools import lru_cache
from dataclasses import dataclass
import re
import math
import numpy as np

def required(data, key, max_len=12000):
    value=data.get(key)
    if not isinstance(value,str) or not value.strip() or len(value)>max_len:
        raise ValueError(f"{key}: provide 1–{max_len} characters")
    return value.strip()

def identifier(value):
    if not re.fullmatch(r"DEMO-[A-Z0-9-]{1,40}",value):
        raise ValueError("Use a fictional identifier beginning DEMO-")
    return value

def whole(value,key,low,high):
    if isinstance(value,bool) or not isinstance(value,(int,str)) or not re.fullmatch(r"[0-9]{1,8}",str(value)):
        raise ValueError(f"{key}: enter a whole number")
    n=int(value)
    if not low<=n<=high: raise ValueError(f"{key}: expected {low}–{high}")
    return n

def decimal_value(value,key,low,high):
    if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,3})?",str(value)):
        raise ValueError(f"{key}: enter a non-negative decimal with up to 3 decimal places")
    n=float(value)
    if not low<=n<=high: raise ValueError(f"{key}: expected {low}–{high}")
    return n

def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-40,40)))

@dataclass(frozen=True)
class Logistic:
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    bias: float
    validation: dict
    def predict(self,features):
        z=(np.asarray(features,float)-self.mean)/self.scale
        return float(sigmoid(z @ self.weights+self.bias)), z*self.weights

def train_logistic(x,y):
    """Fit a standardised binary classifier using full-batch regularised gradient descent.
    Last 20% of generated rows are held out. No real-world performance is implied.
    """
    x=np.asarray(x,float);y=np.asarray(y,float)
    n=int(.8*len(x));train=x[:n];target=y[:n]
    mean=train.mean(axis=0);scale=np.maximum(train.std(axis=0),1e-6)
    z=(train-mean)/scale
    w=np.zeros(z.shape[1]);b=0.
    for _ in range(650):
        error=sigmoid(z @ w+b)-target
        w-=.12*(z.T@error/n+.006*w)
        b-=.12*error.mean()
    test=sigmoid(((x[n:]-mean)/scale)@w+b)
    validation={"training_rows":n,"synthetic_holdout_rows":len(x)-n,
                "synthetic_holdout_accuracy":round(float(np.mean((test>=.5)==y[n:])),3),
                "synthetic_holdout_brier":round(float(np.mean((test-y[n:])**2)),3)}
    return Logistic(mean,scale,w,float(b),validation)

def tier(score):
    return "High" if score>=.70 else "Moderate" if score>=.40 else "Low"

def pct(score):return f"{score*100:.1f}%"

def result(title,summary,metrics,rows,stages,status,actions,model,**extra):
    return dict(title=title,summary=summary,metrics=metrics,rows=rows,stages=stages,status=status,actions=actions,model=model,**extra)
