import requests

BASE_URL = "https://api.mfapi.in"


def get_all_schemes():
    response = requests.get(
        f"{BASE_URL}/mf",
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def get_nav_history(scheme_code):
    response = requests.get(
        f"{BASE_URL}/mf/{scheme_code}",
        timeout=60
    )
    response.raise_for_status()
    return response.json()


def get_latest_nav(scheme_code):
    response = requests.get(
        f"{BASE_URL}/mf/{scheme_code}/latest",
        timeout=30
    )
    response.raise_for_status()
    return response.json()