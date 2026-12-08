"""Paleta y estilos del tablero.

La paleta sale de las portadas más conocidas de The Beatles:
Abbey Road (azul cielo), Sgt. Pepper's (magenta y amarillo), Revolver (negro),
Rubber Soul (verde oliva), Yellow Submarine / Please Please Me (amarillo),
White Album (blanco) y Let It Be (rojo oscuro).
"""

TB, AD = "The Beatles", "Álvaro Díaz"

TINTA = "#16120F"      # negro de Revolver / Let It Be
PAPEL = "#FFFDF7"      # blanco del White Album
CREMA = "#F4EDDD"      # fondo de papel
C_TB = "#2F7FC1"       # azul Abbey Road
C_AD = "#E0357F"       # magenta Sgt. Pepper's
ROJO = "#E0261F"

# Álbum de The Beatles -> (color de fondo, color de texto)
PORTADAS_TB = {
    "Please Please Me": ("#F2B705", TINTA),
    "A Hard Day's Night": ("#2F6DB5", "#FFFFFF"),
    "Help!": ("#E2552B", "#FFFFFF"),
    "Rubber Soul": ("#7C7A2B", "#FFFFFF"),
    "Revolver": (TINTA, "#FFFFFF"),
    "Sgt. Pepper's": ("#E8458B", "#FFFFFF"),
    "Magical Mystery Tour": ("#6A4FB0", "#FFFFFF"),
    "The Beatles (White Album)": ("#FFFFFF", TINTA),
    "Abbey Road": ("#7FB5E0", TINTA),
    "Let It Be": ("#B3261E", "#FFFFFF"),
}

# Álbumes de Álvaro Díaz en tonos magenta (cronológico)
PORTADAS_AD = {
    "Sencillos & Inicios": ("#F6B8D1", TINTA),
    "San Juan Grand Prix": ("#F08CB5", TINTA),
    "Díaz Antes": ("#E8639A", "#FFFFFF"),
    "Felicilandia": ("#E0357F", "#FFFFFF"),
    "SAYONARA": ("#9C1F5C", "#FFFFFF"),
}

# Colores para los segmentos de K-Means
PALETA_SEG = ["#F2B705", "#E2552B", "#4C8A3D", "#6A4FB0", "#1FA6A0", "#16120F"]

_FRANJA = "".join(
    f'<span style="background:{c}"></span>' for c, _ in PORTADAS_TB.values()
)

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bowlby+One&family=DM+Sans:wght@400;500;700;800&display=swap');

.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp button {{
  font-family: 'DM Sans', 'Trebuchet MS', sans-serif; }}
.stApp {{
  color: {TINTA};
  background-color: {CREMA};
  background-image: radial-gradient(rgba(22,18,15,.07) 1.2px, transparent 1.2px);
  background-size: 18px 18px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1240px; padding-top: 2.2rem; }}

/* ---------- barra lateral ---------- */
section[data-testid="stSidebar"] {{ background: {PAPEL}; border-right: 3px solid {TINTA}; }}
.marca {{ display:flex; align-items:center; gap:.7rem; margin-bottom:.4rem; }}
.marca b {{ display:block; font-family:'Bowlby One',Impact,sans-serif; font-size:1.25rem; line-height:1.1; }}
.marca span {{ font-size:.78rem; color:#6B5E50; }}
.mini-disco {{ width:44px; height:44px; flex:none; border-radius:50%; border:2px solid {TINTA};
  background: radial-gradient(circle, {C_AD} 0 24%, #F2B705 24% 32%, {TINTA} 32% 38%, transparent 38%),
              repeating-radial-gradient(circle, #1d1815 0 2px, #2c2521 2px 4px); }}
.bloque-lateral {{ font-size:.82rem; color:#5E5348; margin:.2rem 0 .6rem; }}

/* ---------- portada (hero) ---------- */
.portada {{ position:relative; overflow:hidden; background:{PAPEL}; border:3px solid {TINTA}; border-radius:18px;
  box-shadow: 8px 8px 0 {TINTA}; margin-bottom:1.1rem; }}
.franja {{ display:flex; height:18px; border-bottom:3px solid {TINTA}; }}
.franja span {{ flex:1; border-right:2px solid {TINTA}; }}
.franja span:last-child {{ border-right:0; }}
.portada-cuerpo {{ padding:1.5rem 2rem 1.7rem; max-width:820px; position:relative; z-index:1; }}
.sello {{ display:inline-block; font-size:.72rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase;
  background:{TINTA}; color:#fff; padding:.3rem .7rem; border-radius:99px; }}
.portada h1 {{ font-family:'Bowlby One',Impact,sans-serif; font-weight:400; font-size:clamp(2.1rem,5vw,3.5rem);
  line-height:1.05; margin:.7rem 0 .2rem; padding:0; color:{TINTA}; }}
.portada h2 {{ font-size:clamp(1.15rem,2.6vw,1.65rem); font-weight:800; margin:0 0 .7rem; padding:0; }}
.portada h2 mark {{ background:none; color:{TINTA}; padding:0 .1em; }}
.portada h2 mark.tb {{ box-shadow: inset 0 -.42em 0 rgba(47,127,193,.40); }}
.portada h2 mark.ad {{ box-shadow: inset 0 -.42em 0 rgba(224,53,127,.38); }}
.portada h2 i {{ font-style:normal; display:inline-block; background:{TINTA}; color:#fff; font-size:.65em;
  border-radius:99px; padding:.05em .6em; margin:0 .25em; vertical-align:middle; }}
.portada p {{ margin:0; font-size:1rem; line-height:1.55; color:#3B3128; }}
.disco {{ position:absolute; right:-46px; top:50%; transform:translateY(-50%); width:250px; height:250px; border-radius:50%;
  border:3px solid {TINTA};
  background: radial-gradient(circle, {C_AD} 0 17%, #F2B705 17% 22%, {TINTA} 22% 25%, transparent 25%),
              repeating-radial-gradient(circle, #1d1815 0 3px, #2c2521 3px 5px); }}
@media (max-width: 860px) {{ .disco {{ display:none; }} }}

.guia {{ background:#FFF4C9; border:2px solid {TINTA}; border-radius:12px; padding:.6rem 1rem; font-size:.9rem; margin:0 0 1rem; }}

/* ---------- tarjetas ---------- */
[class*="st-key-card"] {{ background:{PAPEL}; border:3px solid {TINTA}; border-radius:16px; padding:1.1rem 1.3rem;
  box-shadow: 5px 5px 0 {TINTA}; margin-bottom:.4rem; }}
.card-t {{ font-size:1.18rem; font-weight:800; line-height:1.25; margin:0; }}
.card-s {{ font-size:.84rem; color:#5E5348; margin:.15rem 0 .7rem; }}

.fila {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:1rem; margin:.3rem 0 1.1rem; }}
.kpi {{ background:{PAPEL}; border:3px solid {TINTA}; border-radius:14px; padding:.85rem 1.1rem 1rem; box-shadow:4px 4px 0 {TINTA}; }}
.kpi small {{ display:block; text-transform:uppercase; letter-spacing:.09em; font-weight:800; font-size:.68rem; color:#6B5E50; }}
.kpi b {{ display:block; font-family:'Bowlby One',Impact,sans-serif; font-weight:400; font-size:2.1rem; line-height:1.3; }}
.kpi span {{ font-size:.8rem; color:#4B4036; }}
.kpi.mini b {{ font-size:1.5rem; }}

.paso {{ background:{PAPEL}; border:3px solid {TINTA}; border-radius:14px; padding:.9rem 1rem; font-size:.88rem; box-shadow:4px 4px 0 {TINTA}; }}
.paso h4 {{ margin:0 0 .35rem; padding:0; font-size:1rem; font-weight:800; display:flex; align-items:center; gap:.5rem; }}
.num {{ display:inline-flex; align-items:center; justify-content:center; width:1.7rem; height:1.7rem; flex:none;
  border-radius:50%; border:2px solid {TINTA}; font-size:.85rem; font-weight:800; }}

.lee {{ background:#FFF4C9; border:2px solid {TINTA}; border-radius:12px; padding:.6rem .9rem; font-size:.86rem; margin:.5rem 0; line-height:1.5; }}
.lee::before {{ content:"Cómo leerlo"; display:inline-block; background:{TINTA}; color:#fff; font-size:.66rem; font-weight:800;
  letter-spacing:.1em; text-transform:uppercase; border-radius:99px; padding:.1rem .55rem; margin-right:.5rem; }}
.dato {{ background:#E4F0FA; border:2px solid {TINTA}; border-radius:12px; padding:.6rem .9rem; font-size:.86rem; margin:.5rem 0; line-height:1.5; }}
.lectura {{ background:{TINTA}; color:#fff; border-radius:14px; padding:.9rem 1.2rem; font-size:.95rem; line-height:1.6; margin:0 0 1rem; }}
.lectura b {{ color:#F2B705; }}

.glosario {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:.8rem; }}
.term {{ border:2px solid {TINTA}; border-radius:12px; padding:.7rem .9rem; background:#fff; font-size:.85rem; line-height:1.45; }}
.term b {{ display:block; font-size:1rem; }}
.term em {{ font-style:normal; font-size:.72rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; color:#6B5E50; }}

.chips {{ display:flex; flex-wrap:wrap; gap:.45rem; margin:.2rem 0 .8rem; }}
.chip {{ border:2px solid {TINTA}; border-radius:99px; padding:.25rem .75rem; font-size:.8rem; font-weight:700; }}
.chip small {{ font-weight:500; opacity:.85; margin-left:.3rem; }}
.chips-t {{ font-size:.78rem; font-weight:800; letter-spacing:.09em; text-transform:uppercase; color:#6B5E50; margin-top:.5rem; }}

/* ---------- tablas ---------- */
.tabla {{ overflow:auto; border:2px solid {TINTA}; border-radius:12px; background:#fff; }}
.tabla table {{ width:100%; border-collapse:collapse; font-size:.8rem; }}
.tabla th {{ position:sticky; top:0; background:{TINTA}; color:#fff; text-align:left; padding:.55rem .7rem; white-space:nowrap; }}
.tabla td {{ padding:.45rem .7rem; border-top:1px solid #E4D9C3; vertical-align:top; }}
.tabla tr:hover td {{ background:#FFF4C9; }}

/* ---------- pestañas ---------- */
button[data-baseweb="tab"] {{ background:transparent; border-radius:10px 10px 0 0; padding:.55rem 1.1rem; }}
button[data-baseweb="tab"] p {{ font-weight:800; font-size:.95rem; }}
button[data-baseweb="tab"][aria-selected="true"] {{ background:{TINTA}; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color:#fff; }}
div[data-baseweb="tab-highlight"] {{ background-color:{C_AD}; height:4px; }}
div[data-baseweb="tab-border"] {{ background-color:{TINTA}; height:3px; }}

.pie {{ text-align:center; font-size:.8rem; color:#6B5E50; margin:1.6rem 0 .4rem; }}
</style>
"""

CSS_OSCURO = CSS.replace(
    "</style>",
    """
.stApp, .stApp [data-testid="stAppViewContainer"] {
  color:#F4EDDD;
  background-color:#151923;
  background-image:radial-gradient(rgba(244,237,221,.06) 1.2px, transparent 1.2px);
}
section[data-testid="stSidebar"] {
  background:#1E2430;
  border-right-color:#657085;
}
.stApp p, .stApp li, .stApp label, .stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stMarkdownContainer"], .stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5, .stApp h6 {
  color:#F4EDDD;
}
.marca span, .bloque-lateral, .card-s, .kpi small, .kpi span, .term em,
.chips-t, .pie {
  color:#C3CBD8;
}
.portada, [class*="st-key-card"], .kpi, .paso, .term, .tabla {
  background:#252C38;
  border-color:#657085;
  color:#F4EDDD;
}
.portada h1, .portada h2, .portada h2 mark, .portada p,
.card-t, .card-s, .kpi b, .kpi small, .kpi span,
.paso h4, .term b, .tabla td {
  color:#F4EDDD;
}
.guia, .lee, .dato {
  background:#303949;
  border-color:#657085;
  color:#F4EDDD;
}
.lee::before {
  background:#E0357F;
}
.lectura {
  background:#252C38;
  border:1px solid #657085;
  color:#F4EDDD;
}
.tabla {
  background:#252C38;
}
.tabla th {
  background:#171C25;
  color:#FFFFFF;
}
.tabla td {
  border-top-color:#465164;
}
.tabla tr:hover td {
  background:#303949;
}
button[data-baseweb="tab"] p {
  color:#F4EDDD;
}
button[data-baseweb="tab"][aria-selected="true"] {
  background:#303949;
}
div[data-baseweb="tab-border"] {
  background-color:#657085;
}
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div {
  background-color:#252C38;
  color:#F4EDDD;
}
div[data-testid="stVegaLiteChart"] {
  background:#FFFDF7;
  border-radius:12px;
}
</style>""",
)

HERO = f"""
<div class="portada">
  <div class="franja">{_FRANJA}</div>
  <div class="portada-cuerpo">
    <span class="sello">Estudio 64 · Análisis de datos musicales</span>
    <h1>Del dato a la playlist</h1>
    <h2><mark class="tb">The Beatles</mark><i>vs</i><mark class="ad">Álvaro Díaz</mark></h2>
    <p>¿Qué rasgos del sonido separan a dos épocas icónicas de la música y dónde se parecen lo suficiente
    para convivir en una misma playlist? Lo respondemos con 80 canciones: 40 de The Beatles (1963–1970)
    y 40 de Álvaro Díaz (2016–2024).</p>
  </div>
  <div class="disco"></div>
</div>
"""
