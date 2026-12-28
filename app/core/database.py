from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def _build_engine_kwargs(database_url: str) -> dict:
    kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_recycle"] = 1800
        kwargs["pool_size"] = 10
        kwargs["max_overflow"] = 20
    return kwargs


_db_url = settings.DATABASE_URL
if _db_url.startswith("postgres://"):
    _db_url = "postgresql://" + _db_url[len("postgres://"):]
engine = create_engine(_db_url, **_build_engine_kwargs(_db_url))

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


def ensure_runtime_schema() -> None:
    """Safely apply lightweight backward-compatible columns and signature menu items on existing dev databases."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "employees" in tables:
        cols = {c["name"] for c in inspector.get_columns("employees")}
        if "monthly_salary" not in cols:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE employees ADD COLUMN monthly_salary NUMERIC(12, 2) NOT NULL DEFAULT 0.00"
                    )
                )
    if "menu_items" in tables:
        cols = {c["name"] for c in inspector.get_columns("menu_items")}
        if "image_url" not in cols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE menu_items ADD COLUMN image_url VARCHAR(500)")
                )
    if "employees" in tables and "salary_payments" not in tables:
        from app.models.employee import SalaryPayment

        SalaryPayment.__table__.create(bind=engine, checkfirst=True)
    if {"hotels", "menu_categories", "menu_items"} <= tables:
        _sync_signature_menu_items()


def _sync_signature_menu_items() -> None:
    """Ensure signature dishes & dish images exist on seeded hotels without overwriting custom edits."""
    from decimal import Decimal
    from sqlalchemy import select
    from app.models.hotel import Hotel
    from app.models.restaurant import MenuCategory, MenuItem

    with SessionLocal() as db:
        hotel = db.scalar(select(Hotel).order_by(Hotel.id))
        if not hotel:
            return

        default_photos = {
            "Continental Breakfast Platter": "https://images.unsplash.com/photo-1533089860892-a7c6f0a88666?auto=format&fit=crop&w=800&q=80",
            "Avocado Poached Eggs": "https://images.unsplash.com/photo-1525351484163-7529414344d8?auto=format&fit=crop&w=800&q=80",
            "Grilled Herb Salmon": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?auto=format&fit=crop&w=800&q=80",
            "Club Sandwich & Fries": "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=800&q=80",
            "Fresh Orange Juice": "https://images.unsplash.com/photo-1613478223719-2ab802602423?auto=format&fit=crop&w=800&q=80",
            "Artisan Cappuccino": "https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=800&q=80",
        }
        for existing in db.scalars(select(MenuItem)).all():
            if not existing.image_url:
                if existing.name in default_photos:
                    existing.image_url = default_photos[existing.name]
                else:
                    lower_name = existing.name.lower()
                    if "pizza" in lower_name:
                        existing.image_url = "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=800&q=80"
                    elif "burger" in lower_name:
                        existing.image_url = "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80"
                    elif "mutton" in lower_name or "qorma" in lower_name:
                        existing.image_url = "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80"
                    elif "karahi" in lower_name:
                        existing.image_url = "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=800&q=80"
                    else:
                        existing.image_url = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80"

        cat_specs = [
            ("Desi & Pakistani Specials", 4),
            ("Fast Food & Grill", 5),
        ]
        cats_by_name = {
            c.name: c
            for c in db.scalars(
                select(MenuCategory).where(MenuCategory.hotel_id == hotel.id)
            ).all()
        }
        for c_name, sort_ord in cat_specs:
            if c_name not in cats_by_name:
                cat = MenuCategory(hotel_id=hotel.id, name=c_name, sort_order=sort_ord, is_active=True)
                db.add(cat)
                db.flush()
                cats_by_name[c_name] = cat

        existing_names = {m.name for m in db.scalars(select(MenuItem)).all()}
        signature_dishes = [
            (
                "Desi & Pakistani Specials",
                "Chicken Qorma",
                "Slow-cooked traditional chicken qorma in rich yogurt, caramelized onion & aromatic saffron gravy with naan.",
                Decimal("15.00"),
                "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "Desi & Pakistani Specials",
                "Chicken Karahi",
                "Wok-tossed chicken karahi simmered with fresh tomatoes, ginger juliennes, green chilies & crushed coriander.",
                Decimal("18.00"),
                "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "Desi & Pakistani Specials",
                "Mutton Karahi",
                "Tender bone-in mutton slow-seared in classic iron karahi with black pepper, garlic & fresh cilantro.",
                Decimal("26.00"),
                "https://images.unsplash.com/photo-1545247181-516773cae754?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "Desi & Pakistani Specials",
                "Mutton Qorma",
                "Royal slow-braised mutton qorma enriched with cardamom, roasted almonds & fragrant basmati pairing.",
                Decimal("24.00"),
                "https://images.unsplash.com/photo-1565557623262-b51c2513a641?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "Fast Food & Grill",
                "Special BBQ Chicken Pizza",
                "Wood-fired 12-inch artisan crust topped with smoky BBQ chicken, mozzarella, red onions & jalapeños.",
                Decimal("16.00"),
                "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "Fast Food & Grill",
                "Classic Smash Burger & Fries",
                "Juicy double-seared gourmet burger with aged cheddar, caramelized onions, house sauce & crispy fries.",
                Decimal("12.50"),
                "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80",
            ),
        ]
        for cat_name, name, desc, price, img_url in signature_dishes:
            if name not in existing_names:
                db.add(
                    MenuItem(
                        category_id=cats_by_name[cat_name].id,
                        name=name,
                        description=desc,
                        price=price,
                        is_available=True,
                        image_url=img_url,
                    )
                )
        db.commit()


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
