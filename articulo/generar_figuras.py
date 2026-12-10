"""Genera las figuras y las cifras del artículo a partir de los datos crudos.

Lee directamente files/datos-resultados.zip (sin descomprimirlo) y escribe:
  articulo/figuras/fig2_deteccion.png
  articulo/figuras/fig3_failover.png
  articulo/figuras/fig4_ensayo.png
  articulo/figuras/fig5_rendimiento.png
  articulo/figuras/cifras.json   (valores citados en el texto, para verificarlos)

Uso:  python articulo/generar_figuras.py
Requiere: pandas, scipy, matplotlib.
"""
import io
import json
import math
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parent.parent
ZIP = RAIZ / "files" / "datos-resultados.zip"
SALIDA = RAIZ / "articulo" / "figuras"
SALIDA.mkdir(parents=True, exist_ok=True)

BASE = "datos-resultados/datos/"
SEG = BASE + "seg/seg_20261129_1148/"
HA = BASE + "ha/ha_20261129_1523/"
REN = BASE + "ren/ren_20261129_1339/"

# Paleta habitual en figuras de revista (tonos de la paleta tab10 de matplotlib)
AZUL = "#1f77b4"
GRIS = "#7f7f7f"
NARANJA = "#ff7f0e"
VERDE = "#2ca02c"
ROJO = "#d62728"
plt.rcParams.update({
    "font.family": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 7.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.formatter.use_locale": False,
})


def coma(x, dec=1):
    """Formato numérico en español (coma decimal)."""
    return f"{x:.{dec}f}".replace(".", ",")


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (centro - margen), 100 * (centro + margen)


def ic_media(x):
    x = np.asarray(x, dtype=float)
    m, s, n = x.mean(), x.std(ddof=1), len(x)
    h = stats.t.ppf(0.975, n - 1) * s / math.sqrt(n)
    return m, m - h, m + h


def leer_csv(z, nombre):
    return pd.read_csv(io.BytesIO(z.read(nombre)), encoding="utf-8")


cifras = {}
with zipfile.ZipFile(ZIP) as z:
    seg = leer_csv(z, SEG + "seg.csv")
    reglas = leer_csv(z, SEG + "seg_reglas.csv")
    ha = leer_csv(z, HA + "ha_ensayos.csv")
    ren = leer_csv(z, REN + "ren.csv")
    ensayos = {
        int(Path(n).stem.split("_")[1]): leer_csv(z, n)
        for n in z.namelist()
        if n.startswith(HA + "ensayo_") and n.endswith(".csv")
    }

# ------------------------------------------------------------------ seguridad
seg = seg[seg["valida"] == "Sí"]
nombres = {"cmdi": "Inyección de comandos", "xss": "XSS",
           "traversal": "Recorrido de directorios", "sqli": "Inyección SQL"}
filas = []
for tipo, nombre in nombres.items():
    d = seg[seg["tipo"] == tipo]
    k, n = int((d["resultado"] == "TP").sum()), len(d)
    lo, hi = wilson(k, n)
    filas.append((nombre, k, n, 100 * k / n, lo, hi))
ataques = seg[seg["tipo"] != "benigna"]
tp = int((ataques["resultado"] == "TP").sum())
fn = int((ataques["resultado"] == "FN").sum())
ben = seg[seg["tipo"] == "benigna"]
fp = int((ben["resultado"] == "FP").sum())
tn = int((ben["resultado"] == "TN").sum())
tpr_lo, tpr_hi = wilson(tp, tp + fn)
fpr_lo, fpr_hi = wilson(fp, fp + tn)
precision = tp / (tp + fp)
recall = tp / (tp + fn)
cifras["seguridad"] = {
    "TP": tp, "FN": fn, "TN": tn, "FP": fp,
    "TPR": 100 * recall, "TPR_IC": [tpr_lo, tpr_hi],
    "FPR": 100 * fp / (fp + tn), "FPR_IC": [fpr_lo, fpr_hi],
    "precision": 100 * precision,
    "F1": 100 * 2 * precision * recall / (precision + recall),
    "exactitud": 100 * (tp + tn) / (tp + tn + fp + fn),
    "por_tipo": {f[0]: {"bloqueadas": f[1], "n": f[2], "tasa": f[3], "IC": [f[4], f[5]]} for f in filas},
    "reglas_distintas": int(len(reglas)),
    "falso_positivo": ben.loc[ben["resultado"] == "FP", "payload"].tolist(),
}

fig, ax = plt.subplots(figsize=(3.35, 2.2))
etiquetas = [f[0] for f in filas] + ["Total de ataques"]
valores = [f[3] for f in filas] + [100 * recall]
lo = [f[4] for f in filas] + [tpr_lo]
hi = [f[5] for f in filas] + [tpr_hi]
y = np.arange(len(etiquetas))[::-1]
colores = [AZUL] * len(filas) + [NARANJA]
ax.barh(y, valores, color=colores, height=0.62, zorder=2)
ax.errorbar(valores, y, xerr=[np.clip(np.subtract(valores, lo), 0, None), np.clip(np.subtract(hi, valores), 0, None)],
            fmt="none", ecolor="black", elinewidth=0.7, capsize=2.2, zorder=3)
for yi, v, h in zip(y, valores, hi):
    ax.text(h + 1.5, yi, coma(v), va="center", ha="left", fontsize=7.5)
ax.set_yticks(y, etiquetas)
ax.set_xlim(0, 115)
ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel("Tasa de verdaderos positivos (%)")
ax.axvline(90, color=GRIS, ls="--", lw=0.7, zorder=1)
ax.text(90, y[0] + 0.55, "90 %", ha="center", fontsize=6.5, color=GRIS)
ax.grid(axis="x", color="#e5e5e5", lw=0.5, zorder=0)
fig.savefig(SALIDA / "fig2_deteccion.png")
plt.close(fig)

# ------------------------------------------------------- alta disponibilidad
ha = ha[ha["valida"] == "Sí"]
res_ha = {}
for metodo in ["M1", "M2", "Total"]:
    d = ha if metodo == "Total" else ha[ha["metodo"] == metodo]
    m, l, h = ic_media(d["failover_ms"])
    q1, q3 = np.percentile(d["failover_ms"], [25, 75])
    res_ha[metodo] = {
        "n": int(len(d)), "failover_media": m, "failover_IC": [l, h],
        "failover_mediana": float(d["failover_ms"].median()),
        "failover_min": float(d["failover_ms"].min()), "failover_max": float(d["failover_ms"].max()),
        "RLR_media": float(d["rlr_pct"].mean()), "failback_media": float(d["failback_ms"].mean()),
        "restablecidos_pct": 100 * float((d["restablecido"] == "Sí").mean()),
        "atipicos_IQR": d.loc[d["failover_ms"] > q3 + 1.5 * (q3 - q1), "ensayo"].tolist(),
    }
u = stats.mannwhitneyu(ha.loc[ha.metodo == "M1", "failover_ms"], ha.loc[ha.metodo == "M2", "failover_ms"])
res_ha["mann_whitney_p"] = float(u.pvalue)
lev = stats.levene(ha.loc[ha.metodo == "M1", "failover_ms"], ha.loc[ha.metodo == "M2", "failover_ms"], center="median")
res_ha["levene_p"] = float(lev.pvalue)
cifras["alta_disponibilidad"] = res_ha

fig, ax = plt.subplots(figsize=(3.35, 2.3))
rng = np.random.default_rng(7)
for i, (metodo, nombre) in enumerate([("M1", "M1: apagado\nabrupto"), ("M2", "M2: desconexión\nde la interfaz")]):
    v = ha.loc[ha["metodo"] == metodo, "failover_ms"].to_numpy() / 1000
    ax.boxplot(v, positions=[i], widths=0.45, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor=(AZUL, NARANJA)[i] + "40", edgecolor=(AZUL, NARANJA)[i], lw=0.8),
               medianprops=dict(color=(AZUL, NARANJA)[i], lw=1.3), whiskerprops=dict(color=(AZUL, NARANJA)[i], lw=0.8),
               capprops=dict(color=(AZUL, NARANJA)[i], lw=0.8))
    ax.scatter(i + rng.uniform(-0.13, 0.13, len(v)), v, s=7, color=(AZUL, NARANJA)[i], alpha=0.9, zorder=3, lw=0)
ax.set_xticks([0, 1], ["M1: apagado\nabrupto", "M2: desconexión\nde la interfaz"])
ax.set_yscale("log")
ax.set_yticks([2, 3, 5, 10, 30], ["2", "3", "5", "10", "30"])
ax.minorticks_off()
ax.set_ylabel("Tiempo de conmutación (s)")
for umbral, txt in [(3, "3 s"), (5, "5 s")]:
    ax.axhline(umbral, color=GRIS, ls="--", lw=0.7, zorder=1)
    ax.text(1.42, umbral, txt, va="center", fontsize=6.5, color=GRIS)
ax.set_xlim(-0.5, 1.6)
fig.savefig(SALIDA / "fig3_failover.png")
plt.close(fig)

# Ensayo representativo: el de failover más cercano a la mediana global
mediana = ha["failover_ms"].median()
rep = int(ha.iloc[(ha["failover_ms"] - mediana).abs().argsort().iloc[0]]["ensayo"])
fila = ha[ha["ensayo"] == rep].iloc[0]
e = ensayos[rep].copy()
t0 = int(fila["inicio_corte"])
e["t"] = (e["epoch_ms"] - t0) / 1000
e = e[(e["t"] >= -3) & (e["t"] <= 8)]
cifras["ensayo_representativo"] = {"ensayo": rep, "metodo": fila["metodo"], "failover_ms": int(fila["failover_ms"])}
fig, ax = plt.subplots(figsize=(3.35, 1.9))
nivel = {"vm1": 2, "vm2": 1}
for nodo, color, nombre in [("vm1", AZUL, "VM 1 (principal)"), ("vm2", VERDE, "VM 2 (respaldo)")]:
    d = e[(e["http_code"] == 200) & (e["nodo"] == nodo)]
    ax.scatter(d["t"], [nivel[nodo]] * len(d), s=3, color=color, label=nombre, lw=0)
d = e[e["http_code"] != 200]
ax.scatter(d["t"], [0] * len(d), s=6, marker="x", color=ROJO, lw=0.7, label="Sin respuesta")
ax.axvline(0, color=GRIS, ls="--", lw=0.7)
ax.text(0.15, 2.3, "corte", fontsize=6.5, color=GRIS)
fin = (fila["failover_ms"]) / 1000
ax.annotate("", xy=(fin, 0.5), xytext=(0, 0.5), arrowprops=dict(arrowstyle="<->", lw=0.7))
ax.text(fin / 2, 0.62, f"{coma(fin, 2)} s", ha="center", fontsize=7)
ax.set_yticks([0, 1, 2], ["Sin resp.", "VM 2", "VM 1"])
ax.set_ylim(-0.5, 2.6)
ax.set_xlim(-3, 8)
ax.set_xlabel("Tiempo respecto al corte (s)")
ax.legend(loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.45, -0.32), fontsize=6.8, handletextpad=0.2, columnspacing=0.8)
fig.savefig(SALIDA / "fig4_ensayo.png")
plt.close(fig)

# ---------------------------------------------------------------- rendimiento
ren = ren[ren["valida"] == "Sí"]
res_ren = {}
for carga in ["C1", "C2", "C3"]:
    r = {}
    for esc in ["E0", "E1"]:
        d = ren[(ren["carga"] == carga) & (ren["escenario"] == esc)]
        r[esc] = {
            "n": int(len(d)),
            "rps": ic_media(d["rps"]), "lat": ic_media(d["lat_media_ms"]),
            "p95": float(d["lat_p95_ms"].mean()), "p99": float(d["lat_p99_ms"].mean()),
            "cv_rps": 100 * float(d["rps"].std(ddof=1) / d["rps"].mean()),
            "errores": int(d["errores"].sum() + d["non_2xx"].sum()),
        }
    a = ren[(ren.carga == carga) & (ren.escenario == "E0")]["rps"]
    b = ren[(ren.carga == carga) & (ren.escenario == "E1")]["rps"]
    w = stats.ttest_ind(a, b, equal_var=False)
    r["sobrecarga_rps"] = 100 * (a.mean() - b.mean()) / a.mean()
    la = ren[(ren.carga == carga) & (ren.escenario == "E0")]["lat_media_ms"]
    lb = ren[(ren.carga == carga) & (ren.escenario == "E1")]["lat_media_ms"]
    r["sobrecarga_lat"] = 100 * (lb.mean() - la.mean()) / la.mean()
    r["welch_p_rps"] = float(w.pvalue)
    res_ren[carga] = r
cifras["rendimiento"] = res_ren

conc = [10, 25, 50]
fig, axs = plt.subplots(2, 1, figsize=(3.35, 3.9))
for esc, color, mk, nombre in [("E0", NARANJA, "o", "E0: sin WAF"), ("E1", AZUL, "s", "E1: con WAF")]:
    for ax, clave, ylab in [(axs[0], "rps", "Solicitudes por segundo"), (axs[1], "lat", "Latencia media (ms)")]:
        m = [res_ren[c][esc][clave][0] for c in ["C1", "C2", "C3"]]
        l = [res_ren[c][esc][clave][1] for c in ["C1", "C2", "C3"]]
        h = [res_ren[c][esc][clave][2] for c in ["C1", "C2", "C3"]]
        ax.errorbar(conc, m, yerr=[np.clip(np.subtract(m, l), 0, None), np.clip(np.subtract(h, m), 0, None)], color=color, marker=mk,
                    ms=4, lw=1, capsize=2.5, elinewidth=0.7, label=nombre)
        ax.set_ylabel(ylab)
        ax.set_xlabel("Conexiones concurrentes")
        ax.set_xticks(conc)
        ax.grid(axis="y", color="#e5e5e5", lw=0.5)
axs[0].set_ylim(0, None)
axs[1].set_ylim(0, None)
axs[0].set_title("(a) Rendimiento", loc="left")
axs[1].set_title("(b) Latencia", loc="left")
axs[0].legend(frameon=False, loc="center right")
fig.tight_layout(h_pad=1.2)
fig.savefig(SALIDA / "fig5_rendimiento.png")
plt.close(fig)


def a_json(o):
    if isinstance(o, (np.floating, float)):
        return round(float(o), 3)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, tuple):
        return [a_json(x) for x in o]
    if isinstance(o, dict):
        return {k: a_json(v) for k, v in o.items()}
    if isinstance(o, list):
        return [a_json(x) for x in o]
    return o


(SALIDA / "cifras.json").write_text(json.dumps(a_json(cifras), ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(a_json(cifras), ensure_ascii=False, indent=1))
