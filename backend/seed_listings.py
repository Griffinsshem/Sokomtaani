"""Local development: add the sample listings under a demo account.

In production, set SEED_DEMO_LISTINGS_FOR=<your email> on the API service
instead (see app/demo_data.py), so listings use real contact details.
"""
import os
import secrets

from app.utils.script_guard import refuse_in_production

refuse_in_production("seed_listings.py")

from app import create_app  # noqa: E402
from app.demo_data import create_sample_listings  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Listing, User  # noqa: E402

app = create_app()

with app.app_context():
    owner = User.query.first()
    if owner is None:
        # Local-only demo seller; example.com and a clearly fake number.
        owner = User(name="Demo Farmer", email="demo@example.com", phone="+254700000000", location="Nairobi")
        owner.set_password(os.environ.get("DEMO_USER_PASSWORD") or secrets.token_urlsafe(16))
        db.session.add(owner)
        db.session.commit()
        print("Created local demo user demo@example.com")

    if Listing.query.first() is None:
        print(f"Added {create_sample_listings(owner)} sample listings under {owner.email}")
    else:
        print("Listings already exist; nothing to do.")
