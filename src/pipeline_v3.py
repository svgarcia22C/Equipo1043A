"""Pipeline v3: tabla de observaciones, partición purgada sin traslape en la validación,
banderas de 'sin foco previo', imputación ajustada solo con entrenamiento, línea base de
distancia promediada sobre 30 desempates, conteo de aciertos y huertos distintos.
Uso: python pipeline_v3.py huertos.pkl carpeta_salida/"""
import sys, json, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score as AP, roc_auc_score
from sklearn.inspection import permutation_importance

SENT = 99.0
TEST0, VAL0, VAL1, FIN = map(pd.Timestamp, ["2026-09-07", "2026-07-06", "2026-08-03", "2026-11-28"])
X = ["dist_foco_km", "dist_foco_56d_km", "sin_foco_previo", "sin_foco_56d", "focos_2km_28d", "focos_5km_28d",
     "focos_10km_28d", "focos_5km_hist", "mun_focos_28d", "mun_focos_56d", "mun_focos_hist", "mun_critico",
     "altitud", "jalisco", "region_focos_28d"]
LOGC = ["dist_foco_km", "dist_foco_56d_km", "focos_2km_28d", "focos_5km_28d", "focos_10km_28d", "focos_5km_hist",
        "mun_focos_28d", "mun_focos_56d", "mun_focos_hist", "region_focos_28d"]
NSEEDS = 30


def build_panel(d):
    """d: un registro por huerto con lat, lon, altitud (puede ser NaN), municipio, estado, pos, fecha."""
    d = d[d.lat.between(17, 23) & d.lon.between(-106, -100)].reset_index(drop=True)
    fo = d[d.pos].sort_values("fecha").reset_index(drop=True)
    la, lo = np.radians(d.lat.values)[:, None], np.radians(d.lon.values)[:, None]
    fla, flo = np.radians(fo.lat.values)[None, :], np.radians(fo.lon.values)[None, :]
    D = (6371 * 2 * np.arcsin(np.sqrt(np.sin((fla - la) / 2) ** 2 + np.cos(la) * np.cos(fla) * np.sin((flo - lo) / 2) ** 2))).astype(np.float32)
    mun = pd.Series(d.municipio.values); fmun = fo.municipio.values; fdate = fo.fecha.values
    dpos, dfec = d.pos.values, d.fecha.values
    rows = []
    for t in pd.date_range("2026-01-05", "2026-10-26", freq="7D"):
        t64 = np.datetime64(t)
        prev = fdate <= t64; r28 = prev & (fdate > t64 - np.timedelta64(28, "D")); r56 = prev & (fdate > t64 - np.timedelta64(56, "D"))
        risk = ~(dpos & (dfec <= t64))
        Dp, Dr = D[:, prev], D[:, r56]
        ys = {h: (dpos & (dfec > t64) & (dfec <= t64 + np.timedelta64(h, "D"))).astype(np.int8) for h in (14, 30, 60)}
        m28, m56, mall = (pd.Series(fmun[m]).value_counts() for m in (r28, r56, prev))
        f = pd.DataFrame({
            "corte": t, "id": d.id_huerto.values,
            "dist_foco_km": Dp.min(1) if Dp.shape[1] else SENT,
            "dist_foco_56d_km": Dr.min(1) if Dr.shape[1] else SENT,
            "focos_2km_28d": (D[:, r28] <= 2).sum(1), "focos_5km_28d": (D[:, r28] <= 5).sum(1), "focos_10km_28d": (D[:, r28] <= 10).sum(1),
            "focos_5km_hist": (Dp <= 5).sum(1),
            "mun_focos_28d": mun.map(m28).fillna(0).values, "mun_focos_56d": mun.map(m56).fillna(0).values, "mun_focos_hist": mun.map(mall).fillna(0).values,
            "altitud": d.altitud.values, "jalisco": (d.estado.values == "14").astype(np.int8),
            "region_focos_28d": int(r28.sum()), "y14": ys[14], "y": ys[30], "y60": ys[60]})[risk]
        rows.append(f)
    P = pd.concat(rows, ignore_index=True)
    for c in ["dist_foco_km", "dist_foco_56d_km"]: P[c] = P[c].clip(upper=SENT).astype(np.float32)
    P["sin_foco_previo"] = (P.dist_foco_km >= SENT).astype(np.int8)
    P["sin_foco_56d"] = (P.dist_foco_56d_km >= SENT).astype(np.int8)
    P["mun_critico"] = (P.mun_focos_28d >= 3).astype(np.int8)
    return P


def purged(P, first_eval, h=30):
    return P.corte + pd.Timedelta(days=h) < first_eval


def gb(cfg):
    return HistGradientBoostingClassifier(learning_rate=cfg[0], max_iter=300, min_samples_leaf=cfg[1],
                                          l2_regularization=1.0, early_stopping=False, random_state=0)


def logit():
    # imputación (mediana) y estandarización se ajustan SOLO con los datos de entrenamiento al llamar fit
    def logf(Z):
        Z = Z.copy()
        for i, c in enumerate(X):
            if c in LOGC: Z[:, i] = np.log1p(Z[:, i])
        return Z
    return make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(logf), StandardScaler(),
                         LogisticRegression(C=0.5, class_weight="balanced", max_iter=2000))


def dist_score(T, seed):
    j = np.random.default_rng(seed).random(len(T)) * 1e-6
    return (-T.dist_foco_km - 1e-3 * T.dist_foco_56d_km + j).values


def sem_score(T, seed):
    j = np.random.default_rng(1000 + seed).random(len(T)) * 1e-6
    return ((T.dist_foco_km < 1).astype(float) + 1e-4 * (-T.dist_foco_km) + j).values


def mun_score(T, seed):
    j = np.random.default_rng(2000 + seed).random(len(T)) * 1e-6
    return (T.mun_focos_28d + 1e-3 * (-T.dist_foco_km) + j).values


def azar_score(T, seed):
    return np.random.default_rng(3000 + seed).random(len(T))


def metrics(T, s, ycol="y"):
    y = T[ycol].values; g = T.corte.values
    out = {"pr_auc": AP(y, s), "roc_auc": roc_auc_score(y, s)}
    hits130, ids130, prec, rec = 0, set(), {}, {}
    for k in (130, 620, 3100, 4889):
        pk, rk = [], []
        for w in np.unique(g):
            m = g == w; idx = np.argsort(-s[m], kind="stable")[:k]; yy = y[m][idx]
            pk.append(yy.mean()); rk.append(yy.sum() / max(y[m].sum(), 1))
            if k == 130:
                hits130 += int(yy.sum()); ids130 |= set(T.id.values[m][idx][yy == 1])
        prec[k], rec[k] = float(np.mean(pk)), float(np.mean(rk))
    out.update({"prec@130": prec[130], "rec@130": rec[130], "rec@620": rec[620], "rec@3100": rec[3100], "rec@4889": rec[4889],
                "aciertos@130": hits130, "huertos_distintos@130": len(ids130)})
    return out


def avg_metrics(T, fn, ycol="y", n=NSEEDS):
    ms = [metrics(T, fn(T, k), ycol) for k in range(n)]
    out = {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
    out["pr_auc_min"] = float(min(m["pr_auc"] for m in ms)); out["pr_auc_max"] = float(max(m["pr_auc"] for m in ms))
    out["pr_auc_p05"] = float(np.percentile([m["pr_auc"] for m in ms], 5)); out["pr_auc_p95"] = float(np.percentile([m["pr_auc"] for m in ms], 95))
    out["aciertos@130_rango"] = [min(m["aciertos@130"] for m in ms), max(m["aciertos@130"] for m in ms)]
    return out


def split_info(P):
    sel = purged(P, VAL0); va = (P.corte >= VAL0) & (P.corte <= VAL1); fin = purged(P, TEST0); te = P.corte >= TEST0
    return sel, va, fin, te


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    d = pd.read_pickle(src)
    P = build_panel(d)
    sel, va, fin, te = split_info(P)
    R = {"filas": len(P), "columnas": len(P.columns)}
    for n, m in [("entrenamiento_seleccion", sel), ("validacion", va), ("entrenamiento_final", fin), ("prueba", te)]:
        R[n] = {"cortes": int(P.corte[m].nunique()), "desde": str(P.corte[m].min().date()), "hasta": str(P.corte[m].max().date()),
                "filas": int(m.sum()), "pos": int(P.y[m].sum()), "prev": float(P.y[m].mean()), "huertos_positivos_distintos": int(P.id[m & (P.y == 1)].nunique())}
    R["validacion"]["etiqueta_termina"] = str((P.corte[va].max() + pd.Timedelta(days=30)).date())
    print(json.dumps(R, indent=1), flush=True)

    # Centinela y estadísticos sin centinela (entrenamiento final)
    tr = P[fin]
    R["centinela"] = {"obs_entrenamiento": int(fin.sum()),
                      "sin_foco_previo": int(tr.sin_foco_previo.sum()), "sin_foco_56d": int(tr.sin_foco_56d.sum()),
                      "sin_foco_previo_cortes": sorted({str(c.date()) for c in tr.corte[tr.sin_foco_previo == 1]})}
    R["altitud_mediana_entrenamiento"] = float(tr.altitud.median()); R["altitud_faltante_obs_entrenamiento"] = int(tr.altitud.isna().sum())
    from scipy.stats import skew
    desc = {}
    for c in ["dist_foco_km", "dist_foco_56d_km"]:
        v = tr.loc[tr[c] < SENT, c]; vp = tr.loc[(tr[c] < SENT) & (tr.y == 1), c]; vn = tr.loc[(tr[c] < SENT) & (tr.y == 0), c]
        desc[c] = {"n": int(len(v)), "media": float(v.mean()), "de": float(v.std()), "p25": float(v.quantile(.25)), "mediana": float(v.median()),
                   "p75": float(v.quantile(.75)), "max": float(v.max()), "asimetria": float(skew(v)),
                   "media_pos": float(vp.mean()), "media_neg": float(vn.mean()), "mediana_pos": float(vp.median()), "mediana_neg": float(vn.median())}
    R["distancias_sin_centinela"] = desc
    print(json.dumps({k: R[k] for k in ["centinela", "distancias_sin_centinela"]}, indent=1, default=str)[:3000], flush=True)

    # Selección de hiperparámetros (validación sin traslape)
    cfgs = [(0.05, 20), (0.05, 50), (0.1, 50)]; val = {}
    for c in cfgs:
        m = gb(c).fit(P.loc[sel, X], P.y[sel]); val[c] = AP(P.y[va], m.predict_proba(P.loc[va, X])[:, 1])
    best = max(val, key=val.get)
    R["validacion_config"] = {f"lr={a}, hoja={b}": v for (a, b), v in val.items()}; R["config_elegida"] = list(best)
    print(R["validacion_config"], best, flush=True)

    G = gb(best).fit(P.loc[fin, X], P.y[fin]); L = logit().fit(P.loc[fin, X].values.astype(float), P.y[fin])
    T = P[te].copy()
    T["s_gb"] = G.predict_proba(T[X])[:, 1]; T["s_lr"] = L.predict_proba(T[X].values.astype(float))[:, 1]
    roll = []
    for t in sorted(T.corte.unique()):
        Q = P[purged(P, t)]; Q = pd.concat([Q[Q.y == 1], Q[Q.y == 0].sample(frac=0.2, random_state=0)])
        m = gb(best).fit(Q[X], Q.y); mt = (T.corte == t).values
        roll.append(pd.Series(m.predict_proba(T.loc[mt, X])[:, 1], index=T.index[mt]))
    T["s_roll"] = pd.concat(roll)

    M = {"Azar": avg_metrics(T, azar_score), "Semáforo (foco a < 1 km)": avg_metrics(T, sem_score),
         "Distancia al foco más cercano": avg_metrics(T, dist_score), "Focos del municipio (28 días)": avg_metrics(T, mun_score)}
    M["Distancia al foco más cercano"]["pr_auc_sin_desempate"] = float(AP(T.y, -T.dist_foco_km - 1e-3 * T.dist_foco_56d_km))
    for s, n in [("s_roll", "Gradient boosting reentrenado cada semana"), ("s_gb", "Gradient boosting fijo (purgado)"), ("s_lr", "Regresión logística (purgada)")]:
        M[n] = metrics(T, T[s].values)
    R["metricas"] = M; R["meta_prauc"] = 1.1 * M["Distancia al foco más cercano"]["pr_auc"]
    for n, v in M.items(): print(f"{n:45s}", {k: (round(x, 5) if isinstance(x, float) else x) for k, x in v.items()}, flush=True)
    R["pos_prueba_obs"] = int(T.y.sum()); R["pos_prueba_huertos"] = int(T.id[T.y == 1].nunique())
    R["pos_por_semana"] = {str(k.date()): int(v) for k, v in T.groupby("corte").y.sum().items()}

    # Bootstrap por semanas (500), distancia = promedio de 5 desempates en cada remuestreo
    rng = np.random.default_rng(7); wk = np.array(sorted(T.corte.unique())); Gw = {w: T.index[T.corte == w] for w in wk}
    DS = np.column_stack([dist_score(T, k) for k in range(5)])
    base_cols = {"Semáforo (foco a < 1 km)": sem_score(T, 0), "Focos del municipio (28 días)": mun_score(T, 0)}
    pos = {w: np.flatnonzero((T.corte == w).values) for w in wk}
    boots = {n: [] for n in ["Gradient boosting fijo (purgado)", "Gradient boosting reentrenado cada semana", "Regresión logística (purgada)"] + list(base_cols)}
    sc = {"Gradient boosting fijo (purgado)": T.s_gb.values, "Gradient boosting reentrenado cada semana": T.s_roll.values, "Regresión logística (purgada)": T.s_lr.values, **base_cols}
    y = T.y.values
    for _ in range(500):
        ii = np.concatenate([pos[w] for w in rng.choice(wk, len(wk))])
        base = np.mean([AP(y[ii], DS[ii, k]) for k in range(5)])
        for n in boots: boots[n].append(AP(y[ii], sc[n][ii]) - base)
    R["ic95_dif_prauc_vs_distancia"] = {n: {"media": float(np.mean(v)), "ic95": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]} for n, v in boots.items()}
    print(R["ic95_dif_prauc_vs_distancia"], flush=True)

    smp = T.sample(200000, random_state=0)
    pi = permutation_importance(G, smp[X], smp.y, scoring="average_precision", n_repeats=3, random_state=0)
    R["importancia_gb"] = dict(sorted(zip(X, map(float, pi.importances_mean)), key=lambda z: -z[1]))
    R["coef_logistica"] = dict(sorted(zip(X, map(float, L[-1].coef_[0])), key=lambda z: -abs(z[1])))

    HZ = {}
    for h, yc in [(14, "y14"), (30, "y"), (60, "y60")]:
        tm = (P.corte >= TEST0) & (P.corte + pd.Timedelta(days=h) <= FIN); trm = purged(P, TEST0, h)
        Tt = P[tm].copy(); m = gb(best).fit(P.loc[trm, X], P[yc][trm]); sg = m.predict_proba(Tt[X])[:, 1]; prev = float(Tt[yc].mean())
        dd = np.mean([AP(Tt[yc], dist_score(Tt, k)) for k in range(NSEEDS)])
        HZ[h] = {"cortes_prueba": int(Tt.corte.nunique()), "cortes_entrenamiento": int(P.corte[trm].nunique()), "pos_obs": int(Tt[yc].sum()),
                 "pos_huertos": int(Tt.id[Tt[yc] == 1].nunique()), "prev": prev, "prauc_gb": float(AP(Tt[yc], sg)), "prauc_dist": float(dd),
                 "gb_vs_azar": float(AP(Tt[yc], sg) / prev), "dist_vs_azar": float(dd / prev)}
        print(h, HZ[h], flush=True)
    R["horizontes"] = HZ
    json.dump(R, open(f"{out}/v3_resultados.json", "w"), ensure_ascii=False, indent=1, default=str)
    print("FIN", flush=True)
