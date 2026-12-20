"""Check the rental renderer without installing dependencies or scanning user files."""
import os
from pathlib import Path


def renderer_dir():
    override = os.environ.get("MV_RENTAL_DIR")
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            raise SystemExit("MV_RENTAL_DIR must be an absolute rental-video directory")
        return path.resolve()
    skill = Path(__file__).resolve().parent.parent
    if skill.parent.name == "skills" and skill.name == "mv-maker":
        return skill.parent.parent / "rental-video"
    return None


def check():
    root = renderer_dir()
    required = ("make.py", "listing-template.json", "SKILL.md", "scripts/area3d.py",
                "scripts/city3d.py", "area3d/template.html", "city3d/template.html")
    if not root or not all((root / name).is_file() for name in required):
        raise SystemExit("Planning only: rental renderer missing or incomplete. Use the full MV Maker "
                         "checkout or set MV_RENTAL_DIR to its absolute rental-video directory.")
    print(f"Rental sources: {root}")
    print("area3d: building and amenities | city3d: HCMC trip comparison | photo: images | tiles: icons")
    print("Dependencies and listing data have not been checked.")


if __name__ == "__main__":
    check()
