from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.serializers import AnalyticsQuerySerializer
from apps.analytics.services import (
    build_daily_bookings,
    build_doctor_utilization,
    build_summary,
    build_waitlist_metrics,
    get_allowed_doctor_ids,
)


class BaseAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get_query_context(self, request):
        serializer = AnalyticsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        doctor_ids = get_allowed_doctor_ids(
            request.user,
            requested_doctor_id=data.get("doctor_id"),
        )
        return data["start_date"], data["end_date"], doctor_ids


class AnalyticsSummaryView(BaseAnalyticsView):
    def get(self, request):
        start_date, end_date, doctor_ids = self.get_query_context(request)
        return Response(build_summary(start_date, end_date, doctor_ids))


class DailyBookingsAnalyticsView(BaseAnalyticsView):
    def get(self, request):
        start_date, end_date, doctor_ids = self.get_query_context(request)
        return Response(
            {
                "start_date": start_date,
                "end_date": end_date,
                "results": build_daily_bookings(start_date, end_date, doctor_ids),
            }
        )


class DoctorUtilizationAnalyticsView(BaseAnalyticsView):
    def get(self, request):
        start_date, end_date, doctor_ids = self.get_query_context(request)
        return Response(
            {
                "start_date": start_date,
                "end_date": end_date,
                "results": build_doctor_utilization(start_date, end_date, doctor_ids),
            }
        )


class WaitlistAnalyticsView(BaseAnalyticsView):
    def get(self, request):
        start_date, end_date, doctor_ids = self.get_query_context(request)
        return Response(
            {
                "start_date": start_date,
                "end_date": end_date,
                "results": build_waitlist_metrics(start_date, end_date, doctor_ids),
            }
        )
