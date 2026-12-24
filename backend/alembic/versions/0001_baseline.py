"""baseline : schéma complet construit depuis les métadonnées ORM

Revision ID: 0001_baseline
Revises:
Create Date: 2026-06-25

Révision de base (down_revision = None). Aucune base live n'existe au moment
de la création de cette migration : on construit donc tout le schéma à partir
des métadonnées SQLAlchemy (Base.metadata.create_all) plutôt que par DDL manuel.

Les MIGRATIONS FUTURES doivent être générées avec :
    alembic revision --autogenerate -m "<description>"
(qui produira du DDL incrémental classique via op.create_table / op.add_column...).
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

# Importer Base puis les modèles peuple Base.metadata avec toutes les tables.
from app.db.base import Base
import app.db.models  # noqa: F401  (effet de bord : enregistre les tables)

# revision identifiers, used by Alembic.
revision: str = "0001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
