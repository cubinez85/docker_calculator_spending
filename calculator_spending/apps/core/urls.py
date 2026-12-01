from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'trips', views.TripViewSet, basename='trip')
router.register(r'participants', views.ParticipantViewSet, basename='participant')
router.register(r'expenses', views.ExpenseViewSet, basename='expense')

urlpatterns = [
    path('', include(router.urls)),
    # Nested routes для участников и расходов по trip_id
    path(
        'trips/<int:trip_id>/participants/',
        views.ParticipantViewSet.as_view({
            'get': 'list',
            'post': 'create'
        }),
        name='trip-participants'
    ),
    path(
        'trips/<int:trip_id>/expenses/',
        views.ExpenseViewSet.as_view({
            'get': 'list',
            'post': 'create'
        }),
        name='trip-expenses'
    ),
]
