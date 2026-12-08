"""
Módulo analítico central (U2, U3, U4 y U5) para el proyecto:
"Curaduría Sonora · The Beatles vs Álvaro Díaz"
"""
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial.distance import cdist


RUTA_DATOS = Path(__file__).parent / "catalogo_beatles_alvaro.csv"

VARS_NUMERICAS = [
    "energia",
    "bailabilidad",
    "valencia",
    "acusticidad",
    "tempo_bpm",
    "duracion_seg",
    "retencion_pct",
]

ETIQUETAS_VARS = {
    "energia": "Energía (0–1)",
    "bailabilidad": "Bailabilidad (0–1)",
    "valencia": "Valencia emocional (0–1)",
    "acusticidad": "Acusticidad (0–1)",
    "tempo_bpm": "Tempo (BPM)",
    "duracion_seg": "Duración (seg)",
    "retencion_pct": "Retención en playlist (%)",
}


def cargar_datos() -> pd.DataFrame:
    return pd.read_csv(RUTA_DATOS)


# ---------------------------------------------------------------------------
# U2: Estadística descriptiva y regla de Tukey (IQR)
# ---------------------------------------------------------------------------
def resumen_descriptivo(df: pd.DataFrame, col: str) -> Dict[str, float]:
    s = df[col].dropna()
    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    iqr = q3 - q1
    lim_inf = q1 - 1.5 * iqr
    lim_sup = q3 + 1.5 * iqr
    n_out = int(((s < lim_inf) | (s > lim_sup)).sum())
    return {
        "n": int(s.shape[0]),
        "nulos": int(df[col].isna().sum()),
        "media": float(s.mean()),
        "mediana": float(s.median()),
        "desv_std": float(s.std(ddof=1)),
        "min": float(s.min()),
        "max": float(s.max()),
        "rango": float(s.max() - s.min()),
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lim_inf": lim_inf,
        "lim_sup": lim_sup,
        "outliers": n_out,
    }


def detectar_outliers_tukey(df: pd.DataFrame, col: str) -> Tuple[pd.DataFrame, float, float]:
    s = df[col].dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    lim_inf = float(q1 - 1.5 * iqr)
    lim_sup = float(q3 + 1.5 * iqr)
    mask = (df[col] < lim_inf) | (df[col] > lim_sup)
    out = df.loc[mask, ["pista_id", "titulo", "artista", "album", col]].copy()
    out["tipo_anomalia"] = np.where(out[col] > lim_sup, "Atípico superior", "Atípico inferior")
    return out, lim_inf, lim_sup


# ---------------------------------------------------------------------------
# U3: Preparación y limpieza (Mediana, Winsorización, Z-score y Min-Max)
# ---------------------------------------------------------------------------
def limpiar_y_transformar(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Aplica en orden:
      1) Imputación por mediana en variables con valores nulos.
      2) Capping (winsorización por límites de Tukey IQR) en variables con anomalías.
      3) Estandarización Z-score y escalado Min-Max.
    Devuelve (df_limpio, tabla_comparativa_antes_despues).
    """
    df = df_raw.copy()

    # 1. Imputación por mediana (robusta ante sesgo y outliers)
    medianas_imputacion = {}
    for col in VARS_NUMERICAS:
        if df[col].isna().any():
            med = float(df[col].median())
            medianas_imputacion[col] = med
            df[col] = df[col].fillna(med)

    # 2. Capping / Winsorización basada en regla de Tukey (Q1 - 1.5*IQR, Q3 + 1.5*IQR)
    cols_capping = ["duracion_seg", "tempo_bpm", "retencion_pct"]
    for col in cols_capping:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        lim_inf = q1 - 1.5 * iqr
        lim_sup = q3 + 1.5 * iqr
        df[col] = df[col].clip(lower=lim_inf, upper=lim_sup)

    # 3. Estandarización Z-score y Min-Max
    for col in VARS_NUMERICAS:
        mu = df[col].mean()
        sd = df[col].std(ddof=0)
        df[f"{col}_z"] = (df[col] - mu) / (sd if sd > 0 else 1.0)
        mn, mx = df[col].min(), df[col].max()
        df[f"{col}_minmax"] = (df[col] - mn) / (mx - mn if mx > mn else 1.0)

    # Tabla comparativa Antes vs Después
    filas_comp = []
    for col in ["bailabilidad", "tempo_bpm", "duracion_seg", "retencion_pct"]:
        r_raw = resumen_descriptivo(df_raw, col)
        r_cln = resumen_descriptivo(df, col)
        filas_comp.append({
            "Variable": ETIQUETAS_VARS[col],
            "Nulos (Antes)": r_raw["nulos"],
            "Nulos (Después)": r_cln["nulos"],
            "Media (Antes)": round(r_raw["media"], 2),
            "Media (Después)": round(r_cln["media"], 2),
            "Desv. Est. (Antes)": round(r_raw["desv_std"], 2),
            "Desv. Est. (Después)": round(r_cln["desv_std"], 2),
            "Rango (Antes)": round(r_raw["rango"], 2),
            "Rango (Después)": round(r_cln["rango"], 2),
        })

    return df, pd.DataFrame(filas_comp)


# ---------------------------------------------------------------------------
# U4: Análisis inferencial (Prueba t + IC 95% y Regresión Lineal + Pearson)
# ---------------------------------------------------------------------------
def prueba_t_grupos(df: pd.DataFrame, col: str) -> Dict[str, object]:
    g_ad = df.loc[df["artista"] == "Álvaro Díaz", col].dropna().to_numpy()
    g_tb = df.loc[df["artista"] == "The Beatles", col].dropna().to_numpy()

    # Supuestos: normalidad (Shapiro-Wilk) y homogeneidad de varianzas (Levene)
    _, p_shap_ad = stats.shapiro(g_ad)
    _, p_shap_tb = stats.shapiro(g_tb)
    _, p_levene = stats.levene(g_ad, g_tb)
    varianzas_iguales = p_levene >= 0.05

    t_stat, p_val = stats.ttest_ind(g_ad, g_tb, equal_var=varianzas_iguales)

    n1, n2 = len(g_ad), len(g_tb)
    m1, m2 = float(np.mean(g_ad)), float(np.mean(g_tb))
    v1, v2 = float(np.var(g_ad, ddof=1)), float(np.var(g_tb, ddof=1))
    diff = m1 - m2

    if varianzas_iguales:
        df_gl = n1 + n2 - 2
        sp2 = ((n1 - 1) * v1 + (n2 - 1) * v2) / df_gl
        se = np.sqrt(sp2 * (1 / n1 + 1 / n2))
    else:
        se = np.sqrt(v1 / n1 + v2 / n2)
        num = (v1 / n1 + v2 / n2) ** 2
        den = ((v1 / n1) ** 2) / (n1 - 1) + ((v2 / n2) ** 2) / (n2 - 1)
        df_gl = num / den

    t_crit = float(stats.t.ppf(0.975, df_gl))
    ic_low = float(diff - t_crit * se)
    ic_high = float(diff + t_crit * se)

    # Tamaño de efecto (d de Cohen)
    s_pooled = np.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    cohen_d = float(diff / s_pooled) if s_pooled > 0 else 0.0

    return {
        "variable": col,
        "media_alvaro": m1,
        "media_beatles": m2,
        "diferencia": float(diff),
        "ic_95": (ic_low, ic_high),
        "t_stat": float(t_stat),
        "gl": float(df_gl),
        "p_val": float(p_val),
        "cohen_d": cohen_d,
        "p_shapiro_alvaro": float(p_shap_ad),
        "p_shapiro_beatles": float(p_shap_tb),
        "p_levene": float(p_levene),
        "varianzas_iguales": bool(varianzas_iguales),
    }


def regresion_simple(df: pd.DataFrame, x_col: str, y_col: str) -> Dict[str, object]:
    sub = df[[x_col, y_col]].dropna()
    x = sub[x_col].to_numpy()
    y = sub[y_col].to_numpy()

    res = stats.linregress(x, y)
    r_pearson, p_pearson = stats.pearsonr(x, y)

    y_hat = res.intercept + res.slope * x
    residuos = y - y_hat
    _, p_shap_res = stats.shapiro(residuos)

    # IC 95% de la pendiente
    t_crit = float(stats.t.ppf(0.975, len(x) - 2))
    ic_pend = (
        float(res.slope - t_crit * res.stderr),
        float(res.slope + t_crit * res.stderr),
    )

    return {
        "x_col": x_col,
        "y_col": y_col,
        "n": len(x),
        "pendiente": float(res.slope),
        "intercepto": float(res.intercept),
        "r": float(r_pearson),
        "r2": float(r_pearson ** 2),
        "p_val": float(p_pearson),
        "stderr": float(res.stderr),
        "ic_95_pendiente": ic_pend,
        "p_shapiro_residuos": float(p_shap_res),
        "x": x,
        "y": y,
        "y_hat": y_hat,
        "residuos": residuos,
    }


# ---------------------------------------------------------------------------
# U5: K-Means con K-Means++ y selección de k mediante Coeficiente de Silueta
# ---------------------------------------------------------------------------
def _kmeans_pp(X: np.ndarray, k: int, seed: int = 64, n_init: int = 25, max_iter: int = 200) -> Tuple[np.ndarray, np.ndarray, float]:
    rng = np.random.default_rng(seed)
    n = X.shape[0]
    best_labels, best_centroids, best_inertia = None, None, np.inf

    for _ in range(n_init):
        # Inicialización K-Means++
        centroids = np.empty((k, X.shape[1]), dtype=float)
        idx0 = int(rng.integers(0, n))
        centroids[0] = X[idx0]
        for c in range(1, k):
            d2 = np.min(cdist(X, centroids[:c], metric="sqeuclidean"), axis=1)
            probs = d2 / d2.sum()
            centroids[c] = X[int(rng.choice(n, p=probs))]

        labels = np.zeros(n, dtype=int)
        for _ in range(max_iter):
            dists = cdist(X, centroids, metric="euclidean")
            new_labels = np.argmin(dists, axis=1)
            if np.array_equal(new_labels, labels) and _ > 0:
                break
            labels = new_labels
            for c in range(k):
                pts = X[labels == c]
                if len(pts) > 0:
                    centroids[c] = pts.mean(axis=0)
                else:
                    centroids[c] = X[int(rng.integers(0, n))]

        inertia = float(np.sum((X - centroids[labels]) ** 2))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels.copy()
            best_centroids = centroids.copy()

    return best_labels, best_centroids, best_inertia


def coeficiente_silueta(X: np.ndarray, labels: np.ndarray) -> float:
    dists = cdist(X, X, metric="euclidean")
    n = X.shape[0]
    unique_labels = np.unique(labels)
    if len(unique_labels) < 2:
        return 0.0

    sil_vals = np.zeros(n, dtype=float)
    for i in range(n):
        c_i = labels[i]
        same = labels == c_i
        n_same = int(same.sum())
        if n_same <= 1:
            sil_vals[i] = 0.0
            continue
        a_i = float(dists[i, same].sum() / (n_same - 1))
        b_i = np.inf
        for c_other in unique_labels:
            if c_other == c_i:
                continue
            other = labels == c_other
            b_i = min(b_i, float(dists[i, other].mean()))
        sil_vals[i] = (b_i - a_i) / max(a_i, b_i)

    return float(sil_vals.mean())


def ejecutar_kmeans_silueta(
    df_limpio: pd.DataFrame,
    features_z: List[str] = None,
    k_range: range = range(2, 7),
    k_manual: int = None,
) -> Dict[str, object]:
    if features_z is None:
        features_z = ["energia_z", "bailabilidad_z", "valencia_z", "acusticidad_z"]

    X = df_limpio[features_z].to_numpy()

    evaluaciones = []
    modelos = {}
    for k in k_range:
        labels, centroids, inertia = _kmeans_pp(X, k=k, seed=64)
        sil = coeficiente_silueta(X, labels)
        evaluaciones.append({"k": k, "silueta": sil, "inercia": inertia})
        modelos[k] = (labels, centroids, sil, inertia)

    df_eval = pd.DataFrame(evaluaciones)
    k_opt = int(df_eval.loc[df_eval["silueta"].idxmax(), "k"])
    k_usado = k_manual if k_manual is not None else k_opt

    labels_sel, centroids_sel, sil_sel, inertia_sel = modelos[k_usado]
    df_seg = df_limpio.copy()
    df_seg["cluster"] = labels_sel

    return {
        "df_eval": df_eval,
        "k_optimo": k_opt,
        "k_usado": k_usado,
        "silueta_usada": float(sil_sel),
        "inercia_usada": float(inertia_sel),
        "df_segmentado": df_seg,
        "centroides_z": centroids_sel,
        "features_z": features_z,
    }


def nombrar_clusters(df_seg: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Asigna nombres y recomendaciones de curaduría musical propias del dominio
    a partir de los promedios reales (sin escalar) de cada clúster.
    """
    resumen = (
        df_seg.groupby("cluster")
        .agg(
            canciones=("titulo", "count"),
            pct_beatles=("artista", lambda s: round(100 * (s == "The Beatles").mean(), 1)),
            pct_alvaro=("artista", lambda s: round(100 * (s == "Álvaro Díaz").mean(), 1)),
            energia=("energia", "mean"),
            bailabilidad=("bailabilidad", "mean"),
            valencia=("valencia", "mean"),
            acusticidad=("acusticidad", "mean"),
            retencion=("retencion_pct", "mean"),
        )
        .reset_index()
    )

    nombres = {}
    acciones = {}
    for _, row in resumen.iterrows():
        cid = int(row["cluster"])
        if row["acusticidad"] >= 0.45 and row["energia"] < 0.52:
            nombres[cid] = "Sesión Acústica & Melancolía"
            acciones[cid] = "Programar en bloques nocturnos o de enfoque ('Late Night Vinyl' / 'Sayonara Acústico'); funciona como transición emocional entre eras."
        elif row["bailabilidad"] >= 0.72 and row["valencia"] < 0.56:
            nombres[cid] = "Pulso Urbano Nocturno"
            acciones[cid] = "Ubicar en el clímax de playlists nocturnas y de fiesta ('Perreo & Neon'); evitar mezclar directo con baladas folk para no romper el ritmo."
        elif row["bailabilidad"] >= 0.70 and row["valencia"] >= 0.56:
            nombres[cid] = "Groove Luminoso & Crossover"
            acciones[cid] = "Clúster puente ideal: combina el groove de Álvaro Díaz con el pop rítmico de The Beatles para playlists híbridas de alta retención."
        elif row["energia"] >= 0.68 and row["acusticidad"] < 0.35:
            nombres[cid] = "Clásicos Vibrantes & Guitarra"
            acciones[cid] = "Usar como apertura de bloques energéticos ('Mañana & Carretera'); aporta alta energía con identidad clásica."
        else:
            nombres[cid] = "Exploración & Psicodelia"
            acciones[cid] = "Reservar para curaduría editorial especializada o fans profundos ('Lados B & Estudio'); no sobrecargar listas comerciales por menor retención."

    # Evitar duplicados si k es grande
    vistos = {}
    for cid, nom in list(nombres.items()):
        if nom in vistos.values():
            nombres[cid] = f"{nom} #{cid + 1}"
        vistos[cid] = nombres[cid]

    resumen["Segmento"] = resumen["cluster"].map(nombres)
    resumen["Acción recomendada"] = resumen["cluster"].map(acciones)
    df_out = df_seg.copy()
    df_out["segmento"] = df_out["cluster"].map(nombres)
    df_out["accion"] = df_out["cluster"].map(acciones)
    return df_out, resumen
