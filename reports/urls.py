# reports/urls.py

from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('',                        views.reports_index,         name='index'),
    path('csv/inventory/',          views.export_inventory_csv,  name='csv_inventory'),
    path('csv/shipments/',          views.export_shipments_csv,  name='csv_shipments'),
    path('csv/low-stock/',          views.export_low_stock_csv,  name='csv_low_stock'),
    path('pdf/shipment/<str:tracking_id>/', views.export_shipment_pdf, name='pdf_shipment'),
]