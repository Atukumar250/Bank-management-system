"""Regenerate the offline dashboard pages from the Flask preview."""
from pathlib import Path
from shutil import copyfile

from preview import app

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dashboard-preview"
ASSETS = {
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css": "bootstrap.min.css",
    "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css": "bootstrap-icons.min.css",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js": "bootstrap.bundle.min.js",
    "https://cdn.jsdelivr.net/npm/chart.js@4.4.2/dist/chart.umd.min.js": "chart.umd.min.js",
    "/static/css/style.css": "style.css",
    "/static/js/main.js": "main.js",
    "/static/js/simulation.js": "simulation.js",
}
PAGES = {
    "/customer/dashboard": "index.html",
}


def export():
    for asset in ASSETS.values():
        if not (OUTPUT / "assets" / asset).is_file() and asset not in {"style.css", "main.js", "simulation.js"}:
            raise FileNotFoundError(f"Missing offline asset: {asset}")

    copyfile(ROOT / "app/static/css/style.css", OUTPUT / "assets/style.css")
    copyfile(ROOT / "app/static/js/main.js", OUTPUT / "assets/main.js")

    copyfile(ROOT / "app/static/js/simulation.js", OUTPUT / "assets/simulation.js")

    with app.test_client() as client:
        for route, filename in PAGES.items():
            response = client.get(route)
            if response.status_code != 200:
                raise RuntimeError(f"{route} returned HTTP {response.status_code}")
            html = response.get_data(as_text=True)
            for address, asset in ASSETS.items():
                html = html.replace(f'"{address}"', f'"assets/{asset}"')
            html = "\n".join(line.rstrip() for line in html.splitlines()) + "\n"
            (OUTPUT / filename).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    export()
