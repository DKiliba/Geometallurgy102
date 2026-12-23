"""Generate DANALYTICA icon assets from PNG."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PNG = ASSETS / "danalytica_icon.png"
ICO = ASSETS / "danalytica.ico"

if not PNG.exists():
    raise SystemExit(f"Missing {PNG} — run logo generation first.")

img = Image.open(PNG).convert("RGBA")
sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
icons = [img.resize(s, Image.Resampling.LANCZOS) for s in sizes]
icons[0].save(ICO, format="ICO", sizes=[(i.width, i.height) for i in icons], append_images=icons[1:])
print(f"Created {ICO}")
