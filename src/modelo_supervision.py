"""Modelo B: ¿la supervisión de un corte encontrará señales de barrenador?
Solo Michoacán, supervisiones desde el 01/12/2025. Todas las variables usan información anterior
a la fecha de la supervisión. Uso: python modelo_supervision.py carpeta_datos carpeta_salida"""
import sys, json, hashlib, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss

D, OUT = sys.argv[1], sys.argv[2]
SAL = "modelo-b"  # seudonimización local; los registros reales no salen del script
ps = lambda s: hashlib.sha256((SAL + s).encode()).hexdigest()[:12]
SIG = [f"{x}_{p}" for p in ["Tronco", "Fruto"] for x in ["GaleriasInternas", "Perforaciones", "SaviaBlanquesina", "AcumulacionAserrin", "Larva"]]
DEF = ["Rona", "Trips", "TalloLargo", "Destupada", "Gusano", "Granizo", "DanoSol", "Antracnosis", "QuemaduraSol", "AbortoFrutos", "RamasSecas", "DanoSemilla"]

a = pd.read_csv(f"{D}/a.txt", sep="\t", dtype=str, encoding="utf-8")
a["Fecha"] = pd.to_datetime(a.Fecha); a["Id"] = a.Id_Supervision.astype(int)
a = a[(a.Registro_huerto.str[5:7] == "16") & (a.Fecha >= "2025-12-01")].copy()
for c in SIG + DEF: a[c] = a[c].astype(int)
a["y"] = (a[SIG].sum(axis=1) > 0).astype(int)
a["tronco"] = (a[[s for s in SIG if "Tronco" in s]].sum(axis=1) > 0).astype(int)
a["n_def"] = a[DEF].sum(axis=1)
a["huerto"] = a.Registro_huerto.map(ps)
sup = {s: f"S{i+1}" for i, s in enumerate(a.Supervisor.fillna("NA").value_counts().index)}
a["sup"] = a.Supervisor.fillna("NA").map(sup)
c = pd.read_csv(f"{D}/coords.txt", sep="\t", dtype=str, na_values=["NULL"])
c["huerto"] = c.Registro_Huerto.map(ps)
for k in ["Latitud", "Longitud", "ASNM"]: c[k] = pd.to_numeric(c[k], errors="coerce")
c["fb"] = pd.to_datetime(c.FechaBarrenador, errors="coerce").where(c.Barrenador == "1")
a = a.merge(c[["huerto", "Latitud", "Longitud", "ASNM", "fb"]], on="huerto", how="left")
a.loc[~a.ASNM.between(500, 3500), "ASNM"] = np.nan
a = a.sort_values(["Fecha", "Id"]).reset_index(drop=True)

# Focos oficiales (extracto seudonimizado, coordenadas redondeadas a 0.01°)
f = pd.read_csv(f"{D}/focos_extracto.txt", sep="\t", header=None, na_values=["NULL"],
                names=["id", "edo", "mun", "lat", "lon", "alt", "b", "fecha", "fuente"], encoding="latin-1")
f = f[(f.b == 1) & f.lat.between(17, 23) & f.lon.between(-106, -100)].copy(); f["fecha"] = pd.to_datetime(f.fecha)
fl, fo, fd = np.radians(f.lat.values), np.radians(f.lon.values), f.fecha.values

# ---- Variables con información anterior a la fecha ----
rows = []
hist = {}  # huerto -> lista de (fecha, y, tronco, n_def)
mun_hist = {}  # municipio -> lista de (fecha, y)
for r in a.itertuples():
    t = np.datetime64(r.Fecha)
    h = [x for x in hist.get(r.huerto, []) if x[0] < r.Fecha]
    mh = [x for x in mun_hist.get(r.Municipio, []) if x[0] < r.Fecha]
    e = {"n_prev": len(h), "n_prev_senal": sum(x[1] for x in h),
         "ult_senal": h[-1][1] if h else np.nan, "ult_tronco": h[-1][2] if h else np.nan,
         "ult_n_def": h[-1][3] if h else np.nan,
         "dias_ult": (r.Fecha - h[-1][0]).days if h else np.nan,
         "tasa_prev": np.mean([x[1] for x in h]) if h else np.nan,
         "mun_tasa_prev": (sum(x[1] for x in mh) + 0.5 * 10) / (len(mh) + 10),  # suavizada hacia 0.5
         "mun_n_prev": len(mh), "altitud": r.ASNM,
         "bloqueado_antes": int(pd.notna(r.fb) and r.fb < r.Fecha)}
    if pd.notna(r.Latitud):
        la, lo = np.radians(r.Latitud), np.radians(r.Longitud); prev = fd < t
        d = 6371 * 2 * np.arcsin(np.sqrt(np.sin((fl - la) / 2) ** 2 + np.cos(la) * np.cos(fl) * np.sin((fo - lo) / 2) ** 2))
        r28 = prev & (fd > t - np.timedelta64(28, "D")); r56 = prev & (fd > t - np.timedelta64(56, "D"))
        e.update({"dist_foco_km": d[prev].min() if prev.any() else np.nan, "focos_2km_56d": int((d[r56] <= 2).sum()),
                  "focos_5km_56d": int((d[r56] <= 5).sum()), "focos_10km_28d": int((d[r28] <= 10).sum()), "focos_5km_hist": int((d[prev] <= 5).sum())})
    e["region_focos_28d"] = int(((fd < t) & (fd > t - np.timedelta64(28, "D"))).sum())
    rows.append(e)
    hist.setdefault(r.huerto, []).append((r.Fecha, r.y, r.tronco, r.n_def)); mun_hist.setdefault(r.Municipio, []).append((r.Fecha, r.y))
F = pd.concat([a[["Fecha", "huerto", "sup", "Municipio", "y"]], pd.DataFrame(rows)], axis=1)
F["sin_historial"] = F.n_prev.eq(0).astype(int)

NUM = ["n_prev", "n_prev_senal", "ult_senal", "ult_tronco", "ult_n_def", "dias_ult", "tasa_prev", "sin_historial", "mun_tasa_prev", "mun_n_prev",
       "altitud", "bloqueado_antes", "dist_foco_km", "focos_2km_56d", "focos_5km_56d", "focos_10km_28d", "focos_5km_hist", "region_focos_28d"]
tr = F.Fecha < "2026-07-01"; va = (F.Fecha >= "2026-07-01") & (F.Fecha < "2026-09-01"); te = F.Fecha >= "2026-09-01"
R = {"n": len(F), "prev": float(F.y.mean()), "supervisores": int(F.sup.nunique())}
for k, m in [("entrenamiento", tr), ("validacion", va), ("prueba", te)]:
    R[k] = {"n": int(m.sum()), "pos": int(F.y[m].sum()), "prev": float(F.y[m].mean()), "desde": str(F.Fecha[m].min().date()), "hasta": str(F.Fecha[m].max().date()), "huertos": int(F.huerto[m].nunique())}

def lr_pipe(num, cat):
    pre = ColumnTransformer([("n", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), num)] +
                            ([("c", OneHotEncoder(handle_unknown="ignore"), cat)] if cat else []))
    return make_pipeline(pre, LogisticRegression(C=1.0, max_iter=3000))

def gb_fit(Xtr, ytr, cfg):
    return HistGradientBoostingClassifier(learning_rate=cfg[0], max_iter=cfg[1], min_samples_leaf=cfg[2], l2_regularization=1.0,
                                          categorical_features="from_dtype", random_state=0).fit(Xtr, ytr)

def gbX(Z, cols):
    Z = Z[cols].copy()
    if "sup" in Z: Z["sup"] = pd.Categorical(Z.sup, categories=sorted(F.sup.unique()))
    return Z

def evaluar(y, p, Fe):
    w = Fe.sup.values; within = []
    for s in np.unique(w):
        m = w == s
        if y[m].min() != y[m].max() and m.sum() >= 20: within.append((roc_auc_score(y[m], p[m]), m.sum()))
    wa = sum(x * n for x, n in within) / sum(n for _, n in within)
    return {"roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)), "brier": float(brier_score_loss(y, p)), "auc_dentro_supervisor": float(wa)}

yte = F.y[te].values; Fte = F[te]; res = {}; scores = {}
# Líneas base
res["Prevalencia del entrenamiento"] = evaluar(yte, np.full(te.sum(), F.y[tr].mean()) + np.random.default_rng(0).random(te.sum()) * 1e-9, Fte)
specs = {"Solo supervisor": ([], ["sup"]), "Supervisor + resultado anterior": (["ult_senal", "sin_historial"], ["sup"]),
         "Supervisor + historial de la huerta": (["n_prev", "n_prev_senal", "ult_senal", "ult_tronco", "dias_ult", "tasa_prev", "sin_historial"], ["sup"]),
         "Regresión logística completa": (NUM, ["sup"]), "Regresión logística sin supervisor": (NUM, [])}
trva = tr | va
for n, (num, cat) in specs.items():
    m = lr_pipe(num, cat).fit(F[trva][num + cat], F.y[trva]); p = m.predict_proba(Fte[num + cat])[:, 1]; res[n] = evaluar(yte, p, Fte); scores[n] = p
    if n == "Regresión logística completa": lr_full = m
# Gradient boosting: selección en validación
cols = NUM + ["sup"]; cfgs = [(0.05, 200, 20), (0.05, 300, 40), (0.1, 150, 20)]
val = {c_: roc_auc_score(F.y[va], gb_fit(gbX(F[tr], cols), F.y[tr], c_).predict_proba(gbX(F[va], cols))[:, 1]) for c_ in cfgs}
best = max(val, key=val.get); R["gb_validacion"] = {str(k): v for k, v in val.items()}; R["gb_config"] = list(best)
gb = gb_fit(gbX(F[trva], cols), F.y[trva], best); p = gb.predict_proba(gbX(Fte, cols))[:, 1]; res["Gradient boosting completo"] = evaluar(yte, p, Fte); scores["Gradient boosting completo"] = p
R["metricas"] = res

# Bootstrap por semana de la diferencia de ROC-AUC contra "Supervisor + historial de la huerta"
rng = np.random.default_rng(7); wk = Fte.Fecha.dt.isocalendar().week.values; uw = np.unique(wk); idx = {w: np.flatnonzero(wk == w) for w in uw}
ref = scores["Supervisor + historial de la huerta"]; B = {}
for n in ["Regresión logística completa", "Gradient boosting completo", "Supervisor + resultado anterior", "Solo supervisor"]:
    dd = []
    for _ in range(1000):
        ii = np.concatenate([idx[w] for w in rng.choice(uw, len(uw))])
        if yte[ii].min() == yte[ii].max(): continue
        dd.append(roc_auc_score(yte[ii], scores[n][ii]) - roc_auc_score(yte[ii], ref[ii]))
    B[n] = {"media": float(np.mean(dd)), "ic95": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}
R["ic95_dif_rocauc_vs_historial"] = B

# Coeficientes de la logística completa (variables numéricas estandarizadas)
names = lr_full[0].get_feature_names_out(); coefs = lr_full[-1].coef_[0]
R["coef_logistica"] = dict(sorted(((n_, float(v)) for n_, v in zip(names, coefs)), key=lambda z: -abs(z[1]))[:20])
from sklearn.inspection import permutation_importance
pi = permutation_importance(gb, gbX(Fte, cols), yte, scoring="roc_auc", n_repeats=20, random_state=0)
R["importancia_gb"] = dict(sorted(zip(cols, map(float, pi.importances_mean)), key=lambda z: -z[1]))

# Validez: ¿las señales de supervisión anticipan el bloqueo oficial?
g = a.groupby("huerto").agg(senal=("y", "max"), primera_senal=("Fecha", lambda s: s[a.loc[s.index, "y"] == 1].min()), fb=("fb", "first"))
g["bloq"] = g.fb.notna()
R["validez"] = {"huertos": int(len(g)), "con_senal": int(g.senal.sum()),
                "bloqueo_oficial_si_senal": float(g.bloq[g.senal == 1].mean()), "bloqueo_oficial_sin_senal": float(g.bloq[g.senal == 0].mean()),
                "senal_antes_de_bloqueo": int(((g.senal == 1) & g.bloq & (g.primera_senal < g.fb)).sum()), "bloqueados": int(g.bloq.sum())}
R["supervisor_tasas"] = F.groupby("sup").y.agg(["size", "mean"]).round(3).to_dict("index")
json.dump(R, open(f"{OUT}/modelo_b_resultados.json", "w"), ensure_ascii=False, indent=1, default=str)
F.drop(columns=["huerto"]).to_csv(f"{OUT}/tabla_modelo_b.csv", index=False)
print(json.dumps({k: R[k] for k in ["n", "prev", "entrenamiento", "validacion", "prueba", "gb_config", "validez"]}, indent=1, default=str))
for k, v in res.items(): print(f"{k:42s}", {a_: round(b_, 3) for a_, b_ in v.items()})
print(json.dumps(B, indent=1)); print(R["importancia_gb"]); print(R["coef_logistica"])
