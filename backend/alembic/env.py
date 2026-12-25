from __future__ import annotations

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Importer Base puis les modèles : importer app.db.models peuple Base.metadata.
from app.core.config import get_settings
from app.db.base import Base
import app.db.models  # noqa: F401  (effet de bord : enregistre toutes les tables)

config = context.config

# Logging Alembic (si un fichier de config est fourni).
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Métadonnées cibles pour l'autogénération des futures migrations.
target_metadata = Base.metadata

# URL injectée depuis les settings (mysql+pymysql, charset utf8mb4).
config.set_main_option("sqlalchemy.url", get_settings().sqlalchemy_database_url)


def run_migrations_offline() -> None:
    """Migrations en mode offline (génère du SQL sans connexion live)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Migrations en mode online.

    Si une connexion partagée est fournie via config.attributes['connection']
    (upgrade programmatique depuis main.py), on la réutilise ; sinon on crée
    un engine depuis l'URL configurée.
    """
    connectable = config.attributes.get("connection", None)

    if connectable is not None:
        context.configure(connection=connectable, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
        return

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
