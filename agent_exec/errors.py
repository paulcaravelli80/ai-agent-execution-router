class TransientError(Exception):
    """429, 5xx or a network failure. Safe to retry."""


class PermanentError(Exception):
    """4xx other than 429. Retrying will not help."""
