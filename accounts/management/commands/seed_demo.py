import os

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from rest_framework.authtoken.models import Token

from accounts.models import User
from warehouse.demo import seed_warehouse


class Command(BaseCommand):
    help = "Prepare demo accounts from EVAL_* environment variables and initialize inventory."

    def handle(self, *args, **options):
        credentials = {}
        missing = []
        for role in User.Role:
            username_var = f"EVAL_{role.upper()}_USERNAME"
            password_var = f"EVAL_{role.upper()}_PASSWORD"
            username = os.environ.get(username_var, "")
            password = os.environ.get(password_var, "")
            missing.extend(name for name, value in ((username_var, username), (password_var, password)) if not value.strip())
            credentials[role] = (User.normalize_username(username), password)

        if missing:
            raise CommandError("Missing environment variables: " + ", ".join(missing))
        if len({name.casefold() for name, _ in credentials.values()}) != len(credentials):
            raise CommandError("Demo usernames must be distinct.")

        with transaction.atomic():
            for role, (username, password) in credentials.items():
                user = User.objects.filter(demo_role=role).first()
                collision = User.objects.filter(username__iexact=username)
                if user:
                    collision = collision.exclude(pk=user.pk)
                if collision.exists():
                    raise CommandError(f"The {role} demo username conflicts with an existing account.")

                if user is None:
                    user = User(demo_role=role)
                had_access = user.is_active
                password_changed = not user.check_password(password)
                user.username = username
                user.role = role
                user.is_active = True
                if password_changed:
                    user.set_password(password)
                try:
                    user.full_clean()
                except ValidationError as exc:
                    raise CommandError(f"Invalid {role} demo account fields: {', '.join(exc.message_dict)}") from None
                user.save()
                if password_changed or not had_access:
                    Token.objects.filter(user=user).delete()

            seed_warehouse()

        self.stdout.write(self.style.SUCCESS("Demo accounts and warehouse are ready."))
