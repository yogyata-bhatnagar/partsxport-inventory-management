# stores/views.py

import json
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from stores.models import Store, StoreInventory, ReorderAlert
from parts.models import Part
from shipments.models import Shipment


@login_required
def dashboard(request):
    """Dispatcher: routes admin → admin_dashboard, store_manager → store_dashboard."""
    if request.user.role == 'admin':
        return admin_dashboard(request)
    elif request.user.role == 'store_manager':
        try:
            request.user.managed_store
        except Store.DoesNotExist:
            messages.error(request, 'No store is linked to your account yet.')
            return redirect('parts:list')
        return store_dashboard(request)
    return redirect('parts:list')


@login_required
def store_dashboard(request):
    store     = request.user.managed_store
    inventory = store.inventory.select_related('part').all()
    alerts    = ReorderAlert.objects.filter(store=store, status='pending').select_related('part')

    # Build Chart.js data: stock vs reorder level (top 10 items)
    inv_list = list(inventory[:10])
    chart_labels  = json.dumps([inv.part.name[:18] for inv in inv_list])
    chart_stock   = json.dumps([inv.current_stock for inv in inv_list])
    chart_reorder = json.dumps([inv.part.reorder_level for inv in inv_list])

    return render(request, 'stores/dashboard.html', {
        'store':          store,
        'inventory':      inventory,
        'alerts':         alerts,
        'chart_labels':   chart_labels,
        'chart_stock':    chart_stock,
        'chart_reorder':  chart_reorder,
    })


@login_required
def admin_dashboard(request):
    total_parts          = Part.objects.count()
    total_shipments      = Shipment.objects.count()
    total_pending_alerts = ReorderAlert.objects.filter(status='pending').count()
    total_stores         = Store.objects.count()
    all_alerts           = ReorderAlert.objects.filter(status='pending') \
                                .select_related('store', 'part')[:20]
    recent_shipments     = Shipment.objects.select_related('destination_store') \
                                .order_by('-created_at')[:10]

    # Urgency counts for doughnut chart
    high_count   = ReorderAlert.objects.filter(status='pending', urgency='high').count()
    medium_count = ReorderAlert.objects.filter(status='pending', urgency='medium').count()
    low_count    = ReorderAlert.objects.filter(status='pending', urgency='low').count()

    return render(request, 'stores/admin_dashboard.html', {
        'total_parts':          total_parts,
        'total_shipments':      total_shipments,
        'total_pending_alerts': total_pending_alerts,
        'total_stores':         total_stores,
        'all_alerts':           all_alerts,
        'recent_shipments':     recent_shipments,
        'high_count':           high_count,
        'medium_count':         medium_count,
        'low_count':            low_count,
    })