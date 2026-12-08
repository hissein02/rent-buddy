import os

from django.core.exceptions import ValidationError

from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsAdminRole

from .models import CompanyInfo
from .serializers import CompanyInfoSerializer
from .validators import validate_logo


def _branding(info: CompanyInfo) -> dict:
    return {"display_name": info.display_name, "logo_url": info.logo.url if info.logo else None}


class BrandingView(APIView):
    """Name and logo, public so the sign-in page can show them."""

    standard_access = True
    permission_classes = []
    authentication_classes = []

    def get(self, request):
        return Response(_branding(CompanyInfo.load()))


class CompanyInfoView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def put(self, request):
        serializer = CompanyInfoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        info = CompanyInfo.load()
        info.display_name = serializer.validated_data["display_name"]
        info.save()
        return Response(_branding(info))


class CompanyLogoView(APIView):
    """POST to upload a logo, DELETE to go back to the default one."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file = request.FILES.get("logo")
        if not file:
            return Response(
                {"detail": "No file provided. Send as 'logo' field."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_logo(file)
        except ValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

        info = CompanyInfo.load()
        if info.logo:
            info.logo.delete(save=False)
        file.name = f"logo{os.path.splitext(file.name)[1].lower()}"
        info.logo = file
        info.save()
        return Response(_branding(info))

    def delete(self, request):
        info = CompanyInfo.load()
        if info.logo:
            info.logo.delete(save=False)
            info.logo = ""
            info.save()
        return Response(_branding(info))
