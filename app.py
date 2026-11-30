import folium
from geopy.geocoders import Nominatim
import requests
import streamlit as st
from streamlit_folium import st_folium

# 1. Configuración de página
st.set_page_config(
    page_title="Mi Ruta | Logística", page_icon="📍", layout="centered"
)

# 2. Estilos CSS personalizados para darle aspecto de App Móvil
st.markdown(
    """
<style>
    /* Reducir márgenes superiores en celular */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    /* Botones más modernos y táctiles */
    .stButton > button, .stLinkButton > a {
        border-radius: 12px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease;
    }
    /* Etiquetas de estado */
    .badge-pendiente {
        background-color: #FFF3CD;
        color: #856404;
        padding: 3px 8px;
        border-radius: 8px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .badge-entregado {
        background-color: #D4EDDA;
        color: #155724;
        padding: 3px 8px;
        border-radius: 8px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .numero-parada {
        background-color: #0066FF;
        color: white;
        padding: 2px 8px;
        border-radius: 50%;
        font-weight: bold;
        font-size: 0.9rem;
        margin-right: 6px;
    }
    .numero-entregado {
        background-color: #28A745;
        color: white;
        padding: 2px 8px;
        border-radius: 50%;
        font-weight: bold;
        font-size: 0.9rem;
        margin-right: 6px;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Encabezado limpio
st.markdown("## 📍 Mi Ruta")
st.caption("Tu copiloto inteligente de entregas")

if "paradas" not in st.session_state:
    st.session_state.paradas = []

# 3. Barra de progreso y métricas (Solo aparece si hay paradas)
if st.session_state.paradas:
    total = len(st.session_state.paradas)
    completadas = sum(1 for p in st.session_state.paradas if p["entregado"])
    pendientes = total - completadas

    c1, c2, c3 = st.columns(3)
    c1.metric("📦 Total", total)
    c2.metric("⏳ Pendientes", pendientes)
    c3.metric("✅ Listas", completadas)

    st.progress(completadas / total)
    st.divider()

# 4. Formulario para agregar direcciones (Abierto si no hay rutas, plegable si ya hay)
abierto = len(st.session_state.paradas) == 0
with st.expander("➕ Agregar nueva parada", expanded=abierto):
    with st.form("agregar_parada", clear_on_submit=True):
        col_dir, col_ciu = st.columns([2, 1])
        with col_dir:
            direccion = st.text_input(
                "Dirección o lugar", placeholder="Ej: Calle 80 # 15-20"
            )
        with col_ciu:
            ciudad = st.text_input("Ciudad", value="Bogotá, Colombia")

        nota = st.text_input(
            "Nota / Paquete (opcional)",
            placeholder="Ej: Caja azul, preguntar por Ana",
        )
        agregar = st.form_submit_button(
            "Guardar parada", type="primary", use_container_width=True
        )

        if agregar and direccion:
            with st.spinner("Ubicando en el mapa..."):
                geolocator = Nominatim(user_agent="app_mi_ruta_colombia_v5")
                ubicacion = geolocator.geocode(f"{direccion}, {ciudad}")

                if ubicacion:
                    st.session_state.paradas.append({
                        "direccion": direccion,
                        "nota": nota,
                        "lat": ubicacion.latitude,
                        "lon": ubicacion.longitude,
                        "entregado": False,
                    })
                    st.toast(f"Agregada: {direccion}", icon="📍")
                    st.rerun()
                else:
                    st.error(
                        "No encontré esa dirección. Intenta con el barrio o un"
                        " sitio cercano."
                    )

# 5. Botones principales de control
if len(st.session_state.paradas) >= 2:
    col_opt, col_limp = st.columns([2, 1])
    with col_opt:
        if st.button(
            "⚡ OPTIMIZAR RECORRIDO", type="primary", use_container_width=True
        ):
            coords = ";".join(
                [f"{p['lon']},{p['lat']}" for p in st.session_state.paradas]
            )
            url = f"http://project-osrm.org{coords}?source=first&roundtrip=false"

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
                    st.toast("¡Ruta optimizada en el mejor orden!", icon="⚡")
                    st.rerun()
                else:
                    st.warning("No se pudo optimizar ahora. Intenta de nuevo.")
            except Exception:
                st.error("Error de conexión con el servidor de rutas.")
    with col_limp:
        if st.button("🗑️ Vaciar", use_container_width=True):
            st.session_state.paradas = []
            st.rerun()

# 6. Mapa interactivo moderno (Arriba de la lista para verlo rápido)
if st.session_state.paradas:
    st.markdown("### 🗺️ Mapa de ruta")
    primera = st.session_state.paradas
    # CartoDB positron da un aspecto mucho más limpio y moderno tipo app comercial
    mapa = folium.Map(
        location=[primera["lat"], primera["lon"]],
        zoom_start=12,
        tiles="CartoDB positron",
    )

    puntos_linea = []
    for i, p in enumerate(st.session_state.paradas):
        color_pin = "#28A745" if p["entregado"] else "#0066FF"

        # Pin circular con el número de parada adentro
        icon_html = f"""
        <div style="
            background-color: {color_pin};
            color: white;
            border-radius: 50%;
            width: 28px;
            height: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            font-size: 13px;
            border: 2px solid white;
            box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        ">{i+1}</div>
        """

        folium.Marker(
            [p["lat"], p["lon"]],
            popup=f"<b>{i+1}. {p['direccion']}</b><br>{p['nota']}",
            icon=folium.DivIcon(html=icon_html),
        ).add_to(mapa)
        puntos_linea.append([p["lat"], p["lon"]])

    if len(puntos_linea) >= 2:
        folium.PolyLine(
            puntos_linea,
            color="#0066FF",
            weight=4,
            opacity=0.8,
            dash_array="5, 5",
        ).add_to(mapa)

    st_folium(mapa, height=280, use_container_width=True, returned_objects=[])

# 7. Tarjetas de paradas
if st.session_state.paradas:
    st.markdown("### 📋 Lista de entregas")
    for i, p in enumerate(st.session_state.paradas):
        with st.container(border=True):
            col_info, col_botones = st.columns([2.5, 1.2])

            with col_info:
                if p["entregado"]:
                    st.markdown(
                        f"<span class='numero-entregado'>✓</span>"
                        f" <s>{p['direccion']}</s> <span"
                        " class='badge-entregado'>ENTREGADO</span>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<span class='numero-parada'>{i+1}</span>"
                        f" <b>{p['direccion']}</b> <span"
                        " class='badge-pendiente'>PENDIENTE</span>",
                        unsafe_allow_html=True,
                    )

                if p["nota"]:
                    st.caption(f"📦 {p['nota']}")

            with col_botones:
                waze_url = (
                    f"https://waze.com{p['lat']},{p['lon']}&navigate=yes"
                )
                st.link_button("🚗 Ir", waze_url, use_container_width=True)

                b1, b2 = st.columns(2)
                with b1:
                    icono_check = "↩️" if p["entregado"] else "✅"
                    if st.button(
                        icono_check,
                        key=f"chk_{i}",
                        help="Marcar entregado",
                        use_container_width=True,
                    ):
                        st.session_state.paradas[i]["entregado"] = not p[
                            "entregado"
                        ]
                        st.rerun()
                with b2:
                    if st.button(
                        "❌",
                        key=f"del_{i}",
                        help="Eliminar parada",
                        use_container_width=True,
                    ):
                        st.session_state.paradas.pop(i)
                        st.rerun()
else:
    st.info(
        "👆 Agrega tus direcciones arriba para armar y visualizar tu ruta."
    )
