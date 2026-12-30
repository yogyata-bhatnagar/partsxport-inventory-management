import csv
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from accounts.decorators import role_required
from parts.models import Part
from stores.models import Store, StoreInventory
from shipments.models import Shipment

@login_required
def reports_index(request):
    return render(request, 'reports/index.html')


# ── CSV 1: Full Inventory Snapshot ───────────────────────────────────────────

@login_required
@role_required('admin', 'store_manager')
def export_inventory_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_snapshot.csv"'

    writer = csv.writer(response)
    writer.writerow(['Part ID', 'Part Name', 'Category', 'Store', 'Current Stock',
                     'Reorder Level', 'Status'])

    inventory = StoreInventory.objects.select_related(
        'part', 'part__category', 'store'
    ).order_by('store__name', 'part__name')

    for item in inventory:
        status = 'LOW STOCK' if item.current_stock < item.part.reorder_level else 'OK'
        writer.writerow([
            item.part.part_id,
            item.part.name,
            item.part.category,
            item.store.name,
            item.current_stock,
            item.part.reorder_level,
            status,
        ])

    return response


# ── CSV 2: Shipments Report ───────────────────────────────────────────────────

@login_required
def export_shipments_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="shipments_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Tracking ID', 'Supplier', 'Destination Store',
                     'Origin Country', 'Status', 'Parts Count', 'Created At'])

    if request.user.role == 'supplier':
        shipments = Shipment.objects.filter(supplier=request.user)
    else:
        shipments = Shipment.objects.all()

    shipments = shipments.select_related('supplier', 'destination_store').prefetch_related('items')

    for s in shipments:
        writer.writerow([
            s.tracking_id,
            s.supplier,
            s.destination_store,
            s.origin_country or '—',
            s.get_status_display(),
            s.items.count(),
            s.created_at.strftime('%d %b %Y'),
        ])

    return response


# ── CSV 3: Low Stock Alert Report ─────────────────────────────────────────────

@login_required
@role_required('admin', 'store_manager')
def export_low_stock_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="low_stock_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['Part ID', 'Part Name', 'Category', 'Store',
                     'Current Stock', 'Reorder Level', 'Shortage'])

    inventory = StoreInventory.objects.select_related(
        'part', 'part__category', 'store'
    ).order_by('store__name')

    for item in inventory:
        if item.current_stock < item.part.reorder_level:
            shortage = item.part.reorder_level - item.current_stock
            writer.writerow([
                item.part.part_id,
                item.part.name,
                item.part.category,
                item.store.name,
                item.current_stock,
                item.part.reorder_level,
                shortage,
            ])

    return response


# ── PDF: Shipment Invoice ─────────────────────────────────────────────────────

@login_required
def export_shipment_pdf(request, tracking_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    import io

    shipment = get_object_or_404(Shipment, tracking_id=tracking_id)
    if request.user.role == 'supplier' and shipment.supplier_id != request.user.id:
        messages.error(request, 'You do not have permission to view that shipment.')
        return redirect('shipments:list')
    items = shipment.items.select_related('part', 'part__category')

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph("PartsXport — Shipment Invoice", styles['Title']))
    elements.append(Spacer(1, 0.5*cm))

    # Shipment details table
    details = [
        ['Tracking ID', shipment.tracking_id],
        ['Supplier',    str(shipment.supplier)],
        ['Destination', str(shipment.destination_store)],
        ['Origin',      shipment.origin_country or '—'],
        ['Status',      shipment.get_status_display()],
        ['Date',        shipment.created_at.strftime('%d %b %Y')],
    ]

    detail_table = Table(details, colWidths=[5*cm, 10*cm])
    detail_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#2c2c2c')),
        ('TEXTCOLOR',  (0, 0), (0, -1), colors.white),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#1a1a1a')),
        ('TEXTCOLOR',  (1, 0), (1, -1), colors.lightgrey),
        ('FONTNAME',   (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.HexColor('#2c2c2c'), colors.HexColor('#252525')]),
        ('PADDING',    (0, 0), (-1, -1), 8),
    ]))

    elements.append(detail_table)
    elements.append(Spacer(1, 0.8*cm))

    # Parts table
    elements.append(Paragraph("Parts in this Shipment", styles['Heading2']))
    elements.append(Spacer(1, 0.3*cm))

    parts_data = [['#', 'Part ID', 'Part Name', 'Category', 'Quantity']]
    total_qty = 0

    for idx, item in enumerate(items, 1):
        parts_data.append([
            idx,
            item.part.part_id,
            item.part.name,
            str(item.part.category),
            item.quantity,
        ])
        total_qty += item.quantity

    parts_data.append(['', '', '', 'TOTAL', total_qty])

    parts_table = Table(parts_data, colWidths=[1*cm, 3*cm, 7*cm, 3.5*cm, 2.5*cm])
    parts_table.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (-1, 0),  colors.HexColor('#f5a623')),
        ('TEXTCOLOR',   (0, 0), (-1, 0),  colors.black),
        ('FONTNAME',    (0, 0), (-1, 0),  'Helvetica-Bold'),
        ('BACKGROUND',  (0, 1), (-1, -2), colors.HexColor('#1e1e1e')),
        ('TEXTCOLOR',   (0, 1), (-1, -2), colors.lightgrey),
        ('BACKGROUND',  (0, -1),(-1, -1), colors.HexColor('#2c2c2c')),
        ('TEXTCOLOR',   (0, -1),(-1, -1), colors.white),
        ('FONTNAME',    (0, -1),(-1, -1), 'Helvetica-Bold'),
        ('GRID',        (0, 0), (-1, -1), 0.4, colors.grey),
        ('ALIGN',       (4, 0), (4, -1),  'CENTER'),
        ('ALIGN',       (0, 0), (0, -1),  'CENTER'),
        ('PADDING',     (0, 0), (-1, -1), 7),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.HexColor('#1e1e1e'), colors.HexColor('#252525')]),
    ]))

    elements.append(parts_table)
    elements.append(Spacer(1, 1*cm))

    # Footer
    generated = timezone.now().strftime('%d %b %Y, %I:%M %p')
    elements.append(Paragraph(f"Generated on {generated} by {request.user}", styles['Normal']))

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{tracking_id}.pdf"'
    return response