class PostFailed(Exception):
    """Definitely not sent."""


class PostUncertain(Exception):
    """May have been sent."""


class Fatal(Exception):
    """Fix the settings first."""
