from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOrUsernameBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()

        # The login form sends its email in Django's "username" field.
        if username and "@" in username:
            users = list(
                User._default_manager.filter(email__iexact=username)[:2]
            )

            # Avoid logging in ambiguously if the email is duplicated.
            if len(users) != 1:
                return None

            username = users[0].get_username()

        # Django checks the stored password hash here.
        return super().authenticate(
            request,
            username=username,
            password=password,
            **kwargs,
        )