from app import app
from models import db


with app.app_context():
    inspector = db.inspect(db.engine)

    tables = inspector.get_table_names()

    print("\nLIBVIA NEXUS DATABASE STRUCTURE")
    print("=" * 50)

    for table in tables:
        print(f"\nTABLE: {table}")
        print("-" * 50)

        columns = inspector.get_columns(table)

        for column in columns:
            print(
                f"  {column['name']} "
                f"| {column['type']} "
                f"| nullable={column['nullable']}"
            )