"""Schema v1 is created idempotently by Database; user_version tracks upgrades."""
SCHEMA_VERSION = 1


def migrate(path):
    from storage.database import Database
    return Database(path)
