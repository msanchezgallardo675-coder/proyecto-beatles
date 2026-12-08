"""
Del dato a la playlist · The Beatles vs Álvaro Díaz
Proyecto final INC-2505 Análisis y Exploración de Datos (Streamlit).

Todo lo que se ve (cifras, gráficas, pruebas, segmentos y textos) se recalcula
con los filtros de la barra lateral.
"""
from html import escape

import numpy as np
import pandas as pd
import streamlit as st

import graficas as g
from analisis_core import (
    ETIQUETAS_VARS, VARS_NUMERICAS, cargar_datos, ejecutar_kmeans_silueta,
    limpiar_y_transformar, nombrar_clusters, prueba_t_grupos, regresion_simple,
    resumen_descriptivo,
)
from estilo import (
    AD, C_AD, C_TB, CSS, CSS_OSCURO, HERO, PALETA_SEG, PORTADAS_AD, PORTADAS_TB, TB, TINTA,
)

st.set_page_config(page_title="Del dato a la playlist · The Beatles vs Álvaro Díaz", page_icon="🎧",
                   layout="wide", initial_sidebar_state="expanded")
st.html(CSS_OSCURO if st.session_state.get("modo_oscuro", False) else CSS)

RASGOS = ["energia", "bailabilidad", "valencia", "acusticidad"]
NOMBRE_RASGO = {"bailabilidad": "Bailabilidad", "energia": "Energía", "valencia": "Valencia", "acusticidad": "Acusticidad"}
VARS_T = ["bailabilidad", "valencia", "acusticidad", "energia", "retencion_pct", "tempo_bpm", "duracion_seg"]
VARS_X = ["energia", "bailabilidad", "valencia", "acusticidad", "tempo_bpm"]


# --------------------------------------------------------------------------- datos
@st.cache_data
def preparar():
    raw = cargar_datos()
    limpio, _ = limpiar_y_transformar(raw)
    return raw, limpio


@st.cache_data(show_spinner="Recalculando segmentos…")
def segmentar(ids: tuple, k):
    """K-Means con las canciones visibles. Se re-estandariza con ellas, así que cambia con cada filtro."""
    _, limpio = preparar()
    df = limpio[limpio["pista_id"].isin(ids)].copy().reset_index(drop=True)
    for c in RASGOS:
        sd = df[c].std(ddof=0)
        df[f"{c}_z"] = (df[c] - df[c].mean()) / (sd if sd > 0 else 1.0)
    kmax = min(6, len(df) // 3)
    km = ejecutar_kmeans_silueta(df, features_z=[f"{c}_z" for c in RASGOS], k_range=range(2, kmax + 1), k_manual=k)
    seg, resumen = nombrar_clusters(km["df_segmentado"])
    return km, seg, resumen, kmax


raw, limpio = preparar()

# --------------------------------------------------------------------------- barra lateral (filtros)
etapas_info = (raw.groupby(["artista", "etapa"])["anio"].min().reset_index()
               .assign(o=lambda d: d["artista"].map({TB: 0, AD: 1})).sort_values(["o", "anio"]))
ETAPA_ARTISTA = dict(zip(etapas_info["etapa"], etapas_info["artista"]))
ETAPAS_ORDEN = etapas_info["etapa"].tolist()


def restablecer():
    st.session_state["f_artista"] = "Ambos"
    st.session_state["f_etapas"] = []
    st.session_state["f_limpios"] = True


ROT_ARTISTA = {"Ambos": "Ambos artistas (80)", TB: "Solo The Beatles (40)", AD: "Solo Álvaro Díaz (40)"}

with st.sidebar:
    st.html('<div class="marca"><div class="mini-disco"></div><div><b>Estudio 64</b><span>Curaduría sonora</span></div></div>')
    st.toggle("Modo oscuro", key="modo_oscuro", help="Cambia el tablero a un fondo oscuro de mayor contraste.")
    st.html('<div class="bloque-lateral">Cambia estos filtros y todo el tablero se recalcula: cifras, gráficas, pruebas y segmentos.</div>')
    artista = st.radio("Catálogo visible", ["Ambos", TB, AD], key="f_artista", format_func=ROT_ARTISTA.get)
    opciones = [e for e in ETAPAS_ORDEN if artista == "Ambos" or ETAPA_ARTISTA[e] == artista]
    if "f_etapas" in st.session_state:
        st.session_state["f_etapas"] = [e for e in st.session_state["f_etapas"] if e in opciones]
    etapas = st.multiselect("Etapas (vacío = todas)", opciones, key="f_etapas")
    usar_limpios = st.toggle("Usar datos limpios", value=True, key="f_limpios",
                             help="Apagado: se ven los datos tal como llegaron, con nulos y valores extremos.")
    st.button("Restablecer filtros", on_click=restablecer)
    st.html('<div class="bloque-lateral" style="margin-top:1rem">Los datos son <b>simulados</b> con fines académicos. '
            'Ver la pestaña <b>Contexto</b> para el detalle.</div>')


def filtrar(df, con_artista=True):
    if etapas:
        df = df[df["etapa"].isin(etapas)]
    if con_artista and artista != "Ambos":
        df = df[df["artista"] == artista]
    return df


base = limpio if usar_limpios else raw
vista = filtrar(base)
vista_limpia = filtrar(limpio)
vista_cruda = filtrar(raw)

# --------------------------------------------------------------------------- utilidades de interfaz
def card_titulo(t, sub=""):
    st.html(f'<div class="card-t">{escape(t)}</div><div class="card-s">{sub}</div>')


def tabla(df, alto=320):
    if df.empty:
        st.info("No hay filas con estos filtros.")
        return
    cab = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    filas = ""
    for fila in df.itertuples(index=False):
        celdas = ""
        for v in fila:
            if pd.isna(v):
                v = "—"
            elif isinstance(v, float):
                v = f"{v:.0f}" if v.is_integer() else f"{v:.3f}".rstrip("0")
            celdas += f"<td>{escape(str(v))}</td>"
        filas += f"<tr>{celdas}</tr>"
    st.html(f'<div class="tabla" style="max-height:{alto}px"><table><thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table></div>')


def kpi(etq, valor, sub, color, mini=False):
    return (f'<div class="kpi{" mini" if mini else ""}" style="border-top:12px solid {color}">'
            f'<small>{etq}</small><b>{valor}</b><span>{sub}</span></div>')


def fmt_p(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def calidad_silueta(s):
    if s >= .70:
        return "grupos muy nítidos"
    if s >= .50:
        return "grupos bien definidos"
    if s >= .25:
        return "grupos que se solapan"
    return "sin estructura clara"


def tamano_efecto(d):
    d = abs(d)
    return "muy pequeña" if d < .2 else "pequeña" if d < .5 else "mediana" if d < .8 else "grande"


def presentes(df):
    return [a for a in (TB, AD) if (df["artista"] == a).any()]


def resumen_vista(seg, resumen):
    """Perfil por segmento con las canciones visibles."""
    filas = []
    for _, r in resumen.sort_values("cluster").iterrows():
        s = seg[seg["cluster"] == r["cluster"]]
        if len(s):
            filas.append({
                "Segmento": r["Segmento"], "Canciones": len(s),
                "% Beatles": f"{100 * (s['artista'] == TB).mean():.0f}%",
                "% Álvaro": f"{100 * (s['artista'] == AD).mean():.0f}%",
                **{NOMBRE_RASGO[c]: round(float(s[c].mean()), 2) for c in RASGOS},
                "Retención": f"{s['retencion_pct'].mean():.1f}%",
                "Acción recomendada": r["Acción recomendada"],
            })
    return pd.DataFrame(filas)


# --------------------------------------------------------------------------- cálculos globales de la vista
if vista.empty:
    st.html(HERO)
    st.warning("Ninguna canción cumple esos filtros. Prueba con otra etapa o pulsa «Restablecer filtros».")
    st.stop()

reg = None
if len(vista) >= 3 and vista["energia"].nunique() > 1:
    reg = regresion_simple(vista, "energia", "retencion_pct")

HAY_SEG = len(vista_limpia) >= 6
ids = tuple(sorted(vista_limpia["pista_id"]))
if HAY_SEG:
    km, seg, resumen_seg, KMAX = segmentar(ids, None)
else:
    km = seg = resumen_seg = None
    KMAX = 0

n_tb, n_ad = int((vista["artista"] == TB).sum()), int((vista["artista"] == AD).sum())
ambos = n_tb > 0 and n_ad > 0

# --------------------------------------------------------------------------- portada y KPIs
st.html(HERO)
st.html('<div class="guia"><b>Cómo usar este tablero:</b> elige artista, etapas y tipo de datos en la barra lateral. '
        'Las pestañas van de la idea general (Contexto) a los modelos (Inferencia y Segmentos).</div>')

if ambos:
    m = vista.groupby("artista")["bailabilidad"].mean()
    k2 = kpi("Brecha de bailabilidad", f"{m[AD] - m[TB]:+.2f}", f"Álvaro {m[AD]:.2f} vs Beatles {m[TB]:.2f}", C_AD)
else:
    k2 = kpi("Bailabilidad media", f"{vista['bailabilidad'].mean():.2f}", "Elige «Ambos» para ver la brecha entre artistas", C_AD)
k4 = (kpi("Cohesión de segmentos", f"{km['silueta_usada']:.2f}", f"k = {km['k_usado']} · {calidad_silueta(km['silueta_usada'])}", "#F2B705")
      if HAY_SEG else kpi("Cohesión de segmentos", "—", "Se necesitan al menos 6 canciones", "#F2B705"))
st.html('<div class="fila">' + "".join([
    kpi("Canciones en vista", len(vista), f"{n_tb} Beatles · {n_ad} Álvaro · nulos: {int(vista[VARS_NUMERICAS].isna().sum().sum())}", C_TB),
    k2,
    kpi("Energía → retención (R²)", f"{reg['r2'] * 100:.1f}%" if reg else "—",
        f"Correlación r = {reg['r']:.2f}" if reg else "Faltan datos para la regresión", "#E2552B"),
    k4,
]) + "</div>")

t_ctx, t_res, t_exp, t_inf, t_seg = st.tabs(
    ["Contexto", "Resumen", "Exploración y limpieza", "Inferencia", "Segmentos"])

# =========================================================================== CONTEXTO
with t_ctx:
    a, b = st.columns([1.15, 1])
    with a, st.container(key="card_situacion"):
        card_titulo("¿De qué trata este proyecto?")
        st.markdown(
            "**Estudio 64** es un laboratorio de curaduría musical imaginario. Quiere armar playlists que mezclen "
            "a **The Beatles** (Liverpool, 1963–1970) con **Álvaro Díaz** (Puerto Rico, 2016–2024), dos artistas "
            "de épocas y géneros muy distintos.\n\n"
            "Para decidir qué canciones juntar, medimos cada una con seis rasgos (energía, bailabilidad, valencia, "
            "acusticidad, tempo y retención) y nos preguntamos:\n\n"
            "1. ¿Qué rasgos diferencian a los dos artistas y cuáles tienen en común?\n"
            "2. ¿La energía de una canción se relaciona con que la gente la escuche completa?\n"
            "3. ¿Qué grupos de canciones (segmentos) pueden convivir en una playlist coherente?")
    with b, st.container(key="card_etica"):
        card_titulo("Origen de los datos y ética")
        st.markdown(
            "- **Sin datos personales:** todo está a nivel de canción, no de oyente.\n"
            "- **Datos simulados:** los rasgos y la retención se generaron con `generar_dataset.py` (semilla 64) "
            "a partir de perfiles sonoros asignados a mano. **No** son mediciones de Spotify ni de personas reales.\n"
            "- **Nulos y valores extremos a propósito:** se incluyeron para practicar la limpieza.\n"
            "- **Alcance:** los resultados ilustran el método; no demuestran cómo escucha el público.\n"
            "- **Propiedad intelectual:** no se distribuye audio ni letras.")

    with st.container(key="card_glosario"):
        card_titulo("Cómo leer las variables", "Cada canción tiene estos rasgos; así se interpretan")
        termos = [
            ("Energía", "0 a 1", "Qué tan intensa y fuerte se siente. Alta: rock o trap acelerado. Baja: una balada tranquila.", "#F2B705"),
            ("Bailabilidad", "0 a 1", "Qué tan fácil es moverse con la canción según su ritmo y regularidad.", "#E2552B"),
            ("Valencia", "0 a 1", "Positividad emocional. Alta suena alegre y luminosa; baja suena triste u oscura.", "#E8458B"),
            ("Acusticidad", "0 a 1", "Cuánto dominan los instrumentos acústicos (guitarra, piano) frente a los electrónicos.", "#4C8A3D"),
            ("Tempo", "BPM", "Pulsos por minuto: qué tan rápida es la canción.", "#2F7FC1"),
            ("Retención", "%", "Porcentaje estimado de oyentes que termina la canción dentro de una playlist (simulado).", "#6A4FB0"),
        ]
        st.html('<div class="glosario">' + "".join(
            f'<div class="term" style="border-left:12px solid {c}"><em>{u}</em><b>{escape(n)}</b>{escape(d)}</div>'
            for n, u, d, c in termos) + "</div>")

    with st.container(key="card_catalogo"):
        card_titulo("El catálogo analizado", "Canciones por álbum; los colores de The Beatles vienen de sus portadas")
        cnt = raw.groupby("album").size()

        def chips(titulo_, portadas):
            html = f'<div class="chips-t">{titulo_}</div><div class="chips">'
            for alb, (bg, fg) in portadas.items():
                html += f'<span class="chip" style="background:{bg};color:{fg}">{escape(alb)}<small>{cnt.get(alb, 0)}</small></span>'
            return html + "</div>"
        st.html(chips("The Beatles · 40 canciones", PORTADAS_TB) + chips("Álvaro Díaz · 40 canciones", PORTADAS_AD))

    with st.container(key="card_ruta"):
        card_titulo("Ruta del análisis", "Cada paso tiene su pestaña")
        pasos = [
            ("1", "Explorar", "Resumimos cada variable y buscamos canciones atípicas con la regla de Tukey.", "Exploración y limpieza", "#F2B705"),
            ("2", "Limpiar", "Rellenamos nulos con la mediana, acotamos extremos y estandarizamos.", "Exploración y limpieza", "#E2552B"),
            ("3", "Comparar", "Prueba t entre artistas y regresión de la retención.", "Inferencia", "#E8458B"),
            ("4", "Segmentar", "K-Means agrupa canciones parecidas; la silueta dice cuántos grupos usar.", "Segmentos", "#6A4FB0"),
            ("5", "Decidir", "Las conclusiones y el plan editorial salen de lo anterior.", "Resumen", "#7FB5E0"),
        ]
        st.html('<div class="fila">' + "".join(
            f'<div class="paso"><h4><span class="num" style="background:{c}">{n}</span>{t}</h4>{escape(d)}<br><small><b>→ {p}</b></small></div>'
            for n, t, d, p, c in pasos) + "</div>")

    with st.container(key="card_dicc"):
        card_titulo("Diccionario de variables")
        tabla(pd.DataFrame([
            ("pista_id", "Identificador", "Código único de cada canción"),
            ("titulo, album, artista, etapa", "Texto", "Qué canción es y a qué época pertenece"),
            ("anio", "Discreta", "Año de publicación"),
            ("duracion_seg", "Continua", "Duración en segundos"),
            ("energia, bailabilidad, valencia, acusticidad", "Continua 0–1", "Rasgos sonoros (simulados)"),
            ("tempo_bpm", "Continua", "Pulsos por minuto; incluye nulos y errores de captura a propósito"),
            ("retencion_pct", "Continua %", "Escucha completa estimada (simulada)"),
        ], columns=["Variable", "Tipo", "Descripción"]))

    with st.container(key="card_explorador"):
        card_titulo("Explorador del catálogo", "Respeta los filtros de la barra lateral")
        q = st.text_input("Buscar por título o álbum", placeholder="Yesterday, Problemón, SAYONARA…").strip()
        v = vista
        if q:
            v = v[v["titulo"].str.contains(q, case=False, regex=False) | v["album"].str.contains(q, case=False, regex=False)]
        tabla(v[["titulo", "artista", "album", "anio", "duracion_seg", "energia", "bailabilidad", "valencia", "tempo_bpm", "retencion_pct"]]
              .rename(columns={"titulo": "Canción", "artista": "Artista", "album": "Álbum", "anio": "Año", "duracion_seg": "Seg",
                               "energia": "Energía", "bailabilidad": "Bailab.", "valencia": "Valencia", "tempo_bpm": "BPM",
                               "retencion_pct": "Retención %"}), 380)

# =========================================================================== RESUMEN
with t_res:
    # ---- lectura rápida dinámica
    frases = [f"En esta vista hay <b>{len(vista_limpia)}</b> canciones"
              + (f" ({n_tb} de The Beatles y {n_ad} de Álvaro Díaz)." if ambos else f" de {presentes(vista_limpia)[0]}.")]
    if len(presentes(vista_limpia)) == 2:
        med = vista_limpia.groupby("artista")[RASGOS].mean()
        dif = (med.loc[AD] - med.loc[TB])
        mayor, menor = dif.abs().idxmax(), dif.abs().idxmin()
        frases.append(f"Lo que más los separa es la <b>{NOMBRE_RASGO[mayor].lower()}</b> (Álvaro {med.loc[AD, mayor]:.2f} vs Beatles {med.loc[TB, mayor]:.2f}) "
                      f"y donde más se parecen es la <b>{NOMBRE_RASGO[menor].lower()}</b> ({med.loc[AD, menor]:.2f} vs {med.loc[TB, menor]:.2f}).")
    if reg:
        frases.append(f"La energía explica <b>{reg['r2'] * 100:.0f}%</b> de las diferencias de retención.")
    st.html('<div class="lectura">' + " ".join(frases) + "</div>")

    a, b = st.columns(2)
    with a, st.container(key="card_huella"):
        card_titulo("Su huella sonora", f"Promedio de cada rasgo · {len(vista_limpia)} canciones (datos limpios)")
        g.mostrar(g.huella_sonora(vista_limpia), 300)
        st.html('<div class="lee">Barras largas = el rasgo es fuerte en ese artista. Si las barras de ambos son casi iguales, '
                'el rasgo no los distingue.</div>')
    with b, st.container(key="card_mapa"):
        if HAY_SEG:
            card_titulo("El mapa de segmentos", f"K-Means con k = {km['k_usado']} · cada punto es una canción")
            color_seg = {n: PALETA_SEG[i % len(PALETA_SEG)] for i, n in enumerate(resumen_seg.sort_values("cluster")["Segmento"])}
            g.mostrar(g.mapa_segmentos(seg, color_seg), 300)
            st.html('<div class="lee">Los puntos cercanos son canciones parecidas. El color es el segmento y la forma indica el artista '
                    '(círculo = Beatles, rombo = Álvaro).</div>')
        else:
            card_titulo("El mapa de segmentos")
            st.info("Se necesitan al menos 6 canciones para segmentar.")

    # ---- cinco conclusiones dinámicas
    if HAY_SEG:
        tam = seg["segmento"].value_counts()
        principal = f"El segmento más grande es <b>{escape(tam.index[0])}</b> ({tam.iloc[0]} de {len(seg)} canciones)."
        cruz = pd.crosstab(seg["segmento"], seg["artista"], normalize="columns") * 100
        puente_txt = None
        if ambos:
            cruz["menor"] = cruz[[TB, AD]].min(axis=1)
            if cruz["menor"].max() >= 15:
                nom = cruz["menor"].idxmax()
                ret = seg.loc[seg["segmento"] == nom, "retencion_pct"].mean()
                puente_txt = (f"Priorizar <b>{escape(nom)}</b> como puente: reúne a {cruz.loc[nom, TB]:.0f}% de las canciones de Beatles y "
                              f"{cruz.loc[nom, AD]:.0f}% de las de Álvaro, con {ret:.1f}% de retención.")
            else:
                puente_txt = "Ningún segmento reúne a ambos artistas de forma equilibrada: conviene armar playlists separadas."
        accion = puente_txt or f"Usar los segmentos para ordenar las playlists de {presentes(vista_limpia)[0]} por ambiente."
    else:
        principal, accion = "Hay muy pocas canciones para segmentar.", "Amplía los filtros para obtener segmentos."
    compara = (f"Álvaro promedia <b>{med.loc[AD, 'bailabilidad']:.2f}</b> en bailabilidad y The Beatles <b>{med.loc[TB, 'bailabilidad']:.2f}</b>."
               if len(presentes(vista_limpia)) == 2 else "Elige «Ambos» para comparar a los dos artistas.")
    interp = (f"La energía explica <b>{reg['r2'] * 100:.1f}%</b> de la variación en retención (r = {reg['r']:.2f}). Esto no implica causalidad."
              if reg else "No hay datos suficientes para la regresión.")
    pasos5 = [
        ("1", "Resultado", principal + (f" Silueta: {km['silueta_usada']:.2f}." if HAY_SEG else ""), "#F2B705"),
        ("2", "Comparación", compara, "#E2552B"),
        ("3", "Interpretación", interp, "#E8458B"),
        ("4", "Acción", accion, "#6A4FB0"),
        ("5", "Decisión", "Aprobar un piloto de 4 semanas que mida la tasa de salto con escuchas reales.", "#7FB5E0"),
    ]
    st.html('<div class="fila">' + "".join(
        f'<div class="paso"><h4><span class="num" style="background:{c}">{n}</span>{t}</h4>{d}</div>' for n, t, d, c in pasos5) + "</div>")

    with st.container(key="card_plan"):
        card_titulo("Plan editorial por segmento", "Calculado con las canciones visibles")
        if HAY_SEG:
            tabla(resumen_vista(seg, resumen_seg)[["Segmento", "Canciones", "% Beatles", "% Álvaro", "Retención", "Acción recomendada"]])
        else:
            st.info("Se necesitan al menos 6 canciones para segmentar.")

# =========================================================================== EXPLORACIÓN Y LIMPIEZA
with t_exp:
    st.html('<div class="lee">Aquí revisamos cómo se distribuye cada variable y qué canciones se salen de lo normal. '
            'Con el interruptor «Usar datos limpios» puedes ver la diferencia entre los datos originales y los corregidos.</div>')
    var = st.selectbox("Variable a inspeccionar", VARS_NUMERICAS, index=4, format_func=ETIQUETAS_VARS.get, key="v_exp")
    if vista[var].notna().any():
        r = resumen_descriptivo(vista, var)
        st.html('<div class="fila">' + "".join([
            kpi("Media", f"{r['media']:.2f}", f"Mediana {r['mediana']:.2f}", C_TB, True),
            kpi("Desviación", f"{r['desv_std']:.2f}", f"Rango {r['rango']:.2f}", "#F2B705", True),
            kpi("IQR", f"{r['iqr']:.2f}", f"Cercos {r['lim_inf']:.2f} a {r['lim_sup']:.2f}", "#E2552B", True),
            kpi("Atípicas", r["outliers"], f"Nulos: {r['nulos']} · {'datos limpios' if usar_limpios else 'datos crudos'}", C_AD, True),
        ]) + "</div>")
        a, b = st.columns(2)
        with a, st.container(key="card_hist"):
            card_titulo("Distribución", ETIQUETAS_VARS[var])
            g.mostrar(g.histograma(vista, var), 300)
            st.html('<div class="lee">Cada barra cuenta cuántas canciones caen en un rango de valores. Si las dos '
                    'distribuciones se montan una sobre otra, los artistas se parecen en esa variable.</div>')
        with b, st.container(key="card_caja"):
            card_titulo("Caja y regla de Tukey", "La línea roja marca el límite entre lo normal y lo atípico")
            g.mostrar(g.caja_tukey(vista, var, r["lim_inf"], r["lim_sup"]), 300)
            st.html('<div class="lee">La caja contiene el 50% central de las canciones y la raya negra es la mediana. '
                    'Los puntos rojos están fuera de los cercos (Q1 − 1.5·IQR y Q3 + 1.5·IQR).</div>')
        a, b = st.columns(2)
        with a, st.container(key="card_etapa"):
            card_titulo("Promedio por etapa", f"{ETIQUETAS_VARS[var]} en cada época")
            g.mostrar(g.por_etapa(vista, var), 300)
        with b, st.container(key="card_atipicos"):
            card_titulo("Canciones atípicas", f"Según {ETIQUETAS_VARS[var]} en la vista actual")
            out = vista[(vista[var] < r["lim_inf"]) | (vista[var] > r["lim_sup"])]
            if out.empty:
                st.success("Ninguna canción queda fuera de los cercos de Tukey en esta vista.")
            else:
                tabla(out[["titulo", "artista", "album", var]].rename(
                    columns={"titulo": "Canción", "artista": "Artista", "album": "Álbum", var: ETIQUETAS_VARS[var]}), 300)
    else:
        st.info("Esa variable no tiene datos con estos filtros.")

    with st.container(key="card_limpieza"):
        card_titulo("Antes y después de limpiar", "Comparación con las canciones visibles")
        nulos_vista = int(vista_cruda[VARS_NUMERICAS].isna().sum().sum())
        st.markdown(
            f"- **Mediana** para rellenar los nulos (hay {nulos_vista} en esta vista): resiste los valores extremos.\n"
            "- **Winsorización (IQR)** en duración, tempo y retención: los extremos se acotan sin borrar canciones.\n"
            "- **Z-score** para que K-Means compare variables en la misma escala.")
        filas = []
        for c in ["bailabilidad", "tempo_bpm", "duracion_seg", "retencion_pct"]:
            ra, rd = resumen_descriptivo(vista_cruda, c), resumen_descriptivo(vista_limpia, c)
            filas.append({
                "Variable": ETIQUETAS_VARS[c], "Nulos antes": ra["nulos"], "Nulos después": rd["nulos"],
                "Media antes": round(ra["media"], 2), "Media después": round(rd["media"], 2),
                "Desv. antes": round(ra["desv_std"], 2), "Desv. después": round(rd["desv_std"], 2),
                "Rango antes": round(ra["rango"], 2), "Rango después": round(rd["rango"], 2),
            })
        tabla(pd.DataFrame(filas))

# =========================================================================== INFERENCIA
with t_inf:
    st.html('<div class="lee"><b>Prueba t:</b> ¿la diferencia entre artistas es real o pudo ser casualidad? '
            '<b>Regresión:</b> ¿cuánto cambia la retención cuando sube un rasgo? Ambas se recalculan con tus filtros.</div>')
    s1, s2 = st.columns(2)
    var_t = s1.selectbox("Variable para la prueba t (Álvaro vs The Beatles)", VARS_T, format_func=ETIQUETAS_VARS.get, key="v_t")
    var_x = s2.selectbox("Predictor de la retención (regresión)", VARS_X, format_func=ETIQUETAS_VARS.get, key="v_x")
    a, b = st.columns(2)

    with a, st.container(key="card_ttest"):
        comp = filtrar(base, con_artista=False)  # la prueba t necesita a los dos artistas
        comparable = all(comp.loc[comp["artista"] == x, var_t].count() >= 3 for x in (TB, AD))
        if comparable:
            res = prueba_t_grupos(comp, var_t)
            sig = res["p_val"] < .05
            card_titulo("Sí hay diferencia significativa" if sig else "No hay diferencia significativa",
                        f"{'Student' if res['varianzas_iguales'] else 'Welch'} · t = {res['t_stat']:.2f} · gl = {res['gl']:.1f} · "
                        f"{fmt_p(res['p_val'])} · d de Cohen = {res['cohen_d']:.2f}")
            g.mostrar(g.medias_ic(comp, var_t), 220)
            st.html(f'<div class="dato"><b>H₀:</b> las medias son iguales · <b>H₁:</b> son distintas (α = 0.05).<br>'
                    f'Diferencia (Álvaro − Beatles): <b>{res["diferencia"]:+.3f}</b>, IC 95% [{res["ic_95"][0]:+.3f}, {res["ic_95"][1]:+.3f}].<br>'
                    f'Supuestos: Levene p = {res["p_levene"]:.3f} · Shapiro Beatles p = {res["p_shapiro_beatles"]:.3f}, Álvaro p = {res["p_shapiro_alvaro"]:.3f}.</div>')
            veredicto = ("El intervalo no contiene el 0, así que la diferencia no parece casualidad" if sig
                         else "El intervalo contiene el 0, así que con estos datos no podemos afirmar que difieran")
            st.html(f'<div class="lee">{veredicto}. El tamaño del efecto es <b>{tamano_efecto(res["cohen_d"])}</b>. '
                    'La prueba t usa a los dos artistas, así que ignora el filtro de artista (sí respeta las etapas).</div>')
        else:
            card_titulo("Prueba t no disponible", "Necesita 3 o más canciones con dato de cada artista")
            st.info("Con las etapas elegidas uno de los artistas no tiene suficientes canciones. Amplía las etapas para compararlos.")

    with b, st.container(key="card_regresion"):
        d = vista.dropna(subset=[var_x, "retencion_pct"])
        if len(d) >= 3 and d[var_x].nunique() > 1:
            rg = regresion_simple(d, var_x, "retencion_pct")
            card_titulo(f"{ETIQUETAS_VARS[var_x]} explica {rg['r2'] * 100:.1f}% de la retención",
                        f"r = {rg['r']:.3f} · pendiente {rg['pendiente']:+.2f} · {fmt_p(rg['p_val'])} · n = {rg['n']}")
            g.mostrar(g.regresion(d, var_x, "retencion_pct", rg["intercepto"], rg["pendiente"]), 300)
            st.html(f'<div class="dato">ŷ = {rg["intercepto"]:.1f} + {rg["pendiente"]:.1f}·x · IC 95% de la pendiente '
                    f'[{rg["ic_95_pendiente"][0]:+.2f}, {rg["ic_95_pendiente"][1]:+.2f}] · Shapiro de residuos p = {rg["p_shapiro_residuos"]:.3f}.</div>')
            sentido = "sube" if rg["pendiente"] > 0 else "baja"
            st.html(f'<div class="lee">La recta resume la tendencia: al subir una unidad de {ETIQUETAS_VARS[var_x].split(" (")[0].lower()}, '
                    f'la retención {sentido} en promedio {abs(rg["pendiente"]):.1f} puntos. <b>Correlación no es causalidad</b>; además, '
                    'la retención es simulada a partir de la energía y la bailabilidad.</div>')
        else:
            card_titulo("Regresión no disponible")
            st.info("Se necesitan al menos 3 canciones con valores distintos.")

# =========================================================================== SEGMENTOS
with t_seg:
    st.html('<div class="lee">K-Means agrupa canciones con rasgos parecidos (energía, bailabilidad, valencia y acusticidad) sin saber de qué '
            'artista son. La <b>silueta</b> mide qué tan separados quedan los grupos y sugiere cuántos usar. '
            'Los segmentos siempre usan los datos limpios, porque K-Means no admite nulos.</div>')
    if not HAY_SEG:
        st.info("Se necesitan al menos 6 canciones en la vista para segmentar. Amplía los filtros.")
    else:
        opciones_k = ["Auto"] + list(range(2, KMAX + 1))
        if st.session_state.get("k_sel") not in opciones_k:
            st.session_state["k_sel"] = "Auto"
        sel = st.segmented_control("Número de segmentos (k)", opciones_k, key="k_sel",
                                   format_func=lambda x: f"Auto (k = {km['k_optimo']})" if x == "Auto" else str(x)) or "Auto"
        if sel == "Auto" or int(sel) == km["k_usado"]:
            km_k, seg_k, res_k = km, seg, resumen_seg
        else:
            km_k, seg_k, res_k, _ = segmentar(ids, int(sel))
        nombres_k = list(res_k.sort_values("cluster")["Segmento"])
        col_k = {n: PALETA_SEG[i % len(PALETA_SEG)] for i, n in enumerate(nombres_k)}

        a, b = st.columns(2)
        with a, st.container(key="card_silueta"):
            card_titulo(f"k = {km_k['k_optimo']} tiene la mejor silueta",
                        f"★ = mejor opción · elegido: k = {km_k['k_usado']} ({calidad_silueta(km_k['silueta_usada'])})")
            g.mostrar(g.silueta(km_k["df_eval"], km_k["k_usado"], km_k["k_optimo"]), 260)
        with b, st.container(key="card_codo"):
            card_titulo("Método del codo", "Si la curva deja de caer rápido, más grupos ya no aportan mucho")
            g.mostrar(g.codo(km_k["df_eval"], km_k["k_usado"]), 260)

        a, b = st.columns([1.15, 1])
        with a, st.container(key="card_segmentos"):
            card_titulo(f"Segmentos con k = {km_k['k_usado']}", "★ = centro de cada segmento")
            g.mostrar(g.mapa_segmentos(seg_k, col_k, estrellas=True), 340)
        with b, st.container(key="card_comp"):
            card_titulo("¿Quién vive en cada segmento?", "Proporción de canciones de cada artista")
            g.mostrar(g.composicion(seg_k, col_k), 340)

        with st.container(key="card_perfil"):
            card_titulo("Perfil de cada segmento", "Valores reales promedio con las canciones visibles")
            tabla(resumen_vista(seg_k, res_k))

        with st.container(key="card_playlist"):
            card_titulo("Arma tu playlist", "Ordenada por retención")
            lista_seg = [n for n in nombres_k if (seg_k["segmento"] == n).any()]
            if st.session_state.get("pl_seg") not in lista_seg:
                st.session_state["pl_seg"] = lista_seg[0]
            elegido = st.selectbox("Segmento", lista_seg, key="pl_seg")
            lista = seg_k[seg_k["segmento"] == elegido].sort_values("retencion_pct", ascending=False)
            tabla(lista[["titulo", "artista", "album", "retencion_pct"]].rename(
                columns={"titulo": "Canción", "artista": "Artista", "album": "Álbum", "retencion_pct": "Retención %"}))
            st.download_button("Descargar playlist (CSV)", lista[["titulo", "artista", "album"]].to_csv(index=False).encode("utf-8-sig"),
                               "playlist.csv", "text/csv")

st.html('<div class="pie">Estudio 64 · Proyecto final INC-2505 Análisis y Exploración de Datos · datos simulados con fines académicos</div>')
