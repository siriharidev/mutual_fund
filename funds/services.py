
import requests

from decimal import Decimal, InvalidOperation
from datetime import datetime
from django.utils import timezone
from django.db import transaction

from .models import NAVHistory
from .models import MutualFund


BASE_URL = "https://api.mfapi.in/mf"


def get_mfapi_schemes():
    response = requests.get(BASE_URL, timeout=30)
    response.raise_for_status()
    return response.json()


def sync_scheme_catalogue():
    schemes = get_mfapi_schemes()

    created_count = 0
    updated_count = 0

    for item in schemes:
        scheme_code = item.get("schemeCode")
        scheme_name = item.get("schemeName")

        if not scheme_code or not scheme_name:
            continue

        fund, created = MutualFund.objects.update_or_create(
            scheme_code=scheme_code,
            defaults={
                "scheme_name": scheme_name,
                "is_active": True,
            }
        )

        if created:
            created_count += 1
        else:
            updated_count += 1

    return {
        "created": created_count,
        "updated": updated_count,
        "total": len(schemes),
    }


def sync_latest_nav(fund):
    url = f"{BASE_URL}/{fund.scheme_code}/latest"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    data = response.json()
    nav_data = data.get("data", [])

    if not nav_data:
        return False

    latest = nav_data[0]

    try:
        nav = Decimal(str(latest["nav"]))
        nav_date = datetime.strptime(
            latest["date"], "%d-%m-%Y"
        ).date()
    except (KeyError, ValueError, InvalidOperation):
        return False

    fund.latest_nav = nav
    fund.latest_nav_date = nav_date
    fund.last_synced = timezone.now()

    fund.save(update_fields=[
        "latest_nav",
        "latest_nav_date",
        "last_synced",
        "updated_at",
    ])

    return True


def sync_fund_history(fund):
    url = f"{BASE_URL}/{fund.scheme_code}"

    response = requests.get(url, timeout=90)
    response.raise_for_status()

    payload = response.json()

    if payload.get("status") == "ERROR":
        raise ValueError("MFAPI returned an error status.")

    records = payload.get("data", [])

    if not isinstance(records, list) or not records:
        raise ValueError("No historical NAV data returned.")

    nav_objects = []

    for item in records:
        try:
            nav_date = datetime.strptime(
                item["date"], "%d-%m-%Y"
            ).date()

            nav_value = Decimal(str(item["nav"]))

            if not nav_value.is_finite() or nav_value <= 0:
                continue

            nav_objects.append(
                NAVHistory(
                    fund=fund,
                    nav_date=nav_date,
                    nav=nav_value
                )
            )

        except (KeyError, ValueError, InvalidOperation):
            continue

    if not nav_objects:
        raise ValueError("No valid NAV records found.")

    with transaction.atomic():
        NAVHistory.objects.bulk_create(
            nav_objects,
            ignore_conflicts=True,
            batch_size=1000
        )

        latest_record = max(
            nav_objects,
            key=lambda record: record.nav_date
        )

        fund.latest_nav = latest_record.nav
        fund.latest_nav_date = latest_record.nav_date
        fund.history_last_synced = timezone.now()
        fund.history_sync_error = ""

        fund.save(update_fields=[
            "latest_nav",
            "latest_nav_date",
            "history_last_synced",
            "history_sync_error",
            "updated_at",
        ])

    return {
        "received": len(records),
        "valid": len(nav_objects),
    }
