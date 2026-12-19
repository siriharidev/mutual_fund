
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q,Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from datetime import date,timedelta

from .models import NAVHistory
from .services import sync_fund_history
from .models import MutualFund
from .services import sync_scheme_catalogue, sync_latest_nav
from .forms import InvestmentTransactionForm
from .models import InvestmentTransaction
from .portfolio import calculate_portfolio
from .analytics import (
    calculate_fund_xirr,
    calculate_portfolio_xirr,
    calculate_period_return,
    calculate_nav_risk_metrics
)


@login_required
def catalogue(request):
    
    search = request.GET.get("q", "").strip()

    funds = MutualFund.objects.filter(is_active=True)

    if search:
        funds = funds.filter(
            Q(scheme_name__icontains=search)
            | Q(scheme_code__icontains=search)
        )

    paginator = Paginator(funds, 25)
    page = paginator.get_page(request.GET.get("page"))

    return render(request, "funds/catalogue.html", {
        "page": page,
        "search": search,
    })


@login_required
def watchlist(request):
    funds = MutualFund.objects.filter(
        is_tracked=True,
        is_active=True
    )

    return render(request, "funds/watchlist.html", {
        "funds": funds,
    })


@login_required
def fund_detail(request, scheme_code):
    fund = get_object_or_404(
        MutualFund,
        scheme_code=scheme_code
    )

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "track":
            fund.is_tracked = True
            fund.save(update_fields=["is_tracked"])
            messages.success(request, "Fund added to watchlist.")

        elif action == "untrack":
            fund.is_tracked = False
            fund.save(update_fields=["is_tracked"])
            messages.success(request, "Fund removed from watchlist.")

        elif action == "sync":
            try:
                success = sync_latest_nav(fund)
                if success:
                    messages.success(request, "Latest NAV synchronized.")
                else:
                    messages.warning(request, "No NAV data was returned.")
            except Exception as exc:
                messages.error(request, f"NAV synchronization failed: {exc}")

        return redirect("fund_detail", scheme_code=scheme_code)

    return render(request, "funds/detail.html", {
        "fund": fund,
    })


@login_required
def sync_catalogue(request):
    if request.method == "POST":
        try:
            result = sync_scheme_catalogue()
            messages.success(
                request,
                f"Catalogue synchronized. "
                f"Created: {result['created']}, "
                f"updated: {result['updated']}."
            )
        except Exception as exc:
            messages.error(request, f"Catalogue sync failed: {exc}")

    return redirect("catalogue")



@login_required
def sync_history(request, scheme_code):
    if request.method == "POST":
        fund = get_object_or_404(
            MutualFund,
            scheme_code=scheme_code
        )

        try:
            result = sync_fund_history(fund)

            messages.success(
                request,
                f"History synchronized. "
                f"Received {result['received']} records; "
                f"processed {result['valid']} valid records."
            )

        except Exception as exc:
            try:
                fund.history_sync_error = str(exc)[:2000]
                fund.save(update_fields=["history_sync_error"])
            except Exception:
                pass


            messages.error(
                request,
                f"History synchronization failed: {exc}"
            )

        return redirect("fund_history", scheme_code=scheme_code)

    return redirect("fund_history", scheme_code=scheme_code)


@login_required
def sync_all_history(request):
    if request.method == "POST":
        funds = MutualFund.objects.filter(
            is_tracked=True,
            is_active=True
        )

        succeeded = 0
        failed = 0

        for fund in funds:
            try:
                sync_fund_history(fund)
                succeeded += 1

            except Exception as exc:
                failed += 1
                fund.history_sync_error = str(exc)[:2000]
                fund.save(update_fields=["history_sync_error"])

        messages.info(
            request,
            f"History synchronization completed. "
            f"Successful: {succeeded}; failed: {failed}."
        )

        return redirect("watchlist")

    return redirect("watchlist")


@login_required
def fund_history(request, scheme_code):
    fund = get_object_or_404(
        MutualFund,
        scheme_code=scheme_code
    )

    records = NAVHistory.objects.filter(fund=fund)

    paginator = Paginator(records, 50)
    page = paginator.get_page(request.GET.get("page"))

    total_records = records.count()

    return render(request, "funds/history.html", {
        "fund": fund,
        "page": page,
        "total_records": total_records,
    })


@login_required
def transaction_list(request):
    transactions = InvestmentTransaction.objects.select_related(
        "fund"
    ).all()

    paginator = Paginator(transactions, 30)
    page = paginator.get_page(request.GET.get("page"))

    return render(request, "funds/transactions.html", {
        "page": page,
    })


@login_required
def transaction_create(request):
    form = InvestmentTransactionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Investment transaction saved successfully."
        )

        return redirect("transactions")

    return render(request, "funds/transaction_form.html", {
        "form": form,
        "page_title": "Add Investment Transaction",
    })


@login_required
def transaction_edit(request, transaction_id):
    transaction = get_object_or_404(
        InvestmentTransaction,
        id=transaction_id
    )

    form = InvestmentTransactionForm(
        request.POST or None,
        instance=transaction
    )

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Transaction updated successfully."
        )

        return redirect("transactions")

    return render(request, "funds/transaction_form.html", {
        "form": form,
        "page_title": "Edit Investment Transaction",
    })


@login_required
def transaction_delete(request, transaction_id):
    transaction = get_object_or_404(
        InvestmentTransaction,
        id=transaction_id
    )

    if request.method == "POST":
        transaction.delete()

        messages.success(
            request,
            "Transaction deleted successfully."
        )

    return redirect("transactions")


@login_required
def portfolio(request):
    data = calculate_portfolio()

    return render(request, "funds/portfolio.html", data)



@login_required
def analytics_dashboard(request):

    funds = MutualFund.objects.filter(
        is_tracked=True,
        is_active=True
    )

    fund_results = []
    total_market_value = 0
    total_invested = 0

    for fund in funds:

        result = calculate_fund_xirr(fund)


        result["return_1m"] = calculate_period_return(fund, 30)
        result["return_3m"] = calculate_period_return(fund, 90)
        result["return_1y"] = calculate_period_return(fund, 365)

        result.update(calculate_nav_risk_metrics(fund))


        transactions = InvestmentTransaction.objects.filter(
            fund=fund
        )

        purchases = transactions.filter(
            transaction_type__in=["BUY", "SIP", "SWITCH_IN"]
        ).aggregate(total=Sum("amount"))["total"] or 0

        redemptions = transactions.filter(
            transaction_type__in=["REDEEM", "SWITCH_OUT"]
        ).aggregate(total=Sum("amount"))["total"] or 0

        net_invested = purchases - redemptions

        result["net_invested"] = net_invested

        fund_results.append(result)

        total_market_value += result["market_value"]
        total_invested += net_invested

    portfolio_result = calculate_portfolio_xirr()

    for result in fund_results:
        if total_market_value > 0:
            result["allocation"] = (
                float(result["market_value"])
                / float(total_market_value)
            ) * 100
        else:
            result["allocation"] = 0

    return render(request, "funds/analytics.html", {
        "fund_results": fund_results,
        "portfolio_xirr": portfolio_result["xirr"],
        "total_market_value": total_market_value,
        "total_invested": total_invested,
        "valuation_date": date.today(),
    })
