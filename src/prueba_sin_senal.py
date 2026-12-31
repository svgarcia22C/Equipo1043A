"""Prueba con datos sin señal (simulación nula).
En cada repetición se conservan el padrón real (coordenadas, altitud, municipio) y las 458 fechas reales
de bloqueo, pero los huertos bloqueados se eligen AL AZAR entre todo el padrón. Así no existe ninguna
relación real entre ubicación, vecindad o altitud y el bloqueo: un pipeline sin fuga debe dar una PR-AUC
igual, en promedio, a la prevalencia (cociente 1.0).
Se evalúan dos protocolos con la misma configuración del gradient boosting:
  - purgado: entrenamiento con cortes cuya etiqueta termina antes del 07/09 (protocolo vigente);
  - con traslape: entrenamiento hasta el 31/08 (protocolo de la primera versión).
Uso: python prueba_sin_senal.py huertos.pkl v3_resultados.json n_repeticiones salida.json"""
import sys, json, time, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from pipeline_v3 import build_panel, purged, gb, X, TEST0, dist_score
from sklearn.metrics import average_precision_score as AP

d0 = pd.read_pickle(sys.argv[1]); best = tuple(json.load(open(sys.argv[2]))["config_elegida"])
N = int(sys.argv[3]); out = sys.argv[4]
ok = d0.lat.between(17, 23) & d0.lon.between(-106, -100)
fechas = d0.loc[d0.pos, "fecha"].values; npos = len(fechas)
res = []
for r in range(N):
    t0 = time.time(); rng = np.random.default_rng(100 + r)
    d = d0.copy(); d["pos"] = False; d["fecha"] = pd.NaT
    elegidos = rng.choice(np.flatnonzero(ok.values), npos, replace=False)
    d.loc[d.index[elegidos], "pos"] = True; d.loc[d.index[elegidos], "fecha"] = rng.permutation(fechas)
    P = build_panel(d); te = P.corte >= TEST0; T = P[te]; prev = float(T.y.mean())
    fila = {"rep": r, "prev": prev, "pos_prueba": int(T.y.sum())}
    for nombre, mtr in [("purgado", purged(P, TEST0)), ("con_traslape", P.corte <= pd.Timestamp("2026-08-31"))]:
        m = gb(best).fit(P.loc[mtr, X], P.y[mtr]); fila[nombre] = float(AP(T.y, m.predict_proba(T[X])[:, 1]) / prev)
    fila["distancia"] = float(AP(T.y, dist_score(T, 0)) / prev)
    res.append(fila); print(fila, f"{time.time()-t0:.0f}s", flush=True)
    json.dump(res, open(out, "w"), indent=1)
