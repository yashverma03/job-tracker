"""Settings for the Django-Q worker (`manage.py qcluster`)."""

from config.settings import *  # noqa: F403

# The cluster forks its processes, and Django's connection pool does not survive a fork.
DATABASES['default']['OPTIONS'] = {}  # noqa: F405
