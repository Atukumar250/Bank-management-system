"""Flask application entry point."""
import os
from app import create_app
from app.config import config_map

config_name = os.getenv("FLASK_ENV", "development")
app = create_app(config_map.get(config_name, config_map["default"]))

if __name__ == "__main__":
    app.run(debug=True)
