"""EDA del barrenador del aguacate con el extracto seudonimizado de dim_huerto.
Uso: python eda.py extracto.txt carpeta_figuras/"""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
AZ,NA,GR,RO="#0098CD","#E67E22","#8C8F9A","#C0392B"
src,out=sys.argv[1],sys.argv[2]
cols=["id_huerto","estado","municipio","lat","lon","altitud","barrenador","fecha","fuente"]
raw=pd.read_csv(src,sep="\t",header=None,names=cols,na_values=["NULL"],dtype=str,encoding="latin-1")
for k in ["lat","lon","altitud","barrenador"]: raw[k]=pd.to_numeric(raw[k],errors="coerce")
raw["fecha"]=pd.to_datetime(raw["fecha"],errors="coerce")
R={}
R["filas_extracto"]=len(raw); R["duplicados_filas"]=int(raw.duplicated("id_huerto",keep=False).sum())
d=raw.drop_duplicates("id_huerto").copy(); R["huertos"]=len(d)
d["edo"]=d.estado.map({"16":"Michoacán","14":"Jalisco"})
okc=d.lat.between(17,23)&d.lon.between(-106,-100)
R["coord_nulas"]=int(d.lat.isna().sum()); R["coord_cero"]=int(((d.lat==0)|(d.lon==0)).sum()); R["coord_validas"]=int(okc.sum())
d.loc[~d.altitud.between(500,3500),"altitud"]=np.nan; R["altitud_faltante"]=int(d.altitud.isna().sum())
R["liberados_revisar"]=int(((d.barrenador==0)&d.fecha.notna()).sum())
d["pos"]=(d.barrenador==1)
f=d[d.pos].copy(); R["focos"]=len(f); R["focos_mich"]=int((f.edo=="Michoacán").sum()); R["focos_jal"]=int((f.edo=="Jalisco").sum())
R["fecha_min"]=str(f.fecha.min().date()); R["fecha_max"]=str(f.fecha.max().date())
R["fuentes"]=f.fuente.value_counts().to_dict()
R["municipios_con_foco"]=int(f.municipio.nunique()); R["municipios_padron"]=int(d.municipio.nunique())
def save(n): plt.tight_layout(); plt.savefig(f"{out}/{n}.png",dpi=200); plt.close()

# Municipios: focos y tasa por 1,000 huertos
g=d.groupby("municipio").agg(huertos=("id_huerto","size"),focos=("pos","sum"))
g["tasa"]=g.focos/g.huertos*1000; top=g.sort_values("focos",ascending=False).head(15)
R["top_mun"]=top.reset_index().to_dict("records")
R["top5_share"]=float(g.focos.nlargest(5).sum()/len(f))
fig,ax=plt.subplots(1,2,figsize=(7.5,4.2),sharey=True); yy=np.arange(len(top))[::-1]
ax[0].barh(yy,top.focos,color=RO); ax[1].barh(yy,top.tasa,color=NA)
for a,v,fmt in [(ax[0],top.focos,"{:.0f}"),(ax[1],top.tasa,"{:.1f}")]:
    for y_,x_ in zip(yy,v): a.text(x_,y_,"  "+fmt.format(x_),va="center",fontsize=8)
ax[0].set_yticks(yy,[m.title() for m in top.index]); ax[0].set_xlabel("Huertos con barrenador"); ax[1].set_xlabel("Por cada 1,000 huertos del padrón")
ax[0].set_xlim(0,top.focos.max()*1.2); ax[1].set_xlim(0,top.tasa.max()*1.25); save("eda_municipios")

# Altitud: focos vs padrón
bins=np.arange(800,3201,200); dd=d[d.altitud.notna()]
hp=np.histogram(dd.altitud,bins)[0]/len(dd)*100; hf=np.histogram(dd[dd.pos].altitud,bins)[0]/dd.pos.sum()*100
fig,ax=plt.subplots(figsize=(7,3.2)); x=np.arange(len(hp)); w=.4
ax.bar(x-w/2,hp,w,color=GR,label="Padrón"); ax.bar(x+w/2,hf,w,color=RO,label="Huertos con barrenador")
ax.set_xticks(x,[f"{int(b)}" for b in bins[:-1]],rotation=45); ax.set_xlabel("Altitud, límite inferior del rango (msnm)"); ax.set_ylabel("% de huertos"); ax.legend(frameon=False); save("eda_altitud")
R["alt_med_padron"]=float(dd.altitud.median()); R["alt_med_focos"]=float(dd[dd.pos].altitud.median())
from scipy.stats import mannwhitneyu, ks_2samp
R["alt_mw_p"]=float(mannwhitneyu(dd[dd.pos].altitud,dd[~dd.pos].altitud).pvalue)
fa=dd[dd.pos].copy(); fa["t"]=(fa.fecha-fa.fecha.min()).dt.days
R["alt_pendiente_m_dia"]=float(np.polyfit(fa.t,fa.altitud,1)[0])

# Mapa
s=d[okc]; fs=s[s.pos].copy()
per=pd.cut(fs.fecha,pd.to_datetime(["2025-12-01","2026-02-01","2026-06-01","2026-09-01","2026-12-01"]),labels=["dic–ene","feb–may","jun–ago","sep–nov"],right=False)
fig,ax=plt.subplots(figsize=(7,4.6)); ax.scatter(s.lon,s.lat,s=1,c="#D5D7DD",lw=0,label="Padrón",rasterized=True)
for lab,c in zip(["dic–ene","feb–may","jun–ago","sep–nov"],["#F2C14E",NA,AZ,RO]):
    q=fs[per==lab]; ax.scatter(q.lon,q.lat,s=14,c=c,edgecolor="white",lw=.3,label=f"{lab} 2025–26 ({len(q)})")
ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud"); ax.set_aspect("equal"); ax.legend(frameon=False,fontsize=8,loc="lower left",markerscale=1.5)
ax.set_xlim(s.lon.quantile(.001)-.1,s.lon.quantile(.999)+.1); ax.set_ylim(s.lat.quantile(.001)-.1,s.lat.quantile(.999)+.1); save("eda_mapa")

# Distancia al foco previo más cercano vs huerto al azar
def hav(la1,lo1,la2,lo2):
    la1,lo1,la2,lo2=map(np.radians,(la1,lo1,la2,lo2)); a=np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2
    return 6371*2*np.arcsin(np.sqrt(a))
fs=fs.sort_values("fecha"); dnew=[]; drand=[]; rng=np.random.default_rng(1); neg=s[~s.pos]
for _,r in fs.iterrows():
    prev=fs[fs.fecha<r.fecha-pd.Timedelta(days=0)]; prev=prev[prev.fecha<r.fecha]
    if len(prev)<10: continue
    dnew.append(hav(r.lat,r.lon,prev.lat.values,prev.lon.values).min())
    z=neg.iloc[rng.integers(len(neg))]; drand.append(hav(z.lat,z.lon,prev.lat.values,prev.lon.values).min())
dnew,drand=np.array(dnew),np.array(drand)
R["dist_n"]=len(dnew); R["dist_med_focos"]=float(np.median(dnew)); R["dist_med_azar"]=float(np.median(drand))
R["dist_focos_le5"]=float((dnew<=5).mean()); R["dist_azar_le5"]=float((drand<=5).mean()); R["dist_focos_le1"]=float((dnew<=1.2).mean())
fig,ax=plt.subplots(figsize=(7,3.1)); bb=np.arange(0,62,2)
ax.hist(np.clip(drand,0,60),bb,color=GR,alpha=.7,label="Huerto sin barrenador al azar"); ax.hist(np.clip(dnew,0,60),bb,color=RO,alpha=.8,label="Foco nuevo")
ax.set_xlabel("Distancia al foco previo más cercano (km; ≥60 agrupado)"); ax.set_ylabel("Casos"); ax.legend(frameon=False); save("eda_distancia")

# Prueba de Knox (espacio <=5 km, tiempo <=30 días), 999 permutaciones
la,lo=np.radians(fs.lat.values),np.radians(fs.lon.values); t=fs.fecha.values.astype("datetime64[D]").astype(int)
D=6371*2*np.arcsin(np.sqrt(np.sin((la[:,None]-la)/2)**2+np.cos(la[:,None])*np.cos(la)*np.sin((lo[:,None]-lo)/2)**2))
iu=np.triu_indices(len(fs),1); S=(D<=5)[iu]
def knox(tt): T=(np.abs(tt[:,None]-tt)<=30)[iu]; return int((S&T).sum())
obs=knox(t); sims=np.array([knox(rng.permutation(t)) for _ in range(999)])
R["knox_obs"]=obs; R["knox_esp"]=float(sims.mean()); R["knox_p"]=float((1+(sims>=obs).sum())/1000); R["knox_ratio"]=float(obs/sims.mean())

# Fuente por mes
m=f.groupby([f.fecha.dt.to_period("M"),"fuente"]).size().unstack(fill_value=0)
m=m[[c for c in ["APEAM","Interno","Programa de Cortes"] if c in m]]
R["fuente_mes"]={str(k):v for k,v in m.to_dict("index").items()}
lab_es={1:"ene",2:"feb",3:"mar",4:"abr",5:"may",6:"jun",7:"jul",8:"ago",9:"sep",10:"oct",11:"nov",12:"dic"}
fig,ax=plt.subplots(figsize=(7,3)); bot=np.zeros(len(m))
for c,col in zip(m.columns,[AZ,GR,NA]): ax.bar(range(len(m)),m[c],bottom=bot,color=col,label=c); bot+=m[c].values
ax.set_xticks(range(len(m)),[lab_es[p.month] for p in m.index]); ax.set_ylabel("Bloqueos nuevos"); ax.legend(frameon=False); save("eda_fuente")
json.dump(R,open(f"{out}/eda_resultados.json","w"),ensure_ascii=False,indent=1,default=str)
d.to_pickle(f"{out}/../huertos.pkl")
print(json.dumps({k:v for k,v in R.items() if k not in("top_mun","fuente_mes")},ensure_ascii=False,indent=0,default=str))
