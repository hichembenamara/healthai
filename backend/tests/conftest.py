import os
import secrets

# Les tests utilisent une clé éphémère si aucune clé de test n’est fournie.
os.environ.setdefault("JWT_SECRET_KEY", secrets.token_hex(32))
