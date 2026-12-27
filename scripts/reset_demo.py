import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import Base, engine
from scripts.seed_demo import main as seed_main


def main():
    Base.metadata.drop_all(bind=engine)
    seed_main()
    print("Demo database reset complete.")


if __name__ == "__main__":
    main()
