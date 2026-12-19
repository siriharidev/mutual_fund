
from datetime import date,timedelta
from math import isfinite
from decimal import Decimal

from .models import (
    InvestmentTransaction,
    MutualFund,
    NAVHistory,
)

def calculate_xirr(cashflows):

    """
    cashflows: list of (date, amount)
    Investor contributions are negative.
    Withdrawals and ending market value are positive.
    """

    cashflows = [
        (flow_date, float(amount))
        for flow_date, amount in cashflows
        if amount != 0
    ]

    if not cashflows:
        return None

    if not any(amount < 0 for _, amount in cashflows):
        return None

    if not any(amount > 0 for _, amount in cashflows):
        return None

    start_date = min(flow_date for flow_date, _ in cashflows)

    def npv(rate):

        if rate <= -1:
            return float("inf")

        return sum(
            amount / (
                (1 + rate) **
                ((flow_date - start_date).days / 365.25)
            )
            for flow_date, amount in cashflows
        )

    low = -0.9999
    high = 1.0

    while npv(low) * npv(high) > 0 and high < 10000:
        high = high * 2 + 1

    if npv(low) * npv(high) > 0:
        return None

    for _ in range(200):

        mid = (low + high) / 2
        value = npv(mid)

        if not isfinite(value):
            return None

        if abs(value) < 0.000001:
            return mid * 100

        if npv(low) * value < 0:
            high = mid
        else:
            low = mid

    return ((low + high) / 2) * 100





ZERO = Decimal("0")


def calculate_fund_xirr(fund, as_of=None):

    as_of = as_of or date.today()

    transactions = InvestmentTransaction.objects.filter(
        fund=fund,
        transaction_date__lte=as_of
    ).order_by("transaction_date", "id")

    cashflows = []

    for tx in transactions:

        if tx.transaction_type in ("BUY", "SIP"):
            cashflows.append((tx.transaction_date, -tx.amount))

        elif tx.transaction_type == "REDEEM":
            cashflows.append((tx.transaction_date, tx.amount))

        elif tx.transaction_type == "SWITCH_IN":
            cashflows.append((tx.transaction_date, -tx.amount))

        elif tx.transaction_type == "SWITCH_OUT":
            cashflows.append((tx.transaction_date, tx.amount))

    units = sum(
        (tx.signed_units for tx in transactions),
        ZERO
    )

    if units < ZERO:
        raise ValueError(
            f"Negative units for scheme {fund.scheme_code}"
        )

    nav_record = NAVHistory.objects.filter(
        fund=fund,
        nav_date__lte=as_of
    ).order_by("-nav_date").first()

    if nav_record:
        current_nav = nav_record.nav
    elif fund.latest_nav_date and fund.latest_nav_date <= as_of:
        current_nav = fund.latest_nav
    else:
        current_nav = ZERO

    market_value = units * current_nav

    if market_value > ZERO:
        cashflows.append((as_of, market_value))

    xirr = calculate_xirr(cashflows)

    return {
        "fund": fund,
        "units": units,
        "nav": current_nav,
        "market_value": market_value,
        "xirr": xirr,
        "valuation_date": as_of,
    }


def calculate_portfolio_xirr(as_of=None):

    as_of = as_of or date.today()

    funds = MutualFund.objects.filter(
        is_tracked=True,
        is_active=True
    )

    cashflows = []
    total_market_value = ZERO

    for fund in funds:

        transactions = InvestmentTransaction.objects.filter(
            fund=fund,
            transaction_date__lte=as_of
        )

        for tx in transactions:

            if tx.transaction_type in ("BUY", "SIP"):
                cashflows.append(
                    (tx.transaction_date, -tx.amount)
                )

            elif tx.transaction_type == "REDEEM":
                cashflows.append(
                    (tx.transaction_date, tx.amount)
                )

            # Switches are internal portfolio transfers.
            # They are not external portfolio cash flows.

        units = sum(
            (tx.signed_units for tx in transactions),
            ZERO
        )

        if units < ZERO:
            raise ValueError(
                f"Negative units for scheme {fund.scheme_code}"
            )

        nav_record = NAVHistory.objects.filter(
            fund=fund,
            nav_date__lte=as_of
        ).order_by("-nav_date").first()

        if nav_record:
            nav = nav_record.nav
        elif fund.latest_nav_date and fund.latest_nav_date <= as_of:
            nav = fund.latest_nav
        else:
            nav = ZERO

        total_market_value += units * nav

    if total_market_value > ZERO:
        cashflows.append((as_of, total_market_value))

    return {
        "xirr": calculate_xirr(cashflows),
        "market_value": total_market_value,
        "valuation_date": as_of,
    }


def calculate_cagr(start_value, end_value, start_date, end_date):

    if start_value <= 0 or end_value < 0:
        return None

    days = (end_date - start_date).days

    if days <= 0:
        return None

    years = days / 365.25

    return (
        (float(end_value) / float(start_value)) ** (1 / years) - 1
    ) * 100


from math import sqrt


def calculate_period_return(fund, days, as_of=None):

    as_of = as_of or date.today()
    start_date = as_of - timedelta(days=days)

    latest = NAVHistory.objects.filter(
        fund=fund,
        nav_date__lte=as_of
    ).order_by("-nav_date").first()

    previous = NAVHistory.objects.filter(
        fund=fund,
        nav_date__lte=start_date
    ).order_by("-nav_date").first()

    if not latest or not previous or previous.nav <= 0:
        return None

    return (
        (latest.nav / previous.nav) - Decimal("1")
    ) * Decimal("100")


def calculate_nav_risk_metrics(fund, as_of=None):

    as_of = as_of or date.today()

    records = list(
        NAVHistory.objects.filter(
            fund=fund,
            nav_date__lte=as_of
        ).order_by("-nav_date")[:253]
    )

    records.reverse()

    if len(records) < 2:
        return {
            "volatility": None,
            "max_drawdown": None,
        }

    nav_values = [float(record.nav) for record in records]

    daily_returns = [
        (nav_values[i] / nav_values[i - 1]) - 1
        for i in range(1, len(nav_values))
        if nav_values[i - 1] > 0
    ]

    volatility = None

    if len(daily_returns) > 1:
        mean_return = sum(daily_returns) / len(daily_returns)

        variance = sum(
            (value - mean_return) ** 2
            for value in daily_returns
        ) / (len(daily_returns) - 1)

        volatility = sqrt(variance) * sqrt(252) * 100

    peak = nav_values[0]
    max_drawdown = 0

    for value in nav_values:

        peak = max(peak, value)

        if peak > 0:
            drawdown = (value / peak - 1) * 100
            max_drawdown = min(max_drawdown, drawdown)

    return {
        "volatility": volatility,
        "max_drawdown": max_drawdown,
    }
