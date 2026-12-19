
from django.urls import path

from . import views


urlpatterns = [
    path("", views.catalogue, name="catalogue"),
    path("watchlist/", views.watchlist, name="watchlist"),
    path("sync/", views.sync_catalogue, name="sync_catalogue"),

    path(
        "history/sync-all/",
        views.sync_all_history,
        name="sync_all_history"
    ),

    path(
        "fund/<int:scheme_code>/",
        views.fund_detail,
        name="fund_detail"
    ),

    path(
        "fund/<int:scheme_code>/history/",
        views.fund_history,
        name="fund_history"
    ),

    path(
        "fund/<int:scheme_code>/history/sync/",
        views.sync_history,
        name="sync_history"
    ),


    path("portfolio/", views.portfolio, name="portfolio"),

    path("transactions/", views.transaction_list, name="transactions"),

    path(
        "transactions/add/",
        views.transaction_create,
        name="transaction_create"
    ),

    path(
        "transactions/<int:transaction_id>/edit/",
        views.transaction_edit,
        name="transaction_edit"
    ),

    path(
        "transactions/<int:transaction_id>/delete/",
        views.transaction_delete,
        name="transaction_delete"
    ),


    path(
        "analytics/",
        views.analytics_dashboard,
        name="analytics"
    ),

]
