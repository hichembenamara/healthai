from sqlalchemy.dialects.mysql.mariadb import MariaDBDialect

from app.db.models import CoachPostureSession


def test_coach_posture_user_foreign_key_matches_mariadb_parent_type():
    column = CoachPostureSession.__table__.c.utilisateur_id
    target = next(iter(column.foreign_keys)).column
    dialect = MariaDBDialect()

    assert column.type.compile(dialect=dialect) == target.type.compile(dialect=dialect)
