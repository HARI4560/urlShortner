
import secrets
import string

# Base-62 alphabet: digits + lowercase + uppercase
_ALPHABET = string.ascii_letters + string.digits  # 62 characters
_CODE_LENGTH = 6


def generate_short_code() -> str:
    """
    Generate a cryptographically secure, random 6-character short code.

    Returns:
        A string of length 6 drawn uniformly from [a-zA-Z0-9].

    Example::

        >>> code = generate_short_code()
        >>> len(code)
        6
    """
    return "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))
