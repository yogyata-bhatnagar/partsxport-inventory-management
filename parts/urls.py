# parts/urls.py

from django.urls import path
from . import views

app_name = 'parts'

urlpatterns = [
    path('',               views.parts_list,       name='list'),
    path('ajax-search/',   views.ajax_part_search, name='ajax_search'),
    path('<str:part_id>/', views.part_detail,       name='detail'),
]