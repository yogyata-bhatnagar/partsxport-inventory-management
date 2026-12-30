# shipments/urls.py

from django.urls import path
from . import views

app_name = 'shipments'

urlpatterns = [
    path('',                           views.shipment_list,          name='list'),
    path('create/',                    views.shipment_create,        name='create'),
    path('track/<str:tracking_id>/',   views.ajax_track,             name='ajax_track'),
    path('<str:tracking_id>/',         views.shipment_detail,        name='detail'),
    path('<str:tracking_id>/status/',  views.shipment_update_status, name='update_status'),
]