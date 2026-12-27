import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import init_db


def main():
    init_db()
    print("Database initialized successfully.")


if __name__ == "__main__":
    main()
