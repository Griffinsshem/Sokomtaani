"""Sample listings for a fresh database.

Seeded on start-up when SEED_DEMO_LISTINGS_FOR is set to the email of an
existing account: the listings are created under that account, so buyers
who press Call/WhatsApp reach the real owner, not an invented number.
Runs only when the listings table is empty, so it is safe to leave the
variable set across restarts (remove it once seeded).
"""
import os

SAMPLE_LISTINGS = [
    ("Organic Tomatoes", "Fresh organic tomatoes, harvested daily. Perfect for salads and cooking.", 250, "Fresh Vegetables"),
    ("Sweet Corn", "Sweet corn harvested this morning, perfect for grilling or boiling.", 120, "Fresh Vegetables"),
    ("Ripe Avocados", "Creamy Hass avocados, perfect for guacamole or sandwiches.", 300, "Fresh Fruits"),
    ("Fresh Milk", "Fresh dairy milk from grass-fed cows. Per litre.", 150, "Dairy Products"),
    ("Free-Range Eggs", "Organic free-range chicken eggs. Tray of 12.", 400, "Eggs"),
    ("Maize Grain", "High-quality maize grain for animal feed or human consumption. 1 kg bag.", 80, "Grains & Cereals"),
    ("Local Chicken", "Healthy free-range local (kienyeji) chicken.", 1200, "Livestock & Poultry"),
    ("Organic Honey", "Pure organic honey from local bees. 500 g jar.", 800, "Honey & Bee Products"),
    ("Sukuma Wiki", "Fresh kale (sukuma wiki) from the farm. Bunch of 10 leaves.", 50, "Fresh Vegetables"),
    ("Mangoes", "Sweet ripe mangoes from Eastern Kenya. Price per kg.", 200, "Fresh Fruits"),
]


def create_sample_listings(owner):
    """Create SAMPLE_LISTINGS under `owner`. Returns how many were added."""
    from app.extensions import db
    from app.models import Category, Listing

    categories = {c.name: c.id for c in Category.query.all()}
    added = 0
    for title, description, price, category in SAMPLE_LISTINGS:
        if category not in categories:
            continue
        db.session.add(Listing(
            title=title,
            description=description,
            price=price,
            category_id=categories[category],
            user_id=owner.id,
            location=owner.location,
            contact_email=owner.email,
            contact_phone=owner.phone,
        ))
        added += 1
    db.session.commit()
    return added


def seed_demo_listings_if_requested(app):
    email = os.environ.get("SEED_DEMO_LISTINGS_FOR", "").strip().lower()
    if not email:
        return

    from app.extensions import db
    from app.models import Listing, User

    owner = User.query.filter(db.func.lower(User.email) == email).first()
    if owner is None:
        app.logger.warning("demo_seed.skipped reason=owner_not_found (sign up with that email first)")
        return
    if Listing.query.first() is not None:
        app.logger.info("demo_seed.skipped reason=listings_exist")
        return

    added = create_sample_listings(owner)
    app.logger.warning("demo_seed.done listings=%d owner_id=%s", added, owner.id)
