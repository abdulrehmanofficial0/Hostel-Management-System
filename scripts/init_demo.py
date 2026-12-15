"""Create tables and seed demo data only on a fresh database.

On a persistent database (e.g. Neon Postgres) existing data is preserved:
seeding is skipped when users already exist, so redeploys never wipe or
duplicate data.
"""
from sqlalchemy import select

import app.models  # noqa: F401
from app.core.database import SessionLocal, engine
from app.models.base import Base
from app.models.user import User
from scripts.seed_demo_data import seed_all_demo_data

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        has_users = db.scalar(select(User.id).limit(1)) is not None
    finally:
        db.close()
    if has_users:
        print("Existing database found - data preserved, seeding skipped.")
    else:
        seed_all_demo_data()
        print("Fresh database seeded with demo data.")
    print("Database ready.")
