"""modelo.py v2 - Estadísticos descriptivos, comparación por clase, correlaciones de Spearman y VIF
de las variables predictoras en el periodo de entrenamiento (entrenamiento final purgado, cortes 05/01 a 03/08/2026).
Uso: python estadisticos.py huertos.pkl carpeta_salida/"""
import sys, json, numpy as np, pandas as pd
from scipy.stats import skew, mannwhitneyu
H=30; K=130
d=pd.read_pickle(sys.argv[1]); out=sys.argv[2]
d=d[d.lat.between(17,23)&d.lon.between(-106,-100)].reset_index(drop=True)
d["altitud"]=d.altitud.fillna(d.altitud.median())
fo=d[d.pos].sort_values("fecha").reset_index(drop=True)
la,lo=np.radians(d.lat.values)[:,None],np.radians(d.lon.values)[:,None]
fla,flo=np.radians(fo.lat.values)[None,:],np.radians(fo.lon.values)[None,:]
D=(6371*2*np.arcsin(np.sqrt(np.sin((fla-la)/2)**2+np.cos(la)*np.cos(fla)*np.sin((flo-lo)/2)**2))).astype(np.float32)
mun=d.municipio.values; fmun=fo.municipio.values; fdate=fo.fecha.values
cortes=pd.date_range("2026-01-05","2026-10-26",freq="7D")
rows=[]
for t in cortes:
    t64=np.datetime64(t); prev=fdate<=t64; r28=prev&(fdate>t64-np.timedelta64(28,"D")); r56=prev&(fdate>t64-np.timedelta64(56,"D"))
    blocked=d.pos.values&(d.fecha.values<=t64); risk=~blocked
    Dp=D[:,prev]; Dr=D[:,r56]
    y=d.pos.values&(d.fecha.values>t64)&(d.fecha.values<=t64+np.timedelta64(H,"D"))
    m28=pd.Series(fmun[r28]).value_counts(); m56=pd.Series(fmun[r56]).value_counts(); mall=pd.Series(fmun[prev]).value_counts()
    f=pd.DataFrame({"corte":t,"id":d.id_huerto.values,
      "dist_foco_km":Dp.min(1) if Dp.shape[1] else 99.,
      "dist_foco_56d_km":Dr.min(1) if Dr.shape[1] else 99.,
      "focos_2km_28d":(D[:,r28]<=2).sum(1),"focos_5km_28d":(D[:,r28]<=5).sum(1),"focos_10km_28d":(D[:,r28]<=10).sum(1),
      "focos_5km_hist":(Dp<=5).sum(1),
      "mun_focos_28d":pd.Series(mun).map(m28).fillna(0).values,"mun_focos_56d":pd.Series(mun).map(m56).fillna(0).values,
      "mun_focos_hist":pd.Series(mun).map(mall).fillna(0).values,
      "altitud":d.altitud.values,"jalisco":(d.estado.values=="14").astype(int),
      "region_focos_28d":int(r28.sum()),"y":y.astype(int)})[risk]
    rows.append(f)
P=pd.concat(rows,ignore_index=True); P["dist_foco_km"]=P.dist_foco_km.clip(upper=99); P["dist_foco_56d_km"]=P.dist_foco_56d_km.clip(upper=99)
P["mun_critico"]=(P.mun_focos_28d>=3).astype(int)
X=[c for c in P.columns if c not in("corte","id","y")]
X=["dist_foco_km","dist_foco_56d_km","focos_2km_28d","focos_5km_28d","focos_10km_28d","focos_5km_hist","mun_focos_28d","mun_focos_56d","mun_focos_hist","mun_critico","altitud","jalisco","region_focos_28d"]
tr=P[P.corte+pd.Timedelta(days=30)<pd.Timestamp("2026-09-07")]  # entrenamiento final purgado (05/01-03/08)
# Tabla de descriptivos
desc=pd.DataFrame({"Media":tr[X].mean(),"D. E.":tr[X].std(),"P25":tr[X].quantile(.25),"Mediana":tr[X].median(),
                   "P75":tr[X].quantile(.75),"Máx.":tr[X].max(),"Asimetría":[skew(tr[c]) for c in X]})
# Comparación por clase
pos,neg=tr[tr.y==1],tr[tr.y==0]
clase=pd.DataFrame({"Media bloquea (y=1)":pos[X].mean(),"Media no bloquea (y=0)":neg[X].mean(),
   "Mediana y=1":pos[X].median(),"Mediana y=0":neg[X].median(),
   "p Mann-Whitney":[mannwhitneyu(pos[c],neg[c]).pvalue for c in X]})
# Spearman (muestra de 300,000 filas) y VIF
smp=tr[X].sample(300000,random_state=0)
sp=smp.rank().corr()
C=np.corrcoef(smp.values,rowvar=False); vif=pd.Series(np.diag(np.linalg.pinv(C)),index=X,name="VIF")
out=sys.argv[2]
with pd.ExcelWriter(f"{out}/tabla8_estadisticos.xlsx") as w:
    desc.round(3).to_excel(w,sheet_name="Descriptivos"); clase.to_excel(w,sheet_name="Por clase")
    sp.round(2).to_excel(w,sheet_name="Spearman"); vif.round(2).to_excel(w,sheet_name="VIF")
pd.set_option("display.width",200); pd.set_option("display.max_columns",20)
print("FILAS",len(tr),"POS",int(tr.y.sum()))
print(desc.round(3)); print(clase); print(vif.round(2))
pairs=[(a,b,sp.loc[a,b]) for i,a in enumerate(X) for b in X[i+1:] if abs(sp.loc[a,b])>=0.7]
print("SPEARMAN>=0.7",[(a,b,round(v,2)) for a,b,v in sorted(pairs,key=lambda z:-abs(z[2]))])
