"""Figura 14: proporción de supervisiones con señales por supervisor dentro de cada municipio.
Michoacán, supervisiones desde el 01/12/2025, claves S como en modelo_supervision.py.
Uso: python fig14.py a.txt salida.png"""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
SIG = [f"{x}_{p}" for p in ["Tronco", "Fruto"] for x in ["GaleriasInternas", "Perforaciones", "SaviaBlanquesina", "AcumulacionAserrin", "Larva"]]
a = pd.read_csv(sys.argv[1], sep="\t", dtype=str, encoding="utf-8"); a["Fecha"] = pd.to_datetime(a.Fecha)
a = a[(a.Registro_huerto.str[5:7] == "16") & (a.Fecha >= "2025-12-01")].copy()
a["y"] = (a[SIG].astype(int).sum(axis=1) > 0).astype(int); a["Id"] = a.Id_Supervision.astype(int)
sup = {s: f"S{i+1}" for i, s in enumerate(a.Supervisor.fillna("NA").value_counts().index)}
a["S"] = a.Supervisor.fillna("NA").map(sup)
w = a.groupby(["Municipio", "S"]).y.agg(["size", "mean"]).reset_index().query("size>=15")
w = w.groupby("Municipio").filter(lambda z: len(z) >= 3)
orden = w.groupby("Municipio")["mean"].agg(lambda s: s.max() - s.min()).sort_values().index
fig, ax = plt.subplots(figsize=(7, 3.8))
for i, mu in enumerate(orden):
    z = w[w.Municipio == mu].sort_values("mean")
    ax.plot([z["mean"].min() * 100, z["mean"].max() * 100], [i, i], color="#D5D7DD", lw=3, zorder=1)
    ax.scatter(z["mean"] * 100, [i] * len(z), s=z["size"] * 1.4, color="#0098CD", edgecolor="white", zorder=2)
    for j, (_, r) in enumerate(z.iterrows()):
        ax.text(r["mean"] * 100, i + (0.25 if j % 2 == 0 else -0.47), r.S, ha="center", fontsize=7, color="#5B5F6E")
ax.set_yticks(range(len(orden)), [s.title() for s in orden]); ax.set_xlim(-3, 105)
ax.set_xlabel("Supervisiones con señales (%)  ·  tamaño del punto: número de supervisiones", fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=200)
# Datos de apoyo para el texto
rng = {mu: [round(w[w.Municipio == mu]["mean"].min() * 100), round(w[w.Municipio == mu]["mean"].max() * 100)] for mu in orden}
a = a.sort_values(["Registro_huerto", "Fecha", "Id"]); g = a.groupby("Registro_huerto")
a["ps"] = g.y.shift(); a["pS"] = g.S.shift(); q = a[a.ps.notna()]
re = {f"{'mismo' if m else 'distinto'}_supervisor_previa_{'con' if p else 'sin'}_senal": {"n": int(len(z)), "tasa": round(float(z.y.mean()) * 100, 1)}
      for (m, p), z in q.assign(m=q.S == q.pS).groupby(["m", "ps"])}
print(json.dumps({"claves": {v: int((a.S == v).sum()) for v in sorted(set(sup.values()), key=lambda s: int(s[1:]))}, "rangos_municipio": rng, "reincidencia": re}, ensure_ascii=False, indent=1))
