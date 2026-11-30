"""Tabla de observaciones huerto x semana y modelos de riesgo de bloqueo a 30 días.
Uso: python modelo.py huertos.pkl carpeta_figuras/

Versión 2 (Entrega 2, corrección de fuga de información):
- Purga temporal: un corte solo entra a un entrenamiento si su ventana de etiqueta
  (corte + H días) termina ANTES del primer corte que se va a evaluar. En la versión 1
  el modelo final se entrenaba con cortes hasta el 31/08 (etiquetas hasta el 30/09) y se
  evaluaba desde el 07/09, de modo que veía los bloqueos de septiembre que debía predecir.
- Se conserva la versión 1 solo como referencia ("con traslape") para documentar el efecto.
- Se agregan: estadísticos descriptivos, correlaciones y VIF, sensibilidad al horizonte
  (14, 30 y 60 días) y al tamaño de la revisión (K), e IC por bootstrap de semanas.
"""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score, roc_auc_score, precision_recall_curve
from sklearn.inspection import permutation_importance
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
AZ, NA, GR, RO = "#0098CD", "#E67E22", "#8C8F9A", "#C0392B"
H = 30; K = 130
# Partición usada en el informe de la Entrega 2. La validación (03/08–31/08) tiene etiquetas
# hasta el 30/09 y se traslapa con la prueba; en la Entrega 3 se moverá a 06/07–03/08
# (entrenamiento inicial hasta el 01/06), como se documenta en el apartado 6.3 del informe.
INI_VAL, FIN_VAL, INI_TEST = pd.Timestamp("2026-08-03"), pd.Timestamp("2026-08-31"), pd.Timestamp("2026-09-07")
d = pd.read_pickle(sys.argv[1]); out = sys.argv[2]
d = d[d.lat.between(17, 23) & d.lon.between(-106, -100)].reset_index(drop=True)
d["altitud"] = d.altitud.fillna(d.altitud.median())
fo = d[d.pos].sort_values("fecha").reset_index(drop=True)
la, lo = np.radians(d.lat.values)[:, None], np.radians(d.lon.values)[:, None]
fla, flo = np.radians(fo.lat.values)[None, :], np.radians(fo.lon.values)[None, :]
D = (6371 * 2 * np.arcsin(np.sqrt(np.sin((fla - la) / 2) ** 2 + np.cos(la) * np.cos(fla) * np.sin((flo - lo) / 2) ** 2))).astype(np.float32)
mun = d.municipio.values; fmun = fo.municipio.values; fdate = fo.fecha.values
cortes = pd.date_range("2026-01-05", "2026-10-26", freq="7D")


def construir(h):
    rows = []
    for t in cortes:
        t64 = np.datetime64(t); prev = fdate <= t64; r28 = prev & (fdate > t64 - np.timedelta64(28, "D")); r56 = prev & (fdate > t64 - np.timedelta64(56, "D"))
        blocked = d.pos.values & (d.fecha.values <= t64); risk = ~blocked
        Dp = D[:, prev]; Dr = D[:, r56]
        y = d.pos.values & (d.fecha.values > t64) & (d.fecha.values <= t64 + np.timedelta64(h, "D"))
        m28 = pd.Series(fmun[r28]).value_counts(); m56 = pd.Series(fmun[r56]).value_counts(); mall = pd.Series(fmun[prev]).value_counts()
        f = pd.DataFrame({"corte": t, "id": d.id_huerto.values,
            "dist_foco_km": Dp.min(1) if Dp.shape[1] else 99., "dist_foco_56d_km": Dr.min(1) if Dr.shape[1] else 99.,
            "focos_2km_28d": (D[:, r28] <= 2).sum(1), "focos_5km_28d": (D[:, r28] <= 5).sum(1), "focos_10km_28d": (D[:, r28] <= 10).sum(1),
            "focos_5km_hist": (Dp <= 5).sum(1),
            "mun_focos_28d": pd.Series(mun).map(m28).fillna(0).values, "mun_focos_56d": pd.Series(mun).map(m56).fillna(0).values,
            "mun_focos_hist": pd.Series(mun).map(mall).fillna(0).values,
            "altitud": d.altitud.values, "jalisco": (d.estado.values == "14").astype(int),
            "region_focos_28d": int(r28.sum()), "y": y.astype(np.int8)})[risk]
        rows.append(f)
    P = pd.concat(rows, ignore_index=True)
    P["dist_foco_km"] = P.dist_foco_km.clip(upper=99); P["dist_foco_56d_km"] = P.dist_foco_56d_km.clip(upper=99)
    P["mun_critico"] = (P.mun_focos_28d >= 3).astype(int)
    return P


def antes_de(P, inicio, h):
    """Cortes cuya ventana de etiqueta (corte, corte + h] termina antes de `inicio`."""
    return P.corte + pd.Timedelta(days=h) < inicio


P = construir(H)
X = [c for c in P.columns if c not in ("corte", "id", "y")]
LOGS = ["dist_foco_km", "dist_foco_56d_km", "focos_2km_28d", "focos_5km_28d", "focos_10km_28d", "focos_5km_hist", "mun_focos_28d", "mun_focos_56d", "mun_focos_hist", "region_focos_28d"]


def prep(Z):
    Z = Z[X].astype(float).copy()
    for c in LOGS: Z[c] = np.log1p(Z[c])
    return Z


def gbm(lr_, leaf):
    return HistGradientBoostingClassifier(learning_rate=lr_, max_iter=300, min_samples_leaf=leaf, l2_regularization=1.0, early_stopping=False, random_state=0)


te = P.corte >= INI_TEST
va = (P.corte >= INI_VAL) & (P.corte <= FIN_VAL)
tr_sel = antes_de(P, INI_VAL, H)          # entrenamiento para elegir hiperparámetros (purgado frente a validación)
tr_fin = antes_de(P, INI_TEST, H)         # entrenamiento final (purgado frente a prueba)
tr_v1, trva_v1 = P.corte <= "2026-07-27", P.corte <= FIN_VAL   # partición de la versión 1 (con traslape)
R = {"version": 2, "filas": len(P), "columnas": len(P.columns), "variables": X, "cortes": len(cortes),
     "corte_ini": str(cortes[0].date()), "corte_fin": str(cortes[-1].date()), "pos_total": int(P.y.sum()), "prev": float(P.y.mean())}
for n, m in [("entrenamiento_seleccion", tr_sel), ("validacion", va), ("entrenamiento_final", tr_fin), ("prueba", te)]:
    R[n] = {"filas": int(m.sum()), "pos": int(P.y[m].sum()), "cortes": int(P.corte[m].nunique()), "prev": float(P.y[m].mean()),
            "primer_corte": str(P.corte[m].min().date()), "ultimo_corte": str(P.corte[m].max().date())}

# ---------------------------------------------------------------- EDA de la tabla de observaciones
desc = P.loc[tr_fin, X].describe(percentiles=[.25, .5, .75]).T[["mean", "std", "min", "25%", "50%", "75%", "max"]]
desc.columns = ["media", "desv_est", "min", "p25", "mediana", "p75", "max"]
desc["asimetria"] = P.loc[tr_fin, X].skew()
desc["media_y1"] = P.loc[tr_fin & (P.y == 1), X].mean(); desc["media_y0"] = P.loc[tr_fin & (P.y == 0), X].mean()
R["descriptivos"] = desc.round(3).to_dict("index")
muestra = P.loc[tr_fin, X].sample(min(200000, int(tr_fin.sum())), random_state=0)
C = muestra.corr(method="spearman")
R["spearman"] = C.round(3).to_dict()
Zs = StandardScaler().fit_transform(prep(muestra)); vif = np.diag(np.linalg.pinv(np.corrcoef(Zs, rowvar=False)))
R["vif"] = dict(sorted(zip(X, map(float, np.round(vif, 2))), key=lambda z: -z[1]))
fig, ax = plt.subplots(figsize=(6.8, 5.6)); im = ax.imshow(C.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(X)), X, rotation=60, ha="right", fontsize=7); ax.set_yticks(range(len(X)), X, fontsize=7)
for i in range(len(X)):
    for j in range(len(X)):
        if i != j and abs(C.values[i, j]) >= .6: ax.text(j, i, f"{C.values[i, j]:.2f}", ha="center", va="center", fontsize=6, color="white" if abs(C.values[i, j]) > .8 else "black")
fig.colorbar(im, ax=ax, shrink=.7, label="ρ de Spearman"); plt.tight_layout(); plt.savefig(f"{out}/mod_correlacion.png", dpi=200); plt.close()

# ---------------------------------------------------------------- selección de hiperparámetros (sin traslape)
gb_sel = {}
for lrate, leaf in [(0.05, 20), (0.05, 50), (0.1, 50)]:
    m = gbm(lrate, leaf).fit(P.loc[tr_sel, X], P.y[tr_sel])
    gb_sel[(lrate, leaf)] = average_precision_score(P.y[va], m.predict_proba(P.loc[va, X])[:, 1])
best = max(gb_sel, key=gb_sel.get); R["gb_val"] = {f"lr={a},leaf={b}": v for (a, b), v in gb_sel.items()}; R["gb_best"] = str(best)

lr = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, class_weight="balanced", max_iter=2000)).fit(prep(P[tr_fin]), P.y[tr_fin])
gb = gbm(*best).fit(P.loc[tr_fin, X], P.y[tr_fin])
gb_v1 = gbm(*best).fit(P.loc[trva_v1, X], P.y[trva_v1])     # referencia: versión 1 con traslape

T = P[te].copy(); rng = np.random.default_rng(0)
T["s_azar"] = rng.random(len(T)); jit = rng.random(len(T)) * 1e-6
T["s_semaforo"] = -T.dist_foco_km - 1e-3 * T.dist_foco_56d_km + jit
T["s_regla1km"] = (T.dist_foco_km < 1).astype(float) + 1e-4 * (-T.dist_foco_km) + jit
T["s_municipio"] = T.mun_focos_28d + 1e-3 * (-T.dist_foco_km) + jit
T["s_logistica"] = lr.predict_proba(prep(T))[:, 1]; T["s_gb"] = gb.predict_proba(T[X])[:, 1]; T["s_gb_v1"] = gb_v1.predict_proba(T[X])[:, 1]

# reentrenamiento semanal: en cada corte solo cortes con etiqueta conocida (corte + H < t)
rw = []
for t in sorted(T.corte.unique()):
    Q = P[antes_de(P, t, H)]; Q = pd.concat([Q[Q.y == 1], Q[Q.y == 0].sample(frac=0.2, random_state=0)])
    m = gbm(*best).fit(Q[X], Q.y); g = T[T.corte == t]; rw.append(pd.Series(m.predict_proba(g[X])[:, 1], index=g.index))
T["s_roll"] = pd.concat(rw)

names = {"s_azar": "Línea base: azar (prevalencia)", "s_regla1km": "Línea base: semáforo (foco a <1 km)",
         "s_semaforo": "Línea base: distancia al foco más cercano", "s_municipio": "Línea base: focos del municipio en 28 días",
         "s_logistica": "Regresión logística", "s_gb": "Gradient boosting", "s_roll": "Gradient boosting reentrenado cada semana",
         "s_gb_v1": "Gradient boosting v1 (con traslape, descartado)"}


def topk(s, k, Z=None):
    Z = T if Z is None else Z; p = []; r = []; c = []
    for _, g in Z.groupby("corte"):
        top = g.nlargest(k, s); p.append(top.y.mean()); r.append(top.y.sum() / max(g.y.sum(), 1)); c.append(int(top.y.sum()))
    return float(np.mean(p)), float(np.mean(r)), c


M = {}; semanal = {}
for s, n in names.items():
    pk, rk, cap = topk(s, K); pk6, rk6, _ = topk(s, 620)
    M[n] = {"pr_auc": float(average_precision_score(T.y, T[s])), "roc_auc": float(roc_auc_score(T.y, T[s])),
            "prec@130": pk, "recall@130": rk, "prec@620": pk6, "recall@620": rk6, "pr_auc_sobre_azar": float(average_precision_score(T.y, T[s]) / T.y.mean())}
    semanal[n] = cap
R["metricas"] = M; R["semanal_capturados_top130"] = semanal
R["semanal_positivos"] = [int(g.y.sum()) for _, g in T.groupby("corte")]

wk = T.corte.unique(); boot = {k: [] for k in ["s_gb", "s_roll", "s_logistica"]}
for _ in range(500):
    S = pd.concat([T[T.corte == w] for w in rng.choice(wk, len(wk))])
    base = average_precision_score(S.y, S.s_semaforo)
    for k in boot: boot[k].append(average_precision_score(S.y, S[k]) - base)
R["dif_prauc_vs_distancia"] = {names[k]: {"media": float(np.mean(v)), "ic95": [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]} for k, v in boot.items()}
rule = T.dist_foco_km < 1
R["regla1km"] = {"alertas_semana": float(rule.sum() / len(wk)), "sens_global": float(T.y[rule].sum() / T.y.sum()), "prec": float(T.y[rule].mean()),
                 "nota": "sens_global agrupa las 8 semanas; el recall@K de 'esfuerzo' es el promedio semanal"}
esf = {}
for k in [130, 620, 3100, int(round(rule.sum() / len(wk)))]:
    esf[k] = {n: dict(zip(["prec", "recall"], topk(s, k)[:2])) for s, n in names.items()}
R["esfuerzo"] = esf

# ---------------------------------------------------------------- interpretación (modelo sin traslape)
idx = T.sample(min(200000, len(T)), random_state=0).index
pi = permutation_importance(gb, T.loc[idx, X], T.y.loc[idx], scoring="average_precision", n_repeats=5, random_state=0)
R["importancia"] = dict(sorted(zip(X, map(float, pi.importances_mean)), key=lambda z: -z[1]))
coef = lr[-1].coef_[0]; R["coef_logistica"] = dict(sorted(zip(X, map(float, coef)), key=lambda z: -abs(z[1])))
R["razon_momios_logistica"] = {k: float(np.exp(v)) for k, v in R["coef_logistica"].items()}

# ---------------------------------------------------------------- sensibilidad al horizonte
sens = {}
for h in (14, 30, 60):
    Ph = P if h == H else construir(h)
    trh, teh = antes_de(Ph, INI_TEST, h), Ph.corte >= INI_TEST
    teh = teh & (Ph.corte + pd.Timedelta(days=h) <= pd.Timestamp("2026-11-28"))   # solo cortes con horizonte completo
    g_ = gbm(*best).fit(Ph.loc[trh, X], Ph.y[trh]); Th = Ph[teh]
    prev = float(Th.y.mean())
    sh = {"cortes_prueba": int(Th.corte.nunique()), "prevalencia": prev,
          "pr_auc_gb": float(average_precision_score(Th.y, g_.predict_proba(Th[X])[:, 1])),
          "pr_auc_distancia": float(average_precision_score(Th.y, -Th.dist_foco_km + rng.random(len(Th)) * 1e-6))}
    sh["gb_sobre_azar"] = sh["pr_auc_gb"] / prev; sh["distancia_sobre_azar"] = sh["pr_auc_distancia"] / prev
    sens[f"{h}d"] = sh
    if h != H: del Ph
R["sensibilidad_horizonte"] = sens

# ---------------------------------------------------------------- figuras
fig, ax = plt.subplots(figsize=(6.5, 4))
for s, c, ls in [("s_gb", RO, "-"), ("s_roll", NA, "-"), ("s_logistica", AZ, "-"), ("s_semaforo", "#5B5F6E", "--")]:
    p, r, _ = precision_recall_curve(T.y, T[s]); ax.plot(r, p, color=c, ls=ls, lw=1.6, label=f"{names[s]} (PR-AUC {M[names[s]]['pr_auc']:.4f})")
ax.axhline(T.y.mean(), color=GR, lw=1, ls=":", label=f"Azar (prevalencia {T.y.mean():.4f})")
ax.set_xscale("log"); ax.set_xlim(1e-3, 1); ax.set_ylim(0, .1)
ax.set_xlabel("Exhaustividad (recall, escala logarítmica)"); ax.set_ylabel("Precisión"); ax.legend(frameon=False, fontsize=7); plt.tight_layout(); plt.savefig(f"{out}/mod_pr.png", dpi=200); plt.close()
imp = pd.Series(R["importancia"]).head(10)[::-1]
fig, ax = plt.subplots(figsize=(6.5, 3.4)); ax.barh(imp.index, imp.values, color=AZ); ax.set_xlabel("Caída de PR-AUC al permutar la variable"); plt.tight_layout(); plt.savefig(f"{out}/mod_importancia.png", dpi=200); plt.close()
fig, ax = plt.subplots(figsize=(6.5, 3)); x = np.arange(len(wk))
ax.bar(x, R["semanal_positivos"], color="#E3E5EA", label="Bloqueos en los 30 días siguientes")
for n, c, mk in [(names["s_gb_v1"], "#B0B3BB", "^:"), (names["s_gb"], RO, "o-"), (names["s_roll"], NA, "d-"), (names["s_semaforo"], "#5B5F6E", "s--")]:
    ax.plot(x, semanal[n], mk, color=c, label=f"Top-130: {n}")
ax.set_xticks(x, [pd.Timestamp(k).strftime("%d/%m") for k in sorted(wk)], rotation=45); ax.set_ylabel("Huertos"); ax.legend(frameon=False, fontsize=6.5)
plt.tight_layout(); plt.savefig(f"{out}/mod_semanal.png", dpi=200); plt.close()

json.dump(R, open(f"{out}/modelo_resultados.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: R[k] for k in ("entrenamiento_seleccion", "validacion", "entrenamiento_final", "prueba", "gb_best", "dif_prauc_vs_distancia", "sensibilidad_horizonte")}, ensure_ascii=False, indent=1, default=str))
for n, m in M.items(): print(f"{n:50s} PR-AUC={m['pr_auc']:.4f}  x azar={m['pr_auc_sobre_azar']:.1f}  recall@130={m['recall@130']:.3f}  recall@620={m['recall@620']:.3f}")
