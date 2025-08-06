import logging
import requests
import pandas as pd
import re
import json
from datetime import datetime

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable


def get_wikipedia_page(url):
    try:
        response = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        logging.error(f"❌ Error while fetching Wikipedia page: {e}")
        return None


def get_wikipedia_data(html):
    try:
        df_list = pd.read_html(html, match="Stadium")
        if not df_list:
            return None
        return df_list[0]
    except Exception as e:
        logging.error(f"❌ Error parsing table with pandas: {e}")
        return None


def clean_capacity_column(df):
    capacity_col = next((col for col in df.columns if "capacity" in col.lower()), None)
    if not capacity_col:
        raise ValueError("❌ No column containing 'capacity' found in table.")
    try:
        cleaned = df[capacity_col].astype(str).str.extract(r"^([\d,]+)")[0]
        cleaned = cleaned.str.replace(",", "", regex=False).astype(float)
        df["capacity"] = cleaned
        return df
    except Exception as e:
        logging.error(f"❌ Error cleaning capacity column: {e}")
        raise


def extract_wikipedia_data(**kwargs):
    url = kwargs["url"]

    html = get_wikipedia_page(url)
    if not html:
        raise ValueError("❌ Failed to download HTML content from Wikipedia.")

    df = get_wikipedia_data(html)
    if df is None:
        raise ValueError("❌ Wikipedia table could not be extracted.")

    json_rows = json.dumps(df.to_dict(orient="records"))
    kwargs["ti"].xcom_push(key="rows", value=json_rows)

    return None


def get_lat_lon(city, country):
    try:
        geolocator = Nominatim(user_agent="geoapiExercise", timeout=5)
        location = geolocator.geocode(f"{country}, {city}")
        if location:
            return (location.latitude, location.longitude)
    except (GeocoderTimedOut, GeocoderUnavailable):
        pass
    return None


def transform_wikipedia_data(**kwargs):
    data = kwargs["ti"].xcom_pull(key="rows", task_ids="extract_data_from_wikipedia")
    data = json.loads(data)
    df = pd.DataFrame(data)

    df = clean_capacity_column(df)
    df = df.rename(columns=lambda col: col.strip().lower().replace(" ", "_"))

    df["stadium"] = df["stadium"].str.replace("♦", "", regex=False)

    df["location"] = df.apply(lambda x: get_lat_lon(x["stadium"], x["country"]), axis=1)

    mask = df["location"].isna()
    df.loc[mask, "location"] = df[mask].apply(
        lambda x: get_lat_lon(x["city"], x["country"]),
        axis=1
    )
    print(df.head())
    kwargs["ti"].xcom_push(key="transformed_rows", value=df.to_json(orient="records"))
    return "Ok"



def write_wikipedia_data(**kwargs):
    raw_data = kwargs["ti"].xcom_pull(key="transformed_rows", task_ids="transform_data_from_wikipedia")
    
    if raw_data is None:
        raise ValueError("❌ No data received from transform_wikipedia_data (XCom is None)")
    
    data = json.loads(raw_data)
    df = pd.DataFrame(data)

    filename = "Stadium_data_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv"
    output_path = f"data/{filename}"
    df.to_csv(output_path, index=False)