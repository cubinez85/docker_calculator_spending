from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404

from .models import Trip, Participant, Expense, Debt
from .serializers import (
    TripSerializer, TripCreateSerializer,
    ParticipantSerializer, ParticipantCreateSerializer,
    ExpenseSerializer, ExpenseCreateSerializer,
    SettlementSerializer, DebtSerializer,
)
from .services import ExpenseCalculator


class TripViewSet(viewsets.ModelViewSet):
    """
    CRUD для поездок.
    
    list:   GET    /api/trips/
    create: POST   /api/trips/
    read:   GET    /api/trips/{id}/
    update: PUT    /api/trips/{id}/
    delete: DELETE /api/trips/{id}/
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name']

    def get_queryset(self):
        return Trip.objects.all().prefetch_related('participants', 'expenses')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return TripCreateSerializer
        return TripSerializer

    @action(detail=True, methods=['get'])
    def settlement(self, request, pk=None):
        """
        Расчёт долгов — кто кому сколько должен.
        
        GET /api/trips/{id}/settlement/
        """
        trip = self.get_object()
        summary = ExpenseCalculator.get_trip_summary(trip)
        serializer = SettlementSerializer(summary)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def calculate_and_save(self, request, pk=None):
        """
        Рассчитать и сохранить долги в базу.
        
        POST /api/trips/{id}/calculate_and_save/
        """
        trip = self.get_object()
        debts = ExpenseCalculator.save_settlement(trip)
        serializer = DebtSerializer(debts, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        """
        Полная сводка по поездке.
        
        GET /api/trips/{id}/summary/
        """
        trip = self.get_object()
        summary = ExpenseCalculator.get_trip_summary(trip)
        return Response(summary)

    @action(detail=True, methods=['get'])
    def debts(self, request, pk=None):
        """
        Сохранённые долги по поездке.
        
        GET /api/trips/{id}/debts/
        """
        trip = self.get_object()
        debts = trip.debts.all()
        serializer = DebtSerializer(debts, many=True)
        return Response(serializer.data)


class ParticipantViewSet(viewsets.ModelViewSet):
    """
    CRUD для участников поездки.
    
    list:   GET    /api/trips/{trip_id}/participants/
    create: POST   /api/trips/{trip_id}/participants/
    read:   GET    /api/participants/{id}/
    delete: DELETE /api/participants/{id}/
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = Participant.objects.all()
        trip_id = self.kwargs.get('trip_id')
        if trip_id:
            queryset = queryset.filter(trip_id=trip_id)
        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return ParticipantCreateSerializer
        return ParticipantSerializer

    def perform_create(self, serializer):
        trip_id = self.kwargs.get('trip_id')
        trip = get_object_or_404(Trip, pk=trip_id)
        serializer.save(trip=trip)


class ExpenseViewSet(viewsets.ModelViewSet):
    """
    CRUD для расходов.
    
    list:   GET    /api/trips/{trip_id}/expenses/
    create: POST   /api/trips/{trip_id}/expenses/
    read:   GET    /api/expenses/{id}/
    update: PUT    /api/expenses/{id}/
    delete: DELETE /api/expenses/{id}/
    """
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['category', 'paid_by']
    ordering_fields = ['date', 'amount', 'created_at']

    def get_queryset(self):
        queryset = Expense.objects.all().select_related(
            'paid_by', 'trip'
        ).prefetch_related('expenseparticipant_set__participant')
        
        trip_id = self.kwargs.get('trip_id')
        if trip_id:
            queryset = queryset.filter(trip_id=trip_id)
        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return ExpenseCreateSerializer
        return ExpenseSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        trip_id = self.kwargs.get('trip_id')
        if trip_id:
            context['trip'] = get_object_or_404(Trip, pk=trip_id)
        return context
