from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers


class AnalyticsQuerySerializer(serializers.Serializer):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    doctor_id = serializers.IntegerField(required=False, min_value=1)

    def validate(self, attrs):
        today = timezone.localdate()
        attrs.setdefault("end_date", today)
        attrs.setdefault("start_date", today - timedelta(days=30))

        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before start date."}
            )

        if (attrs["end_date"] - attrs["start_date"]).days > 366:
            raise serializers.ValidationError(
                {"end_date": "Analytics range cannot exceed 366 days."}
            )

        return attrs
