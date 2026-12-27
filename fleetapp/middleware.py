from django.contrib.auth import logout
from social_core.exceptions import AuthAlreadyAssociated
from social_django.middleware import SocialAuthExceptionMiddleware


class FleetSocialAuthExceptionMiddleware(SocialAuthExceptionMiddleware):
    def process_exception(self, request, exception):
        if isinstance(exception, AuthAlreadyAssociated):
            # Clear the conflicting local session before returning to login.
            logout(request)

        return super().process_exception(request, exception)