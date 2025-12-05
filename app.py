import streamlit as st
import requests

# ========= OpenWeather API Key =========
API_KEY = "ba7981d28d23fec8a49765aa5e066a16"
CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
# ===========================================

# Some common cities (used for simple autocomplete suggestion)
COMMON_CITIES = [
    "London", "Los Angeles", "Logan", "New York",
    "Beijing", "Shanghai", "Tokyo", "Paris",
    "Berlin", "Sydney", "Toronto", "Hong Kong"
]

def apply_background(description: str | None):
    """Change background gradient color based on weather description."""
    if not description:
        return

    desc = description.lower()
    if "rain" in desc or "drizzle" in desc or "thunder" in desc:
        c1, c2 = "#373B44", "#4286f4"      # Rainy: dark blue
    elif "cloud" in desc:
        c1, c2 = "#757F9A", "#D7DDE8"      # Cloudy: gray-blue
    elif "snow" in desc:
        c1, c2 = "#83a4d4", "#b6fbff"      # Snowy: light blue
    elif "clear" in desc:
        c1, c2 = "#2980B9", "#6DD5FA"      # Sunny: bright blue
    else:
        c1, c2 = "#314755", "#26a0da"      # Default

    st.markdown(
        f"""
        <style>
        .stApp {{
            background: linear-gradient(135deg, {c1}, {c2});
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

def get_weather(city: str, units: str):
    """Fetch current weather data."""
    params = {"q": city, "appid": API_KEY, "units": units}
    try:
        r = requests.get(CURRENT_URL, params=params, timeout=5)
        data = r.json()
        if data.get("cod") != 200:
            return None, data.get("message", "City not found").capitalize()

        weather = {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temp": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "wind_speed": data["wind"]["speed"],
            "description": data["weather"][0]["description"].title(),
            "icon": data["weather"][0]["icon"],
        }
        return weather, None
    except requests.exceptions.RequestException:
        return None, "Network error, please try again."

def get_forecast(city: str, units: str):
    """Get 5-day forecast (1 entry per day)."""
    params = {"q": city, "appid": API_KEY, "units": units}
    try:
        r = requests.get(FORECAST_URL, params=params, timeout=5)
        data = r.json()
        if data.get("cod") != "200":
            return None, data.get("message", "Forecast not available").capitalize()

        daily = []
        used_dates = set()
        for item in data["list"]:
            dt_txt = item["dt_txt"]
            date_str = dt_txt.split(" ")[0]

            # Select the first entry of each day (max 5 days)
            if date_str not in used_dates and len(daily) < 5:
                used_dates.add(date_str)
                daily.append(
                    {
                        "date": date_str,
                        "temp": item["main"]["temp"],
                        "description": item["weather"][0]["description"].title(),
                        "icon": item["weather"][0]["icon"],
                    }
                )

        return daily, None
    except requests.exceptions.RequestException:
        return None, "Forecast network error, please try again."

def main():
    st.set_page_config(page_title="Weather Dashboard", page_icon="⛅")

    # ---------- Initialize session_state ----------
    if "history" not in st.session_state:
        st.session_state["history"] = []
    if "city_to_search" not in st.session_state:
        st.session_state["city_to_search"] = "New York"
    if "do_search" not in st.session_state:
        st.session_state["do_search"] = False

    st.title("🌤️ Weather Dashboard")

    # -------- Unit toggle: Celsius / Fahrenheit --------
    unit_choice = st.radio(
        "Temperature unit:",
        ["°C (Celsius)", "°F (Fahrenheit)"],
        horizontal=True,
    )
    if unit_choice.startswith("°C"):
        units = "metric"
        temp_unit = "°C"
        wind_unit = "m/s"
    else:
        units = "imperial"
        temp_unit = "°F"
        wind_unit = "mph"

    # -------- City input + suggestions --------
    city = st.text_input(
        "Enter a city name:",
        value=st.session_state["city_to_search"],
    )

    # Autocomplete suggestions (text only)
    if city and len(city) >= 2:
        matches = [c for c in COMMON_CITIES if c.lower().startswith(city.lower())]
        if matches:
            st.caption("Suggestions: " + " / ".join(matches[:5]))

    col1, col2 = st.columns([1, 1])
    with col1:
        search_btn = st.button("Search")
    with col2:
        clear_btn = st.button("Clear History")

    # When Search button is clicked
    if search_btn:
        st.session_state["city_to_search"] = city.strip()
        st.session_state["do_search"] = True

    # Clear history
    if clear_btn:
        st.session_state["history"] = []

    # -------- Search history (clickable buttons) --------
    if st.session_state["history"]:
        st.markdown("---")
        st.write("Recently searched cities:")

        seen = set()
        unique = []
        for c in reversed(st.session_state["history"]):
            if c not in seen:
                seen.add(c)
                unique.append(c)

        cols = st.columns(len(unique[:5]))
        for i, city_name in enumerate(unique[:5]):
            if cols[i].button(city_name, key=f"hist_{i}"):
                st.session_state["city_to_search"] = city_name
                st.session_state["do_search"] = True

    # -------- Execute actual search --------
    weather_data = None
    forecast_data = None
    error_message = None

    if st.session_state["do_search"]:
        st.session_state["do_search"] = False
        city_to_use = st.session_state["city_to_search"]

        if city_to_use:
            weather_data, error_message = get_weather(city_to_use, units)
            if weather_data:
                forecast_data, f_err = get_forecast(city_to_use, units)
                if f_err:
                    st.warning(f"5-Day forecast error: {f_err}")
                st.session_state["history"].append(weather_data["city"])
        else:
            error_message = "Please enter a city name."

    # -------- Error message --------
    if error_message:
        st.error(error_message)

    # -------- Current weather card --------
    if weather_data:
        apply_background(weather_data["description"])

        st.markdown("---")
        st.subheader(f"{weather_data['city']}, {weather_data['country']}")

        col_left, col_right = st.columns([2, 1])
        with col_left:
            st.markdown(
                f"""
                ### {weather_data['description']}
                # {weather_data['temp']:.1f} {temp_unit}
                *Feels like* **{weather_data['feels_like']:.1f} {temp_unit}**
                """
            )
            c1, c2 = st.columns(2)
            with c1:
                st.metric("Humidity", f"{weather_data['humidity']} %")
            with c2:
                st.metric("Wind Speed", f"{weather_data['wind_speed']:.2f} {wind_unit}")
        with col_right:
            icon_url = f"https://openweathermap.org/img/wn/{weather_data['icon']}@2x.png"
            st.image(icon_url, width=100)
            st.caption("Data from OpenWeather")

    # -------- 5-Day Forecast section --------
    if forecast_data:
        st.markdown("## 🔮 5-Day Forecast")
        cols = st.columns(len(forecast_data))

        for i, day in enumerate(forecast_data):
            with cols[i]:
                st.markdown(f"**{day['date']}**")
                icon_url = f"https://openweathermap.org/img/wn/{day['icon']}@2x.png"
                st.image(icon_url, width=70)
                st.write(day["description"])
                st.write(f"{day['temp']:.1f} {temp_unit}")

if __name__ == "__main__":
    main()


