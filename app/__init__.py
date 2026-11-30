import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask, render_template
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from .config import DevelopmentConfig
from .extensions import db, migrate, login_manager, csrf, limiter


def create_app(config_object=DevelopmentConfig):
    """Application factory."""
    app = Flask(__name__)
    app.config.from_object(config_object)
    if not app.testing:
        _configure_database(app)
        if not app.config["SECRET_KEY"]:
            raise RuntimeError("Set SECRET_KEY before starting SecureBank.")

    # Init extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Import models so Alembic sees them
    with app.app_context():
        from .models import User, Account, Transaction, AuditLog  # noqa: F401

    from .cli import create_admin, init_db

    app.cli.add_command(init_db)
    app.cli.add_command(create_admin)

    # Register blueprints
    from .blueprints.auth import auth_bp
    from .blueprints.customer import customer_bp
    from .blueprints.admin import admin_bp
    from .blueprints.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(customer_bp, url_prefix="/customer")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    # Logging
    _configure_logging(app)

    return app


def _configure_database(app: Flask) -> None:
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    try:
        url = make_url(database_url)
    except ArgumentError:
        raise RuntimeError("Set DATABASE_URL to a hosted PostgreSQL or MySQL URL.") from None

    drivers = {"postgresql": "postgresql+psycopg2", "mysql": "mysql+pymysql"}
    if url.get_backend_name() not in drivers or not url.host:
        raise RuntimeError("Set DATABASE_URL to a hosted PostgreSQL or MySQL URL.")
    if url.drivername in drivers:
        url = url.set(drivername=drivers[url.drivername])
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}


def _configure_logging(app: Flask) -> None:
    if not app.debug:
        handler = RotatingFileHandler(
            app.config["LOG_FILE"],
            maxBytes=app.config["LOG_MAX_BYTES"],
            backupCount=app.config["LOG_BACKUP_COUNT"],
        )
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
        )
        handler.setFormatter(formatter)
        app.logger.addHandler(handler)
