import os
import django
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

try:
    from apps.presupuestal.infrastructure.models.rp_model import RP
    print("RP model imported successfully")
except Exception as e:
    print(f"Error importing RP model: {e}")
    import traceback
    traceback.print_exc()
