# Del dato a la playlist · The Beatles vs Álvaro Díaz

Proyecto integrador final para **INC-2505 Análisis y Exploración de Datos** (Unidades 1 a 6).

## Estructura del proyecto
- `app.py`: tablero en Streamlit. Filtros en la barra lateral que recalculan cifras, gráficas, pruebas y segmentos.
- `estilo.py`: paleta (colores de las portadas de The Beatles) y CSS del tablero.
- `graficas.py`: gráficas interactivas con Altair (ya viene con Streamlit), con información al pasar el cursor.
- `analisis_core.py`: pipeline analítico (U2 descriptiva y Tukey, U3 limpieza, U4 prueba t y regresión, U5 K-Means++ y silueta).
- `generar_dataset.py`: genera `catalogo_beatles_alvaro.csv` (80 canciones, con nulos y anomalías intencionales).
- `.streamlit/config.toml` y `requirements.txt`: configuración para ejecutar y publicar.

## Ejecución local
```bash
cd /home/sanchez/Escritorio/analisisdat_final
/home/sanchez/Escritorio/analisisdat/venv/bin/pip install -r requirements.txt
/home/sanchez/Escritorio/analisisdat/venv/bin/streamlit run app.py
```

## Publicar en Streamlit Community Cloud
1. Sube la carpeta a GitHub (`app.py`, `estilo.py`, `graficas.py`, `analisis_core.py`, `generar_dataset.py`, `catalogo_beatles_alvaro.csv`, `requirements.txt`, `.streamlit/config.toml`).
2. En [share.streamlit.io](https://share.streamlit.io) crea una **New app** con tu repositorio, rama `main` y archivo principal `app.py`.
3. Pulsa **Deploy** y usa el enlace público en la entrega.

## Nota sobre los datos
Los rasgos acústicos y la retención son **simulados** (semilla 64) con fines académicos; no provienen de Spotify ni de oyentes reales.
