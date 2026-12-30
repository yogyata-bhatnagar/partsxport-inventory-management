# ml/views.py

import json
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST

from ml.predictor import get_monthly_forecast, predict_demand
from ml.recommender import get_recommendations
from ml.reorder import run_reorder_check
from parts.models import Part
from stores.models import Store, ReorderAlert


@login_required
@require_GET
def demand_forecast(request, part_id):
    """AJAX: Returns 12-month forecast for a part."""
    try:
        part = Part.objects.get(part_id=part_id)
    except Part.DoesNotExist:
        return JsonResponse({'error': 'Part not found'}, status=404)

    forecasts = get_monthly_forecast(part_id)

    if not forecasts:
        return JsonResponse({'error': 'No forecast data for this part'}, status=404)

    return JsonResponse({
        'part_name': part.name,
        'part_id': part_id,
        'forecasts': forecasts,
        'months': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    })


@login_required
@require_GET
def recommendations(request, part_id):
    """AJAX: Returns recommended parts for a given part_id."""
    recs = get_recommendations(part_id)

    result = []
    for rec in recs:
        try:
            part = Part.objects.get(part_id=rec['part_id'])
            result.append({
                'part_id': part.part_id,
                'name': part.name,
                'confidence': int(rec['confidence'] * 100),
            })
        except Part.DoesNotExist:
            pass

    return JsonResponse({'recommendations': result})


@login_required
@require_POST
def trigger_reorder_check(request):
    """AJAX: Runs reorder check for the logged-in store manager's store."""
    try:
        store = request.user.managed_store
    except Store.DoesNotExist:
        return JsonResponse({'error': 'No store linked to this account'}, status=400)

    alerts = run_reorder_check(store)

    return JsonResponse({
        'new_alerts': len(alerts),
        'message': f'{len(alerts)} new reorder alerts generated.'
    })


@login_required
@require_POST
def raise_reorder(request, alert_id):
    """AJAX: Marks a reorder alert as Raised (order placed)."""
    try:
        alert = ReorderAlert.objects.get(id=alert_id, store=request.user.managed_store)
    except ReorderAlert.DoesNotExist:
        return JsonResponse({'error': 'Alert not found'}, status=404)

    alert.status = 'raised'
    alert.save()

    return JsonResponse({'success': True, 'message': f'Reorder raised for {alert.part.name}'})