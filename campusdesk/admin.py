"""Interactive, local CLI operations for administrative accounts."""

import click
from flask import current_app
from sqlalchemy import select

from campusdesk.extensions import db
from campusdesk.models import User


def register_admin_commands(app):
    @app.cli.command("create-admin")
    @click.argument("email")
    def create_admin(email):
        """Create a new administrator; the password is entered interactively."""
        normalized = email.strip().casefold()
        if not normalized or len(normalized) > 320 or "@" not in normalized:
            raise click.ClickException("Enter a valid email address.")
        if db.session.scalar(select(User.id).where(User.email == normalized)):
            raise click.ClickException("That account already exists. Use promote-admin if promotion is intended.")
        password = click.prompt("New password (12+ characters)", hide_input=True, confirmation_prompt=True)
        if len(password) < 12 or len(password) > 256:
            raise click.ClickException("Password must be between 12 and 256 characters.")
        user = User(email=normalized, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrator created for {normalized}.")

    @app.cli.command("promote-admin")
    @click.argument("email")
    def promote_admin(email):
        """Promote an existing account after an explicit interactive confirmation."""
        normalized = email.strip().casefold()
        user = db.session.scalar(select(User).where(User.email == normalized))
        if user is None:
            raise click.ClickException("No account with that email exists.")
        if user.is_admin:
            click.echo("That account is already an administrator.")
            return
        if not click.confirm(f"Promote {normalized} to administrator?", default=False):
            click.echo("No changes made.")
            return
        user.is_admin = True
        db.session.commit()
        click.echo(f"Administrator role granted to {normalized}.")
