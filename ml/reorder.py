# ml/reorder.py

from stores.models import StoreInventory, ReorderAlert
from shipments.models import Shipment
from ml.predictor import predict_demand
from django.utils import timezone
import datetime


def run_reorder_check(store):
    """
    Checks all inventory items for a store.
    Creates ReorderAlert if conditions are met.
    Returns list of new alerts created.
    """
    new_alerts = []
    current_month = timezone.now().month

    for inv in store.inventory.select_related('part').all():
        part = inv.part
        stock = inv.current_stock

        # Rule 1: Stock below reorder level
        rule1 = stock < part.reorder_level

        # Rule 2: Predicted demand > stock × 1.5
        predicted = predict_demand(part.part_id, current_month)
        if predicted is None:
            predicted = part.reorder_level * 2  # fallback
        rule2 = predicted > stock * 1.5

        # Rule 3: No active incoming shipment for this part
        active_shipment = Shipment.objects.filter(
            destination_store=store,
            status__in=['pending', 'in_transit'],
            items__part=part
        ).exists()
        rule3 = not active_shipment

        if rule1 and rule2 and rule3:
            # Avoid duplicate alerts
            already_exists = ReorderAlert.objects.filter(
                store=store,
                part=part,
                status='pending'
            ).exists()

            if not already_exists:
                # Determine urgency
                if stock == 0:
                    urgency = 'high'
                elif stock < part.reorder_level // 2:
                    urgency = 'high'
                else:
                    urgency = 'medium'

                suggested_qty = max(predicted - stock, part.reorder_level)

                alert = ReorderAlert.objects.create(
                    store=store,
                    part=part,
                    current_stock=stock,
                    predicted_demand=predicted,
                    suggested_quantity=suggested_qty,
                    urgency=urgency,
                    status='pending'
                )
                new_alerts.append(alert)

    return new_alerts