import math
import streamlit as st
from streamlit_js_eval import get_geolocation

st.set_page_config(
    page_title="GPS Image & Audio Player",
    page_icon="📍",
    layout="centered",
)

st.title("📍 GPS-Based Image & Audio Player")
st.write(
    "This app detects your current location and automatically displays an image "
    "and plays audio when you are within a configured target radius."
)

# Haversine formula to calculate distance (in meters) between two coordinates
def calculate_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_m = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return earth_radius_m * c

# Target locations configuration
TARGET_LOCATIONS = [
    {
        "name": "Charminar, Hyderabad",
        "lat": 17.3616,
        "lon": 78.4747,
        "radius_m": 200,
        "description": "You are near Charminar, one of Hyderabad's most iconic historic landmarks.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/Charminar_Hyderabad_1.jpg/640px-Charminar_Hyderabad_1.jpg",
        "audio": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3",
    },
    {
        "name": "Golconda Fort, Hyderabad",
        "lat": 17.3833,
        "lon": 78.4011,
        "radius_m": 300,
        "description": "You are near Golconda Fort, famous for its acoustics and historic architecture.",
        "image": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3c/Golconda_Fort_Hyderabad.jpg/640px-Golconda_Fort_Hyderabad.jpg",
        "audio": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-2.mp3",
    },
]

# Sidebar settings
st.sidebar.header("Settings")
demo_mode = st.sidebar.checkbox("Enable Demo Mode (simulate location)", value=False)
autoplay_audio = st.sidebar.checkbox("Autoplay Audio", value=True)

user_lat = None
user_lon = None

if demo_mode:
    selected_name = st.sidebar.selectbox(
        "Select a simulated location",
        [loc["name"] for loc in TARGET_LOCATIONS] + ["Outside All Target Areas"],
    )
    if selected_name == "Outside All Target Areas":
        user_lat, user_lon = 17.4500, 78.5500
    else:
        chosen = next(loc for loc in TARGET_LOCATIONS if loc["name"] == selected_name)
        user_lat, user_lon = chosen["lat"], chosen["lon"]
    st.info(f"Demo Mode active — Simulated Coordinates: ({user_lat:.5f}, {user_lon:.5f})")
else:
    st.subheader("Current Location")
    st.caption("Please allow location access in your browser when prompted.")
    location = get_geolocation()
    if location and isinstance(location, dict) and "coords" in location:
        coords = location["coords"]
        user_lat = coords.get("latitude")
        user_lon = coords.get("longitude")
        accuracy = coords.get("accuracy")
        if user_lat is not None and user_lon is not None:
            st.success(f"Location detected: Latitude {user_lat:.6f}, Longitude {user_lon:.6f}")
            if accuracy is not None:
                st.caption(f"Estimated GPS accuracy: ±{accuracy:.1f} meters")
        else:
            st.warning("Coordinates could not be read from your browser. Try Demo Mode in the sidebar.")
    else:
        st.info("Waiting for GPS location permission from your browser...")

# Match user location against target zones
if user_lat is not None and user_lon is not None:
    st.divider()
    matched_location = None
    st.subheader("Distance to Target Locations")
    for loc in TARGET_LOCATIONS:
        dist = calculate_distance_meters(user_lat, user_lon, loc["lat"], loc["lon"])
        is_inside = dist <= loc["radius_m"]
        status_label = "Inside Zone" if is_inside else "Outside Zone"
        st.write(f"- **{loc['name']}**: {dist:.1f} m away (Target radius: {loc['radius_m']} m) — *{status_label}*")
        if is_inside and matched_location is None:
            matched_location = loc
            
    st.divider()
    if matched_location:
        st.success(f"Target reached: {matched_location['name']}")
        st.write(matched_location["description"])
        st.image(
            matched_location["image"],
            caption=matched_location["name"],
            use_container_width=True,
        )
        st.write("Playing location audio:")
        st.audio(
            matched_location["audio"],
            format="audio/mp3",
            autoplay=autoplay_audio,
        )
    else:
        st.warning(
            "You are not currently inside any configured target location radius. "
            "Move closer to a target location or enable Demo Mode in the sidebar to preview."
        )

# Requirements reminder for Streamlit Cloud deployment
with st.expander("Streamlit Cloud Deployment Notes"):
    st.markdown(
        """
        Include a `requirements.txt` file in the same repository with:
        ```
        streamlit
        streamlit-js-eval
        ```
        """
    )
