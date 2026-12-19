from django.db import models

# Create your models here.


class MutualFund(models.Model):
    scheme_code = models.PositiveIntegerField(
        unique=True
    )
    scheme_name = models.CharField(max_length=500)
    fund_house = models.CharField(
        max_length=255, blank=True
    )
    scheme_category = models.CharField(
        max_length=255, blank=True
    )
    scheme_type = models.CharField(
        max_length=100, blank=True
    )
    last_synced_at = models.DateTimeField(
        null=True, blank=True
    )

    is_tracked = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    latest_nav = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        null=True,
        blank=True
    )

    latest_nav_date = models.DateField(null=True, blank=True)
    last_synced = models.DateTimeField(null=True, blank=True)

    history_last_synced = models.DateTimeField(
        null=True,
        blank=True
    )

    history_sync_error = models.TextField(
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheme_name"]


    def __str__(self):
        return f"{self.scheme_code} - {self.scheme_name}"




class NAVHistory(models.Model):
    fund = models.ForeignKey(
        MutualFund,
        on_delete=models.CASCADE,
        related_name="nav_history"
    )
    nav_date = models.DateField()
    nav = models.DecimalField(
        max_digits=18,
        decimal_places=6
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    history_last_synced = models.DateTimeField(null=True, blank=True)
    history_sync_error = models.TextField(blank=True)


    class Meta:
        ordering = ["-nav_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["fund", "nav_date"],
                name="unique_fund_nav_date"
            )
        ]
        indexes = [
            models.Index(
                fields=["fund", "nav_date"],
                name="fund_nav_date_idx"
            )
        ]

    def __str__(self):
        return f"{self.fund.scheme_code} - {self.nav_date} - {self.nav}"


class InvestmentTransaction(models.Model):

    TRANSACTION_TYPES = [
        ("BUY", "Purchase"),
        ("SIP", "SIP"),
        ("REDEEM", "Redemption"),
        ("SWITCH_IN", "Switch In"),
        ("SWITCH_OUT", "Switch Out"),
    ]

    fund = models.ForeignKey(
        MutualFund,
        on_delete=models.PROTECT,
        related_name="transactions"
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES
    )

    transaction_date = models.DateField()

    amount = models.DecimalField(
        max_digits=18,
        decimal_places=2
    )

    nav = models.DecimalField(
        max_digits=18,
        decimal_places=6
    )

    units = models.DecimalField(
        max_digits=20,
        decimal_places=6
    )

    reference_number = models.CharField(
        max_length=100,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-transaction_date", "-id"]

    def __str__(self):
        return (
            f"{self.fund.scheme_code} "
            f"{self.transaction_type} "
            f"{self.transaction_date}"
        )

    @property
    def signed_units(self):
        if self.transaction_type in ("REDEEM", "SWITCH_OUT"):
            return -self.units

        return self.units
