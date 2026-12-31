"""Validación prospectiva de la regla «no cortar en zona crítica».
Toma una o más fotos semanales de la lista de huertos aptos para corte (Excel de capacidad de cosecha,
hoja «Huertos») y el extracto de bloqueos nuevos, y mide, para cada radio de exclusión:
  - costo: huertos y toneladas disponibles que se dejan de cortar;
  - beneficio: bloqueos de los 30 días siguientes que caen dentro del radio.
Uso: python validacion_prospectiva.py bloqueos_nuevos.txt salida/ foto_S52.xlsx:2026-12-24 [foto_S01.xlsx:2026-12-31 ...]
La fecha de cada foto es el jueves de inicio de su semana (semanas de jueves a miércoles)."""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = 30; RADIOS = [250, 500, 750, 1000, 1500, 2000, 3000]
blq, out, fotos = sys.argv[1], sys.argv[2], sys.argv[3:]
b = pd.read_csv(blq, sep="\t", dtype=str, na_values=["NULL"])
b.columns = [c.strip() for c in b.columns]
b = b[b.Barrenador == "1"].copy(); b["fb"] = pd.to_datetime(b.FechaBarrenador)
b["Registro_Huerto"] = b.Registro_Huerto.str.strip()
res, filas = {}, []
for f in fotos:
    path, fecha = f.split(":"); t0 = pd.Timestamp(fecha); t1 = t0 + pd.Timedelta(days=H)
    h = pd.read_excel(path, sheet_name="Huertos"); h["Registro"] = h.Registro.astype(str).str.strip()
    d = h["Distancia foco m"]
    h = h[d != 0].copy()  # huertos que ya son foco: no son aptos aunque aparezcan en la lista
    if t1 > b.fb.max():
        print(f"Aviso: la ventana de {fecha} termina el {t1.date()}, después del último bloqueo del extracto ({b.fb.max().date()}).")
    nuevos = b[(b.fb >= t0) & (b.fb < t1)]
    h["y"] = h.Registro.isin(nuevos.Registro_Huerto).astype(int); h["foto"] = fecha
    filas.append(h)
F = pd.concat(filas, ignore_index=True)
T, P, Y = F["Disponible t"].sum(), F["AE esperada t"].sum(), F.y.sum()
R = {"fotos": fotos, "huertos_foto": int(len(F)), "bloqueos_30d": int(Y), "tasa": float(F.y.mean())}
curva = []
for r in RADIOS:
    m = F["Distancia foco m"] < r
    curva.append({"radio_m": r, "huertos_excluidos": int(m.sum()), "pct_huertos": float(m.mean() * 100),
                  "t_excluidas": float(F.loc[m, "Disponible t"].sum()), "pct_disponible": float(F.loc[m, "Disponible t"].sum() / T * 100),
                  "pct_AE": float(F.loc[m, "AE esperada t"].sum() / P * 100) if P else None,
                  "bloqueos_dentro": int(F.y[m].sum()), "pct_bloqueos_evitados": float(F.y[m].sum() / Y * 100) if Y else None,
                  "tasa_dentro": float(F.y[m].mean()) if m.any() else None, "tasa_fuera": float(F.y[~m].mean())})
R["curva"] = curva
R["por_zona"] = F.groupby("Zona").agg(huertos=("y", "size"), bloqueos=("y", "sum"), tasa=("y", "mean"), t=("Disponible t", "sum")).reset_index().to_dict("records")
json.dump(R, open(f"{out}/validacion_prospectiva.json", "w"), ensure_ascii=False, indent=1)
C = pd.DataFrame(curva); print(C.round(2).to_string(index=False)); print(pd.DataFrame(R["por_zona"]).round(4).to_string(index=False))
if Y:
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(C.pct_disponible, C.pct_bloqueos_evitados, "o-", color="#C0392B")
    for _, r in C.iterrows(): ax.annotate(f"{int(r.radio_m)} m", (r.pct_disponible, r.pct_bloqueos_evitados), textcoords="offset points", xytext=(6, -10), fontsize=8)
    ax.plot([0, 100], [0, 100], ":", color="#8C8F9A", label="Exclusión al azar")
    ax.set_xlabel("Disponible que se deja de cortar (%)"); ax.set_ylabel("Bloqueos de los 30 días siguientes evitados (%)")
    ax.set_xlim(0, 60); ax.set_ylim(0, 100); ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig(f"{out}/curva_costo_beneficio.png", dpi=200)
