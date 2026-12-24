import math
import streamlit as st
import pandas as pd

from streamlit_geolocation import streamlit_geolocation

st.title("Streamlit Geolocation Example")

# Get user's location
location = streamlit_geolocation()

if  location:
    st.write  ("Location Data:")
    st.json   (location)

lat = location.get('latitude')
lon = location.get('longitude')

if lat and lon:
    st.success(f"Latitude: {lat}, Longitude: {lon}")
    st.map({"lat": [lat], "lon": [lon]})
# Attempt to import Folium; fallback gracefully if unavailable
try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="AuraTracks | India-Wide Geo-Fencing",
    page_icon="📍",
    layout="wide"
)

# --- CONSTANTS & INDIA BOUNDS ---
INDIA_BOUNDS = {
    "min_lat": 6.0,
    "max_lat": 37.5,
    "min_lon": 68.0,
    "max_lon": 97.5,
}

PRESET_CENTERS = {
    "Nagpur (Zero Mile Center)": (21.1458, 79.0882),
    "Hyderabad": (17.3850, 78.4867),
    "New Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639),
    "Guwahati": (26.1445, 91.7362),
    "Custom": None,
}

# --- HELPER FUNCTIONS ---
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points on Earth in km."""
    r = 6371.0  # Earth radius in kilometers
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def clamp(val: float, min_val: float, max_val: float) -> float:
    return max(min_val, min(val, max_val))


# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.title("📍 AuraTracks")
    st.caption("India-Wide Geo-Fencing & Field Media Logger")
    st.divider()

    # 1. Geo-Fence Anchor Selection
    st.subheader("1. Geo-Fence Center")
    selected_preset = st.selectbox(
        "Select Preset City or Custom",
        options=list(PRESET_CENTERS.keys()),
        index=1  # Defaults to Hyderabad
    )

    if selected_preset == "Custom":
        center_lat = st.number_input(
            "Center Latitude (°N)",
            min_value=INDIA_BOUNDS["min_lat"],
            max_value=INDIA_BOUNDS["max_lat"],
            value=21.1458,
            step=0.01,
            format="%.4f"
        )
        center_lon = st.number_input(
            "Center Longitude (°E)",
            min_value=INDIA_BOUNDS["min_lon"],
            max_value=INDIA_BOUNDS["max_lon"],
            value=79.0882,
            step=0.01,
            format="%.4f"
        )
    else:
        center_lat, center_lon = PRESET_CENTERS[selected_preset]
        st.info(f"**Anchor:** {center_lat:.4f}° N, {center_lon:.4f}° E")

    # Radius Slider (10 km to 3,500 km for pan-India coverage)
    radius_km = st.slider(
        "Geo-Fence Radius (km)",
        min_value=10,
        max_value=3500,
        value=250,
        step=10
    )

    st.divider()

    # 2. Target / Tracker Coordinates
    st.subheader("2. Tracked Target Location")
    target_lat = st.number_input(
        "Target Latitude (°N)",
        min_value=INDIA_BOUNDS["min_lat"],
        max_value=INDIA_BOUNDS["max_lat"],
        value=clamp(center_lat + 0.45, INDIA_BOUNDS["min_lat"], INDIA_BOUNDS["max_lat"]),
        step=0.01,
        format="%.4f"
    )
    target_lon = st.number_input(
        "Target Longitude (°E)",
        min_value=INDIA_BOUNDS["min_lon"],
        max_value=INDIA_BOUNDS["max_lon"],
        value=clamp(center_lon + 0.45, INDIA_BOUNDS["min_lon"], INDIA_BOUNDS["max_lon"]),
        step=0.01,
        format="%.4f"
    )

    st.divider()

    # 3. Media Uploaders
    st.subheader("3. Attach Field Media")
    voice_note = st.file_uploader(
        "Upload Voice Note",
        type=["mp3", "wav", "m4a", "ogg"],
        help="Attach an audio log for this geo-fence checkpoint."
    )
    field_image = st.file_uploader(
        "Upload Site Image",
        type=["png", "jpg", "jpeg", "webp"],
        help="Attach visual verification or site photo."
    )


# --- MAIN DASHBOARD ---
st.header("🇮🇳 AuraTracks Geo-Fence Monitor")

# Calculate Distance & Status
distance_km = haversine_km(center_lat, center_lon, target_lat, target_lon)
is_inside = distance_km <= radius_km
delta_km = radius_km - distance_km

# Status Metrics Row
col1, col2, col3, col4 = st.columns(4)

with col1:
    status_label = "🟢 INSIDE" if is_inside else "🔴 OUTSIDE"
    st.metric(label="Geo-Fence Status", value=status_label)

with col2:
    st.metric(
        label="Distance from Center",
        value=f"{distance_km:,.2f} km",
        delta=f"{abs(delta_km):,.2f} km {'buffer left' if is_inside else 'over limit'}",
        delta_color="normal" if is_inside else "inverse"
    )

with col3:
    st.metric(label="Fence Radius", value=f"{radius_km:,} km")

with col4:
    st.metric(label="Active Anchor", value=selected_preset.split(" (")[0])

st.divider()

# --- MAP & MEDIA DISPLAY ---
map_col, media_col = st.columns([2, 1])

with map_col:
    st.subheader("Live Geo-Fence Map")
    if HAS_FOLIUM:
        # Dynamic zoom estimation based on radius
        if radius_km <= 50:
            zoom_start = 10
        elif radius_km <= 250:
            zoom_start = 7
        elif radius_km <= 1000:
            zoom_start = 5
        else:
            zoom_start = 4

        m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_start, tiles="CartoDB positron")

        # Draw Geo-Fence Circle
        fence_color = "#16a34a" if is_inside else "#dc2626"
        folium.Circle(
            location=[center_lat, center_lon],
            radius=radius_km * 1000,  # Folium uses meters
            color=fence_color,
            fill=True,
            fill_color=fence_color,
            fill_opacity=0.15,
            tooltip=f"Geo-Fence ({radius_km} km)"
        ).add_to(m)

        # Center Marker
        folium.Marker(
            location=[center_lat, center_lon],
            popup=f"Center: {selected_preset}",
            tooltip="Geo-Fence Center",
            icon=folium.Icon(color="blue", icon="crosshairs", prefix="fa")
        ).add_to(m)

        # Target Marker
        folium.Marker(
            location=[target_lat, target_lon],
            popup=f"Target ({distance_km:.2f} km from center)",
            tooltip="Tracked Target",
            icon=folium.Icon(color="green" if is_inside else "red", icon="map-pin", prefix="fa")
        ).add_to(m)

        # Connector Line
        folium.PolyLine(
            locations=[[center_lat, center_lon], [target_lat, target_lon]],
            color="#475569",
            weight=2,
            dash_array="5, 5"
        ).add_to(m)

        st_folium(m, width=None, height=480, returned_objects=[])
    else:
        st.warning(
            "`folium` / `streamlit-folium` not detected. Showing fallback map. "
            "Run `pip install folium streamlit-folium` to enable the radius circle overlay."
        )
        fallback_df = pd.DataFrame({
            "lat": [center_lat, target_lat],
            "lon": [center_lon, target_lon]
        })
        st.map(fallback_df)

with media_col:
    st.subheader("Checkpoint Attachments")

    if voice_note is not None:
        st.markdown(f"**🎙️ Voice Note:** `{voice_note.name}`")
        st.audio(voice_note)
    else:
        st.info("No voice note uploaded. Use the sidebar to attach an audio file.")

    st.write("")

    if field_image is not None:
        st.markdown(f"**🖼️ Site Image:** `{field_image.name}`")
        st.image(field_image, use_container_width=True)
    else:
        st.info("No site image uploaded. Use the sidebar to attach a photo.")

