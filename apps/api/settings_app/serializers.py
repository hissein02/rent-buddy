from rest_framework import serializers


class CompanyInfoSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=100)
