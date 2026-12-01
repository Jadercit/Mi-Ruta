import base64
import re
import folium
from folium.plugins import PolyLineTextPath
from geopy.geocoders import Nominatim
import requests
import streamlit as st
from streamlit_folium import st_folium
from streamlit_js_eval import get_geolocation


# ==============================================================================
# UTILIDADES, IDENTIDAD VECTORIAL Y ESTADO INICIAL
# ==============================================================================
ICONO_MARCA_SVG = """
<svg width="44" height="44" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#091322"/>
      <stop offset="100%" stop-color="#13263E"/>
    </linearGradient>
    <filter id="glowCyan" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="1.6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <rect x="2" y="2" width="60" height="60" rx="15" fill="url(#bgGrad)" stroke="#38BDF8" stroke-width="2"/>
  <path d="M12 18H22M42 46H52" stroke="#1E3A5F" stroke-width="1.2" stroke-linecap="round"/>
  <!-- Trazo futurista de ruta -->
  <path d="M18 46C34 46 44 41 44 34C44 28 24 29 24 23C24 18 35 17 45 17"
        stroke="#38BDF8" stroke-width="2.6" stroke-linecap="round" filter="url(#glowCyan)"/>
  <path d="M22 42C32 42 39 39 39 34" stroke="#F43F5E" stroke-width="1.8" stroke-dasharray="3 3" stroke-linecap="round"/>
  <!-- Flechas direccionales -->
  <polyline points="28,43 32,45 28,47" fill="none" stroke="#7DD3FC" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <polyline points="35,28 39,30 35,32" fill="none" stroke="#FB7185" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <!-- Pin origen cian -->
  <ellipse cx="18" cy="48" rx="6" ry="2.2" stroke="#38BDF8" stroke-width="1.3"/>
  <path d="M18 28C13.6 28 10 31.5 10 35.8C10 41.2 18 47.5 18 47.5C18 47.5 26 41.2 26 35.8C26 31.5 22.4 28 18 28Z"
        fill="#0F172A" stroke="#38BDF8" stroke-width="2.2"/>
  <circle cx="18" cy="35.5" r="3.2" fill="#38BDF8"/>
  <!-- Pin destino neón coral/rojo -->
  <ellipse cx="46" cy="24" rx="5.5" ry="2" stroke="#F43F5E" stroke-width="1.3"/>
  <path d="M46 7C42.1 7 39 10.1 39 13.9C39 18.7 46 24 46 24C46 24 53 18.7 53 13.9C53 10.1 49.9 7 46 7Z"
        fill="#1E1B2E" stroke="#F43F5E" stroke-width="2.2"/>
  <circle cx="46" cy="13.8" r="2.8" fill="#FB7185"/>
</svg>
"""

FAVICON_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(ICONO_MARCA_SVG.strip().encode("utf-8")).decode("utf-8")
)

st.set_page_config(
    page_title="Mi Ruta · Smart Logistics",
    page_icon=FAVICON_DATA_URI,
    layout="centered",
    initial_sidebar_state="collapsed",
)


def limpiar_direccion_co(dir_texto: str) -> str:
    """Normaliza abreviaturas comunes en Colombia para mejorar la búsqueda en Nominatim."""
    limpia = re.sub(r"\s+", " ", dir_texto.strip()).replace("#", " ")
    reemplazos = {
        r"\bcra\.?\b": "Carrera",
        r"\bkr\.?\b": "Carrera",
        r"\bcl\.?\b": "Calle",
        r"\bcll\.?\b": "Calle",
        r"\bav\.?\b": "Avenida",
        r"\bdg\.?\b": "Diagonal",
        r"\btv\.?\b": "Transversal",
    }
    for patron, cambio in reemplazos.items():
        limpia = re.sub(patron, cambio, limpia, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", limpia).strip()


@st.cache_data(show_spinner=False, ttl=3600)
def geocodificar_direccion(direccion: str, ciudad: str):
    """Busca coordenadas usando Nominatim con respaldo de dirección normalizada."""
    geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v7", timeout=10)
    candidatas = [
        f"{direccion.strip()}, {ciudad.strip()}",
        f"{limpiar_direccion_co(direccion)}, {ciudad.strip()}",
    ]
    vistas = set()
    for consulta in candidatas:
        if consulta in vistas:
            continue
        vistas.add(consulta)
        try:
            ubicacion = geolocator.geocode(consulta)
            if ubicacion:
                return ubicacion.latitude, ubicacion.longitude
        except Exception:
            continue
    return None, None


def obtener_trazo_calles(puntos_lat_lon: list):
    """Consulta OSRM /route para obtener geometría real por calles, distancia (km) y duración (min)."""
    if len(puntos_lat_lon) < 2:
        return puntos_lat_lon, None, None

    coords = ";".join(f"{lon},{lat}" for lat, lon in puntos_lat_lon)
    host_osrm = "router.project-osrm.org"
    url = (
        f"http://{host_osrm}/route/v1/driving/{coords}"
        "?overview=full&geometries=geojson"
    )
    try:
        resp = requests.get(url, timeout=10).json()
        if resp.get("code") == "Ok" and resp.get("routes"):
            ruta = resp["routes"][0]
            geom = ruta["geometry"]["coordinates"]
            trazo_lat_lon = [[lat, lon] for lon, lat in geom]
            km = round(ruta["distance"] / 1000, 1)
            minutos = max(1, round(ruta["duration"] / 60))
            return trazo_lat_lon, km, minutos
    except Exception:
        pass

    return puntos_lat_lon, None, None


def optimizar_orden_osrm(inicio_lat_lon, paradas_pendientes: list):
    """Optimiza el orden de paradas pendientes desde un punto de inicio usando OSRM /trip."""
    if len(paradas_pendientes) < 2:
        return (
            paradas_pendientes,
            False,
            "Se necesitan al menos 2 paradas pendientes.",
        )

    puntos_calc = []
    tiene_inicio = inicio_lat_lon is not None
    if tiene_inicio:
        puntos_calc.append(f"{inicio_lat_lon[1]},{inicio_lat_lon[0]}")
    for p in paradas_pendientes:
        puntos_calc.append(f"{p['lon']},{p['lat']}")

    coords = ";".join(puntos_calc)
    host_osrm = "router.project-osrm.org"
    url = (
        f"http://{host_osrm}/trip/v1/driving/{coords}"
        "?source=first&roundtrip=false"
    )
    try:
        respuesta = requests.get(url, timeout=10).json()
        if respuesta.get("code") == "Ok":
            waypoints = respuesta["waypoints"]
            wp_paradas = waypoints[1:] if tiene_inicio else waypoints
            orden_nuevo = sorted(
                range(len(wp_paradas)),
                key=lambda i: wp_paradas[i]["waypoint_index"],
            )
            reordenadas = [paradas_pendientes[i] for i in orden_nuevo]
            return reordenadas, True, "¡Ruta optimizada en paradas pendientes!"
        return (
            paradas_pendientes,
            False,
            "No se pudo optimizar ahora. Intenta de nuevo.",
        )
    except Exception:
        return (
            paradas_pendientes,
            False,
            "Error de conexión con el servidor de rutas.",
        )


if "paradas" not in st.session_state:
    st.session_state.paradas = []
if "origen" not in st.session_state:
    st.session_state.origen = None


# ==============================================================================
# SECCIÓN 1: IMAGEN VISUAL (ESTILOS FUTURISTAS, ENCABEZADO Y PUNTO DE PARTIDA)
# ==============================================================================
st.markdown(
    """
<style>
    .stApp {
        background-color: #0B1320 !important;
        background-image:
            radial-gradient(circle at 15% 15%, rgba(56, 189, 248, 0.08) 0%, transparent 45%),
            radial-gradient(circle at 85% 85%, rgba(244, 63, 94, 0.07) 0%, transparent 45%);
        color: #F8FAFC !important;
    }
    .block-container {
        padding-top: 0.65rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        max-width: 520px;
    }
    header[data-testid="stHeader"] { display: none; }

    /* Encabezado futurista con trazos */
    .brand-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        padding: 12px 16px;
        border-radius: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
        border: 1.5px solid #38BDF8;
        box-shadow: 0 0 18px rgba(56, 189, 248, 0.22), inset 0 0 12px rgba(56, 189, 248, 0.08);
        position: relative;
        overflow: hidden;
    }
    .brand-header::after {
        content: "";
        position: absolute;
        bottom: 0;
        left: 14px;
        right: 14px;
        height: 2px;
        background: linear-gradient(90deg, #38BDF8 0%, #F43F5E 50%, #38BDF8 100%);
        opacity: 0.85;
    }
    .brand-left { display: flex; align-items: center; gap: 12px; }
    .brand-title {
        color: #FFFFFF;
        font-size: 1.25rem;
        font-weight: 800;
        letter-spacing: 0.8px;
        margin: 0;
        text-shadow: 0 0 10px rgba(56, 189, 248, 0.35);
    }
    .brand-sub {
        color: #38BDF8;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        display: block;
    }
    .status-chip {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.16), rgba(244, 63, 94, 0.14));
        color: #7DD3FC;
        border: 1px solid #38BDF8;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 800;
        box-shadow: 0 0 10px rgba(56, 189, 248, 0.18);
    }

    /* Títulos y estados GPS */
    .section-kicker {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #38BDF8;
        font-weight: 800;
        font-size: 0.84rem;
        letter-spacing: 0.8px;
        margin-bottom: 4px;
    }
    .gps-status-on {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #10B981;
        font-size: 0.84rem;
        font-weight: 800;
        text-shadow: 0 0 8px rgba(16, 185, 129, 0.35);
    }
    .gps-status-off {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #EF4444;
        font-size: 0.84rem;
        font-weight: 800;
        text-shadow: 0 0 8px rgba(239, 68, 68, 0.35);
    }

    /* Barra de métricas */
    .metrics-bar {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #E2E8F0;
        border: 1.5px solid #38BDF8;
        border-radius: 14px;
        padding: 10px 14px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-around;
        font-size: 0.85rem;
        font-weight: 700;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.16);
    }
    .metrics-bar span b { color: #38BDF8; }

    /* Contenedores y formularios con trazos neón */
    [data-testid="stForm"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%) !important;
        border: 1.5px solid #38BDF8 !important;
        border-radius: 18px !important;
        padding: 14px !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.15) !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%) !important;
        border: 1.5px solid #38BDF8 !important;
        border-radius: 16px !important;
        color: #F8FAFC !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.12) !important;
    }
    .stTextInput input {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        border: 1.5px solid #38BDF8 !important;
        border-radius: 12px !important;
    }
    .stTextInput input::placeholder { color: #64748B !important; opacity: 1 !important; }
    .stRadio label p { color: #E2E8F0 !important; font-weight: 600 !important; }

    .stButton > button, .stLinkButton > a {
        border-radius: 12px !important;
        font-weight: 700 !important;
        height: 44px !important;
    }
    button[kind="primary"], [data-testid="stFormSubmitButton"] button {
        background: linear-gradient(90deg, #0284C7 0%, #38BDF8 65%, #F43F5E 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.3) !important;
    }

    /* Estado vacío con trazos */
    .futuristic-empty {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
        border: 1.5px solid #38BDF8;
        border-radius: 18px;
        padding: 20px 16px;
        text-align: center;
        margin-top: 10px;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.15);
    }
    .futuristic-empty p { color: #CBD5E1; font-size: 0.9rem; margin-top: 10px; margin-bottom: 0; }
    .futuristic-empty strong { color: #38BDF8; }

    /* Nodos de parada */
    .node-badge {
        display: inline-flex; align-items: center; justify-content: center;
        background: #091322; color: #38BDF8; border: 1.5px solid #38BDF8;
        box-shadow: 0 0 8px rgba(56, 189, 248, 0.35);
        width: 26px; height: 26px; border-radius: 8px; font-size: 0.82rem; font-weight: 800; margin-right: 8px;
    }
    .node-done {
        display: inline-flex; align-items: center; justify-content: center;
        background: #10B981; color: #FFFFFF;
        width: 26px; height: 26px; border-radius: 8px; font-size: 0.82rem; font-weight: 800; margin-right: 8px;
    }
</style>
""",
    unsafe_allow_html=True,
)

total = len(st.session_state.paradas)
completadas = sum(1 for p in st.session_state.paradas if p["entregado"])

st.markdown(
    f"""
<div class="brand-header">
    <div class="brand-left">
        {ICONO_MARCA_SVG}
        <div>
            <div class="brand-title">MI RUTA</div>
            <span class="brand-sub">Smart Logistics</span>
        </div>
    </div>
    <div class="status-chip">{completadas} / {total} ENTREGAS</div>
</div>
""",
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown(
        """
        <div class="section-kicker">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="9" stroke="#38BDF8" stroke-width="2"/>
                <circle cx="12" cy="12" r="3.5" fill="#38BDF8"/>
                <path d="M12 1V4M12 20V23M1 12H4M20 12H23" stroke="#F43F5E" stroke-width="2" stroke-linecap="round"/>
            </svg>
            <span>PUNTO DE PARTIDA</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    modo_inicio = st.radio(
        "Modo inicio",
        ["📍 Mi ubicación actual", "🏠 Iniciar desde otra dirección"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if modo_inicio == "📍 Mi ubicación actual":
        loc = get_geolocation(component_key="gps_usuario")
        if loc and "coords" in loc:
            st.session_state.origen = {
                "direccion": "Mi ubicación actual",
                "lat": loc["coords"]["latitude"],
                "lon": loc["coords"]["longitude"],
            }
            st.markdown(
                "<span class='gps-status-on'>● GPS conectado</span>",
                unsafe_allow_html=True,
            )
        else:
            st.session_state.origen = None
            st.markdown(
                "<span class='gps-status-off'>● GPS desconectado</span>",
                unsafe_allow_html=True,
            )
    else:
        col_o1, col_o2 = st.columns([2, 1])
        with col_o1:
            dir_salida = st.text_input(
                "Salida",
                placeholder="Ej: Calle 13 # 68-10, Bogotá",
                label_visibility="collapsed",
                key="input_salida",
            )
        with col_o2:
            if st.button("Fijar inicio", use_container_width=True):
                if dir_salida:
                    with st.spinner("Ubicando salida..."):
                        lat_o, lon_o = geocodificar_direccion(
                            dir_salida, "Colombia"
                        )
                    if lat_o is not None and lon_o is not None:
                        st.session_state.origen = {
                            "direccion": dir_salida,
                            "lat": lat_o,
                            "lon": lon_o,
                        }
                        st.rerun()
                    else:
                        st.error("No ubiqué esa dirección de salida.")
        if st.session_state.origen:
            st.markdown(
                f"<span style='color:#38BDF8; font-size:0.82rem;'>📍 Salida fijada: <b>{st.session_state.origen['direccion']}</b></span>",
                unsafe_allow_html=True,
            )


# ==============================================================================
# SECCIÓN 2: TODO LO RELACIONADO CON EL MAPA
# ==============================================================================
centro = [4.6533, -74.0836]
zoom = 11

if st.session_state.origen is not None:
    centro = [st.session_state.origen["lat"], st.session_state.origen["lon"]]
    zoom = 13
elif len(st.session_state.paradas) > 0:
    centro = [
        st.session_state.paradas[0]["lat"],
        st.session_state.paradas[0]["lon"],
    ]
    zoom = 12

mapa = folium.Map(
    location=centro,
    zoom_start=zoom,
    tiles="OpenStreetMap",
    zoom_control=False,
)

puntos_clave = []
if st.session_state.origen is not None:
    orig = st.session_state.origen
    # Marcador GPS moderno-futurista en lugar de bandera
    icon_gps_moderno = """
    <div style="position:relative;width:38px;height:38px;display:flex;align-items:center;justify-content:center;">
        <svg width="38" height="38" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="20" cy="20" r="17" fill="#0F172A" fill-opacity="0.92" stroke="#38BDF8" stroke-width="2.2"/>
            <circle cx="20" cy="20" r="11" stroke="#F43F5E" stroke-width="1.6" stroke-dasharray="4 3"/>
            <circle cx="20" cy="20" r="4.5" fill="#38BDF8"/>
            <path d="M20 3V8M20 32V37M3 20H8M32 20H37" stroke="#7DD3FC" stroke-width="2" stroke-linecap="round"/>
        </svg>
    </div>
    """
    folium.Marker(
        [orig["lat"], orig["lon"]],
        popup=f"<b>INICIO:</b> {orig['direccion']}",
        icon=folium.DivIcon(
            html=icon_gps_moderno, icon_size=(38, 38), icon_anchor=(19, 19)
        ),
    ).add_to(mapa)
    puntos_clave.append([orig["lat"], orig["lon"]])

for i, p in enumerate(st.session_state.paradas):
    borde = "#10B981" if p["entregado"] else "#38BDF8"
    acento = "#10B981" if p["entregado"] else "#F43F5E"
    fondo = "#064E3B" if p["entregado"] else "#0F172A"
    icon_html = (
        f'<div style="background-color:{fondo};color:{borde};border:2px solid {borde};'
        f'border-bottom:2.5px solid {acento};border-radius:9px;width:28px;height:28px;'
        f'display:flex;align-items:center;justify-content:center;font-weight:800;'
        f'font-size:13px;box-shadow:0 0 10px rgba(56,189,248,0.45);">{i+1}</div>'
    )
    folium.Marker(
        [p["lat"], p["lon"]],
        popup=f"<b>{i+1}. {p['direccion']}</b><br>{p['nota']}",
        icon=folium.DivIcon(
            html=icon_html, icon_size=(28, 28), icon_anchor=(14, 14)
        ),
    ).add_to(mapa)
    puntos_clave.append([p["lat"], p["lon"]])

trazo_calles, km_total, min_total = obtener_trazo_calles(puntos_clave)
if len(trazo_calles) >= 2:
    # Halo luminoso + línea principal + flechas direccionales futuristas
    folium.PolyLine(
        trazo_calles, color="#38BDF8", weight=7, opacity=0.28
    ).add_to(mapa)
    linea_ruta = folium.PolyLine(
        trazo_calles, color="#0284C7", weight=4, opacity=0.95
    ).add_to(mapa)
    PolyLineTextPath(
        linea_ruta,
        "  ➤  ",
        repeat=True,
        offset=6,
        attributes={
            "fill": "#F43F5E",
            "font-weight": "bold",
            "font-size": "13",
        },
    ).add_to(mapa)

if km_total is not None and min_total is not None:
    st.markdown(
        f"""
        <div class="metrics-bar">
            <span>📏 Distancia: <b>{km_total} km</b></span>
            <span>⏱️ Tiempo est.: <b>{min_total} min</b></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

st_folium(mapa, height=270, use_container_width=True, returned_objects=[])


# ==============================================================================
# SECCIÓN 3: CASILLAS DE DIRECCIONES Y OPTIMIZACIÓN DE RUTAS
# ==============================================================================
with st.form("agregar_parada", clear_on_submit=True):
    col_dir, col_nota = st.columns([1.45, 1])
    with col_dir:
        direccion = st.text_input(
            "Dirección",
            placeholder="🔍 Dirección (ej: Calle 80 # 15-20)",
            label_visibility="collapsed",
        )
    with col_nota:
        nota = st.text_input(
            "Nota",
            placeholder="📦 Nota del paquete",
            label_visibility="collapsed",
        )

    col_ciu, col_btn = st.columns([1, 1.3])
    with col_ciu:
        ciudad = st.text_input(
            "Ciudad", value="Bogotá, Colombia", label_visibility="collapsed"
        )
    with col_btn:
        agregar = st.form_submit_button(
            "➕ Agregar parada", type="primary", use_container_width=True
        )

    if agregar and direccion:
        with st.spinner("Localizando coordenada..."):
            lat, lon = geocodificar_direccion(direccion, ciudad)
            if lat is not None and lon is not None:
                st.session_state.paradas.append({
                    "direccion": direccion.strip(),
                    "nota": nota.strip(),
                    "lat": lat,
                    "lon": lon,
                    "entregado": False,
                })
                st.rerun()
            else:
                st.error(
                    "No encontré esa dirección. Prueba con el barrio o un"
                    " punto de referencia cercano."
                )

if not st.session_state.paradas:
    st.markdown(
        """
    <div class="futuristic-empty">
        <svg width="190" height="86" viewBox="0 0 220 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <line x1="20" y1="22" x2="200" y2="22" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>
            <line x1="20" y1="52" x2="200" y2="52" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>
            <line x1="20" y1="82" x2="200" y2="82" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>
            <path d="M 28 80 C 72 80, 62 48, 110 48 C 158 48, 148 20, 192 20" stroke="#38BDF8" stroke-width="4" stroke-linecap="round"/>
            <path d="M 65 68 C 85 56, 95 48, 125 48" stroke="#F43F5E" stroke-width="2.2" stroke-dasharray="4 4" stroke-linecap="round"/>
            <polyline points="82,53 90,51 86,59" fill="none" stroke="#FB7185" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
            <rect x="20" y="72" width="14" height="14" rx="4" fill="#0F172A" stroke="#38BDF8" stroke-width="2.5"/>
            <rect x="103" y="41" width="14" height="14" rx="4" fill="#0F172A" stroke="#F43F5E" stroke-width="2.5"/>
            <polygon points="194,10 204,24 194,21 184,24" fill="#38BDF8"/>
        </svg>
        <p><strong>Sistema de ruta listo</strong><br>Ingresa tus primeras paradas arriba para trazar el recorrido desde tu punto de partida.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )
else:
    pendientes = [p for p in st.session_state.paradas if not p["entregado"]]
    if len(pendientes) >= 2:
        col_opt, col_limp = st.columns([1.6, 1])
        with col_opt:
            if st.button(
                "⚡ OPTIMIZAR MI RUTA", type="primary", use_container_width=True
            ):
                entregadas = [
                    p for p in st.session_state.paradas if p["entregado"]
                ]
                if entregadas:
                    ultima = entregadas[-1]
                    punto_inicio = (ultima["lat"], ultima["lon"])
                elif st.session_state.origen is not None:
                    punto_inicio = (
                        st.session_state.origen["lat"],
                        st.session_state.origen["lon"],
                    )
                else:
                    punto_inicio = None

                with st.spinner("Calculando mejor orden..."):
                    pendientes_opt, ok, msg = optimizar_orden_osrm(
                        punto_inicio, pendientes
                    )
                if ok:
                    st.session_state.paradas = entregadas + pendientes_opt
                    st.toast(msg, icon="⚡")
                    st.rerun()
                else:
                    st.warning(msg)
        with col_limp:
            if st.button("🗑️ Limpiar", use_container_width=True):
                st.session_state.paradas = []
                st.rerun()
    else:
        if st.button("🗑️ Limpiar todo", use_container_width=True):
            st.session_state.paradas = []
            st.rerun()

    for i, p in enumerate(st.session_state.paradas):
        with st.container(border=True):
            if p["entregado"]:
                st.markdown(
                    f"<span class='node-done'>✓</span> <s"
                    f" style='color:#94A3B8;'>{p['direccion']}</s>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<span class='node-badge'>{i+1}</span> <b"
                    f" style='color:#FFFFFF;'>{p['direccion']}</b>",
                    unsafe_allow_html=True,
                )
            if p["nota"]:
                st.markdown(
                    "<span style='color:#CBD5E1; font-size:0.85rem;'>📦"
                    f" {p['nota']}</span>",
                    unsafe_allow_html=True,
                )

            waze_host = "waze.com"
            waze_url = (
                f"https://{waze_host}/ul?ll={p['lat']},{p['lon']}&navigate=yes"
            )
            c_ir, c_ok, c_del = st.columns([1.4, 1, 1])
            with c_ir:
                st.link_button("🚗 Ir", waze_url, use_container_width=True)
            with c_ok:
                texto_btn = "↩️" if p["entregado"] else "✅"
                if st.button(texto_btn, key=f"btn_{i}", use_container_width=True):
                    st.session_state.paradas[i]["entregado"] = not p[
                        "entregado"
                    ]
                    st.rerun()
            with c_del:
                if st.button("🗑️", key=f"del_{i}", use_container_width=True):
                    st.session_state.paradas.pop(i)
                    st.rerun()
