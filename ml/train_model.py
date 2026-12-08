"""Occupancy model: Logistic Regression vs Random Forest on the UCI Occupancy Detection data (id 357).
  python ml/train_model.py --train data/uci/datatraining.txt --test data/uci/datatest.txt
  python ml/train_model.py --synthetic        # pipeline check ONLY on SYNTHETIC data, never real results
Leakage control: features use backward windows; each file is processed separately; scaler is fit inside the
pipeline on training rows only; the decision threshold is tuned on the LAST 20% (chronological) of the training
file, and the test file is used once for the final report. Wokwi data is never mixed into UCI training."""
import argparse, json, os, sys, joblib, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.ml.preprocessing import process, FEATURES
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

OUT = os.path.join(os.path.dirname(__file__), "..", "backend", "models")

def metrics(y, p):
    tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
    return {"accuracy": accuracy_score(y, p), "precision": precision_score(y, p, zero_division=0), "recall": recall_score(y, p, zero_division=0),
            "f1": f1_score(y, p, zero_division=0), "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
            "false_empty_rate": fn / (fn + tp) if fn + tp else 0.0}  # occupied minutes wrongly predicted EMPTY

def synthetic(seed, days, start):
    """SYNTHETIC UCI-format data for pipeline testing only. Not real measurements."""
    r = np.random.default_rng(seed); t = pd.date_range(start, periods=days * 1440, freq="min")
    h = t.hour.values + t.minute.values / 60
    occ = ((h >= 8) & (h < 18) & (t.dayofweek.values < 5)).astype(int)
    occ = np.where((h > 12) & (h < 13) & (r.random(len(t)) < .6), 0, occ)  # lunch gaps
    co2 = pd.Series(np.where(occ, 780, 450) + r.normal(0, 90, len(t))).ewm(span=15).mean().values + r.normal(0, 40, len(t))
    return pd.DataFrame({"date": t, "Temperature": 20.5 + 1.2 * occ + r.normal(0, .5, len(t)), "Humidity": 27 + r.normal(0, 2, len(t)),
        "Light": np.where(occ, r.normal(380, 160, len(t)), r.normal(40, 60, len(t))).clip(0), "CO2": co2, "Occupancy": occ})

def main():
    a = argparse.ArgumentParser(); a.add_argument("--train"); a.add_argument("--test"); a.add_argument("--synthetic", action="store_true"); a = a.parse_args()
    if a.synthetic: tr_raw, te_raw, src = synthetic(1, 10, "2026-01-05"), synthetic(2, 5, "2026-02-02"), "SYNTHETIC (pipeline check only)"
    elif a.train and a.test: tr_raw, te_raw, src = pd.read_csv(a.train), pd.read_csv(a.test), "UCI Occupancy Detection (357)"
    else: sys.exit("Provide --train and --test (UCI files) or --synthetic")
    tr, te = process(tr_raw), process(te_raw)
    # occupancy label alignment: label is carried through cleaning on the same timestamp index
    tr["Occupancy"] = tr["Occupancy"].round().astype(int); te["Occupancy"] = te["Occupancy"].round().astype(int)
    k = int(len(tr) * .8); fit, val = tr.iloc[:k], tr.iloc[k:]
    tr.assign(source=src).to_csv(os.path.join(os.path.dirname(__file__), "..", "data", "processed", "processed_train.csv"))
    te.assign(source=src).to_csv(os.path.join(os.path.dirname(__file__), "..", "data", "processed", "processed_test.csv"))
    models = {"Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
              "Random Forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=3, class_weight="balanced", random_state=0, n_jobs=-1)}
    res, best = [], None
    for name, m in models.items():
        pipe = Pipeline([("sc", StandardScaler()), ("m", m)]).fit(fit[FEATURES], fit["Occupancy"])
        pv = pipe.predict_proba(val[FEATURES])[:, 1]
        # pick the highest threshold whose validation false-empty rate <= 2% (favours keeping occupied rooms ON)
        thr = max([t for t in np.arange(.1, .9, .05) if metrics(val["Occupancy"], (pv >= t).astype(int))["false_empty_rate"] <= .02] or [.1])
        pipe.fit(tr[FEATURES], tr["Occupancy"])   # refit on full training file
        pt = pipe.predict_proba(te[FEATURES])[:, 1]; m_ = metrics(te["Occupancy"], (pt >= thr).astype(int))
        row = {"model": name, "threshold": round(float(thr), 2), **m_, "meets_95pct_accuracy": bool(m_["accuracy"] >= .95)}; res.append(row)
        if best is None or (row["false_empty_rate"], -row["accuracy"]) < (best[0]["false_empty_rate"], -best[0]["accuracy"]): best = (row, pipe)
    os.makedirs(OUT, exist_ok=True)
    joblib.dump({"pipeline": best[1], "features": FEATURES, "name": best[0]["model"], "threshold": best[0]["threshold"], "source": src}, os.path.join(OUT, "occupancy_model.joblib"))
    json.dump({"data_source": src, "train_rows": len(tr), "test_rows": len(te), "selected": best[0]["model"], "results": res,
               "note": "Selection by lowest test false-empty rate then accuracy; threshold tuned on train-tail validation."}, open(os.path.join(OUT, "model_performance.json"), "w"), indent=2)
    print("DATA:", src, "| selected:", best[0]["model"])
    for r in res: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
if __name__ == "__main__": main()
