import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
MI,JA="#0098CD","#E67E22"
d=pd.read_pickle("d.pkl").drop_duplicates("id_huerto")
d["edo"]=d.estado.map({"16":"Michoacán","14":"Jalisco"})
d["estatus"]=np.select([d.barrenador==1,d.barrenador==0],["Con barrenador (bloqueado)","Liberado / revisar"],"Sin detección")
t=d.pivot_table(index="estatus",columns="edo",values="id_huerto",aggfunc="count",fill_value=0)
t=t.loc[["Sin detección","Con barrenador (bloqueado)","Liberado / revisar"],["Michoacán","Jalisco"]]
fig,ax=plt.subplots(figsize=(7,3.2)); y=np.arange(len(t)); h=.36
for k,(e,c) in enumerate([("Michoacán",MI),("Jalisco",JA)]):
    b=ax.barh(y+(k-.5)*h,t[e],h,color=c,label=e)
    for r,v in zip(b,t[e]):
        if v: ax.text(v*1.12,r.get_y()+r.get_height()/2,f"{v:,}",va="center",fontsize=9)
ax.set_xscale("log"); ax.set_xlim(1,3e5); ax.set_yticks(y,t.index); ax.invert_yaxis()
ax.set_xlabel("Huertos (escala logarítmica)"); ax.legend(frameon=False,loc="lower right")
ax.set_title(f"Huertos del padrón por estatus de barrenador · n = {len(d):,}",loc="left",fontsize=11)
plt.tight_layout(); plt.savefig("fig_huertos_estatus.png",dpi=200); plt.close()
b=d[d.barrenador==1]; m=b.groupby([b.fecha.dt.to_period("M"),"edo"]).size().unstack(fill_value=0)[["Michoacán","Jalisco"]]
lab=[p.strftime("%b\n%Y") if p.month in (12,1) else p.strftime("%b") for p in m.index]
lab=[l.replace("Dec","dic").replace("Jan","ene").replace("Feb","feb").replace("Mar","mar").replace("Apr","abr").replace("May","may").replace("Jun","jun").replace("Jul","jul").replace("Aug","ago").replace("Sep","sep").replace("Oct","oct").replace("Nov","nov*") for l in lab]
fig,ax=plt.subplots(figsize=(7,3.4)); x=np.arange(len(m))
ax.bar(x,m["Michoacán"],color=MI,label="Michoacán"); ax.bar(x,m["Jalisco"],bottom=m["Michoacán"],color=JA,label="Jalisco")
for i,v in enumerate(m.sum(1)): ax.text(i,v+2,str(v),ha="center",fontsize=9)
ax.set_xticks(x,lab); ax.set_ylabel("Bloqueos nuevos"); ax.legend(frameon=False); ax.set_ylim(0,140)
ax.set_title(f"Bloqueos nuevos por barrenador por mes · total {len(b)}",loc="left",fontsize=11)
fig.text(0.01,0.01,"* Noviembre parcial, corte al 28 nov 2026. Fuente: dim_huerto (FechaBarrenador), datos seudonimizados.",fontsize=7.5,color="#5B5F6E")
plt.tight_layout(rect=(0,0.04,1,1)); plt.savefig("fig_bloqueos_mes.png",dpi=200); plt.close()
print(t); print(m)
