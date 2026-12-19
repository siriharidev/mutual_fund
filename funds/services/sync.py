from datetime import datetime
from decimal import Decimal
from django.utils import timezone

from funds.models import MutualFund, NAVHistory
from .mfapi import get_nav_history


def sync_fund(scheme_code):

    response = get_nav_history(scheme_code)

    meta = response["meta"]

    fund, _ = MutualFund.objects.update_or_create(
        scheme_code=scheme_code,
        defaults={
            "scheme_name": meta["scheme_name"],
            "fund_house": meta.get("fund_house", ""),
            "scheme_category": meta.get(
                "scheme_category", ""
            ),
            "scheme_type": meta.get("scheme_type", ""),
        }
    )

    records = []

    for item in response["data"]:

        nav_date = datetime.strptime(
            item["date"], "%d-%m-%Y"
        ).date()

        nav = Decimal(item["nav"])

        records.append(
            NAVHistory(
                fund=fund,
                nav_date=nav_date,
                nav=nav
            )
        )

    NAVHistory.objects.bulk_create(
        records,
        batch_size=1000,
        update_conflicts=True,
        update_fields=["nav"],
        unique_fields=["fund", "nav_date"]
    )

    fund.last_synced_at = timezone.now()
    fund.save(update_fields=["last_synced_at"])