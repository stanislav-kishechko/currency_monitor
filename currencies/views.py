import logging
from datetime import datetime
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.dateparse import parse_date
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiExample
)
from drf_spectacular.types import OpenApiTypes

from .models import Currency, ExchangeRate
from .serializers import (
    CurrencySerializer,
    CurrencyCreateSerializer,
    CurrencyUpdateSerializer,
    ExchangeRateHistorySerializer,
    AvailableCurrencySerializer
)
from .services import CurrencyService

logger = logging.getLogger(__name__)


@extend_schema_view(
    list=extend_schema(
        summary="List all currencies",
        description="Retrieve a list of all tracked currencies with their current exchange rates",
        responses={200: CurrencySerializer(many=True)}
    ),
    create=extend_schema(
        summary="Add currency for tracking",
        description="Add a new currency to the monitoring system",
        request=CurrencyCreateSerializer,
        responses={
            201: CurrencySerializer,
            400: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                'Add USD',
                value={'currency_code': 'USD'},
                request_only=True,
            ),
            OpenApiExample(
                'Add EUR',
                value={'currency_code': 'EUR'},
                request_only=True,
            ),
        ]
    ),
    retrieve=extend_schema(
        summary="Get currency details",
        description="Retrieve detailed information about a specific currency",
        responses={200: CurrencySerializer}
    ),
    partial_update=extend_schema(
        summary="Toggle currency monitoring",
        description="Enable or disable monitoring for a specific currency",
        request=CurrencyUpdateSerializer,
        responses={200: CurrencySerializer}
    ),
    destroy=extend_schema(
        summary="Remove currency",
        description="Remove a currency from the monitoring system",
    )
)
class CurrencyViewSet(viewsets.ModelViewSet):
    queryset = Currency.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'currency_name'
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CurrencyCreateSerializer

        elif self.action in ['update', 'partial_update']:
            return CurrencyUpdateSerializer

        return CurrencySerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        currency_code = serializer.validated_data['currency_code']
        
        try:
            currency = CurrencyService.add_currency(currency_code)
            output_serializer = CurrencySerializer(currency)
            
            logger.info(f"User {request.user.username} added currency {currency_code}")
            
            return Response(
                output_serializer.data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            logger.error(f"Error adding currency {currency_code}: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        action_text = "enabled" if instance.is_active else "disabled"
        logger.info(f"User {request.user.username} {action_text} monitoring for {instance.currency_name}")
        
        output_serializer = CurrencySerializer(instance)
        return Response(output_serializer.data)
    
    @extend_schema(
        summary="List available currencies",
        description="Get a list of all currencies that can be added for tracking, "
                   "including their current status (added or not)",
        responses={200: AvailableCurrencySerializer(many=True)},
        examples=[
            OpenApiExample(
                'Available currencies response',
                value=[
                    {
                        'currency_code': 'USD',
                        'currency_code_a': 840,
                        'currency_name': 'USD',
                        'is_added': True
                    },
                    {
                        'currency_code': 'EUR',
                        'currency_code_a': 978,
                        'currency_name': 'EUR',
                        'is_added': False
                    }
                ],
                response_only=True,
            )
        ]
    )
    @action(detail=False, methods=['get'])
    def available(self, request):
        available_currencies = CurrencyService.get_available_currencies()
        serializer = AvailableCurrencySerializer(available_currencies, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Get currency history",
        description="Retrieve historical exchange rates for a specific currency within a date range",
        parameters=[
            OpenApiParameter(
                name='date_from',
                type=OpenApiTypes.DATE,
                location=OpenApiParameter.QUERY,
                description='Start date (YYYY-MM-DD)',
                required=True,
                examples=[
                    OpenApiExample('Example date', value='2024-01-01')
                ]
            ),
            OpenApiParameter(
                name='date_to',
                type=OpenApiTypes.DATE,
                location=OpenApiParameter.QUERY,
                description='End date (YYYY-MM-DD)',
                required=True,
                examples=[
                    OpenApiExample('Example date', value='2024-12-31')
                ]
            ),
        ],
        responses={
            200: ExchangeRateHistorySerializer(many=True),
            400: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT
        },
        examples=[
            OpenApiExample(
                'History response',
                value=[
                    {
                        'id': 1,
                        'currency_name': 'USD',
                        'rate_buy': 41.50,
                        'rate_sell': 42.00,
                        'rate_cross': None,
                        'effective_rate': 41.50,
                        'date': '2024-02-16T14:30:00Z'
                    }
                ],
                response_only=True,
            )
        ]
    )
    @action(detail=True, methods=['get'], url_path='history')
    def history(self, request, currency_name=None):
        currency = self.get_object()

        date_from_str = request.query_params.get('date_from')
        date_to_str = request.query_params.get('date_to')
        
        if not date_from_str or not date_to_str:
            return Response(
                {'error': 'Parameters date_from and date_to are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            date_from = parse_date(date_from_str)
            date_to = parse_date(date_to_str)
            
            if not date_from or not date_to:
                raise ValueError("Invalid date format")
            
            if date_from > date_to:
                return Response(
                    {'error': 'date_from must be less than or equal to date_to'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
        except ValueError as e:
            return Response(
                {'error': f'Invalid date format: {str(e)}. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rates = ExchangeRate.objects.filter(
            currency=currency,
            date__date__gte=date_from,
            date__date__lte=date_to
        ).order_by('-date')
        
        serializer = ExchangeRateHistorySerializer(rates, many=True)
        
        logger.info(
            f"User {request.user.username} requested history for {currency_name} "
            f"from {date_from} to {date_to}. Found {rates.count()} records"
        )
        
        return Response(serializer.data)
