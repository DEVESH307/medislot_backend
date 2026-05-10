from django.urls import path

from apps.analytics.views import (
    AnalyticsSummaryView,
    DailyBookingsAnalyticsView,
    DoctorUtilizationAnalyticsView,
    WaitlistAnalyticsView,
)

urlpatterns = [
    path("summary/", AnalyticsSummaryView.as_view(), name="analytics-summary"),
    path("daily-bookings/", DailyBookingsAnalyticsView.as_view(), name="daily-bookings"),
    path(
        "doctor-utilization/",
        DoctorUtilizationAnalyticsView.as_view(),
        name="doctor-utilization",
    ),
    path("waitlist/", WaitlistAnalyticsView.as_view(), name="waitlist-analytics"),
]
