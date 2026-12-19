from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def dashboard(request):

    context = {
        "invested_amount": "0.00",
        "current_value": "0.00",
        "profit_loss": "0.00",
        "xirr": None,
        "total_funds": 0,
        "tracked_funds": 0,
        "total_transactions": 0,
    }

    return render(
        request,
        "dashboard/index.html",
        context
    )