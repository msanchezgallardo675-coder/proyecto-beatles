"""Gráficas del tablero con Altair (viene incluido con Streamlit).

Cada función recibe el DataFrame que ya está filtrado, así que al cambiar
cualquier filtro de la barra lateral la gráfica se vuelve a dibujar con
los datos nuevos. Todas tienen información al pasar el cursor.
"""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from analisis_core import ETIQUETAS_VARS
from estilo import AD, C_AD, C_TB, ROJO, TB, TINTA

FUENTE = "DM Sans"
ESC_ART = alt.Scale(domain=[TB, AD], range=[C_TB, C_AD])
FORMA_ART = alt.Scale(domain=[TB, AD], range=["circle", "diamond"])
ORDEN_ART = {TB: 0, AD: 1}
RASGOS = ["bailabilidad", "energia", "valencia", "acusticidad"]
NOMBRE_RASGO = {"bailabilidad": "Bailabilidad", "energia": "Energía", "valencia": "Valencia", "acusticidad": "Acusticidad"}


def mostrar(ch, alto=300):
    """Aplica el estilo común y dibuja la gráfica."""
    ch = (
        ch.properties(width="container", height=alto, background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            labelFont=FUENTE, titleFont=FUENTE, labelColor=TINTA, titleColor=TINTA,
            labelFontSize=12, titleFontSize=12, titleFontWeight=700,
            gridColor="#E4D9C3", domainColor=TINTA, tickColor=TINTA,
        )
        .configure_legend(
            labelFont=FUENTE, titleFont=FUENTE, labelColor=TINTA, titleColor=TINTA,
            labelFontSize=12, titleFontSize=12, orient="bottom", symbolStrokeColor=TINTA,
        )
    )
    st.altair_chart(ch, theme=None)


def _artistas_en(df):
    return [a for a in (TB, AD) if (df["artista"] == a).any()]


# ---------------------------------------------------------------- resumen
def huella_sonora(df):
    """Promedio de cada rasgo por artista."""
    filas = [
        {"Artista": a, "Rasgo": NOMBRE_RASGO[r], "Promedio": float(df.loc[df["artista"] == a, r].mean())}
        for a in _artistas_en(df) for r in RASGOS
    ]
    d = pd.DataFrame(filas)
    base = alt.Chart(d).encode(
        y=alt.Y("Rasgo:N", sort=[NOMBRE_RASGO[r] for r in RASGOS], title=None),
        yOffset=alt.YOffset("Artista:N", sort=[TB, AD]),
        x=alt.X("Promedio:Q", scale=alt.Scale(domain=[0, 1.08]), title="Promedio (0 a 1)",
                axis=alt.Axis(values=[0, .2, .4, .6, .8, 1])),
        color=alt.Color("Artista:N", scale=ESC_ART, legend=alt.Legend(title=None)),
    )
    barras = base.mark_bar(stroke=TINTA, strokeWidth=1.6, cornerRadiusEnd=5).encode(
        tooltip=["Artista", "Rasgo", alt.Tooltip("Promedio:Q", format=".3f")])
    texto = base.mark_text(align="left", dx=5, fontWeight="bold", fontSize=12).encode(
        text=alt.Text("Promedio:Q", format=".2f"), color=alt.value(TINTA))
    return barras + texto


def mapa_segmentos(seg, color_seg, x="bailabilidad", y="energia", estrellas=False):
    """Dispersión de canciones coloreada por segmento (forma = artista)."""
    d = seg[["titulo", "artista", "album", "segmento", x, y]].rename(
        columns={"titulo": "Canción", "artista": "Artista", "album": "Álbum", "segmento": "Segmento"})
    esc = alt.Scale(domain=list(color_seg), range=list(color_seg.values()))
    xe = alt.X(f"{x}:Q", title=ETIQUETAS_VARS[x], scale=alt.Scale(zero=False, nice=True), axis=alt.Axis(tickCount=6, format=".2f"))
    ye = alt.Y(f"{y}:Q", title=ETIQUETAS_VARS[y], scale=alt.Scale(zero=False, nice=True), axis=alt.Axis(tickCount=6, format=".2f"))
    puntos = alt.Chart(d).mark_point(filled=True, size=150, opacity=.92, stroke=TINTA, strokeWidth=1.3).encode(
        x=xe, y=ye,
        color=alt.Color("Segmento:N", scale=esc, legend=alt.Legend(title="Segmento", columns=1, symbolType="circle", labelLimit=320)),
        shape=alt.Shape("Artista:N", scale=FORMA_ART, legend=alt.Legend(title="Artista")),
        tooltip=["Canción", "Artista", "Álbum", "Segmento",
                 alt.Tooltip(f"{x}:Q", format=".2f", title=ETIQUETAS_VARS[x]),
                 alt.Tooltip(f"{y}:Q", format=".2f", title=ETIQUETAS_VARS[y])],
    )
    if not estrellas:
        return puntos
    cen = d.groupby("Segmento", as_index=False)[[x, y]].mean()
    estr = alt.Chart(cen).mark_text(text="★", fontSize=34, stroke=TINTA, strokeWidth=1.2).encode(
        x=xe, y=ye, color=alt.Color("Segmento:N", scale=esc, legend=None),
        tooltip=[alt.Tooltip("Segmento:N", title="Centro de")])
    return puntos + estr


# ---------------------------------------------------------------- exploración
def histograma(df, var):
    d = df.dropna(subset=[var])[["artista", var]]
    return alt.Chart(d).mark_bar(opacity=.7, stroke=TINTA, strokeWidth=1.2, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X(f"{var}:Q", bin=alt.Bin(maxbins=14), title=ETIQUETAS_VARS[var]),
        y=alt.Y("count():Q", stack=None, title="Número de canciones"),
        color=alt.Color("artista:N", scale=ESC_ART, legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip("artista:N", title="Artista"), alt.Tooltip("count():Q", title="Canciones")],
    )


def caja_tukey(df, var, lim_inf, lim_sup):
    """Caja por artista + cada canción como punto; en rojo las que quedan fuera de los cercos de Tukey.

    La caja se dibuja a mano (Q1, mediana, Q3 y bigotes dentro de los cercos) para que
    coincida exactamente con las canciones atípicas que lista la tabla.
    """
    arts = _artistas_en(df)
    pos = {a: i for i, a in enumerate(arts)}
    d = df.dropna(subset=[var])[["titulo", "artista", "album", var]].copy()
    d["Tukey"] = np.where((d[var] < lim_inf) | (d[var] > lim_sup), "Atípica", "Normal")
    d["y"] = d["artista"].map(pos) + np.random.default_rng(7).uniform(-.17, .17, len(d))

    filas = []
    for a in arts:
        s = d.loc[d["artista"] == a, var]
        q1, med, q3 = s.quantile([.25, .5, .75])
        dentro = s[(s >= lim_inf) & (s <= lim_sup)]
        filas.append({"artista": a, "p": pos[a], "q1": q1, "med": med, "q3": q3,
                      "lo": dentro.min() if len(dentro) else q1, "hi": dentro.max() if len(dentro) else q3})
    c = pd.DataFrame(filas)
    c["y0"], c["y1"] = c["p"] - .3, c["p"] + .3

    esc_x = alt.Scale(zero=False, nice=True)
    x = alt.X(f"{var}:Q", title=ETIQUETAS_VARS[var], scale=esc_x)
    esc_y = alt.Scale(domain=[-.62, len(arts) - .38], reverse=True)
    y_cat = alt.Y("p:Q", scale=esc_y, title=None, axis=None)
    col = alt.Color("artista:N", scale=ESC_ART, legend=None)

    bigote = alt.Chart(c).mark_rule(color="#7A6C5C", strokeWidth=2).encode(
        x=alt.X("lo:Q", scale=esc_x, title=ETIQUETAS_VARS[var]), x2="hi:Q", y=y_cat)
    caja = alt.Chart(c).mark_rect(opacity=.6, stroke=TINTA, strokeWidth=1.6, cornerRadius=6).encode(
        x=alt.X("q1:Q", scale=esc_x), x2="q3:Q", y=alt.Y("y0:Q", scale=esc_y, axis=None), y2="y1:Q", color=col,
        tooltip=[alt.Tooltip("artista:N", title="Artista"), alt.Tooltip("q1:Q", format=".2f", title="Q1"),
                 alt.Tooltip("med:Q", format=".2f", title="Mediana"), alt.Tooltip("q3:Q", format=".2f", title="Q3")])
    mediana = alt.Chart(c).mark_rule(color=TINTA, strokeWidth=4).encode(
        x=alt.X("med:Q", scale=esc_x), y=alt.Y("y0:Q", scale=esc_y, axis=None), y2="y1:Q")
    puntos = alt.Chart(d).mark_circle(size=70, opacity=.9, stroke="#fff", strokeWidth=.8).encode(
        x=x, y=alt.Y("y:Q", scale=esc_y, axis=None),
        color=alt.Color("Tukey:N", scale=alt.Scale(domain=["Normal", "Atípica"], range=[TINTA, ROJO]),
                        legend=alt.Legend(title="Regla de Tukey")),
        tooltip=[alt.Tooltip("titulo:N", title="Canción"), alt.Tooltip("artista:N", title="Artista"),
                 alt.Tooltip("album:N", title="Álbum"), alt.Tooltip(f"{var}:Q", format=".2f", title=ETIQUETAS_VARS[var])])
    cercos = alt.Chart(pd.DataFrame({"v": [lim_inf, lim_sup]})).mark_rule(
        color=ROJO, strokeDash=[6, 4], strokeWidth=1.6).encode(x=alt.X("v:Q", scale=esc_x))
    rotulos = alt.Chart(c).mark_text(align="left", baseline="bottom", dx=0, dy=-3, fontWeight="bold", fontSize=13, color=TINTA).encode(
        x=alt.value(2), y=alt.Y("y0:Q", scale=esc_y, axis=None), text="artista:N")
    return alt.layer(bigote, caja, mediana, puntos, cercos, rotulos).resolve_scale(color="independent")


def por_etapa(df, var):
    d = (df.dropna(subset=[var]).groupby(["artista", "etapa"], as_index=False)
         .agg(media=(var, "mean"), anio=("anio", "min"), canciones=("titulo", "count")))
    d["o"] = d["artista"].map(ORDEN_ART)
    d = d.sort_values(["o", "anio"])
    return alt.Chart(d).mark_bar(stroke=TINTA, strokeWidth=1.4, cornerRadiusEnd=5).encode(
        y=alt.Y("etapa:N", sort=d["etapa"].tolist(), title=None, axis=alt.Axis(labelLimit=230)),
        x=alt.X("media:Q", title=f"Promedio de {ETIQUETAS_VARS[var]}"),
        color=alt.Color("artista:N", scale=ESC_ART, legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip("etapa:N", title="Etapa"), alt.Tooltip("media:Q", format=".2f", title="Promedio"),
                 alt.Tooltip("canciones:Q", title="Canciones")],
    )


# ---------------------------------------------------------------- inferencia
def medias_ic(df, var):
    """Media e intervalo de confianza del 95 % por artista."""
    from scipy import stats
    filas = []
    for a in _artistas_en(df):
        s = df.loc[df["artista"] == a, var].dropna()
        if len(s) < 2:
            continue
        m = float(s.mean())
        e = float(stats.t.ppf(.975, len(s) - 1) * s.std(ddof=1) / np.sqrt(len(s)))
        filas.append({"Artista": a, "media": m, "bajo": m - e, "alto": m + e, "etq": f"{m:.3f} ± {e:.3f}", "n": len(s)})
    d = pd.DataFrame(filas)
    esc_x = alt.Scale(zero=False, nice=True, padding=30)
    y = alt.Y("Artista:N", title=None, sort=[TB, AD])
    col = alt.Color("Artista:N", scale=ESC_ART, legend=None)
    barra = alt.Chart(d).mark_rule(strokeWidth=7, strokeCap="round").encode(
        y=y, x=alt.X("bajo:Q", scale=esc_x, title=f"Media e IC 95 % · {ETIQUETAS_VARS[var]}"), x2="alto:Q", color=col)
    punto = alt.Chart(d).mark_point(filled=True, size=300, stroke=TINTA, strokeWidth=2).encode(
        y=y, x=alt.X("media:Q", scale=esc_x), color=col,
        tooltip=["Artista", alt.Tooltip("media:Q", format=".3f", title="Media"), alt.Tooltip("n:Q", title="Canciones")])
    texto = alt.Chart(d).mark_text(dy=-24, fontWeight="bold", fontSize=13).encode(
        y=y, x=alt.X("media:Q", scale=esc_x), text="etq:N", color=alt.value(TINTA))
    return barra + punto + texto


def regresion(d, x, y, intercepto, pendiente):
    d = d[["titulo", "artista", "album", x, y]].rename(columns={"titulo": "Canción", "artista": "Artista", "album": "Álbum"})
    xe = alt.X(f"{x}:Q", title=ETIQUETAS_VARS[x], scale=alt.Scale(zero=False, nice=True), axis=alt.Axis(tickCount=6))
    ye = alt.Y(f"{y}:Q", title="Retención en playlist (%)", scale=alt.Scale(zero=False, nice=True))
    pts = alt.Chart(d).mark_point(filled=True, size=120, opacity=.85, stroke=TINTA, strokeWidth=1).encode(
        x=xe, y=ye, color=alt.Color("Artista:N", scale=ESC_ART, legend=alt.Legend(title=None)),
        shape=alt.Shape("Artista:N", scale=FORMA_ART, legend=None),
        tooltip=["Canción", "Artista", "Álbum", alt.Tooltip(f"{x}:Q", format=".2f", title=ETIQUETAS_VARS[x]),
                 alt.Tooltip(f"{y}:Q", format=".1f", title="Retención %")])
    a, b = float(d[x].min()), float(d[x].max())
    recta = pd.DataFrame({x: [a, b], y: [intercepto + pendiente * a, intercepto + pendiente * b]})
    linea = alt.Chart(recta).mark_line(color=TINTA, strokeWidth=3.5, strokeCap="round").encode(x=xe, y=ye)
    return pts + linea


# ---------------------------------------------------------------- segmentos
def silueta(df_eval, k_usado, k_opt):
    d = df_eval.copy()
    d["Estado"] = np.where(d["k"] == k_usado, "Elegido", "Otro")
    d["etq"] = [f"{s:.3f}" + (" ★" if k == k_opt else "") for k, s in zip(d["k"], d["silueta"])]
    base = alt.Chart(d).encode(x=alt.X("k:O", title="Número de segmentos (k)", axis=alt.Axis(labelAngle=0)))
    barras = base.mark_bar(stroke=TINTA, strokeWidth=1.6, cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
        y=alt.Y("silueta:Q", title="Coeficiente de silueta", scale=alt.Scale(domain=[0, max(float(d["silueta"].max()) * 1.2, .1)])),
        color=alt.Color("Estado:N", scale=alt.Scale(domain=["Elegido", "Otro"], range=[C_AD, "#D8CCB1"]), legend=None),
        tooltip=[alt.Tooltip("k:O", title="k"), alt.Tooltip("silueta:Q", format=".3f", title="Silueta")])
    texto = base.mark_text(dy=-9, fontWeight="bold", fontSize=12).encode(y="silueta:Q", text="etq:N", color=alt.value(TINTA))
    return barras + texto


def codo(df_eval, k_usado):
    d = df_eval.copy()
    base = alt.Chart(d).encode(x=alt.X("k:O", title="Número de segmentos (k)", axis=alt.Axis(labelAngle=0)),
                               y=alt.Y("inercia:Q", title="Inercia (menor = grupos más compactos)"))
    linea = base.mark_line(color=TINTA, strokeWidth=3)
    puntos = base.mark_point(filled=True, size=170, stroke=TINTA, strokeWidth=1.6).encode(
        color=alt.condition(alt.datum.k == k_usado, alt.value(C_AD), alt.value("#D8CCB1")),
        tooltip=[alt.Tooltip("k:O", title="k"), alt.Tooltip("inercia:Q", format=".1f", title="Inercia")])
    return linea + puntos


def composicion(seg, color_seg):
    d = seg.groupby(["segmento", "artista"], as_index=False).size().rename(columns={"size": "canciones"})
    orden = list(color_seg)
    return alt.Chart(d).mark_bar(stroke=TINTA, strokeWidth=1.4).encode(
        y=alt.Y("segmento:N", sort=orden, title=None, axis=alt.Axis(labelLimit=230)),
        x=alt.X("canciones:Q", stack="normalize", title="Proporción de canciones", axis=alt.Axis(format="%")),
        color=alt.Color("artista:N", scale=ESC_ART, legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip("segmento:N", title="Segmento"), alt.Tooltip("artista:N", title="Artista"),
                 alt.Tooltip("canciones:Q", title="Canciones")])
