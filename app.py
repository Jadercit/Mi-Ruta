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
ICONO_MARCA_SVG = '<svg width="42" height="42" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="2" y="2" width="60" height="60" rx="15" fill="#081626" stroke="#29C5FF" stroke-width="2"/><path d="M18 46C34 46 44 41 44 34C44 28 24 29 24 23C24 18 35 17 45 17" stroke="#29C5FF" stroke-width="2.6" stroke-linecap="round"/><polyline points="28,43 32,45 28,47" fill="none" stroke="#7DD3FC" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><polyline points="35,28 39,30 35,32" fill="none" stroke="#29C5FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="18" cy="48" rx="5.5" ry="2" stroke="#29C5FF" stroke-width="1.3"/><path d="M18 28C13.6 28 10 31.5 10 35.8C10 41.2 18 47.5 18 47.5C18 47.5 26 41.2 26 35.8C26 31.5 22.4 28 18 28Z" fill="#0B1E33" stroke="#29C5FF" stroke-width="2.2"/><circle cx="18" cy="35.5" r="3" fill="#29C5FF"/><ellipse cx="46" cy="24" rx="5.5" ry="2" stroke="#29C5FF" stroke-width="1.3"/><path d="M46 7C42.1 7 39 10.1 39 13.9C39 18.7 46 24 46 24C46 24 53 18.7 53 13.9C53 10.1 49.9 7 46 7Z" fill="#0B1E33" stroke="#29C5FF" stroke-width="2.2"/><circle cx="46" cy="13.8" r="2.8" fill="#7DD3FC"/></svg>'

PIN_AZUL_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z" fill="#0B2239" stroke="#29C5FF" stroke-width="2"/><circle cx="12" cy="9" r="3" fill="#29C5FF"/></svg>'

LUPA_FUTURISTA_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="10.5" cy="10.5" r="6.5" stroke="#29C5FF" stroke-width="2"/><circle cx="10.5" cy="10.5" r="2.2" fill="#29C5FF" fill-opacity="0.35"/><line x1="15.5" y1="15.5" x2="21" y2="21" stroke="#7DD3FC" stroke-width="2.2" stroke-linecap="round"/><path d="M7.5 8.5C8.2 7.4 9.3 6.8 10.6 6.8" stroke="#E0F7FF" stroke-width="1.4" stroke-linecap="round"/></svg>'

OBS_FUTURISTA_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><rect x="3.5" y="3.5" width="17" height="17" rx="5" fill="#081626" stroke="#29C5FF" stroke-width="1.8"/><line x1="7.5" y1="9" x2="16.5" y2="9" stroke="#7DD3FC" stroke-width="1.6" stroke-linecap="round"/><line x1="7.5" y1="12.5" x2="14" y2="12.5" stroke="#29C5FF" stroke-width="1.6" stroke-linecap="round"/><circle cx="16.8" cy="15.8" r="1.6" fill="#29C5FF"/></svg>'

DISTANCIA_RUTA_SVG = '<svg width="20" height="18" viewBox="0 0 24 22" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="5.2" cy="16.5" r="3" fill="#091626" stroke="#29C5FF" stroke-width="1.8"/><circle cx="5.2" cy="16.5" r="1.1" fill="#7DD3FC"/><path d="M7.8 15.2C11.5 13.5 8.5 8.2 14.5 6.2" stroke="#29C5FF" stroke-width="1.8" stroke-linecap="round"/><polyline points="11.5,14.8 13.3,14.2 12.4,15.9" fill="none" stroke="#7DD3FC" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M18.8 2C16.6 2 14.8 3.8 14.8 6C14.8 8.8 18.8 12.2 18.8 12.2C18.8 12.2 22.8 8.8 22.8 6C22.8 3.8 21 2 18.8 2Z" fill="#2B0A14" stroke="#FB7185" stroke-width="1.7"/><circle cx="18.8" cy="6" r="1.5" fill="#FB7185"/></svg>'

TIEMPO_RUTA_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><circle cx="12" cy="13" r="8" fill="#081626" stroke="#29C5FF" stroke-width="1.9"/><path d="M10 3H14" stroke="#7DD3FC" stroke-width="2" stroke-linecap="round"/><path d="M12 3V5" stroke="#29C5FF" stroke-width="1.8" stroke-linecap="round"/><path d="M12 13L15.4 9.8" stroke="#7DD3FC" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="13" r="1.5" fill="#29C5FF"/><path d="M6.2 7.2L7.8 8.8" stroke="#29C5FF" stroke-width="1.7" stroke-linecap="round"/></svg>'

CARRO_FUTURISTA_SVG = '<svg width="22" height="15" viewBox="0 0 28 20" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M3 12.5L5.2 8.2C5.8 7.1 6.9 6.5 8.1 6.5H16.5C18.3 6.5 19.8 7.4 21 8.8L25.2 10.5C25.8 10.8 26.2 11.4 26.2 12.1V13.5C26.2 14.3 25.5 15 24.7 15H22.5M12.5 15H15.5M5.5 15H3.5C2.7 15 2 14.3 2 13.5C2 12.9 2.4 12.5 3 12.5Z" stroke="#29C5FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M7.5 8.8H16.2L18.6 10.5H6.6L7.5 8.8Z" fill="#29C5FF" fill-opacity="0.25" stroke="#7DD3FC" stroke-width="1.1" stroke-linejoin="round"/><circle cx="8.8" cy="15" r="2.4" fill="#081626" stroke="#7DD3FC" stroke-width="1.7"/><circle cx="19.2" cy="15" r="2.4" fill="#081626" stroke="#7DD3FC" stroke-width="1.7"/><circle cx="25.2" cy="11.5" r="1.1" fill="#E0F7FF"/></svg>'

CARRO_FUTURISTA_DATA_URI = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(CARRO_FUTURISTA_SVG.encode("utf-8")).decode("utf-8")
)

SEPARADOR_FUTURISTA_HTML = '<div class="futuristic-divider"><svg width="100%" height="12" viewBox="0 0 500 12" preserveAspectRatio="none" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="op3Main" x1="0" y1="6" x2="500" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#29C5FF" stop-opacity="0"/><stop offset="18%" stop-color="#29C5FF" stop-opacity="0.45"/><stop offset="50%" stop-color="#7DD3FC" stop-opacity="1"/><stop offset="82%" stop-color="#29C5FF" stop-opacity="0.45"/><stop offset="100%" stop-color="#29C5FF" stop-opacity="0"/></linearGradient><linearGradient id="op3Glow" x1="100" y1="6" x2="400" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#29C5FF" stop-opacity="0"/><stop offset="50%" stop-color="#29C5FF" stop-opacity="0.32"/><stop offset="100%" stop-color="#29C5FF" stop-opacity="0"/></linearGradient></defs><line x1="120" y1="6" x2="380" y2="6" stroke="url(#op3Glow)" stroke-width="6" stroke-linecap="round"/><path d="M110 6C155 3.5 185 8.5 250 6C315 3.5 345 8.5 390 6" stroke="#29C5FF" stroke-width="0.9" stroke-opacity="0.55" fill="none"/><line x1="65" y1="6" x2="435" y2="6" stroke="url(#op3Main)" stroke-width="1.6" stroke-linecap="round"/><line x1="78" y1="6" x2="96" y2="6" stroke="#7DD3FC" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/><line x1="404" y1="6" x2="422" y2="6" stroke="#7DD3FC" stroke-width="1.6" stroke-dasharray="2 3" stroke-linecap="round"/></svg></div>'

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


@st.cache_data(show_spinner=False, ttl=60)
def geocodificar_direccion(direccion: str, ciudad: str):
    """Busca coordenadas en Colombia priorizando Nominatim y cruce vial."""
    limpia = limpiar_direccion_co(direccion)
    ciudad_limpia = ciudad.strip() if ciudad and ciudad.strip() else "Bogotá, Colombia"
    if "colombia" not in ciudad_limpia.lower():
        ciudad_limpia = f"{ciudad_limpia}, Colombia"

    geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v15", timeout=10)

    # Extrae cruce si tiene formato "Carrera 29 79-40" -> "Carrera 29 & Calle 79"
    cruce = re.sub(
        r"^(Calle|Carrera|Avenida|Diagonal|Transversal)\s+(\d+[A-Za-z]?)\s+(\d+[A-Za-z]?)(?:-\d+)?",
        lambda m: (
            f"{m.group(1)} {m.group(2)} & "
            f"{'Carrera' if m.group(1).lower() in ['calle', 'diagonal'] else 'Calle'} {m.group(3)}"
        ),
        limpia,
        flags=re.IGNORECASE,
    )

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

    # Respaldo con Photon filtrando solo resultados en Colombia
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


if "opciones_dir" not in st.session_state:
    st.session_state.opciones_dir = []
if "ultimo_texto_dir" not in st.session_state:
    st.session_state.ultimo_texto_dir = ""

if "id_parada_form" not in st.session_state:
    st.session_state.id_parada_form = 0
if "opciones_dir" not in st.session_state:
    st.session_state.opciones_dir = []
if "ultimo_texto_dir" not in st.session_state:
    st.session_state.ultimo_texto_dir = ""
if "origen" not in st.session_state:
    st.session_state.origen = None

form_ronda = st.session_state.id_parada_form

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
        key=f"dir_parada_input_{form_ronda}",
    )
    if direccion.strip() != st.session_state.ultimo_texto_dir:
        st.session_state.ultimo_texto_dir = direccion.strip()
        if len(direccion.strip()) >= 4:
            ciudad_ref = "Colombia" if st.session_state.origen else "Bogotá, Colombia"
            st.session_state.opciones_dir = buscar_opciones_direccion(
                direccion, ciudad_ref
            )
        else:
            st.session_state.opciones_dir = []

    opcion_elegida = None
    if st.session_state.opciones_dir:
        etiquetas = [op["label"] for op in st.session_state.opciones_dir]
        seleccion = st.selectbox(
            "Sugerencias con nomenclatura",
            etiquetas,
            label_visibility="collapsed",
            key=f"select_opc_{form_ronda}",
        )
        opcion_elegida = next(
            (op for op in st.session_state.opciones_dir if op["label"] == seleccion),
            None,
        )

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

col_tipo, col_btn = st.columns([1, 1.35])
with col_tipo:
    tipo_parada = st.selectbox(
        "Tipo de parada",
        ["Entrega", "Recolección"],
        label_visibility="collapsed",
        key=f"tipo_parada_input_{form_ronda}",
    )
with col_btn:
    agregar = st.button(
        "✓ Aceptar", type="primary", use_container_width=True, key=f"btn_aceptar_{form_ronda}"
    )

if agregar and direccion.strip():
    if opcion_elegida is not None:
        lat, lon = opcion_elegida["lat"], opcion_elegida["lon"]
    else:
        ciudad_ref = "Colombia" if st.session_state.origen else "Bogotá, Colombia"
        with st.spinner("Localizando coordenada..."):
            lat, lon = geocodificar_direccion(direccion, ciudad_ref)

    if lat is not None and lon is not None:
        st.session_state.paradas.append({
            "direccion": direccion.strip(),
            "nota": nota.strip(),
            "tipo": tipo_parada,
            "lat": lat,
            "lon": lon,
            "entregado": False,
            "fallido": False,
        })
        st.session_state.opciones_dir = []
        st.session_state.ultimo_texto_dir = ""
        st.session_state.id_parada_form += 1
        st.session_state.enfocar_proxima_parada = True
        st.rerun()
    else:
        st.error(
            "No encontré esa dirección. Prueba con el barrio o un punto de referencia cercano."
        )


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
if "id_parada_form" not in st.session_state:
    st.session_state.id_parada_form = 0
if "enfocar_proxima_parada" not in st.session_state:
    st.session_state.enfocar_proxima_parada = False
if "scroll_target_idx" not in st.session_state:
    st.session_state.scroll_target_idx = None


# ==============================================================================
# SECCIÓN 1: IMAGEN VISUAL (ESTILOS FUTURISTAS, ENCABEZADO Y PUNTO DE PARTIDA)
# ==============================================================================
st.markdown(
    "<style>"
    ".stApp{background-color:#0B1320!important;background-image:radial-gradient(circle at 15% 15%,rgba(41,197,255,0.09) 0%,transparent 45%),radial-gradient(circle at 85% 85%,rgba(41,197,255,0.06) 0%,transparent 45%);color:#F8FAFC!important;}"
    ".block-container{padding-top:0.65rem!important;padding-bottom:1.5rem!important;padding-left:0.9rem!important;padding-right:0.9rem!important;max-width:520px;}"
    'header[data-testid="stHeader"]{display:none;}'
    ".brand-header{background:linear-gradient(135deg,#091626 0%,#12263F 100%);padding:12px 16px;border-radius:16px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;border:1.5px solid #29C5FF;box-shadow:0 0 18px rgba(41,197,255,0.22);}"
    ".brand-left{display:flex;align-items:center;gap:12px;}"
    ".brand-title{color:#FFFFFF;font-size:1.25rem;font-weight:800;letter-spacing:0.8px;margin:0;line-height:1.15;}"
    ".brand-sub{color:#29C5FF;font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;display:block;margin-top:2px;}"
    ".status-chip{background:rgba(41,197,255,0.14);color:#7DD3FC;border:1px solid #29C5FF;padding:5px 12px;border-radius:20px;font-size:0.78rem;font-weight:800;white-space:nowrap;}"
    ".section-kicker{display:flex;align-items:center;gap:8px;color:#29C5FF;font-weight:800;font-size:0.84rem;letter-spacing:0.8px;margin-bottom:4px;}"
    ".futuristic-divider{width:100%;margin:1px 0!important;line-height:0;}"
    ".gps-status-on{display:inline-flex;align-items:center;gap:6px;color:#10B981;font-size:0.84rem;font-weight:800;margin-top:2px;}"
    ".gps-status-off{display:inline-flex;align-items:center;gap:6px;color:#EF4444;font-size:0.84rem;font-weight:800;margin-top:2px;}"
    ".metrics-bar{background:linear-gradient(135deg,#091626 0%,#12263F 100%);color:#E2E8F0;border:1.5px solid #29C5FF;border-radius:14px;padding:10px 14px;margin-top:8px;margin-bottom:10px;display:flex;justify-content:space-around;align-items:center;font-size:0.85rem;font-weight:700;}"
    ".metric-item{display:inline-flex;align-items:center;gap:6px;}"
    ".metrics-bar span b{color:#29C5FF;}"
    '[data-testid="stForm"]{background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;border:1.5px solid #29C5FF!important;border-radius:18px!important;padding:14px!important;}'
    '[data-testid="stForm"] .stTextInput input{background-color:#0E1B2D!important;background:#0E1B2D!important;color:#E2E8F0!important;border:1.5px solid #25466E!important;border-radius:12px!important;min-height:42px!important;}'
    '[data-testid="stForm"] .stTextInput input:focus{border-color:#29C5FF!important;box-shadow:0 0 0 1px rgba(41,197,255,0.35)!important;}'
    '[data-testid="stForm"] .stTextInput input::placeholder{color:#8FA3BD!important;opacity:1!important;}'
    '[data-testid="stForm"] .stSelectbox div[data-baseweb="select"] > div,[data-testid="stForm"] .stSelectbox div[data-baseweb="select"] > div > div{background-color:#0E1B2D!important;background:#0E1B2D!important;color:#E2E8F0!important;border-radius:12px!important;min-height:42px!important;}'
    '[data-testid="stForm"] .stSelectbox div[data-baseweb="select"] > div{border:1.5px solid #29C5FF!important;}'
    '[data-testid="stForm"] .stSelectbox div[data-baseweb="select"] > div > div{border:none!important;min-height:unset!important;}'
    '[data-testid="stForm"] .stSelectbox span,[data-testid="stForm"] .stSelectbox div[data-baseweb="select"] svg{color:#E2E8F0!important;fill:#29C5FF!important;}'
    'div[data-baseweb="popover"] > div,div[data-baseweb="popover"] ul,div[role="listbox"]{background-color:#0E1B2D!important;background:#0E1B2D!important;border:1.5px solid #29C5FF!important;border-radius:12px!important;}'
    'div[data-baseweb="popover"] li,div[role="option"],div[role="option"] *,div[data-baseweb="popover"] li *{color:#E2E8F0!important;background-color:transparent!important;}'
    'div[data-baseweb="popover"] li:hover,div[data-baseweb="popover"] li:hover *,div[role="option"]:hover,div[role="option"]:hover *{background-color:#152A46!important;color:#7DD3FC!important;}'
    'div[role="option"][aria-selected="true"],div[role="option"][aria-selected="true"] *,li[aria-selected="true"],li[aria-selected="true"] *{background-color:#123254!important;color:#29C5FF!important;font-weight:700!important;}'
    ".dir-lupa-wrap{display:flex;align-items:center;gap:8px;color:#29C5FF;font-size:0.78rem;font-weight:700;margin-bottom:4px;padding-left:2px;}"
    'div[data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stVerticalBlockBorderWrapper"] > div,div[data-testid="stVerticalBlockBorderWrapper"] > div > div,div[data-testid="stVerticalBlockBorderWrapper"] > div > div > div{border:1.5px solid #29C5FF!important;border-color:#29C5FF!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;border:1.5px solid #29C5FF!important;border-radius:16px!important;padding-top:6px!important;padding-bottom:6px!important;color:#F8FAFC!important;box-shadow:0 0 18px rgba(41,197,255,0.25)!important;}'
    'div[data-testid="stElementContainer"]:has(iframe[title*="streamlit_js_eval"]),div:has(> iframe[title*="streamlit_js_eval"]){display:none!important;height:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important;}'
    'iframe[title*="streamlit_js_eval"]{display:none!important;height:0!important;min-height:0!important;width:0!important;border:none!important;background:transparent!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe){background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;border:1.5px solid #29C5FF!important;border-radius:16px!important;padding:6px!important;box-shadow:0 0 18px rgba(41,197,255,0.25)!important;overflow:hidden!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe) > div:first-child{border:none!important;border-top:none!important;padding:0!important;}'
    'div[data-testid="stVerticalBlockBorderWrapper"]:has(iframe) iframe{border:none!important;border-top:none!important;border-radius:12px!important;display:block!important;}'
    ".stTextInput input{background-color:#F8FAFC!important;color:#0F172A!important;border:1.5px solid #29C5FF!important;border-radius:12px!important;}"
    ".stTextInput input::placeholder{color:#64748B!important;opacity:1!important;}"
    ".stRadio{margin-bottom:0!important;}"
    '.stRadio div[role="radiogroup"]{background:transparent!important;gap:10px!important;}'
    ".stRadio label{background:transparent!important;color:#E2E8F0!important;}"
    ".stRadio label p{color:#E2E8F0!important;font-weight:600!important;}"
    'div[data-testid="stHorizontalBlock"]{align-items:center!important;}'
    ".stButton > button,.stLinkButton > a{border-radius:12px!important;font-weight:700!important;height:42px!important;min-height:42px!important;padding:0 8px!important;display:inline-flex!important;align-items:center!important;justify-content:center!important;}"
    ".stButton > button,.stLinkButton > a{background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;color:#E2E8F0!important;border:1.5px solid #29C5FF!important;}"
    ".stButton > button *,.stButton > button p,.stLinkButton > a *,.stLinkButton > a p{border:none!important;background:transparent!important;font-size:0.8rem!important;font-weight:800!important;white-space:nowrap!important;}"
    ".stButton > button:hover,.stLinkButton > a:hover{background:linear-gradient(180deg,#0D223A 0%,#183556 100%)!important;border-color:#7DD3FC!important;box-shadow:0 0 12px rgba(41,197,255,0.28)!important;}"
    'button[kind="primary"],button[kind="primary"] *,button[kind="primary"] p{background:linear-gradient(90deg,#0284C7 0%,#29C5FF 100%)!important;color:#FFFFFF!important;border:none!important;}'
    'button[kind="primary"] *,button[kind="primary"] p{background:transparent!important;}'
    '[data-testid="stFormSubmitButton"] button,[data-testid="stFormSubmitButton"] button *,[data-testid="stFormSubmitButton"] button p,[data-testid="stFormSubmitButton"] button span{background:linear-gradient(90deg,#0284C7 0%,#29C5FF 100%)!important;color:#34D399!important;font-weight:800!important;letter-spacing:0.3px!important;text-shadow:0 0 10px rgba(52,211,153,0.35)!important;border:none!important;}'
    '[data-testid="stFormSubmitButton"] button *,[data-testid="stFormSubmitButton"] button p,[data-testid="stFormSubmitButton"] button span{background:transparent!important;}'
    f'.btn-ir-futurista a::before{{content:"";display:inline-block;width:22px;height:15px;margin-right:5px;vertical-align:middle;background-image:url("{CARRO_FUTURISTA_DATA_URI}");background-size:contain;background-repeat:no-repeat;background-position:center;}}'
    "div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button,div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button *,div[data-testid='stElementContainer']:has(.btn-ok-verde) + div[data-testid='stElementContainer'] button p{color:#34D399!important;}"
    "div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button,div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button *,div[data-testid='stElementContainer']:has(.btn-fail-rojo) + div[data-testid='stElementContainer'] button p{color:#FB7185!important;}"
    ".obs-line{display:inline-flex;align-items:center;gap:6px;color:#CBD5E1;font-size:0.85rem;margin-top:2px;margin-bottom:6px;}"
    ".futuristic-empty{background:linear-gradient(180deg,#091626 0%,#12263F 100%);border:1.5px solid #29C5FF;border-radius:18px;padding:20px 16px;text-align:center;margin-top:10px;}"
    ".futuristic-empty p{color:#CBD5E1;font-size:0.9rem;margin-top:10px;margin-bottom:0;}"
    ".futuristic-empty strong{color:#29C5FF;}"
    ".node-badge{display:inline-flex;align-items:center;justify-content:center;background:#081626;color:#29C5FF;border:1.5px solid #29C5FF;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-badge-rec{display:inline-flex;align-items:center;justify-content:center;background:#1C1406;color:#FBBF24;border:1.5px solid #F59E0B;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-done{display:inline-flex;align-items:center;justify-content:center;background:#10B981;color:#FFFFFF;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
    ".node-fail{display:inline-flex;align-items:center;justify-content:center;background:#9F1239;color:#FFE4E6;border:1.5px solid #FB7185;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}"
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
                f'<span style="color:#29C5FF;font-size:0.82rem;">Salida fijada: <b>{st.session_state.origen["direccion"]}</b></span>',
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
        "background:radial-gradient(circle,#E0F7FF 0%,#29C5FF 55%,#0284C7 100%);"
        "border:2.5px solid #FFFFFF;"
        'box-shadow:0 0 0 5px rgba(41,197,255,0.28),0 0 12px #29C5FF;"></div>'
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
        borde = "#29C5FF"
        fondo = "#091626"
    icon_html = (
        f'<div style="background-color:{fondo};color:{borde};border:2px solid {borde};'
        f"border-radius:8px;width:26px;height:26px;display:flex;align-items:center;"
        f"justify-content:center;font-weight:800;font-size:12px;"
        f'box-shadow:0 0 8px rgba(41,197,255,0.35);">{i+1}</div>'
    )
    folium.Marker(
        [p["lat"], p["lon"]],
        popup=f"<b>{i+1}. {p['direccion']}</b><br>{p['nota']}",
        icon=folium.DivIcon(
            html=icon_html, icon_size=(26, 26), icon_anchor=(13, 13)
        ),
    ).add_to(mapa)
    puntos_clave.append([p["lat"], p["lon"]])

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
            mins = round(routes[0]["duration"] / 60.0)
            return trazo, km, mins
    except Exception:
        pass

    return puntos_lat_lon, 0.0, 0.0


trazo_calles, km_total, min_total = obtener_trazo_calles(puntos_clave)
if len(trazo_calles) >= 2:
    folium.PolyLine(
        trazo_calles, color="#29C5FF", weight=6, opacity=0.22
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
            "fill": "#7DD3FC",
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

if "opciones_dir" not in st.session_state:
    st.session_state.opciones_dir = []

form_ronda = st.session_state.id_parada_form

with st.form("agregar_parada", clear_on_submit=False):
    col_dir, col_nota = st.columns([1.35, 1])
    with col_dir:
        st.markdown(
            f'<div class="dir-lupa-wrap">{LUPA_FUTURISTA_SVG}<span>Dirección</span></div>',
            unsafe_allow_html=True,
        )
        direccion = st.text_input(
            "Dirección",
            placeholder="Ej: carrera 29 # 79-40",
            label_visibility="collapsed",
            key=f"dir_parada_input_{form_ronda}",
        )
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

    col_tipo, col_buscar = st.columns([1, 1.25])
    with col_tipo:
        tipo_parada = st.selectbox(
            "Tipo de parada",
            ["Entrega", "Recolección"],
            label_visibility="collapsed",
            key=f"tipo_parada_input_{form_ronda}",
        )
    with col_buscar:
        buscar_opc = st.form_submit_button(
            "🔎 Buscar opciones", use_container_width=True
        )

    if buscar_opc and direccion.strip():
        ciudad_ref = "Colombia" if st.session_state.origen else "Bogotá, Colombia"
        with st.spinner("Buscando posibles direcciones..."):
            st.session_state.opciones_dir = buscar_opciones_direccion(
                direccion, ciudad_ref
            )
        if not st.session_state.opciones_dir:
            st.warning(
                "No se encontraron coincidencias claras. Intenta incluir barrio o ciudad."
            )

    opcion_elegida = None
    if st.session_state.opciones_dir:
        etiquetas = [op["label"] for op in st.session_state.opciones_dir]
        seleccion = st.selectbox(
            "Elige la dirección correcta de la lista:",
            etiquetas,
            key=f"select_opc_{form_ronda}",
        )
        opcion_elegida = next(
            (op for op in st.session_state.opciones_dir if op["label"] == seleccion),
            None,
        )

    agregar = st.form_submit_button(
        "✓ Aceptar", type="primary", use_container_width=True
    )

    if agregar and direccion.strip():
        if opcion_elegida is not None:
            lat, lon = opcion_elegida["lat"], opcion_elegida["lon"]
        else:
            ciudad_ref = "Colombia" if st.session_state.origen else "Bogotá, Colombia"
            with st.spinner("Localizando coordenada..."):
                lat, lon = geocodificar_direccion(direccion, ciudad_ref)

        if lat is not None and lon is not None:
            st.session_state.paradas.append({
                "direccion": direccion.strip(),
                "nota": nota.strip(),
                "tipo": tipo_parada,
                "lat": lat,
                "lon": lon,
                "entregado": False,
                "fallido": False,
            })
            st.session_state.opciones_dir = []
            st.session_state.id_parada_form += 1
            st.session_state.enfocar_proxima_parada = True
            st.rerun()
        else:
            st.error(
                "No encontré esa dirección. Prueba con el barrio o un punto de referencia cercano."
            )

if st.session_state.enfocar_proxima_parada:
    st.session_state.enfocar_proxima_parada = False
    st.markdown(
        "<script>"
        "const inputs = window.parent.document.querySelectorAll('[data-testid=\"stForm\"] input[type=\"text\"]');"
        "if (inputs.length > 0) { inputs[0].focus(); }"
        "</script>",
        unsafe_allow_html=True,
    )

if not st.session_state.paradas:
    empty_html = (
        '<div class="futuristic-empty">'
        '<svg width="180" height="82" viewBox="0 0 220 100" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<line x1="20" y1="22" x2="200" y2="22" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>'
        '<line x1="20" y1="52" x2="200" y2="52" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>'
        '<line x1="20" y1="82" x2="200" y2="82" stroke="#1E3A5F" stroke-width="1" stroke-dasharray="4 4"/>'
        '<path d="M 28 80 C 72 80, 62 48, 110 48 C 158 48, 148 20, 192 20" stroke="#29C5FF" stroke-width="4" stroke-linecap="round"/>'
        '<polyline points="82,53 90,51 86,59" fill="none" stroke="#7DD3FC" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<rect x="20" y="72" width="14" height="14" rx="4" fill="#091626" stroke="#29C5FF" stroke-width="2.5"/>'
        '<rect x="103" y="41" width="14" height="14" rx="4" fill="#091626" stroke="#29C5FF" stroke-width="2.5"/>'
        '<polygon points="194,10 204,24 194,21 184,24" fill="#29C5FF"/>'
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
                st.rerun()
    else:
        if st.button(
            "♲ Limpiar todo", key="btn_limpiar_todo", use_container_width=True
        ):
            st.session_state.paradas = []
            st.rerun()

    if km_total is not None and min_total is not None:
        st.markdown(
            f'<div class="metrics-bar"><span class="metric-item">{DISTANCIA_RUTA_SVG}<span>Distancia: <b>{km_total} km</b></span></span><span class="metric-item">{TIEMPO_RUTA_SVG}<span>Tiempo est.: <b>{min_total} min</b></span></span></div>',
            unsafe_allow_html=True,
        )

    for i, p in enumerate(st.session_state.paradas):
        tipo_actual = p.get("tipo", "Entrega")
        es_recoleccion = tipo_actual == "Recolección"
        color_tipo = "#FBBF24" if es_recoleccion else "#29C5FF"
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
            gmaps_url = (
                f"https://www.google.com/maps/search/?api=1&query={p['lat']},{p['lon']}"
            )
            c_ir, c_gm, c_ok, c_fail, c_del = st.columns([1.0, 0.85, 0.9, 1.05, 0.85])
            with c_ir:
                st.markdown(
                    '<div class="btn-ir-futurista">', unsafe_allow_html=True
                )
                st.link_button("Ir", waze_url, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with c_gm:
                st.link_button("Maps", gmaps_url, use_container_width=True)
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
