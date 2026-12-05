from rest_framework.response import Response
from rest_framework.views import APIView

from modules.app_config.dto import AppConfigResponseDTO
from modules.app_config.services.config_service import get_client_config


class AppConfigView(APIView):
    def get(self, request):
        return Response(AppConfigResponseDTO(get_client_config()).data)
