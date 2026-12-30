# ml/train.py
# Run with: python manage.py shell < ml/train.py

import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partsxport.settings')
django.setup()

from ml.predictor import train_model
from ml.recommender import build_rules

print("Training demand model...")
train_model()

print("Building recommendation rules...")
build_rules()

print("Done! Models saved to data/")