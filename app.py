import folium
from geopy.geocoders import Nominatim
import requests
import streamlit as st
from streamlit_folium import st_folium
from streamlit_js_eval import get_geolocation

st.set_page_config(
    page_title="Mi Ruta",
    page_icon="💠",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    .stApp { background-color: #F1F5F9 !important; color: #0F172A !important; }
    .block-container { padding-top: 0.6rem !important; padding-bottom: 1.5rem !important; padding-left: 0.9rem !important; padding-right: 0.9rem !important; max-width: 520px; }
    header[data-testid="stHeader"] { display: none; }
    .brand-header {
        background: linear-gradient(135deg, #1E293B 0%, #334155 100%);
        padding: 12px 16px; border-radius: 16px; display: flex; justify-content: space-between; align-items: center;
        margin-bottom: 10px; border: 1.5px solid #38BDF8; box-shadow: 0 4px 12px rgba(30, 41, 59, 0.15);
    }
    .brand-left { display: flex; align-items: center; gap: 10px; }
    .brand-title { color: #FFFFFF; font-size: 1.25rem; font-weight: 800; letter-spacing: 0.5px; margin: 0; }
    .brand-sub { color: #38BDF8; font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; display: block; }
    .status-chip {
        background-color: rgba(56, 189, 248, 0.18); color: #38BDF8; border: 1px solid #38BDF8;
        padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 700;
    }
    [data-testid="stForm"] {
        background-color: #1E293B !important;
        border: 1.5px solid #38BDF8 !important;
        border-radius: 18px !important;
        padding: 14px !important;
    }
    .stTextInput input {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1.5px solid #94A3B8 !important;
        border-radius: 12px !important;
    }
    .stTextInput input::placeholder { color: #64748B !important; opacity: 1 !important; }
    .stButton > button, .stLinkButton > a { border-radius: 12px !important; font-weight: 700 !important; height: 44px !important; }
    button[kind="primary"], [data-testid="stFormSubmitButton"] button {
        background: linear-gradient(90deg, #0284C7 0%, #38BDF8 100%) !important;
        color: #FFFFFF !important; border: none !important;
    }
    .futuristic-empty {
        background: linear-gradient(180deg, #1E293B 0%, #334155 100%);
        border: 1.5px solid #38BDF8; border-radius: 18px; padding: 20px 16px; text-align: center; margin-top: 10px;
    }
    .futuristic-empty p { color: #CBD5E1; font-size: 0.9rem; margin-top: 10px; margin-bottom: 0; }
    .futuristic-empty strong { color: #38BDF8; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #1E293B !important;
        border: 1.5px solid #38BDF8 !important;
        border-radius: 16px !important;
        color: #F8FAFC !important;
    }
    .node-badge {
        display: inline-flex; align-items: center; justify-content: center;
        background: #0F172A; color: #38BDF8; border: 1.5px solid #38BDF8;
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

if "paradas" not in st.session_state:
    st.session_state.paradas = []
if "origen" not in st.session_state:
    st.session_state.origen = None

total = len(st.session_state.paradas)
completadas = sum(1 for p in st.session_state.paradas if p["entregado"])

st.markdown(
    f"""
<div class="brand-header">
    <div class="brand-left">
        <svg width="34" height="34" viewBox="0 0 40 40" fill="none" xmlns="http://w3.org">
            <rect width="40" height="40" rx="10" fill="#38BDF8" fill-opacity="0.18"/>
            <path d="M10 30C10 22 28 24 28 14C28 10 24 8 20 8" stroke="#38BDF8" stroke-width="2.8" stroke-linecap="round"/>
            <circle cx="10" cy="30" r="3.5" fill="#1E293B" stroke="#38BDF8" stroke-width="2.2"/>
            <circle cx="25" cy="20" r="3" fill="#38BDF8"/>
            <polygon points="20,4 24,11 16,11" fill="#7DD3FC"/>
        </svg>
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
        "<span style='color:#38BDF8; font-weight:800; font-size:0.85rem;'>🚩"
        " PUNTO DE PARTIDA</span>",
        unsafe_allow_html=True,
    )
    modo_inicio = st.radio(
        "Modo inicio",
        ["📡 Mi ubicación GPS actual", "🏠 Iniciar desde otra dirección"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if modo_inicio == "📡 Mi ubicación GPS actual":
        loc = get_geolocation(component_key="gps_usuario")
        if loc and "coords" in loc:
            st.session_state.origen = {
                "direccion": "Mi ubicación actual (GPS)",
                "lat": loc["coords"]["latitude"],
                "lon": loc["coords"]["longitude"],
            }
            st.markdown(
                "<span style='color:#10B981; font-size:0.82rem; font-weight:700;'>●"
                " GPS conectado y listo como punto de salida</span>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<span style='color:#FBBF24; font-size:0.82rem;'>⏳ Permitiendo"
                " acceso al GPS del celular...</span>",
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
                    geolocator = Nominatim(user_agent="mi_ruta_origen_v1")
                    ub_origen = geolocator.geocode(f"{dir_salida}, Colombia")
                    if ub_origen:
                        st.session_state.origen = {
                            "direccion": dir_salida,
                            "lat": ub_origen.latitude,
                            "lon": ub_origen.longitude,
                        }
                        st.rerun()
                    else:
                        st.error("No ubiqué esa dirección de salida.")
        if st.session_state.origen:
            st.markdown(
                "<span style='color:#38BDF8; font-size:0.82rem;'>🚩 Salida"
                f" fijada: <b>{st.session_state.origen['direccion']}</b></span>",
                unsafe_allow_html=True,
            )
                with b2:
                    if st.button("❌", key=f"del_{i}", use_container_width=True):
                        st.session_state.paradas.pop(i)
                        st.rerun()
if st.session_state.origen:
    centro = [st.session_state.origen["lat"], st.session_state.origen["lon"]]
    zoom = 13
elif st.session_state.paradas:
    centro = [
        st.session_state.paradas[0]["lat"],
        st.session_state.paradas[0]["lon"],
    ]
    zoom = 12
else:
    centro = [4.6533, -74.0836]
    zoom = 11

mapa = folium.Map(
    location=centro,
    zoom_start=zoom,
    tiles="OpenStreetMap",
    zoom_control=False,
)

puntos_linea = []
if st.session_state.origen:
    orig = st.session_state.origen
    icon_inicio = '<div style="background-color:#0F172A;color:#FACC15;border:2.5px solid #FACC15;border-radius:50%;width:30px;height:30px;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:14px;box-shadow:0 0 12px rgba(250,204,21,0.6);">🚩</div>'
    folium.Marker(
        [orig["lat"], orig["lon"]],
        popup=f"<b>INICIO:</b> {orig['direccion']}",
        icon=folium.DivIcon(html=icon_inicio),
    ).add_to(mapa)
    puntos_linea.append([orig["lat"], orig["lon"]])

for i, p in enumerate(st.session_state.paradas):
    borde = "#10B981" if p["entregado"] else "#38BDF8"
    fondo = "#064E3B" if p["entregado"] else "#1E293B"
    icon_html = f'<div style="background-color:{fondo};color:{borde};border:2px solid {borde};border-radius:8px;width:28px;height:28px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;box-shadow:0 2px 8px rgba(30,41,59,0.45);">{i+1}</div>'
    folium.Marker(
        [p["lat"], p["lon"]],
        popup=f"<b>{i+1}. {p['direccion']}</b><br>{p['nota']}",
        icon=folium.DivIcon(html=icon_html),
    ).add_to(mapa)
    puntos_linea.append([p["lat"], p["lon"]])

if len(puntos_linea) >= 2:
    folium.PolyLine(
        puntos_linea, color="#0284C7", weight=4, opacity=0.9
    ).add_to(mapa)

st_folium(mapa, height=270, use_container_width=True, returned_objects=[])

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
            geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v4")
            ubicacion = geolocator.geocode(f"{direccion}, {ciudad}")
            if ubicacion:
                st.session_state.paradas.append({
                    "direccion": direccion,
                    "nota": nota,
                    "lat": ubicacion.latitude,
                    "lon": ubicacion.longitude,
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
        <svg width="160" height="80" viewBox="0 0 200 100" fill="none" xmlns="http://w3.org">
            <line x1="20" y1="25" x2="180" y2="25" stroke="#475569" stroke-width="0.8" stroke-dasharray="3 3"/>
            <line x1="20" y1="55" x2="180" y2="55" stroke="#475569" stroke-width="0.8" stroke-dasharray="3 3"/>
            <line x1="20" y1="85" x2="180" y2="85" stroke="#475569" stroke-width="0.8" stroke-dasharray="3 3"/>
            <path d="M 25 82 C 65 82, 55 45, 100 45 C 145 45, 135 18, 175 18" stroke="#38BDF8" stroke-width="4" stroke-linecap="round"/>
            <rect x="19" y="76" width="12" height="12" rx="3" fill="#1E293B" stroke="#38BDF8" stroke-width="2.5"/>
            <rect x="94" y="39" width="12" height="12" rx="3" fill="#1E293B" stroke="#38BDF8" stroke-width="2.5"/>
            <polygon points="175,8 184,22 175,19 166,22" fill="#7DD3FC"/>
        </svg>
        <p><strong>Sistema de ruta listo</strong><br>Ingresa tus primeras paradas arriba para trazar el recorrido desde tu punto de partida.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )
else:
    if len(st.session_state.paradas) >= 2:
        col_opt, col_limp = st.columns([1.6, 1])
        with col_opt:
            if st.button(
                "⚡ OPTIMIZAR MI RUTA", type="primary", use_container_width=True
            ):
                puntos_calc = []
                tiene_origen = st.session_state.origen is not None
                if tiene_origen:
                    puntos_calc.append(
                        f"{st.session_state.origen['lon']},{st.session_state.origen['lat']}"
                    )
                for p in st.session_state.paradas:
                    puntos_calc.append(f"{p['lon']},{p['lat']}")

                coords = ";".join(puntos_calc)
                host_osrm = "router.project-osrm.org"
                url = f"http://{host_osrm}/trip/v1/driving/{coords}?source=first&roundtrip=false"
                try:
                    respuesta = requests.get(url, timeout=10).json()
                    if respuesta.get("code") == "Ok":
                        waypoints = respuesta["waypoints"]
                        if tiene_origen:
                            wp_paradas = waypoints[1:]
                            orden_nuevo = sorted(
                                range(len(wp_paradas)),
                                key=lambda i: wp_paradas[i]["waypoint_index"],
                            )
                        else:
                            orden_nuevo = sorted(
                                range(len(waypoints)),
                                key=lambda i: waypoints[i]["waypoint_index"],
                            )
                        st.session_state.paradas = [
                            st.session_state.paradas[i] for i in orden_nuevo
                        ]
                        st.toast("¡Ruta optimizada desde tu salida!", icon="⚡")
                        st.rerun()
                    else:
                        st.warning(
                            "No se pudo optimizar ahora. Intenta de nuevo."
                        )
                except Exception:
                    st.error("Error de conexión con el servidor de rutas.")
        with col_limp:
            if st.button("🗑️ Limpiar", use_container_width=True):
                st.session_state.paradas = []
                st.rerun()

   [4:10 p. m., 30/11/2026] Jader fabian Melo Huepa: with col2:
                waze_host = "waze.com"
                waze_url = f"https://{waze_host}/ul?ll={p['lat']},{p['lon']}&navigate=yes"
                st.link_button("🚗 Ir", waze_url, use_container_width=True)

                b1, b2 = st.columns(2)
                with b1:
                    texto_btn = "↩️" if p["entregado"] else "✅"
                    if st.button(
                        texto_btn, key=f"btn_{i}", use_container_width=True
                    ):
                        st.session_state.paradas[i]["entregado"] = not p[
                            "entregado"
                        ]
                        st.rerun()
                with b2:
                    if st.button("❌", key=f"del_{i}", use_container_width=True):
                        st.session_state.paradas.pop(i)
                        st.rerun()
[4:13 p. m., 30/11/2026] Jader fabian Melo Huepa: for i, p in enumerate(st.session_state.paradas):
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
            c_ir, c_ok, c_del = st.columns([2, 1, 1])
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
                if st.button("❌", key=f"del_{i}", use_container_width=True):
                    st.session_state.paradas.pop(i)
                    st.rerun()
