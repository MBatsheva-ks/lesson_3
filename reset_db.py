from sqlalchemy import text
from database import engine

TABLES = ["tasks", "projects", "users", "alembic_version"]

with engine.begin() as conn:
    # CASE כללי - לא תלוי בסדר הנכון של הטבלאות
    conn.execute(text("DROP TABLE IF EXISTS " + ", ".join(TABLES) + " CASCADE"))

print("הטבלאות נמחקו")