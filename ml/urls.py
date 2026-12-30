# ml/urls.py

from django.urls import path
from ml import views

app_name = 'ml'

urlpatterns = [
    path('forecast/<str:part_id>/', views.demand_forecast, name='demand_forecast'),
    path('recommendations/<str:part_id>/', views.recommendations, name='recommendations'),
    path('reorder/check/', views.trigger_reorder_check, name='trigger_reorder_check'),
    path('reorder/raise/<int:alert_id>/', views.raise_reorder, name='raise_reorder'),
]