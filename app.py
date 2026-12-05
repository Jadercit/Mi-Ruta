import base64
import datetime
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
ICONO_MARCA_SVG = '<svg width="42" height="42" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="2" y="2" width="60" height="60" rx="15" fill="#080E26" stroke="#C084FC" stroke-width="2"/><path d="M18 46C34 46 44 41 44 34C44 28 24 29 24 23C24 18 35 17 45 17" stroke="#A855F7" stroke-width="2.6" stroke-linecap="round"/><polyline points="28,43 32,45 28,47" fill="none" stroke="#E9D5FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><polyline points="35,28 39,30 35,32" fill="none" stroke="#60A5FA" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="18" cy="48" rx="5.5" ry="2" stroke="#60A5FA" stroke-width="1.3"/><path d="M18 28C13.6 28 10 31.5 10 35.8C10 41.2 18 47.5 18 47.5C18 47.5 26 41.2 26 35.8C26 31.5 22.4 28 18 28Z" fill="#0E173B" stroke="#C084FC" stroke-width="2.2"/><circle cx="18" cy="35.5" r="3" fill="#E9D5FF"/><ellipse cx="46" cy="24" rx="5.5" ry="2" stroke="#60A5FA" stroke-width="1.3"/><path d="M46 7C42.1 7 39 10.1 39 13.9C39 18.7 46 24 46 24C46 24 53 18.7 53 13.9C53 10.1 49.9 7 46 7Z" fill="#0E173B" stroke="#60A5FA" stroke-width="2.2"/><circle cx="46" cy="13.8" r="2.8" fill="#E9D5FF"/></svg>'

PIN_AZUL_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z" fill="#0D1638" stroke="#C084FC" stroke-width="2"/><circle cx="12" cy="9" r="3" fill="#E9D5FF"/></svg>'

LUPA_FUTURISTA_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="10.5" cy="10.5" r="6.5" stroke="#C084FC" stroke-width="2"/><circle cx="10.5" cy="10.5" r="2.2" fill="#A855F7" fill-opacity="0.38"/><line x1="15.5" y1="15.5" x2="21" y2="21" stroke="#E9D5FF" stroke-width="2.2" stroke-linecap="round"/><path d="M7.5 8.5C8.2 7.4 9.3 6.8 10.6 6.8" stroke="#FFFFFF" stroke-width="1.4" stroke-linecap="round"/></svg>'

OBS_FUTURISTA_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="3.5" y="3.5" width="17" height="17" rx="5" fill="#080E26" stroke="#818CF8" stroke-width="1.8"/><line x1="7.5" y1="9" x2="16.5" y2="9" stroke="#E9D5FF" stroke-width="1.6" stroke-linecap="round"/><line x1="7.5" y1="12.5" x2="14" y2="12.5" stroke="#C084FC" stroke-width="1.6" stroke-linecap="round"/><circle cx="16.8" cy="15.8" r="1.6" fill="#C084FC"/></svg>'

DISTANCIA_RUTA_SVG = '<svg width="20" height="18" viewBox="0 0 24 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="5.2" cy="16.5" r="3" fill="#080E26" stroke="#60A5FA" stroke-width="1.8"/><circle cx="5.2" cy="16.5" r="1.1" fill="#E9D5FF"/><path d="M7.8 15.2C11.5 13.5 8.5 8.2 14.5 6.2" stroke="#C084FC" stroke-width="1.8" stroke-linecap="round"/><polyline points="11.5,14.8 13.3,14.2 12.4,15.9" fill="none" stroke="#E9D5FF" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M18.8 2C16.6 2 14.8 3.8 14.8 6C14.8 8.8 18.8 12.2 18.8 12.2C18.8 12.2 22.8 8.8 22.8 6C22.8 3.8 21 2 18.8 2Z" fill="#2B0A14" stroke="#FB7185" stroke-width="1.7"/><circle cx="18.8" cy="6" r="1.5" fill="#FB7185"/></svg>'

TIEMPO_RUTA_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="13" r="8" fill="#080E26" stroke="#C084FC" stroke-width="1.9"/><path d="M10 3H14" stroke="#E9D5FF" stroke-width="2" stroke-linecap="round"/><path d="M12 3V5" stroke="#60A5FA" stroke-width="1.8" stroke-linecap="round"/><path d="M12 13L15.4 9.8" stroke="#E9D5FF" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="13" r="1.5" fill="#C084FC"/><path d="M6.2 7.2L7.8 8.8" stroke="#60A5FA" stroke-width="1.7" stroke-linecap="round"/></svg>'

CARRO_FUTURISTA_SVG = '<svg width="22" height="15" viewBox="0 0 28 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M3 12.5L5.2 8.2C5.8 7.1 6.9 6.5 8.1 6.5H16.5C18.3 6.5 19.8 7.4 21 8.8L25.2 10.5C25.8 10.8 26.2 11.4 26.2 12.1V13.5C26.2 14.3 25.5 15 24.7 15H22.5M12.5 15H15.5M5.5 15H3.5C2.7 15 2 14.3 2 13.5C2 12.9 2.4 12.5 3 12.5Z" stroke="#E9D5FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M7.5 8.8H16.2L18.6 10.5H6.6L7.5 8.8Z" fill="#A855F7" fill-opacity="0.32" stroke="#C084FC" stroke-width="1.1" stroke-linejoin="round"/><circle cx="8.8" cy="15" r="2.4" fill="#080E26" stroke="#C084FC" stroke-width="1.7"/><circle cx="19.2" cy="15" r="2.4" fill="#080E26" stroke="#C084FC" stroke-width="1.7"/><circle cx="25.2" cy="11.5" r="1.1" fill="#FFFFFF"/></svg>'

CARRO_FUTURISTA_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(CARRO_FUTURISTA_SVG.encode("utf-8")).decode("utf-8")
)

SEPARADOR_FUTURISTA_HTML = '<div class="futuristic-divider"><svg width="100%" height="12" viewBox="0 0 500 12" preserveAspectRatio="none" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="op3Main" x1="0" y1="6" x2="500" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#3B82F6" stop-opacity="0"/><stop offset="18%" stop-color="#60A5FA" stop-opacity="0.5"/><stop offset="50%" stop-color="#E9D5FF" stop-opacity="1"/><stop offset="82%" stop-color="#C084FC" stop-opacity="0.55"/><stop offset="100%" stop-color="#9333EA" stop-opacity="0"/></linearGradient><linearGradient id="op3Glow" x1="100" y1="6" x2="400" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#2563EB" stop-opacity="0"/><stop offset="50%" stop-color="#A855F7" stop-opacity="0.38"/><stop offset="100%" stop-color="#2563EB" stop-opacity="0"/></linearGradient></defs><line x1="120" y1="6" x2="380" y2="6" stroke="url(#op3Glow)" stroke-width="6" stroke-linecap="round"/><path d="M110 6C155 3.5 185 8.5 250 6C315 3.5 345 8.5 390 6" stroke="#C084FC" stroke-width="0.9" stroke-opacity="0.6" fill="none"/><line x1="65" y1="6" x2="435" y2="6" stroke="url(#op3Main)" stroke-width="1.6" stroke-linecap="round"/><line x1="78" y1="6" x2="96" y2="6" stroke="#E9D5FF" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/><line x1="404" y1="6" x2="422" y2="6" stroke="#E9D5FF" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/></svg></div>'

FAVICON_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(ICONO_MARCA_SVG.encode("utf-8")).decode("utf-8")
)

st.set_page_config(
    page_title="Mi Ruta · Smart Logistics",
    page_icon=FAVICON_DATA_URI,
    layout="centered",
    initial_sidebar_state="collapsed",
)


def limpiar_direccion_co(dir_texto: str) -> str:
    """Normaliza abreviaturas comunes en Colombia para mejorar la búsqueda."""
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


def construir_cruce_co(dir_limpia: str) -> str:
    """Convierte 'Carrera 29 79-40' en 'Carrera 29 & Calle 79' cuando aplica."""
    return re.sub(
        r"^(Calle|Carrera|Avenida|Diagonal|Transversal)\s+(\d+[A-Za-z]?)\s+(\d+[A-Za-z]?)(?:-\d+)?",
        lambda m: (
            f"{m.group(1)} {m.group(2)} & "
            f"{'Carrera' if m.group(1).lower() in ['calle', 'diagonal'] else 'Calle'} {m.group(3)}"
        ),
        dir_limpia,
        flags=re.IGNORECASE,
    )


@st.cache_data(show_spinner=False, ttl=60)
def geocodificar_direccion(direccion: str, ciudad: str):
    """Busca coordenadas en Colombia priorizando Nominatim y respaldo en Photon."""
    limpia = limpiar_direccion_co(direccion)
    ciudad_limpia = (
        ciudad.strip() if ciudad and ciudad.strip() else "Bogotá, Colombia"
    )
    if "colombia" not in ciudad_limpia.lower():
        ciudad_limpia = f"{ciudad_limpia}, Colombia"

    geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v15", timeout=10)
    cruce = construir_cruce_co(limpia)

    candidatas = [
        f"{limpia}, {ciudad_limpia}",
        f"{direccion.strip()}, {ciudad_limpia}",
        f"{cruce}, {ciudad_limpia}",
    ]
    vistas = set()
    for q in candidatas:
        if q in vistas:
            continue
        vistas.add(q)
        try:
            ubicacion = geolocator.geocode(q, country_codes="co")
            if ubicacion:
                return ubicacion.latitude, ubicacion.longitude
        except Exception:
            continue

    try:
        resp = requests.get(
            "https://photon.komoot.io/api/",
            params={
                "q": f"{cruce}, {ciudad_limpia}",
                "lat": 4.6533,
                "lon": -74.0836,
                "limit": 5,
            },
            timeout=8,
        ).json()
        for feat in resp.get("features", []):
            props = feat.get("properties", {})
            pais = (props.get("countrycode") or "").upper()
            if pais and pais != "CO":
                continue
            lon, lat = feat["geometry"]["coordinates"]
            return lat, lon
    except Exception:
        pass

    return None, None


@st.cache_data(show_spinner=False, ttl=120)
def buscar_opciones_direccion(direccion: str, ciudad: str, limite: int = 5):
    """Devuelve opciones candidatas con nomenclatura y coordenadas en Colombia."""
    limpia = limpiar_direccion_co(direccion)
    ciudad_limpia = (
        ciudad.strip() if ciudad and ciudad.strip() else "Bogotá, Colombia"
    )
    if "colombia" not in ciudad_limpia.lower():
        ciudad_limpia = f"{ciudad_limpia}, Colombia"

    cruce = construir_cruce_co(limpia)
    consultas = []
    for base in [limpia, cruce, direccion.strip()]:
        if base:
            consultas.append(f"{base}, {ciudad_limpia}")

    opciones = []
    vistas_coords = set()

    for q in consultas:
        try:
            resp = requests.get(
                "https://photon.komoot.io/api/",
                params={
                    "q": q,
                    "lat": 4.6533,
                    "lon": -74.0836,
                    "limit": limite,
                },
                timeout=8,
            ).json()
            for feat in resp.get("features", []):
                props = feat.get("properties", {})
                pais = (props.get("countrycode") or "").upper()
                if pais and pais != "CO":
                    continue
                lon, lat = feat["geometry"]["coordinates"]
                clave = (round(lat, 5), round(lon, 5))
                if clave in vistas_coords:
                    continue
                vistas_coords.add(clave)

                partes = [
                    props.get("name") or props.get("street") or limpia,
                    props.get("housenumber"),
                    props.get("district") or props.get("suburb"),
                    props.get("city") or props.get("county"),
                ]
                etiqueta = " · ".join([str(p).strip() for p in partes if p])
                opciones.append({
                    "label": etiqueta or q,
                    "lat": lat,
                    "lon": lon,
                })
                if len(opciones) >= limite:
                    return opciones
        except Exception:
            continue

    if not opciones:
        lat, lon = geocodificar_direccion(direccion, ciudad_limpia)
        if lat is not None and lon is not None:
            opciones.append({
                "label": f"{limpia} ({ciudad_limpia})",
                "lat": lat,
                "lon": lon,
            })

    return opciones


@st.cache_data(show_spinner=False, ttl=3600)
def obtener_trazo_calles(puntos_lat_lon: list):
    """Obtiene el trazo por calles usando OSRM con respaldo en línea recta."""
    if not puntos_lat_lon or len(puntos_lat_lon) < 2:
        return puntos_lat_lon or [], 0.0, 0.0

    coords_str = ";".join(f"{lon},{lat}" for lat, lon in puntos_lat_lon)
    url = f"https://router.project-osrm.org/route/v1/driving/{coords_str}"
    try:
        resp = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            timeout=10,
        ).json()
        routes = resp.get("routes", [])
        if routes:
            geom = routes[0]["geometry"]["coordinates"]
            trazo = [[lat, lon] for lon, lat in geom]
            km = round(routes[0]["distance"] / 1000.0, 1)
            mins = max(1, round(routes[0]["duration"] / 60.0))
            return trazo, km, mins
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


def _seleccionar_sugerencia_dir(
    input_key: str,
    texto_elegido: str,
    lat: float,
    lon: float,
    sug_oculta_key: str,
):
    """Callback seguro (antes de instanciar widgets) para pasar la opción elegida a la caja principal."""
    st.session_state[input_key] = texto_elegido
    st.session_state.coord_seleccionada_dir = {
        "label": texto_elegido,
        "lat": lat,
        "lon": lon,
    }
    st.session_state[sug_oculta_key] = True


if "paradas" not in st.session_state:
    st.session_state.paradas = []
if "origen" not in st.session_state:
    st.session_state.origen = None
if "id_parada_form" not in st.session_state:
    st.session_state.id_parada_form = 0
if "enfocar_proxima_parada" not in st.session_state:
    st.session_state.enfocar_proxima_parada = False
if "scroll_target_idx" not in st.session_state:
    st.session_state.scroll_target_idx = None
if "opciones_dir" not in st.session_state:
    st.session_state.opciones_dir = []
if "coord_seleccionada_dir" not in st.session_state:
    st.session_state.coord_seleccionada_dir = None
if "ruta_finalizada" not in st.session_state:
    st.session_state.ruta_finalizada = False
if "rutas_guardadas" not in st.session_state:
    st.session_state.rutas_guardadas = []


# ==============================================================================
# SECCIÓN 1: IMAGEN VISUAL (ESTILOS FUTURISTAS, ENCABEZADO Y PUNTO DE PARTIDA)
# ==============================================================================
st.markdown(
    "<style>"
    ".stApp{background-color:#070B1E!important;background-image:radial-gradient(circle at 18% 14%,rgba(37,99,235,0.22) 0%,transparent 48%),radial-gradient(circle at 82% 22%,rgba(168,85,247,0.20) 0%,transparent 46%),radial-gradient(circle at 50% 90%,rgba(99,102,241,0.14) 0%,transparent 50%);color:#F8FAFC!important;}"
    ".block-container{padding-top:0.65rem!important;padding-bottom:1.5rem!important;padding-left:0.9rem!important;padding-right:0.9rem!important;max-width:520px;}"
    'header[data-testid="stHeader"]{display:none;}'
    ".brand-header{background:linear-gradient(135deg,#080E26 0%,#141E4A 52%,#2A1659 100%);padding:12px 16px;border-radius:16px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;border:1.5px solid #A855F7;box-shadow:0 0 22px rgba(168,85,247,0.28),0 0 12px rgba(59,130,246,0.22);}"
    ".brand-left{display:flex;align-items:center;gap:12px;}"
    ".brand-title{color:#FFFFFF;font-size:1.25rem;font-weight:800;letter-spacing:0.8px;margin:0;line-height:1.15;text-shadow:0 0 12px rgba(233,213,255,0.25);}"
    ".brand-sub{color:#D8B4FE;font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;display:block;margin-top:2px;}"
    ".status-chip{background:linear-gradient(135deg,rgba(37,99,235,0.28) 0%,rgba(168,85,247,0.28) 100%);color:#F3E8FF;border:1px solid #C084FC;padding:5px 12px;border-radius:20px;font-size:0.78rem;font-weight:800;white-space:nowrap;box-shadow:0 0 10px rgba(168,85,247,0.25);}"
    ".section-kicker{display:flex;align-items:center;gap:8px;color:#E9D5FF;font-weight:800;font-size:0.84rem;letter-spacing:0.8px;margin-bottom:4px;}"
    ".futuristic-divider{width:100%;margin:1px 0!important;line-height:0;}"
    ".gps-status-on{display:inline-flex;align-items:center;gap:6px;color:#34D399;font-size:0.84rem;font-weight:800;margin-top:2px;}"
    ".gps-status-off{display:inline-flex;align-items:center;gap:6px;color:#FB7185;font-size:0.84rem;font-weight:800;margin-top:2px;}"
    ".metrics-bar{background:linear-gradient(135deg,#080E26 0%,#141E4A 55%,#261552 100%);color:#F8FAFC;border:1.5px solid #9333EA;border-radius:14px;padding:10px 14px;margin-top:8px;margin-bottom:10px;display:flex;justify-content:space-around;align-items:center;font-size:0.85rem;font-weight:700;box-shadow:0 0 16px rgba(147,51,234,0.24);}"
    ".metric-item{display:inline-flex;align-items:center;gap:6px;}"
    ".metrics-bar span b{color:#E9D5FF;}"
    ".caja-parada-shell{background:linear-gradient(180deg,#080E26 0%,#111B42 55%,#211247 100%);border:1.5px solid #A855F7;border-radius:18px;padding:14px;margin-top:6px;margin-bottom:10px;box-shadow:0 0 20px rgba(168,85,247,0.22);}"
    ".caja-parada-shell .stTextInput input{background-color:#070E24!important;background:#070E24!important;color:#F8FAFC!important;border:1.5px solid #A855F7!important;border-radius:14px!important;min-height:42px!important;}"
    ".caja-parada-shell .stTextInput input:focus{border-color:#E9D5FF!important;box-shadow:0 0 0 2px rgba(168,85,247,0.42)!important;}"
    ".caja-parada-shell .stTextInput input::placeholder{color:#94A3D3!important;opacity:1!important;}"
    ".lista-sugerencias-item{margin-top:5px;}"
    ".lista-sugerencias-item .stButton > button{background:linear-gradient(135deg,#070D24 0%,#121B46 100%)!important;color:#F8FAFC!important;border:1.5px solid #A855F7!important;border-radius:14px!important;min-height:42px!important;height:auto!important;padding:8px 12px!important;justify-content:flex-start!important;text-align:left!important;}"
    ".lista-sugerencias-item .stButton > button:hover,.lista-sugerencias-item .stButton > button:focus{background:linear-gradient(90deg,#2E1065 0%,#4C1D95 55%,#5B21B6 100%)!important;border-color:#E9D5FF!important;box-shadow:0 0 14px rgba(168,85,247,0.45)!important;}"
    ".lista-sugerencias-item .stButton > button p{white-space:normal!important;text-align:left!important;font-size:0.84rem!important;font-weight:700!important;color:#FFFFFF!important;}"
    ".caja-parada-shell .stRadio > div[role='radiogroup']{background:linear-gradient(135deg,#0B1230 0%,#161F4D 60%,#23134B 100%)!important;border:1.5px solid #7E22CE!important;border-radius:12px!important;padding:8px 12px!important;gap:14px!important;}"
    ".caja-parada-shell .stRadio label,.caja-parada-shell .stRadio label *,.caja-parada-shell .stRadio label p,.caja-parada-shell .stRadio label span{background:transparent!important;background-color:transparent!important;color:#F3E8FF!important;}"
    'div[data-baseweb="popover"] > div,div[data-baseweb="popover"] ul,div[role="listbox"]{background-color:#0B1230!important;background:#0B1230!important;border:1.5px solid #A855F7!important;border-radius:12px!important;}'
    'div[data-baseweb="popover"] li,div[role="option"],div[role="option"] *,div[data-baseweb="popover"] li *{color:#F8FAFC!important;background-color:transparent!important;}'
    'div[data-baseweb="popover"] li:hover,div[data-baseweb="popover"] li:hover *,div[role="option"]:hover,div[role="option"]:hover *{background-color:#1E1B4B!important;color:#E9D5FF!important;}'
    'div[role="option"][aria-selected="true"],div[role="option"][aria-selected="true"] *,li[aria-selected="true"],li[aria-selected="true"] *{background-color:#2E1065!important;color:#F3E8FF!important;font-weight:700!important;}'
    ".dir-lupa-wrap{display:flex;align-items:center;gap:8px;color:#E9D5FF;font-size:0.78rem;font-weight:700;margin-bottom:4px;padding-left:2px;}"
    'div[data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stVerticalBlockBorderWrapper"] > div,div[data-testid="stVerticalBlockBorderWrapper"] > div > div,div[data-testid="stVerticalBlockBorderWrapper"] > div > div > div{border:1.5px solid #7E22CE!important;border-color:#7E22CE!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(180deg,#080E26 0%,#121C45 60%,#1F1142 100%)!important;border:1.5px solid #9333EA!important;border-radius:16px!important;padding-top:6px!important;padding-bottom:6px!important;color:#F8FAFC!important;box-shadow:0 0 18px rgba(147,51,234,0.24),0 0 10px rgba(37,99,235,0.16)!important;}'
    'div[data-testid="stElementContainer"]:has(iframe[title*="streamlit_js_eval"]),div:has(> iframe[title*="streamlit_js_eval"]){display:none!important;height:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important;}'
    'iframe[title*="streamlit_js_eval"]{display:none!important;height:0!important;min-height:0!important;width:0!important;border:none!important;background:transparent!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe){background:linear-gradient(180deg,#080E26 0%,#121C45 60%,#1F1142 100%)!important;border:1.5px solid #A855F7!important;border-radius:16px!important;padding:6px!important;box-shadow:0 0 20px rgba(168,85,247,0.26)!important;overflow:hidden!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe) > div:first-child{border:none!important;border-top:none!important;padding:0!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe) iframe{border:none!important;border-top:none!important;border-radius:12px!important;display:block!important;}'
    ".stTextInput input{background-color:#0B1230!important;color:#F8FAFC!important;border:1.5px solid #A855F7!important;border-radius:12px!important;}"
    ".stTextInput input::placeholder{color:#94A3D3!important;opacity:1!important;}"
    ".stRadio{margin-bottom:0!important;}"
    '.stRadio div[role="radiogroup"]{background:transparent!important;gap:10px!important;flex-wrap:nowrap!important;}'
    ".stRadio label{background:transparent!important;color:#F8FAFC!important;}"
    ".stRadio label p{color:#F8FAFC!important;font-weight:700!important;white-space:nowrap!important;}"
    'div[data-testid="stHorizontalBlock"]{align-items:center!important;}'
    ".stButton > button,.stLinkButton > a{border-radius:12px!important;font-weight:700!important;height:42px!important;min-height:42px!important;padding:0 8px!important;display:inline-flex!important;align-items:center!important;justify-content:center!important;}"
    ".stButton > button,.stLinkButton > a{background:linear-gradient(135deg,#09102B 0%,#162354 55%,#271454 100%)!important;color:#F8FAFC!important;border:1.5px solid #818CF8!important;}"
    ".stButton > button *,.stButton > button p,.stLinkButton > a *,.stLinkButton > a p{border:none!important;background:transparent!important;font-size:0.8rem!important;font-weight:800!important;white-space:nowrap!important;}"
    ".stButton > button:hover,.stLinkButton > a:hover{background:linear-gradient(135deg,#111D4A 0%,#1E2F70 55%,#381B78 100%)!important;border-color:#E9D5FF!important;box-shadow:0 0 14px rgba(168,85,247,0.35)!important;}"
    'button[kind="primary"],button[kind="primary"] *,button[kind="primary"] p{background:linear-gradient(90deg,#2563EB 0%,#7E22CE 55%,#C084FC 100%)!important;color:#FFFFFF!important;border:none!important;}'
    'button[kind="primary"] *,button[kind="primary"] p{background:transparent!important;}'
    '[data-testid="stFormSubmitButton"] button,[data-testid="stFormSubmitButton"] button *,[data-testid="stFormSubmitButton"] button p,[data-testid="stFormSubmitButton"] button span{background:linear-gradient(90deg,#1D4ED8 0%,#7E22CE 55%,#A855F7 100%)!important;color:#FFFFFF!important;font-weight:800!important;letter-spacing:0.3px!important;text-shadow:0 0 10px rgba(233,213,255,0.45)!important;border:none!important;}'
    '[data-testid="stFormSubmitButton"] button *,[data-testid="stFormSubmitButton"] button p,[data-testid="stFormSubmitButton"] button span{background:transparent!important;}'
    f'.btn-ir-futurista a::before{{content:"";display:inline-block;width:22px;height:15px;margin-right:5px;vertical-align:middle;background-image:url("{CARRO_FUTURISTA_DATA_URI}");background-size:contain;background-repeat:no-repeat;background-position:center;}}'
    "div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button,div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button *,div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button p{color:#34D399!important;}"
    "div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button,div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button *,div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button p{color:#FB7185!important;}"
    ".obs-line{display:inline-flex;align-items:center;gap:6px;color:#E2E8F0;font-size:0.85rem;margin-top:2px;margin-bottom:6px;}"
    ".futuristic-empty{background:linear-gradient(180deg,#080E26 0%,#121C45 55%,#211247 100%);border:1.5px solid #A855F7;border-radius:18px;padding:20px 16px;text-align:center;margin-top:10px;box-shadow:0 0 20px rgba(168,85,247,0.22);}"
    ".futuristic-empty p{color:#E2E8F0;font-size:0.9rem;margin-top:10px;margin-bottom:0;}"
    ".futuristic-empty strong{color:#E9D5FF;}"
    ".node-badge{display:inline-flex;align-items:center;justify-content:center;background:#080E26;color:#E9D5FF;border:1.5px solid #C084FC;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-badge-rec{display:inline-flex;align-items:center;justify-content:center;background:#1C1406;color:#FBBF24;border:1.5px solid #F59E0B;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-done{display:inline-flex;align-items:center;justify-content:center;background:#10B981;color:#FFFFFF;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-fail{display:inline-flex;align-items:center;justify-content:center;background:#9F1239;color:#FFE4E6;border:1.5px solid #FB7185;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".sec4-wrap{margin-top:12px;}"
    ".sec4-btn-finalizar .stButton > button{background:linear-gradient(90deg,#1D4ED8 0%,#7E22CE 55%,#C084FC 100%)!important;color:#FFFFFF!important;border:1.5px solid #E9D5FF!important;border-radius:14px!important;height:48px!important;min-height:48px!important;box-shadow:0 0 20px rgba(168,85,247,0.42),0 0 12px rgba(37,99,235,0.35)!important;}"
    ".sec4-btn-finalizar .stButton > button p{font-size:0.95rem!important;font-weight:800!important;letter-spacing:0.6px!important;color:#FFFFFF!important;text-shadow:0 0 10px rgba(233,213,255,0.45)!important;}"
    ".resumen-futurista-card{position:relative;overflow:hidden;background:linear-gradient(180deg,#080E26 0%,#121C45 55%,#22124A 100%);border:1.5px solid #C084FC;border-radius:18px;padding:18px 16px;margin-top:12px;box-shadow:0 0 24px rgba(168,85,247,0.34),0 0 14px rgba(37,99,235,0.22);}"
    ".resumen-content{position:relative;z-index:2;}"
    ".confeti-lluvia-capa{position:absolute;inset:0;pointer-events:none;z-index:1;overflow:hidden;}"
    ".confeti-pieza{position:absolute;top:-16px;border-radius:3px;opacity:0.92;animation:lluviaConfetiFuturista 3.2s linear infinite;}"
    "@keyframes lluviaConfetiFuturista{0%{transform:translateY(-16px) rotate(0deg) translateX(0px);opacity:1;}50%{transform:translateY(95px) rotate(180deg) translateX(8px);opacity:0.95;}100%{transform:translateY(215px) rotate(360deg) translateX(-6px);opacity:0;}}"
    ".resumen-titulo{color:#E9D5FF;font-size:1.05rem;font-weight:800;text-align:center;margin:0 0 4px 0;text-shadow:0 0 12px rgba(192,132,252,0.55);}"
    ".resumen-sub{color:#CBD5E1;font-size:0.78rem;text-align:center;margin-bottom:14px;}"
    ".resumen-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px;}"
    ".resumen-box{background:rgba(8,14,38,0.85);border:1px solid rgba(192,132,252,0.45);border-radius:12px;padding:10px 8px;text-align:center;}"
    ".resumen-box-label{display:block;font-size:0.7rem;color:#CBD5E1;font-weight:700;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;}"
    ".resumen-entregas-val{display:block;font-size:1.25rem;font-weight:800;color:#39FF14;text-shadow:0 0 10px rgba(57,255,20,0.65);}"
    ".resumen-fallidas-val{display:block;font-size:1.25rem;font-weight:800;color:#FB7185;text-shadow:0 0 10px rgba(251,113,133,0.45);}"
    ".resumen-tiempo-val{display:block;font-size:1.1rem;font-weight:800;color:#E9D5FF;text-shadow:0 0 10px rgba(192,132,252,0.45);}"
    "</style>",
    unsafe_allow_html=True,
)

total = len(st.session_state.paradas)
completadas = sum(1 for p in st.session_state.paradas if p["entregado"])

header_html = (
    '<div class="brand-header">'
    '<div class="brand-left">'
    f"{ICONO_MARCA_SVG}"
    '<div><div class="brand-title">MI RUTA</div><span class="brand-sub">Smart Logistics</span></div>'
    "</div>"
    f'<div class="status-chip">{completadas} / {total} ENTREGAS</div>'
    "</div>"
)
st.markdown(header_html, unsafe_allow_html=True)

with st.container(border=True):
    st.markdown(
        f'<div class="section-kicker">{PIN_AZUL_SVG}<span>PUNTO DE PARTIDA</span></div>',
        unsafe_allow_html=True,
    )
    modo_inicio = st.radio(
        "Modo inicio",
        ["Mi ubicación actual", "Iniciar desde otra dirección"],
        horizontal=True,
        label_visibility="collapsed",
    )

    st.markdown(SEPARADOR_FUTURISTA_HTML, unsafe_allow_html=True)

    if modo_inicio == "Mi ubicación actual":
        loc = get_geolocation(component_key="gps_usuario")
        if loc and "coords" in loc:
            st.session_state.origen = {
                "direccion": "Mi ubicación actual",
                "lat": loc["coords"]["latitude"],
                "lon": loc["coords"]["longitude"],
            }
            st.markdown(
                '<span class="gps-status-on">● GPS conectado</span>',
                unsafe_allow_html=True,
            )
        else:
            st.session_state.origen = None
            st.markdown(
                '<span class="gps-status-off">● GPS desconectado</span>',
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
                f'<span style="color:#E9D5FF;font-size:0.82rem;">Salida fijada: <b>{st.session_state.origen["direccion"]}</b></span>',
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
    punto_azul_html = (
        '<div style="width:18px;height:18px;border-radius:50%;'
        "background:radial-gradient(circle,#FFFFFF 0%,#C084FC 55%,#2563EB 100%);"
        "border:2.5px solid #FFFFFF;"
        'box-shadow:0 0 0 5px rgba(168,85,247,0.32),0 0 14px #A855F7;"></div>'
    )
    folium.Marker(
        [orig["lat"], orig["lon"]],
        popup=f"<b>INICIO:</b> {orig['direccion']}",
        icon=folium.DivIcon(
            html=punto_azul_html, icon_size=(18, 18), icon_anchor=(9, 9)
        ),
    ).add_to(mapa)
    puntos_clave.append([orig["lat"], orig["lon"]])

for i, p in enumerate(st.session_state.paradas):
    es_rec = p.get("tipo") == "Recolección"
    if p["entregado"]:
        borde = "#10B981"
        fondo = "#064E3B"
    elif p.get("fallido"):
        borde = "#FB7185"
        fondo = "#4C0519"
    elif es_rec:
        borde = "#F59E0B"
        fondo = "#1C1406"
    else:
        borde = "#C084FC"
        fondo = "#121A40"
    icon_html = (
        f'<div style="background-color:{fondo};color:{borde};border:2px solid {borde};'
        f"border-radius:8px;width:26px;height:26px;display:flex;align-items:center;"
        f"justify-content:center;font-weight:800;font-size:12px;"
        f'box-shadow:0 0 10px rgba(168,85,247,0.38);">{i+1}</div>'
    )
    folium.Marker(
        [p["lat"], p["lon"]],
        popup=f"<b>{i+1}. {p['direccion']}</b><br>{p['nota']}",
        icon=folium.DivIcon(
            html=icon_html, icon_size=(26, 26), icon_anchor=(13, 13)
        ),
    ).add_to(mapa)
    puntos_clave.append([p["lat"], p["lon"]])

trazo_calles, km_total, min_total = obtener_trazo_calles(puntos_clave)
if len(trazo_calles) >= 2:
    folium.PolyLine(
        trazo_calles, color="#A855F7", weight=6, opacity=0.25
    ).add_to(mapa)
    linea_ruta = folium.PolyLine(
        trazo_calles, color="#3B82F6", weight=4, opacity=0.95
    ).add_to(mapa)
    PolyLineTextPath(
        linea_ruta,
        "  ➤  ",
        repeat=True,
        offset=6,
        attributes={
            "fill": "#E9D5FF",
            "font-weight": "bold",
            "font-size": "12",
        },
    ).add_to(mapa)

with st.container(border=True):
    st_folium(mapa, height=270, use_container_width=True, returned_objects=[])


# ==============================================================================
# SECCIÓN 3: CASILLAS DE DIRECCIONES Y OPTIMIZACIÓN DE RUTAS
# ==============================================================================
form_ronda = st.session_state.id_parada_form
ciudad_ref = "Colombia" if st.session_state.origen else "Bogotá, Colombia"
dir_input_key = f"dir_parada_input_{form_ronda}"
sug_oculta_key = f"sug_oculta_{form_ronda}"
ultimo_dir_key = f"ultimo_dir_{form_ronda}"

if sug_oculta_key not in st.session_state:
    st.session_state[sug_oculta_key] = False
if ultimo_dir_key not in st.session_state:
    st.session_state[ultimo_dir_key] = ""

st.markdown('<div class="caja-parada-shell">', unsafe_allow_html=True)

col_dir, col_nota = st.columns([1.35, 1])
with col_dir:
    st.markdown(
        f'<div class="dir-lupa-wrap">{LUPA_FUTURISTA_SVG}<span>Dirección</span></div>',
        unsafe_allow_html=True,
    )
    direccion = st.text_input(
        "Dirección",
        placeholder="Agregar parada",
        label_visibility="collapsed",
        key=dir_input_key,
    )

    dir_actual = direccion.strip()
    if dir_actual != st.session_state[ultimo_dir_key]:
        st.session_state[ultimo_dir_key] = dir_actual
        sel_actual = st.session_state.coord_seleccionada_dir
        if not sel_actual or sel_actual.get("label") != dir_actual:
            st.session_state[sug_oculta_key] = False

    if len(dir_actual) >= 4 and not st.session_state[sug_oculta_key]:
        sugerencias = buscar_opciones_direccion(dir_actual, ciudad_ref)
        for idx_op, op in enumerate(sugerencias):
            st.markdown(
                '<div class="lista-sugerencias-item">', unsafe_allow_html=True
            )
            st.button(
                op["label"],
                key=f"opc_dir_{form_ronda}_{idx_op}_{dir_actual}",
                use_container_width=True,
                on_click=_seleccionar_sugerencia_dir,
                args=(
                    dir_input_key,
                    op["label"],
                    op["lat"],
                    op["lon"],
                    sug_oculta_key,
                ),
            )
            st.markdown("</div>", unsafe_allow_html=True)

with col_nota:
    st.markdown(
        '<div class="dir-lupa-wrap"><span>Observaciones de la entrega</span></div>',
        unsafe_allow_html=True,
    )
    nota = st.text_input(
        "Observaciones de la entrega",
        placeholder="Observaciones de la entrega",
        label_visibility="collapsed",
        key=f"obs_parada_input_{form_ronda}",
    )

col_tipo, col_limpiar_caja = st.columns([1.45, 0.85])
with col_tipo:
    tipo_parada = st.radio(
        "Tipo de parada",
        ["Entrega", "Recolección"],
        horizontal=True,
        label_visibility="collapsed",
        key=f"tipo_parada_radio_{form_ronda}",
    )
with col_limpiar_caja:
    limpiar_caja = st.button(
        "♲ Limpiar",
        use_container_width=True,
        key=f"btn_limpiar_caja_{form_ronda}",
    )

if limpiar_caja:
    st.session_state.opciones_dir = []
    st.session_state.coord_seleccionada_dir = None
    st.session_state.id_parada_form += 1
    st.session_state.enfocar_proxima_parada = True
    st.rerun()

agregar = st.button(
    "✓ Aceptar",
    type="primary",
    use_container_width=True,
    key=f"btn_aceptar_parada_{form_ronda}",
)

if agregar and direccion.strip():
    sel_coord = st.session_state.coord_seleccionada_dir
    if sel_coord is not None and sel_coord.get("label") == direccion.strip():
        lat, lon = sel_coord["lat"], sel_coord["lon"]
        dir_guardada = sel_coord["label"]
    else:
        with st.spinner("Localizando coordenada..."):
            lat, lon = geocodificar_direccion(direccion, ciudad_ref)
        dir_guardada = direccion.strip()

    if lat is not None and lon is not None:
        st.session_state.paradas.append({
            "direccion": dir_guardada,
            "nota": nota.strip(),
            "tipo": tipo_parada,
            "lat": lat,
            "lon": lon,
            "entregado": False,
            "fallido": False,
        })
        st.session_state.ruta_finalizada = False
        st.session_state.opciones_dir = []
        st.session_state.coord_seleccionada_dir = None
        st.session_state.id_parada_form += 1
        st.session_state.enfocar_proxima_parada = True
        st.rerun()
    else:
        st.error(
            "No encontré esa dirección. Prueba con el barrio o un punto de referencia cercano."
        )

st.markdown("</div>", unsafe_allow_html=True)

if st.session_state.enfocar_proxima_parada:
    st.session_state.enfocar_proxima_parada = False
    st.markdown(
        "<script>"
        "const inputs = window.parent.document.querySelectorAll('input[type=\"text\"]');"
        "if (inputs.length > 0) { inputs[inputs.length - 1].focus(); }"
        "</script>",
        unsafe_allow_html=True,
    )

if not st.session_state.paradas:
    empty_html = (
        '<div class="futuristic-empty">'
        '<svg width="180" height="82" viewBox="0 0 220 100" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<line x1="20" y1="22" x2="200" y2="22" stroke="#312E81" stroke-width="1" stroke-dasharray="4 4"/>'
        '<line x1="20" y1="52" x2="200" y2="52" stroke="#312E81" stroke-width="1" stroke-dasharray="4 4"/>'
        '<line x1="20" y1="82" x2="200" y2="82" stroke="#312E81" stroke-width="1" stroke-dasharray="4 4"/>'
        '<path d="M 28 80 C 72 80, 62 48, 110 48 C 158 48, 148 20, 192 20" stroke="#C084FC" stroke-width="4" stroke-linecap="round"/>'
        '<polyline points="82,53 90,51 86,59" fill="none" stroke="#E9D5FF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<rect x="20" y="72" width="14" height="14" rx="4" fill="#080E26" stroke="#60A5FA" stroke-width="2.5"/>'
        '<rect x="103" y="41" width="14" height="14" rx="4" fill="#080E26" stroke="#C084FC" stroke-width="2.5"/>'
        '<polygon points="194,10 204,24 194,21 184,24" fill="#E9D5FF"/>'
        "</svg>"
        "<p><strong>Sistema de ruta listo</strong><br>Ingresa tus primeras paradas arriba para trazar el recorrido desde tu punto de partida.</p>"
        "</div>"
    )
    st.markdown(empty_html, unsafe_allow_html=True)
else:
    pendientes = [
        p
        for p in st.session_state.paradas
        if not p["entregado"] and not p.get("fallido")
    ]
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
                    restantes = [
                        p for p in st.session_state.paradas if p.get("fallido")
                    ]
                    st.session_state.paradas = (
                        entregadas + pendientes_opt + restantes
                    )
                    st.toast(msg, icon="⚡")
                    st.rerun()
                else:
                    st.warning(msg)
        with col_limp:
            if st.button(
                "♲ Limpiar", key="btn_limpiar_parcial", use_container_width=True
            ):
                st.session_state.paradas = []
                st.session_state.ruta_finalizada = False
                st.rerun()
    else:
        if st.button(
            "♲ Limpiar todo", key="btn_limpiar_todo", use_container_width=True
        ):
            st.session_state.paradas = []
            st.session_state.ruta_finalizada = False
            st.rerun()

    if km_total is not None and min_total is not None:
        st.markdown(
            f'<div class="metrics-bar"><span class="metric-item">{DISTANCIA_RUTA_SVG}<span>Distancia: <b>{km_total} km</b></span></span><span class="metric-item">{TIEMPO_RUTA_SVG}<span>Tiempo est.: <b>{min_total} min</b></span></span></div>',
            unsafe_allow_html=True,
        )

    for i, p in enumerate(st.session_state.paradas):
        tipo_actual = p.get("tipo", "Entrega")
        es_recoleccion = tipo_actual == "Recolección"
        color_tipo = "#FBBF24" if es_recoleccion else "#E9D5FF"
        clase_badge = "node-badge-rec" if es_recoleccion else "node-badge"

        st.markdown(f'<div id="parada_card_{i}"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            if p["entregado"]:
                st.markdown(
                    f'<span class="node-done">✓</span> <s style="color:#94A3B8;">{p["direccion"]}</s> <span style="color:#34D399;font-size:0.78rem;font-weight:700;">· Entregado</span>',
                    unsafe_allow_html=True,
                )
            elif p.get("fallido"):
                st.markdown(
                    f'<span class="node-fail">✕</span> <s style="color:#FDA4AF;">{p["direccion"]}</s> <span style="color:#FB7185;font-size:0.78rem;font-weight:700;">· Fallido</span>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<span class="{clase_badge}">{i+1}</span> <b style="color:#FFFFFF;">{p["direccion"]}</b> <span style="color:{color_tipo};font-size:0.78rem;font-weight:800;">· {tipo_actual}</span>',
                    unsafe_allow_html=True,
                )
            if p["nota"]:
                st.markdown(
                    f'<div class="obs-line">{OBS_FUTURISTA_SVG}<span>{p["nota"]}</span></div>',
                    unsafe_allow_html=True,
                )

            waze_host = "waze.com"
            waze_url = (
                f"https://{waze_host}/ul?ll={p['lat']},{p['lon']}&navigate=yes"
            )
            c_ir, c_ok, c_fail, c_del = st.columns([1.05, 0.9, 1.05, 0.85])
            with c_ir:
                st.markdown(
                    '<div class="btn-ir-futurista">', unsafe_allow_html=True
                )
                st.link_button("Ir", waze_url, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with c_ok:
                texto_btn = "↩ Deshacer" if p["entregado"] else "✓ OK"
                st.markdown('<div class="btn-ok-verde">', unsafe_allow_html=True)
                if st.button(texto_btn, key=f"btn_{i}", use_container_width=True):
                    nuevo_entregado = not p["entregado"]
                    st.session_state.paradas[i]["entregado"] = nuevo_entregado
                    if nuevo_entregado:
                        st.session_state.paradas[i]["fallido"] = False
                        siguiente_idx = next(
                            (
                                j
                                for j in range(
                                    i + 1, len(st.session_state.paradas)
                                )
                                if not st.session_state.paradas[j]["entregado"]
                                and not st.session_state.paradas[j].get(
                                    "fallido"
                                )
                            ),
                            min(i + 1, len(st.session_state.paradas) - 1),
                        )
                        st.session_state.scroll_target_idx = siguiente_idx
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
            with c_fail:
                texto_fail = (
                    "↩ Reintentar" if p.get("fallido") else "✕ Fallido"
                )
                st.markdown(
                    '<div class="btn-fail-rojo">', unsafe_allow_html=True
                )
                if st.button(texto_fail, key=f"fail_{i}", use_container_width=True):
                    nuevo_fallido = not p.get("fallido", False)
                    st.session_state.paradas[i]["fallido"] = nuevo_fallido
                    if nuevo_fallido:
                        st.session_state.paradas[i]["entregado"] = False
                        siguiente_idx = next(
                            (
                                j
                                for j in range(
                                    i + 1, len(st.session_state.paradas)
                                )
                                if not st.session_state.paradas[j]["entregado"]
                                and not st.session_state.paradas[j].get(
                                    "fallido"
                                )
                            ),
                            min(i + 1, len(st.session_state.paradas) - 1),
                        )
                        st.session_state.scroll_target_idx = siguiente_idx
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
            with c_del:
                if st.button("♲ Borrar", key=f"del_{i}", use_container_width=True):
                    st.session_state.paradas.pop(i)
                    st.rerun()

if st.session_state.scroll_target_idx is not None:
    target_idx = st.session_state.scroll_target_idx
    st.session_state.scroll_target_idx = None
    st.markdown(
        f"<script>"
        f"const el = window.parent.document.getElementById('parada_card_{target_idx}');"
        f"if (el) {{ el.scrollIntoView({{ behavior: 'smooth', block: 'center' }}); }}"
        f"</script>",
        unsafe_allow_html=True,
    )


# ==============================================================================
# SECCIÓN 4: FINALIZAR RUTA, MODAL FUTURISTA OSCURO Y GUARDAR Y CERRAR
# ==============================================================================
ICONO_FINALIZAR_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg">'
    '<path d="M5 3V21" stroke="#E9D5FF" stroke-width="2.2" stroke-linecap="round"/>'
    '<path d="M5 4H18L15.2 9L18 14H5" fill="#A855F7" fill-opacity="0.32" '
    'stroke="#E9D5FF" stroke-width="1.9" stroke-linejoin="round"/>'
    '<circle cx="11.5" cy="9" r="1.5" fill="#39FF14"/>'
    '</svg>'
)

ICONO_GUARDAR_CERRAR_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg">'
    '<path d="M5 4H16.5L20 7.5V19C20 20.1 19.1 21 18 21H6C4.9 21 4 20.1 4 19V5'
    'C4 4.45 4.45 4 5 4Z" fill="#0B1230" stroke="#C084FC" stroke-width="1.9" '
    'stroke-linejoin="round"/>'
    '<path d="M8 4V9H15V4" stroke="#60A5FA" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M8.5 15.5L11 18L15.8 13.2" stroke="#39FF14" stroke-width="2.1" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

ICONO_FINALIZAR_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(ICONO_FINALIZAR_SVG.encode("utf-8")).decode("utf-8")
)

ICONO_GUARDAR_CERRAR_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(ICONO_GUARDAR_CERRAR_SVG.encode("utf-8")).decode("utf-8")
)

if hasattr(st, "dialog"):

    @st.dialog("Resumen de ruta", width="small")
    def _mostrar_modal_cierre_ruta(
        total_entregas: int,
        total_fallidas: int,
        tiempo_resumen: str,
        distancia_texto: str,
        total_paradas: int,
    ):
        colores_confeti = [
            "#39FF14",
            "#C084FC",
            "#60A5FA",
            "#E9D5FF",
            "#A855F7",
            "#34D399",
            "#818CF8",
            "#39FF14",
            "#C084FC",
            "#60A5FA",
            "#E9D5FF",
            "#A855F7",
            "#34D399",
            "#818CF8",
            "#39FF14",
            "#C084FC",
        ]
        piezas_html = "".join(
            f'<span class="confeti-pieza" style="'
            f"left:{(idx * 6) + 2}%;"
            f"width:{6 if idx % 2 == 0 else 8}px;"
            f"height:{10 if idx % 3 == 0 else 6}px;"
            f"background:{colores_confeti[idx % len(colores_confeti)]};"
            f"box-shadow:0 0 8px {colores_confeti[idx % len(colores_confeti)]};"
            f"animation-delay:{(idx % 7) * 0.28}s;"
            f"animation-duration:{2.6 + (idx % 4) * 0.35}s;"
            f'"></span>'
            for idx in range(16)
        )

        st.markdown(
            '<div class="resumen-futurista-card">'
            f'<div class="confeti-lluvia-capa">{piezas_html}</div>'
            '<div class="resumen-content">'
            '<div class="resumen-titulo">Felicitaciones, has completado tu ruta.</div>'
            '<div class="resumen-sub">Ruta finalizada · Resumen de recorrido</div>'
            '<div class="resumen-grid">'
            '<div class="resumen-box">'
            '<span class="resumen-box-label">Entregas</span>'
            f'<span class="resumen-entregas-val">{total_entregas}</span>'
            "</div>"
            '<div class="resumen-box">'
            '<span class="resumen-box-label">Entregas fallidas</span>'
            f'<span class="resumen-fallidas-val">{total_fallidas}</span>'
            "</div>"
            '<div class="resumen-box">'
            '<span class="resumen-box-label">Tiempo recorrido</span>'
            f'<span class="resumen-tiempo-val">{tiempo_resumen}</span>'
            "</div>"
            "</div>"
            f'<div style="text-align:center;color:#CBD5E1;font-size:0.78rem;">Total paradas: <b style="color:#E9D5FF;">{total_paradas}</b>{distancia_texto}</div>'
            "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sec4-btn-guardar-cerrar">', unsafe_allow_html=True)
        if st.button(
            "Guardar y cerrar",
            use_container_width=True,
            key="btn_guardar_cerrar_sec4",
        ):
            fecha_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            nombre_ruta = f"Ruta {fecha_str} ({len(st.session_state.paradas)} paradas)"
            st.session_state.rutas_guardadas.append({
                "nombre": nombre_ruta,
                "fecha": fecha_str,
                "origen": st.session_state.origen,
                "paradas": [
                    {
                        "direccion": p["direccion"],
                        "nota": p.get("nota", ""),
                        "tipo": p.get("tipo", "Entrega"),
                        "lat": p["lat"],
                        "lon": p["lon"],
                    }
                    for p in st.session_state.paradas
                ],
            })
            st.session_state.paradas = []
            st.session_state.ruta_finalizada = False
            st.session_state.coord_seleccionada_dir = None
            st.session_state.id_parada_form += 1
            st.toast(f"Ruta guardada: {nombre_ruta}", icon="✅")
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


if st.session_state.paradas:
    st.markdown(
        "<style>"
        ".sec4-wrap{margin-top:12px;}"
        ".sec4-btn-finalizar .stButton > button{background:linear-gradient(90deg,#1D4ED8 0%,#7E22CE 55%,#C084FC 100%)!important;color:#FFFFFF!important;border:1.5px solid #E9D5FF!important;border-radius:14px!important;height:48px!important;min-height:48px!important;box-shadow:0 0 20px rgba(168,85,247,0.42),0 0 12px rgba(37,99,235,0.35)!important;}"
        ".sec4-btn-finalizar .stButton > button p{font-size:0.95rem!important;font-weight:800!important;letter-spacing:0.6px!important;color:#FFFFFF!important;text-shadow:0 0 10px rgba(233,213,255,0.45)!important;}"
        f'.sec4-btn-finalizar .stButton > button p::before{{content:"";display:inline-block;width:18px;height:18px;margin-right:7px;vertical-align:-3px;background-image:url("{ICONO_FINALIZAR_DATA_URI}");background-size:contain;background-repeat:no-repeat;background-position:center;}}'
        'div[data-testid="stDialog"],div[data-testid="stDialog"] > div,div[data-testid="stDialog"] > div > div{background:linear-gradient(180deg,#080E26 0%,#121C45 55%,#22124A 100%)!important;background-color:#080E26!important;border:1.5px solid #C084FC!important;border-radius:18px!important;color:#F8FAFC!important;box-shadow:0 0 28px rgba(168,85,247,0.48),0 0 18px rgba(37,99,235,0.32)!important;}'
        'div[data-testid="stDialog"] [data-testid="stHeader"],div[data-testid="stDialog"] header{background:transparent!important;color:#E9D5FF!important;}'
        'div[data-testid="stDialog"] h1,div[data-testid="stDialog"] h2,div[data-testid="stDialog"] h3,div[data-testid="stDialog"] p,div[data-testid="stDialog"] span,div[data-testid="stDialog"] div{color:#F8FAFC;}'
        'div[data-testid="stDialog"] button[aria-label="Close"]{color:#E9D5FF!important;background:rgba(18,28,69,0.85)!important;border:1px solid rgba(192,132,252,0.5)!important;border-radius:10px!important;}'
        ".resumen-futurista-card{position:relative;overflow:hidden;width:100%;background:linear-gradient(180deg,#080E26 0%,#121C45 55%,#22124A 100%);border:1.5px solid #C084FC;border-radius:18px;padding:18px 16px;margin-top:4px;margin-bottom:10px;box-shadow:0 0 24px rgba(168,85,247,0.38),0 0 14px rgba(37,99,235,0.24);}"
        ".resumen-content{position:relative;z-index:2;}"
        ".confeti-lluvia-capa{position:absolute;inset:0;pointer-events:none;z-index:1;overflow:hidden;}"
        ".confeti-pieza{position:absolute;top:-16px;border-radius:3px;opacity:0.92;animation:lluviaConfetiFuturista 3.2s linear infinite;}"
        "@keyframes lluviaConfetiFuturista{0%{transform:translateY(-16px) rotate(0deg) translateX(0px);opacity:1;}50%{transform:translateY(95px) rotate(180deg) translateX(8px);opacity:0.95;}100%{transform:translateY(215px) rotate(360deg) translateX(-6px);opacity:0;}}"
        ".resumen-titulo{color:#E9D5FF;font-size:1.08rem;font-weight:800;text-align:center;margin:0 0 4px 0;text-shadow:0 0 12px rgba(192,132,252,0.55);}"
        ".resumen-sub{color:#CBD5E1;font-size:0.78rem;text-align:center;margin-bottom:14px;}"
        ".resumen-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px;}"
        ".resumen-box{background:rgba(8,14,38,0.85);border:1px solid rgba(192,132,252,0.45);border-radius:12px;padding:10px 8px;text-align:center;}"
        ".resumen-box-label{display:block;font-size:0.7rem;color:#CBD5E1;font-weight:700;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;}"
        ".resumen-entregas-val{display:block;font-size:1.25rem;font-weight:800;color:#39FF14;text-shadow:0 0 10px rgba(57,255,20,0.65);}"
        ".resumen-fallidas-val{display:block;font-size:1.25rem;font-weight:800;color:#FB7185;text-shadow:0 0 10px rgba(251,113,133,0.45);}"
        ".resumen-tiempo-val{display:block;font-size:1.1rem;font-weight:800;color:#E9D5FF;text-shadow:0 0 10px rgba(192,132,252,0.45);}"
        ".sec4-btn-guardar-cerrar .stButton > button{background:linear-gradient(90deg,#1D4ED8 0%,#7E22CE 55%,#A855F7 100%)!important;color:#FFFFFF!important;border:1.5px solid #E9D5FF!important;border-radius:14px!important;height:46px!important;min-height:46px!important;box-shadow:0 0 18px rgba(168,85,247,0.36)!important;}"
        ".sec4-btn-guardar-cerrar .stButton > button p{font-size:0.92rem!important;font-weight:800!important;letter-spacing:0.4px!important;color:#FFFFFF!important;}"
        f'.sec4-btn-guardar-cerrar .stButton > button p::before{{content:"";display:inline-block;width:18px;height:18px;margin-right:7px;vertical-align:-3px;background-image:url("{ICONO_GUARDAR_CERRAR_DATA_URI}");background-size:contain;background-repeat:no-repeat;background-position:center;}}'
        "</style>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sec4-wrap">', unsafe_allow_html=True)
    st.markdown('<div class="sec4-btn-finalizar">', unsafe_allow_html=True)
    if st.button(
        "FINALIZAR RUTA",
        use_container_width=True,
        key="btn_finalizar_ruta_sec4",
    ):
        st.session_state.ruta_finalizada = True
        st.balloons()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.ruta_finalizada:
        total_entregas = sum(
            1 for p in st.session_state.paradas if p.get("entregado")
        )
        total_fallidas = sum(
            1 for p in st.session_state.paradas if p.get("fallido")
        )
        tiempo_resumen = (
            f"{min_total} min" if min_total is not None else "No disponible"
        )
        distancia_texto = (
            f" · Distancia: <b style='color:#E9D5FF;'>{km_total} km</b>"
            if km_total is not None
            else ""
        )

        _mostrar_modal_cierre_ruta(
            total_entregas=total_entregas,
            total_fallidas=total_fallidas,
            tiempo_resumen=tiempo_resumen,
            distancia_texto=distancia_texto,
            total_paradas=len(st.session_state.paradas),
        )

    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# SECCIÓN 5: TRES LÍNEAS SIN FONDO EN HEADER Y PANTALLA SUPERPUESTA DE RUTAS
# ==============================================================================
if "nombre_usuario_app" not in st.session_state:
    st.session_state.nombre_usuario_app = "Conductor"
if "correo_usuario_app" not in st.session_state:
    st.session_state.correo_usuario_app = ""
if "menu_rutas_abierto" not in st.session_state:
    st.session_state.menu_rutas_abierto = False
if "nombre_ruta_actual" not in st.session_state:
    st.session_state.nombre_ruta_actual = ""
if "buscar_ruta_guardada" not in st.session_state:
    st.session_state.buscar_ruta_guardada = ""

ICONO_TRES_LINEAS_HEADER_SVG = (
    '<svg width="24" height="18" viewBox="0 0 24 18" fill="none" '
    'xmlns="http://www.w3.org/2000/svg">'
    '<line x1="1.5" y1="3" x2="22.5" y2="3" stroke="#E9D5FF" stroke-width="2.5" stroke-linecap="round"/>'
    '<line x1="1.5" y1="9" x2="22.5" y2="9" stroke="#C084FC" stroke-width="2.5" stroke-linecap="round"/>'
    '<line x1="1.5" y1="15" x2="15.5" y2="15" stroke="#60A5FA" stroke-width="2.5" stroke-linecap="round"/>'
    '</svg>'
)

ICONO_TRES_LINEAS_HEADER_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(ICONO_TRES_LINEAS_HEADER_SVG.encode("utf-8")).decode("utf-8")
)

st.markdown(
    "<style>"
    ".brand-header{padding-left:46px!important;position:relative!important;}"
    ".sec5-header-btn{position:fixed!important;top:24px!important;left:22px!important;z-index:10020!important;width:30px!important;height:24px!important;}"
    ".sec5-header-btn > div,"
    ".sec5-header-btn .stButton,"
    ".sec5-header-btn .stButton > button,"
    ".sec5-header-btn .stButton > button:hover,"
    ".sec5-header-btn .stButton > button:focus,"
    ".sec5-header-btn .stButton > button:active{"
    "width:30px!important;height:24px!important;min-width:30px!important;min-height:24px!important;"
    "padding:0!important;margin:0!important;"
    "background:transparent!important;background-color:transparent!important;background-image:none!important;"
    "border:none!important;border-color:transparent!important;outline:none!important;box-shadow:none!important;border-radius:0!important;}"
    ".sec5-header-btn .stButton > button *{"
    "font-size:0!important;line-height:0!important;color:transparent!important;background:transparent!important;border:none!important;box-shadow:none!important;}"
    f'.sec5-header-btn .stButton > button p::before{{content:"";display:inline-block;width:24px;height:18px;background-image:url("{ICONO_TRES_LINEAS_HEADER_URI}");background-size:contain;background-repeat:no-repeat;background-position:center;filter:drop-shadow(0 0 7px rgba(192,132,252,0.65));}}'
    ".sec5-overlay-backdrop{position:fixed!important;inset:0!important;background:rgba(4,7,18,0.72)!important;z-index:10005!important;pointer-events:none!important;}"
    ".sec5-drawer-container{position:fixed!important;top:68px!important;left:16px!important;right:16px!important;max-height:78vh!important;overflow-y:auto!important;z-index:10015!important;background:linear-gradient(180deg,#080E26 0%,#121C45 55%,#22124A 100%)!important;border:1.5px solid #C084FC!important;border-radius:18px!important;padding:16px 14px!important;box-shadow:0 0 32px rgba(168,85,247,0.48),0 0 18px rgba(37,99,235,0.32)!important;}"
    ".sec5-user-banner{background:rgba(8,14,38,0.9);border:1px solid rgba(192,132,252,0.52);border-radius:14px;padding:10px 12px;margin-bottom:12px;}"
    ".sec5-user-title{color:#E9D5FF;font-size:0.96rem;font-weight:800;letter-spacing:0.4px;}"
    ".sec5-user-sub{color:#94A3D3;font-size:0.74rem;margin-top:2px;}"
    ".sec5-section-lbl{color:#E9D5FF;font-size:0.82rem;font-weight:800;letter-spacing:0.6px;display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;margin-top:6px;}"
    ".sec5-fecha-tag{color:#60A5FA;font-size:0.75rem;font-weight:700;}"
    ".sec5-ruta-card{background:rgba(8,14,38,0.88);border:1px solid rgba(192,132,252,0.42);border-radius:14px;padding:10px 12px;margin-top:8px;}"
    ".sec5-ruta-nombre{color:#FFFFFF;font-size:0.88rem;font-weight:800;}"
    ".sec5-ruta-meta{color:#CBD5E1;font-size:0.75rem;margin-top:2px;margin-bottom:6px;}"
    "</style>",
    unsafe_allow_html=True,
)

fecha_hoy_app = datetime.datetime.now().strftime("%Y-%m-%d")

# Tres líneas limpias sin fondo ubicadas a la izquierda dentro del encabezado
st.markdown('<div class="sec5-header-btn">', unsafe_allow_html=True)
if st.button(" ", key="btn_tres_lineas_encabezado_sec5"):
    st.session_state.menu_rutas_abierto = not st.session_state.menu_rutas_abierto
    st.rerun()
st.markdown("</div>", unsafe_allow_html=True)

# Sincroniza el nombre personalizado de la ruta al guardar desde Sección 4
if st.session_state.rutas_guardadas:
    ultima_ruta = st.session_state.rutas_guardadas[-1]
    if ultima_ruta.get("fecha") == fecha_hoy_app and not ultima_ruta.get(
        "nombre_personalizado_aplicado"
    ):
        nombre_limpio = st.session_state.nombre_ruta_actual.strip()
        if nombre_limpio:
            ultima_ruta["nombre"] = nombre_limpio
            ultima_ruta["nombre_personalizado_aplicado"] = True

# Pantalla superpuesta de usuario y rutas guardadas encima de la aplicación
if st.session_state.menu_rutas_abierto:
    usuario_actual = (
        st.session_state.nombre_usuario_app.strip() or "Usuario"
    )
    correo_actual = st.session_state.correo_usuario_app.strip()
    sub_correo = (
        f"Cuenta vinculada: {correo_actual}"
        if correo_actual
        else "Listo para vincular a correo de usuario"
    )

    st.markdown('<div class="sec5-overlay-backdrop"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec5-drawer-container">', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sec5-user-banner">'
        f'<div class="sec5-user-title">{usuario_actual} · Rutas guardadas</div>'
        f'<div class="sec5-user-sub">{sub_correo}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    c_u1, c_u2 = st.columns(2)
    with c_u1:
        nuevo_nombre_u = st.text_input(
            "Nombre usuario",
            value=st.session_state.nombre_usuario_app,
            placeholder="Nombre del usuario",
            label_visibility="collapsed",
            key="input_nombre_usuario_sec5",
        )
        st.session_state.nombre_usuario_app = nuevo_nombre_u
    with c_u2:
        nuevo_correo_u = st.text_input(
            "Correo usuario",
            value=st.session_state.correo_usuario_app,
            placeholder="Correo (futuro registro)",
            label_visibility="collapsed",
            key="input_correo_usuario_sec5",
        )
        st.session_state.correo_usuario_app = nuevo_correo_u

    st.markdown(
        f'<div class="sec5-section-lbl"><span>NOMBRE DE RUTA ACTUAL</span><span class="sec5-fecha-tag">{fecha_hoy_app}</span></div>',
        unsafe_allow_html=True,
    )
    nombre_r = st.text_input(
        "Nombre de la ruta",
        value=st.session_state.nombre_ruta_actual,
        placeholder="Bautiza esta ruta (ej. Ruta Norte)",
        label_visibility="collapsed",
        key="input_nombre_ruta_sec5",
    )
    st.session_state.nombre_ruta_actual = nombre_r

    st.markdown(SEPARADOR_FUTURISTA_HTML, unsafe_allow_html=True)
    st.markdown(
        '<div class="sec5-section-lbl"><span>RUTAS GUARDADAS</span></div>',
        unsafe_allow_html=True,
    )
    busqueda_r = st.text_input(
        "Buscar ruta",
        value=st.session_state.buscar_ruta_guardada,
        placeholder="Buscar ruta por nombre...",
        label_visibility="collapsed",
        key="input_buscar_ruta_sec5",
    )
    st.session_state.buscar_ruta_guardada = busqueda_r

    rutas_visibles = [
        (idx_r, r)
        for idx_r, r in enumerate(st.session_state.rutas_guardadas)
        if not busqueda_r.strip()
        or busqueda_r.strip().lower() in r.get("nombre", "").lower()
    ]

    if not rutas_visibles:
        st.markdown(
            '<div class="sec5-ruta-meta">No hay rutas guardadas para mostrar todavía.</div>',
            unsafe_allow_html=True,
        )
    else:
        for idx_real, ruta_item in reversed(rutas_visibles):
            total_dirs = len(ruta_item.get("paradas", []))
            fecha_r = ruta_item.get("fecha", fecha_hoy_app)
            st.markdown('<div class="sec5-ruta-card">', unsafe_allow_html=True)
            st.markdown(
                f'<div class="sec5-ruta-nombre">{ruta_item.get("nombre", "Ruta sin nombre")}</div>'
                f'<div class="sec5-ruta-meta">{fecha_r} · {total_dirs} direcciones</div>',
                unsafe_allow_html=True,
            )
            c_load, c_del = st.columns([1.3, 1])
            with c_load:
                if st.button(
                    "+ Cargar ruta",
                    key=f"btn_cargar_ruta_sec5_{idx_real}",
                    use_container_width=True,
                ):
                    st.session_state.paradas = [
                        {
                            "direccion": p["direccion"],
                            "nota": p.get("nota", ""),
                            "tipo": p.get("tipo", "Entrega"),
                            "lat": p["lat"],
                            "lon": p["lon"],
                            "entregado": False,
                            "fallido": False,
                        }
                        for p in ruta_item.get("paradas", [])
                    ]
                    if ruta_item.get("origen") is not None:
                        st.session_state.origen = ruta_item["origen"]
                    st.session_state.nombre_ruta_actual = ruta_item.get(
                        "nombre", ""
                    )
                    st.session_state.ruta_finalizada = False
                    st.session_state.menu_rutas_abierto = False
                    st.rerun()
            with c_del:
                if st.button(
                    "Eliminar",
                    key=f"btn_eliminar_ruta_sec5_{idx_real}",
                    use_container_width=True,
                ):
                    st.session_state.rutas_guardadas.pop(idx_real)
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    if st.button(
        "Cerrar panel",
        key="btn_cerrar_panel_sec5",
        use_container_width=True,
    ):
        st.session_state.menu_rutas_abierto = False
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
