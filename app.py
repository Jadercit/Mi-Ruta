import folium
from geopy.geocoders import Nominatim
import requests
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Mi Ruta",
    page_icon="💠",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    .stApp { background-color: #F4F7FA !important; color: #0F172A !important; }
    .block-container { padding-top: 0.6rem !important; padding-bottom: 1.5rem !important; padding-left: 0.9rem !important; padding-right: 0.9rem !important; max-width: 520px; }
    header[data-testid="stHeader"] { display: none; }
    .brand-header {
        background: linear-gradient(135deg, #0284C7 0%, #38BDF8 100%);
        padding: 12px 16px; border-radius: 16px; display: flex; justify-content: space-between; align-items: center;
        margin-bottom: 10px; box-shadow: 0 4px 14px rgba(56, 189, 248, 0.35);
    }
    .brand-left { display: flex; align-items: center; gap: 10px; }
    .brand-title { color: #FFFFFF; font-size: 1.25rem; font-weight: 800; letter-spacing: 0.5px; margin: 0; }
    .brand-sub { color: #E0F2FE; font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; display: block; }
    .status-chip {
        background-color: rgba(255, 255, 255, 0.22); color: #FFFFFF; border: 1px solid rgba(255, 255, 255, 0.5);
        padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 700;
    }
    .stTextInput input { background-color: #FFFFFF !important; color: #0F172A !important; border: 1px solid #CBD5E1 !important; border-radius: 12px !important; }
    .stButton > button, .stLinkButton > a { border-radius: 12px !important; font-weight: 700 !important; height: 44px !important; }
    button[kind="primary"], [data-testid="stFormSubmitButton"] button {
        background: linear-gradient(90deg, #0EA5E9 0%, #38BDF8 100%) !important; color: #FFFFFF !important; border: none !important;
    }
    .futuristic-empty {
        background: #FFFFFF; border: 1px solid #BAE6FD; border-radius: 18px; padding: 22px 16px; text-align: center; margin-top: 8px;
    }
    .futuristic-empty p { color: #64748B; font-size: 0.9rem; margin-top: 10px; margin-bottom: 0; }
    .futuristic-empty strong { color: #0284C7; }
    .node-badge {
        display: inline-flex; align-items: center; justify-content: center;
        background: #E0F2FE; color: #0284C7; border: 1.5px solid #38BDF8;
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

total = len(st.session_state.paradas)
completadas = sum(1 for p in st.session_state.paradas if p["entregado"])

st.markdown(
        """
    <div class="futuristic-empty">
        <svg width="160" height="80" viewBox="0 0 200 100" fill="none" xmlns="http://w3.org">
            <line x1="20" y1="25" x2="180" y2="25" stroke="#E0F2FE" stroke-width="1" stroke-dasharray="3 3"/>
            <line x1="20" y1="55" x2="180" y2="55" stroke="#E0F2FE" stroke-width="1" stroke-dasharray="3 3"/>
            <line x1="20" y1="85" x2="180" y2="85" stroke="#E0F2FE" stroke-width="1" stroke-dasharray="3 3"/>
            <path d="M 25 82 C 65 82, 55 45, 100 45 C 145 45, 135 18, 175 18" stroke="#0EA5E9" stroke-width="4" stroke-linecap="round"/>
            <rect x="19" y="76" width="12" height="12" rx="3" fill="#FFFFFF" stroke="#0EA5E9" stroke-width="2.5"/>
            <rect x="94" y="39" width="12" height="12" rx="3" fill="#FFFFFF" stroke="#0EA5E9" stroke-width="2.5"/>
            <polygon points="175,8 184,22 175,19 166,22" fill="#0284C7"/>
        </svg>
        <p><strong>Sistema de ruta listo</strong><br>Ingresa tus primeras paradas arriba para trazar el recorrido óptimo.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )
if st.session_state.paradas:
    centro = [
        st.session_state.paradas["lat"],
        st.session_state.paradas["lon"],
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
for i, p in enumerate(st.session_state.paradas):
    borde = "#10B981" if p["entregado"] else "#00E5FF"
    fondo = "#064E3B" if p["entregado"] else "#0B1120"
    icon_html = f'<div style="background-color:{fondo};color:{borde};border:2px solid {borde};border-radius:8px;width:28px;height:28px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;box-shadow:0 0 10px rgba(0,229,255,0.45);">{i+1}</div>'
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

st_folium(mapa, height=280, use_container_width=True, returned_objects=[])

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
            geolocator = Nominatim(user_agent="mi_ruta_colombia_pro_v1")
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
        <svg width="160" height="85" viewBox="0 0 200 100" fill="none" xmlns="http://w3.org">
            <defs>
                <linearGradient id="rutaGrad" x1="20" y1="85" x2="180" y2="15" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stop-color="#0284C7"/>
                    <stop offset="50%" stop-color="#00E5FF"/>
                    <stop offset="100%" stop-color="#38BDF8"/>
                </linearGradient>
            </defs>
            <line x1="20" y1="25" x2="180" y2="25" stroke="#334155" stroke-width="0.6" stroke-dasharray="3 3"/>
            <line x1="20" y1="55" x2="180" y2="55" stroke="#334155" stroke-width="0.6" stroke-dasharray="3 3"/>
            <line x1="20" y1="85" x2="180" y2="85" stroke="#334155" stroke-width="0.6" stroke-dasharray="3 3"/>
            <path d="M 25 82 C 65 82, 55 45, 100 45 C 145 45, 135 18, 175 18" stroke="url(#rutaGrad)" stroke-width="4" stroke-linecap="round"/>
            <rect x="19" y="76" width="12" height="12" rx="3" fill="#0B1120" stroke="#00E5FF" stroke-width="2.5"/>
            <rect x="94" y="39" width="12" height="12" rx="3" fill="#0B1120" stroke="#00E5FF" stroke-width="2.5"/>
            <polygon points="175,8 184,22 175,19 166,22" fill="#00E5FF"/>
        </svg>
        <p><strong>Sistema de ruta listo</strong><br>Ingresa tus primeras paradas arriba para trazar el recorrido óptimo.</p>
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
                lista_coords = [
                    f"{p['lon']},{p['lat']}" for p in st.session_state.paradas
                ]
                coords = ";".join(lista_coords)
                host_osrm = "router.project-osrm.org"
                url = f"http://{host_osrm}/trip/v1/driving/{coords}?source=first&roundtrip=false"
                try:
                    respuesta = requests.get(url, timeout=10).json()
                    if respuesta.get("code") == "Ok":
                        waypoints = respuesta["waypoints"]
                        orden_nuevo = sorted(
                            range(len(waypoints)),
                            key=lambda i: waypoints[i]["waypoint_index"],
                        )
                        st.session_state.paradas = [
                            st.session_state.paradas[i] for i in orden_nuevo
                        ]
                        st.toast("¡Ruta optimizada!", icon="⚡")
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

    for i, p in enumerate(st.session_state.paradas):
        with st.container(border=True):
            col1, col2 = st.columns([2.6, 1.3])
            with col1:
                if p["entregado"]:
                    st.markdown(
                        f"<span class='node-done'>✓</span>"
                        f" <s>{p['direccion']}</s>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<span class='node-badge'>{i+1}</span>"
                        f" <b>{p['direccion']}</b>",
                        unsafe_allow_html=True,
                    )
                if p["nota"]:
                    st.caption(f"📦 {p['nota']}")
            with col2:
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
