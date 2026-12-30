# shipments/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse

from .models import Shipment, ShipmentItem
from stores.models import Store
from parts.models import Part


@login_required
def shipment_detail(request, tracking_id):
    shipment = get_object_or_404(Shipment, tracking_id=tracking_id)
    if request.user.role == 'supplier' and shipment.supplier_id != request.user.id:
        messages.error(request, 'You do not have permission to view that shipment.')
        return redirect('shipments:list')
    items = shipment.items.select_related('part')
    return render(request, 'shipments/detail.html', {'shipment': shipment, 'items': items})

@login_required
def shipment_create(request):
    if request.user.role not in ['supplier', 'admin']:
        messages.error(request, 'Only suppliers can create shipments.')
        return redirect('shipments:list')

    stores = Store.objects.all()
    parts  = Part.objects.all()

    if request.method == 'POST':
        tracking_id    = request.POST.get('tracking_id', '').strip()
        destination_id = request.POST.get('destination_store')
        origin_country = request.POST.get('origin_country', '').strip()
        part_ids       = request.POST.getlist('part_id')
        quantities     = request.POST.getlist('quantity')

        if not tracking_id or not destination_id:
            messages.error(request, 'Tracking ID and destination store are required.')
        elif Shipment.objects.filter(tracking_id=tracking_id).exists():
            messages.error(request, 'That Tracking ID already exists.')
        else:
            store    = get_object_or_404(Store, id=destination_id)
            shipment = Shipment.objects.create(
                tracking_id=tracking_id,
                supplier=request.user,
                destination_store=store,
                origin_country=origin_country,
                status='pending',
            )
            for pid, qty in zip(part_ids, quantities):
                if pid and qty:
                    try:
                        part = Part.objects.get(id=pid)
                        quantity = int(qty)
                        if quantity > 0:
                            ShipmentItem.objects.create(shipment=shipment, part=part, quantity=quantity)
                    except (Part.DoesNotExist, ValueError):
                        continue
            messages.success(request, f'Shipment {tracking_id} created successfully!')
            return redirect('shipments:detail', tracking_id=tracking_id)

    return render(request, 'shipments/create.html', {'stores': stores, 'parts': parts})


@login_required
def shipment_update_status(request, tracking_id):
    if request.user.role not in ['supplier', 'admin']:
        messages.error(request, 'Permission denied.')
        return redirect('shipments:list')

    shipment   = get_object_or_404(Shipment, tracking_id=tracking_id)
    new_status = request.POST.get('status')

    if new_status in dict(Shipment.STATUS_CHOICES):
        shipment.status = new_status
        shipment.save()
        messages.success(request, f'Status updated to {shipment.get_status_display()}.')
    else:
        messages.error(request, 'Invalid status.')

    return redirect('shipments:detail', tracking_id=tracking_id)


@login_required
def ajax_track(request, tracking_id):
    """AJAX: Returns live tracking status for a shipment."""
    try:
        shipment = Shipment.objects.select_related(
            'destination_store', 'supplier'
        ).get(tracking_id=tracking_id)
    except Shipment.DoesNotExist:
        return JsonResponse({'error': 'Shipment not found'}, status=404)

    if request.user.role == 'supplier' and shipment.supplier_id != request.user.id:
        return JsonResponse({'error': 'You do not have permission to view that shipment.'}, status=403)

    stages  = ['pending', 'in_transit', 'delivered']
    current = stages.index(shipment.status) if shipment.status in stages else -1

    return JsonResponse({
        'tracking_id':    shipment.tracking_id,
        'status':         shipment.status,
        'status_display': shipment.get_status_display(),
        'supplier':       str(shipment.supplier),
        'destination':    str(shipment.destination_store),
        'origin':         shipment.origin_country or '—',
        'created_at':     shipment.created_at.strftime('%d %b %Y'),
        'stages':         stages,
        'current_stage':  current,
    })