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
    .block-container {
        padding-top: 0.6rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        max-width: 520px;
    }
    header[data-testid="stHeader"] { display: none; }
    .brand-header {
        background: linear-gradient(135deg, #0B1120 0%, #1E293B 100%);
        padding: 12px 16px;
        border-radius: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
        border: 1px solid rgba(0, 229, 255, 0.25);
        box-shadow: 0 4px 15px rgba(11, 17, 32, 0.15);
    }
    .brand-left { display: flex; align-items: center; gap: 10px; }
    .brand-title { color: #F8FAFC; font-size: 1.25rem; font-weight: 800; letter-spacing: 0.5px; margin: 0; }
    .brand-sub { color: #00E5FF; font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; display: block; }
    .status-chip {
        background-color: rgba(0, 229, 255, 0.12);
        color: #00E5FF;
        border: 1px solid rgba(0, 229, 255, 0.4);
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 700;
    }
    .stButton > button, .stLinkButton > a { border-radius: 12px !important; font-weight: 700 !important; height: 44px !important; }
    button[kind="primary"] {
        background: linear-gradient(90deg, #0284C7 0%, #00B4D8 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.3) !important;
    }
    .futuristic-empty {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
        border: 1px solid rgba(0, 229, 255, 0.2);
        border-radius: 18px;
        padding: 24px 16px;
        text-align: center;
        margin-top: 8px;
    }
    .futuristic-empty p { color: #94A3B8; font-size: 0.9rem; margin-top: 12px; margin-bottom: 0; }
    .futuristic-empty strong { color: #F8FAFC; }
    .node-badge {
        display: inline-flex; align-items: center; justify-content: center;
        background: #0B1120; color: #00E5FF; border: 1.5px solid #00E5FF;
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
    f"""
<div class="brand-header">
    <div class="brand-left">
        <svg width="34" height="34" viewBox="0 0 40 40" fill="none" xmlns="http://w3.org">
            <rect width="40" height="40" rx="10" fill="#00E5FF" fill-opacity="0.12"/>
            <path d="M10 30C10 22 28 24 28 14C28 10 24 8 20 8" stroke="#00E5FF" stroke-width="2.8" stroke-linecap="round"/>
            <circle cx="10" cy="30" r="3.5" fill="#0B1120" stroke="#00E5FF" stroke-width="2.2"/>
            <circle cx="25" cy="20" r="3" fill="#00E5FF"/>
            <polygon points="20,4 24,11 16,11" fill="#38BDF8"/>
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
    tiles="CartoDB positron",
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
