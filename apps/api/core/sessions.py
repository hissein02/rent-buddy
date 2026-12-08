from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken


def end_sessions(user) -> None:
    """Stop every refresh token of this user from being renewed.

    Access tokens already die on a password change (CHECK_REVOKE_TOKEN).
    """
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
