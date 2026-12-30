# PartsXport — Auto Parts Import/Export & Inventory Management

A Django web application for managing automotive parts inventory, cross-border shipments, and demand forecasting across multiple stores and suppliers.

## Features
- Role-based accounts: Admin, Supplier, Store Manager (role is assigned by an admin, not self-selected at registration)
- Parts catalog with vehicle compatibility and category search
- Shipment creation and tracking (pending → in transit → delivered), with
  suppliers restricted to viewing/downloading only their own shipments
- Per-store inventory with automated low-stock reorder alerts
- ML-based 12-month demand forecasting — per-product linear regression on
  historical monthly demand plus a trend term to capture growth/decline
  across years
- Simple association-rule "frequently reordered together" recommendations
- CSV/PDF reporting: inventory snapshot, shipments, low-stock alerts, shipment invoices (inventory-wide reports restricted to Admin / Store Manager roles)

## Tech Stack
- Django 6.1
- SQLite (default; swap via `DATABASES` for production)
- pandas, scikit-learn (demand forecasting)
- reportlab (PDF invoice generation)
- python-dotenv (environment variable management)
- Bootstrap 5 (UI)

## Setup

```bash
git clone https://github.com/<your-username>/partsxport-inventory-management.git
cd partsxport-inventory-management
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root (same folder as `manage.py`):
DJANGO_SECRET_KEY=your-own-generated-secret-key
DJANGO_DEBUG=True

Generate a secret key with:
```bash
python manage.py shell -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Then:
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

### Seeding demo data (optional)
```bash
python manage.py seed
```

### Training the forecasting model
```bash
python manage.py shell < ml/train.py        # Linux/Mac
# or on Windows PowerShell:
Get-Content ml/train.py | python manage.py shell
```

## Project Structure
- `accounts/` — custom user model, auth, role-based access
- `parts/` — parts catalog, categories, vehicles
- `shipments/` — shipment creation and tracking
- `stores/` — stores, inventory, reorder alerts
- `reports/` — CSV/PDF export endpoints
- `ml/` — demand forecasting and recommendation logic

## Known limitations
- Recommendation rules use a simplified co-occurrence/confidence approach
  rather than full support/lift association-rule mining.
- Demand forecasting is a per-product linear model with a trend term, not a
  full time-series model (e.g. ARIMA/Prophet).

## License
MIT (or your choice)