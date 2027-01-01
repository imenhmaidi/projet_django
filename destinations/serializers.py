from rest_framework import serializers


class DestinationSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    country = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    best_season = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    avg_budget = serializers.IntegerField(min_value=0, required=False, default=0)
    tags = serializers.ListField(child=serializers.CharField(max_length=30), required=False, default=list)
    cover = serializers.CharField(required=False, allow_blank=True, default="")  # URL externe
    image = serializers.FileField(required=False)