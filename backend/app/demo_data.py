"""Sample listings for a fresh database.

Seeded on start-up when SEED_DEMO_LISTINGS_FOR is set to the email of an
existing account: the listings are created under that account, so buyers
who press Call/WhatsApp reach the real owner, not an invented number.
Runs only when the listings table is empty; if the sample listings already
exist, it only adds the sample photo to those that have none. Safe to leave
set across restarts (clear it once done).
"""
import os

PEXELS = "?auto=compress&cs=tinysrgb&w=800"

# (title, description, price KSh, category, image_url)
# Photos: Pixabay Content License / Pexels License / WordPress Photos (CC0),
# all free to use without attribution.
SAMPLE_LISTINGS = [
    ("Organic Tomatoes", "Fresh organic tomatoes, harvested daily. Perfect for salads and cooking.", 250, "Fresh Vegetables",
     "https://images.pexels.com/photos/5561311/pexels-photo-5561311.jpeg" + PEXELS),
    ("Sweet Corn", "Sweet corn harvested this morning, perfect for grilling or boiling.", 120, "Fresh Vegetables",
     "https://images.pexels.com/photos/872483/pexels-photo-872483.jpeg" + PEXELS),
    ("Ripe Avocados", "Creamy Hass avocados, perfect for guacamole or sandwiches.", 300, "Fresh Fruits",
     "https://cdn.pixabay.com/photo/2018/05/14/12/26/avocados-3399809_1280.jpg"),
    ("Fresh Milk", "Fresh dairy milk from grass-fed cows. Per litre.", 150, "Dairy Products",
     "https://cdn.pixabay.com/photo/2017/07/05/15/41/milk-2474993_1280.jpg"),
    ("Free-Range Eggs", "Organic free-range chicken eggs. Tray of 12.", 400, "Eggs",
     "https://cdn.pixabay.com/photo/2014/04/07/02/51/egg-318227_1280.jpg"),
    ("Maize Grain", "High-quality maize grain for animal feed or human consumption. 1 kg bag.", 80, "Grains & Cereals",
     "https://images.pexels.com/photos/3040708/pexels-photo-3040708.jpeg" + PEXELS),
    ("Local Chicken", "Healthy free-range local (kienyeji) chicken.", 1200, "Livestock & Poultry",
     "https://images.pexels.com/photos/101830/pexels-photo-101830.jpeg" + PEXELS),
    ("Organic Honey", "Pure organic honey from local bees. 500 g jar.", 800, "Honey & Bee Products",
     "https://cdn.pixabay.com/photo/2017/02/07/11/15/honey-2045580_1280.jpg"),
    ("Sukuma Wiki", "Fresh kale (sukuma wiki) from the farm. Bunch of 10 leaves.", 50, "Fresh Vegetables",
     "https://cdn.pixabay.com/photo/2021/02/02/21/44/kale-5975540_640.jpg"),
    ("Mangoes", "Sweet ripe mangoes from Eastern Kenya. Price per kg.", 200, "Fresh Fruits",
     "https://pd.w.org/2026/04/14069e3b8c4b2a856.34956770.jpg"),
]
SAMPLE_IMAGES = {title: image for title, _d, _p, _c, image in SAMPLE_LISTINGS}


def create_sample_listings(owner):
    """Create SAMPLE_LISTINGS under `owner`. Returns how many were added."""
    from app.extensions import db
    from app.models import Category, Listing

    categories = {c.name: c.id for c in Category.query.all()}
    added = 0
    for title, description, price, category, image_url in SAMPLE_LISTINGS:
        if category not in categories:
            continue
        db.session.add(Listing(
            title=title,
            description=description,
            price=price,
            category_id=categories[category],
            image_url=image_url,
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
        # Already seeded: only fill in photos on the owner's sample listings
        # that still have none (never overwrites a photo the owner set).
        filled = 0
        for listing in Listing.query.filter_by(user_id=owner.id).all():
            if not listing.image_url and listing.title in SAMPLE_IMAGES:
                listing.image_url = SAMPLE_IMAGES[listing.title]
                filled += 1
        if filled:
            db.session.commit()
            app.logger.warning("demo_seed.images_added count=%d owner_id=%s", filled, owner.id)
        else:
            app.logger.info("demo_seed.skipped reason=listings_exist")
        return

    added = create_sample_listings(owner)
    app.logger.warning("demo_seed.done listings=%d owner_id=%s", added, owner.id)
