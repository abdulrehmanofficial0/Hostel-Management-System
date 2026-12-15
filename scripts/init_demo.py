"""Create tables and seed demo data if needed (for hosted demo deploys)."""
import app.models  # noqa: F401
from app.core.database import engine
from app.models.base import Base
from scripts.seed_demo_data import seed_all_demo_data

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    seed_all_demo_data()
    print("Database ready.")
