import pandas as pd
import requests
from datetime import datetime, timedelta

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@data_loader
def load_weather_data(*args, **kwargs):
    """
    Load Indian city coordinates from dataset and fetch weather data 
    (temperature, precipitation, wind) for each city using Open-Meteo API.
    """

    # --- STEP 1: Load Indian cities dataset ---
    df_cities = pd.read_csv("/home/src/my_mage_project/data_loaders/Indian Cities Database.csv")

    # Optional: filter for a particular state (e.g., Telangana)
    # df_cities = df_cities[df_cities['State'] == 'Telangana']

    # --- STEP 2: Set time range for last 7 days ---
    end_date = datetime.today().date()
    start_date = end_date - timedelta(days=7)

    # --- STEP 3: Define weather parameters ---
    variables = [
        'temperature_2m_max',
        'temperature_2m_min',
        'precipitation_sum',
        'windspeed_10m_max'
    ]

    all_data = []

    # --- STEP 4: Loop through each city and get data ---
    for idx, row in df_cities.iterrows():
        city = row['City']
        state = row['State']
        lat = row['Lat']
        lon = row['Long']

        url = (
            f"https://archive-api.open-meteo.com/v1/archive?"
            f"latitude={lat}&longitude={lon}"
            f"&start_date={start_date}&end_date={end_date}"
            f"&daily={','.join(variables)}"
            f"&timezone=auto"
        )

        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()

            if "daily" not in data:
                print(f"No weather data for {city}")
                continue

            df_weather = pd.DataFrame(data["daily"])
            df_weather["city"] = city
            df_weather["state"] = state
            df_weather["latitude"] = lat
            df_weather["longitude"] = lon

            all_data.append(df_weather)

        except Exception as e:
            print(f"Failed for {city} ({state}): {e}")
            continue

    # --- STEP 5: Combine and clean up ---
    if not all_data:
        raise ValueError("No weather data fetched for any city.")

    weather_df = pd.concat(all_data, ignore_index=True)

    weather_df.rename(
        columns={
            'temperature_2m_max': 'temp_max',
            'temperature_2m_min': 'temp_min',
            'precipitation_sum': 'precipitation',
            'windspeed_10m_max': 'wind_max',
            'time': 'date'
        },
        inplace=True
    )

    return weather_df


@test
def test_output(output, *args) -> None:
    """
    Test the DataFrame for expected columns and non-empty output.
    """
    assert output is not None, "Output is None"
    required_cols = {'city', 'state', 'date', 'temp_max', 'temp_min', 'precipitation', 'wind_max'}
    assert required_cols.issubset(set(output.columns)), \
        f"Missing columns: {required_cols - set(output.columns)}"
    assert len(output) > 0, "Output DataFrame is empty"