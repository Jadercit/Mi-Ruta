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

SEPARADOR_FUTURISTA_HTML = '<div class="futuristic-divider"><svg width="100%" height="14" viewBox="0 0 400 14" preserveAspectRatio="none" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="divGrad" x1="0" y1="7" x2="400" y2="7" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#29C5FF" stop-opacity="0.05"/><stop offset="25%" stop-color="#29C5FF" stop-opacity="0.55"/><stop offset="50%" stop-color="#7DD3FC" stop-opacity="0.95"/><stop offset="75%" stop-color="#29C5FF" stop-opacity="0.55"/><stop offset="100%" stop-color="#29C5FF" stop-opacity="0.05"/></linearGradient></defs><line x1="8" y1="7" x2="392" y2="7" stroke="url(#divGrad)" stroke-width="1.5"/><path d="M90 7C145 4.5 255 9.5 310 7" stroke="#29C5FF" stroke-width="0.9" stroke-opacity="0.65"/><circle cx="200" cy="7" r="2.2" fill="#7DD3FC"/></svg></div>'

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


@st.cache_data(show_spinner=False, ttl=3600)
def geocodificar_direccion(direccion: str, ciudad: str):
    """Busca coordenadas usando Nominatim con respaldo de dirección normalizada."""
    geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v9", timeout=10)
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
    '<style>'
    '.stApp{background-color:#0B1320!important;background-image:radial-gradient(circle at 15% 15%,rgba(41,197,255,0.09) 0%,transparent 45%),radial-gradient(circle at 85% 85%,rgba(41,197,255,0.06) 0%,transparent 45%);color:#F8FAFC!important;}'
    '.block-container{padding-top:0.65rem!important;padding-bottom:1.5rem!important;padding-left:0.9rem!important;padding-right:0.9rem!important;max-width:520px;}'
    'header[data-testid="stHeader"]{display:none;}'
    '.brand-header{background:linear-gradient(135deg,#091626 0%,#12263F 100%);padding:12px 16px;border-radius:16px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;border:1.5px solid #29C5FF;box-shadow:0 0 18px rgba(41,197,255,0.22);position:relative;overflow:hidden;}'
    '.brand-header::after{content:"";position:absolute;bottom:0;left:14px;right:14px;height:2px;background:linear-gradient(90deg,#29C5FF 0%,#7DD3FC 50%,#29C5FF 100%);}'
    '.brand-left{display:flex;align-items:center;gap:12px;}'
    '.brand-title{color:#FFFFFF;font-size:1.25rem;font-weight:800;letter-spacing:0.8px;margin:0;line-height:1.15;}'
    '.brand-sub{color:#29C5FF;font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;display:block;margin-top:2px;}'
    '.status-chip{background:rgba(41,197,255,0.14);color:#7DD3FC;border:1px solid #29C5FF;padding:5px 12px;border-radius:20px;font-size:0.78rem;font-weight:800;white-space:nowrap;}'
    '.section-kicker{display:flex;align-items:center;gap:8px;color:#29C5FF;font-weight:800;font-size:0.84rem;letter-spacing:0.8px;margin-bottom:6px;}'
    '.futuristic-divider{width:100%;margin:6px 0;line-height:0;}'
    '.gps-status-on{display:inline-flex;align-items:center;gap:6px;color:#10B981;font-size:0.84rem;font-weight:800;margin-top:4px;}'
    '.gps-status-off{display:inline-flex;align-items:center;gap:6px;color:#EF4444;font-size:0.84rem;font-weight:800;margin-top:4px;}'
    '.metrics-bar{background:linear-gradient(135deg,#091626 0%,#12263F 100%);color:#E2E8F0;border:1.5px solid #29C5FF;border-radius:14px;padding:10px 14px;margin-bottom:10px;display:flex;justify-content:space-around;font-size:0.85rem;font-weight:700;}'
    '.metrics-bar span b{color:#29C5FF;}'
    '[data-testid="stForm"]{background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;border:1.5px solid #29C5FF!important;border-radius:18px!important;padding:14px!important;}'
    '[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stVerticalBlockBorderWrapper"] > div{border-color:#29C5FF!important;}'
    '[data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(180deg,#091626 0%,#12263F 100%)!important;border:1.5px solid #29C5FF!important;border-radius:16px!important;color:#F8FAFC!important;box-shadow:0 0 14px rgba(41,197,255,0.14)!important;}'
    '.map-frame-wrap{border:1.5px solid #29C5FF;border-radius:16px;overflow:hidden;background:#091626;box-shadow:0 0 16px rgba(41,197,255,0.2);margin-bottom:10px;line-height:0;}'
    '.map-frame-wrap iframe{border-radius:14px!important;display:block!important;}'
    '.stTextInput input{background-color:#F8FAFC!important;color:#0F172A!important;border:1.5px solid #29C5FF!important;border-radius:12px!important;}'
    '.stTextInput input::placeholder{color:#64748B!important;opacity:1!important;}'
    '.stRadio div[role="radiogroup"]{background:transparent!important;gap:10px!important;}'
    '.stRadio label{background:transparent!important;color:#E2E8F0!important;}'
    '.stRadio label p{color:#E2E8F0!important;font-weight:600!important;}'
    '.stButton > button,.stLinkButton > a{border-radius:12px!important;font-weight:700!important;height:44px!important;}'
    'button[kind="primary"],[data-testid="stFormSubmitButton"] button{background:linear-gradient(90deg,#0284C7 0%,#29C5FF 100%)!important;color:#FFFFFF!important;border:none!important;}'
    '.futuristic-empty{background:linear-gradient(180deg,#091626 0%,#12263F 100%);border:1.5px solid #29C5FF;border-radius:18px;padding:20px 16px;text-align:center;margin-top:10px;}'
    '.futuristic-empty p{color:#CBD5E1;font-size:0.9rem;margin-top:10px;margin-bottom:0;}'
    '.futuristic-empty strong{color:#29C5FF;}'
    '.node-badge{display:inline-flex;align-items:center;justify-content:center;background:#081626;color:#29C5FF;border:1.5px solid #29C5FF;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}'
    '.node-done{display:inline-flex;align-items:center;justify-content:center;background:#10B981;color:#FFFFFF;width:26px;height:26px;border-radius:8px;font-size:0.82rem;font-weight:800;margin-right:8px;}'
    '</style>',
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
    zoom = 1
