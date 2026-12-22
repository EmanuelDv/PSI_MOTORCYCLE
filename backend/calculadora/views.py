"""POST /api/calculo-psi/. Calcula y responde; no escribe en la base ni registra los pesos."""

from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import CalculoPsiSerializer
from .servicio import calcular


class CalculoPsi(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calculo"

    def post(self, request):
        serializer = CalculoPsiSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(calcular(serializer.validated_data))
