from django.contrib import admin

# Register your models here.

from .models import MutualFund, NAVHistory, InvestmentTransaction


@admin.register(MutualFund)
class MutualFundAdmin(admin.ModelAdmin):
    list_display = (
        "scheme_code",
        "scheme_name",
        "latest_nav",
        "latest_nav_date",
        "is_tracked",
        "is_active",
        
    )

    list_filter = ("is_tracked", "is_active")
    search_fields = ("scheme_name", "scheme_code")


 
@admin.register(NAVHistory)
class NAVHistoryAdmin(admin.ModelAdmin):
    list_display = ("fund", "nav_date", "nav")
    list_filter = ("nav_date",)
    search_fields = ("fund__scheme_name", "fund__scheme_code")
    date_hierarchy = "nav_date"






@admin.register(InvestmentTransaction)
class InvestmentTransactionAdmin(admin.ModelAdmin):

    list_display = (
        "transaction_date",
        "fund",
        "transaction_type",
        "amount",
        "nav",
        "units",
    )

    list_filter = (
        "transaction_type",
        "transaction_date",
    )

    search_fields = (
        "fund__scheme_name",
        "reference_number",
    )
