
from decimal import Decimal

from django.db.models import Sum

from .models import MutualFund, InvestmentTransaction


ZERO = Decimal("0")


def calculate_fund_holding(fund):

    transactions = InvestmentTransaction.objects.filter(
        fund=fund
    )

    purchases = transactions.filter(
        transaction_type__in=["BUY", "SIP", "SWITCH_IN"]
    )

    redemptions = transactions.filter(
        transaction_type__in=["REDEEM", "SWITCH_OUT"]
    )

    purchased_units = purchases.aggregate(
        total=Sum("units")
    )["total"] or ZERO

    redeemed_units = redemptions.aggregate(
        total=Sum("units")
    )["total"] or ZERO

    purchase_amount = purchases.aggregate(
        total=Sum("amount")
    )["total"] or ZERO

    redemption_amount = redemptions.aggregate(
        total=Sum("amount")
    )["total"] or ZERO

    units_held = purchased_units - redeemed_units

    if units_held < ZERO:
        raise ValueError(
            f"Negative holding detected for {fund.scheme_name}"
        )

    current_nav = fund.latest_nav or ZERO

    market_value = units_held * current_nav

    invested_amount = purchase_amount - redemption_amount

    profit_loss = market_value - invested_amount

    absolute_return = (
        (profit_loss / invested_amount) * 100
        if invested_amount > ZERO
        else ZERO
    )

    average_purchase_nav = (
        purchase_amount / purchased_units
        if purchased_units > ZERO
        else ZERO
    )

    return {
        "fund": fund,
        "purchased_units": purchased_units,
        "redeemed_units": redeemed_units,
        "units_held": units_held,
        "purchase_amount": purchase_amount,
        "redemption_amount": redemption_amount,
        "invested_amount": invested_amount,
        "current_nav": current_nav,
        "market_value": market_value,
        "profit_loss": profit_loss,
        "absolute_return": absolute_return,
        "average_purchase_nav": average_purchase_nav,
    }


def calculate_portfolio():

    funds = MutualFund.objects.filter(
        is_tracked=True,
        is_active=True
    )

    holdings = []
    total_invested = ZERO
    total_market_value = ZERO

    for fund in funds:
        holding = calculate_fund_holding(fund)

        if holding["units_held"] > ZERO:
            holdings.append(holding)

            total_invested += holding["invested_amount"]
            total_market_value += holding["market_value"]

    total_profit_loss = total_market_value - total_invested

    total_return = (
        total_profit_loss / total_invested * 100
        if total_invested > ZERO
        else ZERO
    )

    return {
        "holdings": holdings,
        "total_invested": total_invested,
        "total_market_value": total_market_value,
        "total_profit_loss": total_profit_loss,
        "total_return": total_return,
    }
