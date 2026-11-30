"""Database setup commands for SecureBank."""
import click
from flask.cli import with_appcontext

from .extensions import db
from .models import RoleEnum
from .services.auth_service import AuthError, AuthService


@click.command("init-db")
@with_appcontext
def init_db():
    """Create missing tables in the configured database."""
    db.create_all()
    click.echo("Database tables are ready.")


@click.command("create-admin")
@click.option("--email", prompt=True)
@click.option("--full-name", prompt=True)
@click.option("--phone", prompt=True)
@click.password_option()
@with_appcontext
def create_admin(email, full_name, phone, password):
    """Create an administrator with the supplied credentials."""
    try:
        user = AuthService.register(email, full_name, phone, password, role=RoleEnum.ADMIN)
    except AuthError as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Administrator created: {user.email}")
