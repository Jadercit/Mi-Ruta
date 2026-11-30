import streamlit as st
from geopy.geocoders import Nominatim
import requests
import folium
from streamlit_folium import st_folium

# Configuración e identidad de "Mi Ruta"
st.set_page_config(page_title="Mi Ruta", page_icon="📍", layout="centered")
st.title("📍 Mi Ruta")
st.caption("Organiza tus entregas en segundos y navega sin perder tiempo.")

# Memoria de la sesión
if "paradas" not in st.session_state:
    st.session_state.paradas = []

# 1. AGREGAR PARADAS
with st.form("agregar_parada", clear_on_submit=True):
    ciudad = st.text_input("Ciudad / Zona", value="Bogotá, Colombia")
    direccion = st.text_input("Dirección (ej: Calle 80 # 15-20 o Centro Comercial Andino)")
    nota = st.text_input("Nota del paquete (ej: Caja azul, asiento trasero, timbre 201)")
    agregar = st.form_submit_button("➕ Agregar a Mi Ruta", use_container_width=True)

    if agregar and direccion:
        with st.spinner("Buscando ubicación..."):
            geolocator = Nominatim(user_agent="app_mi_ruta_colombia_v1")
            busqueda_completa = f"{direccion}, {ciudad}"
            ubicacion = geolocator.geocode(busqueda_completa)
            
            if ubicacion:
                st.session_state.paradas.append({
                    "direccion": direccion,
                    "nota": nota,
                    "lat": ubicacion.latitude,
                    "lon": ubicacion.longitude,
                    "entregado": False
                })
                st.success(f"¡Agregada: {direccion}!")
            else:
                st.error("No encontré esa dirección exacta. Prueba escribiendo el nombre del barrio, un lugar cercano o sin el símbolo '#'.")

# 2. BOTÓN DE OPTIMIZAR RUTA
if len(st.session_state.paradas) >= 2:
    col_opt, col_limp = st.columns([3, 1])
    with col_opt:
        if st.button("⚡ OPTIMIZAR MI RUTA", type="primary", use_container_width=True):
            coords = ";".join([f"{p['lon']},{p['lat']}" for p in st.session_state.paradas])
            url = f"http://project-osrm.org{coords}?source=first&roundtrip=false"
            
            try:
                respuesta = requests.get(url, timeout=10).json()
                if respuesta.get("code") == "Ok":
                    waypoints = respuesta["waypoints"]
                    orden_nuevo = sorted(range(len(waypoints)), key=lambda i: waypoints[i]["waypoint_index"])
                    st.session_state.paradas = [st.session_state.paradas[i] for i in orden_nuevo]
                    st.toast("¡Ruta optimizada de la más cercana a la más lejana!")
                else:
                    st.warning("No se pudo optimizar en este momento. Intenta de nuevo.")
            except Exception:
                st.error("Error de conexión con el servidor de rutas.")
    with col_limp:
        if st.button("🗑️ Limpiar", use_container_width=True):
            st.session_state.paradas = []
            st.rerun()

# 3. LISTA DE PARADAS Y NAVEGACIÓN
st.subheader(f"Paradas programadas ({len(st.session_state.paradas)})")

if not st.session_state.paradas:
    st.info("Agrega al menos 2 direcciones arriba para empezar a optimizar tu recorrido.")

for i, p in enumerate(st.session_state.paradas):
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            estado = "✅ " if p["entregado"] else f"*{i+1}.* "
            st.markdown(f"{estado}{p['direccion']}")
            if p["nota"]:
                st.caption(f"📦 {p['nota']}")
        with col2:
            # Salto directo a Waze
            waze_url = f"https://waze.com{p['lat']},{p['lon']}&navigate=yes"
            st.link_button("🚗 Ir (Waze)", waze_url, use_container_width=True)
            
            # Botón de completado
            texto_btn = "Deshacer" if p["entregado"] else "Entregado"
            if st.button(texto_btn, key=f"btn_{i}", use_container_width=True):
                st.session_state.paradas[i]["entregado"] = not p["entregado"]
                st.rerun()

# 4. MAPA DE LA RUTA
if st.session_state.paradas:
    st.subheader("Vista en el mapa")
    primera = st.session_state.paradas[0]
    mapa = folium.Map(location=[primera["lat"], primera["lon"]], zoom_start=12)
    
    puntos_linea = []
    for i, p in enumerate(st.session_state.paradas):
        color = "green" if p["entregado"] else "blue"
        folium.Marker(
            [p["lat"], p["lon"]], 
            popup=f"{i+1}. {p['direccion']}", 
            icon=folium.Icon(color=color)
        ).add_to(mapa)
        puntos_linea.append([p["lat"], p["lon"]])
    
    # Dibuja una línea conectando el orden de las paradas
    if len(puntos_linea) >= 2:
        folium.PolyLine(puntos_linea, color="blue", weight=3, opacity=0.7).add_to(mapa)
        
    st_folium(mapa, height=350, use_container_width=True)
