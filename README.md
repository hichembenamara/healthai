# HealthAI

HealthAI regroupe un journal alimentaire, le suivi de l’activité et du sommeil, un coach de posture et l’analyse de repas à partir d’une photo. Les espaces d’administration suivent les données et les imports.

## Architecture

Next.js et TypeScript côté interface. FastAPI, MariaDB et Alembic côté backend. Le backend transmet les photos à un second service FastAPI, qui utilise MongoDB. Les ETL Python importent les jeux de données dans MariaDB.

## Démarrage

Copier `.env.example` vers `.env`, puis lancer `docker compose up --build` à la racine. Ouvrir http://localhost:3000. L’API est disponible sur http://localhost:8000/api/docs.
Pour essayer la connexion locale, définir `DEMO_MODE=true` dans `.env` avant le démarrage. Utiliser `demo-utilisateur` et la valeur de `DEMO_USER_PASSWORD` dans ce fichier.

## Tests

Python 3.12. Dans `backend/`, installer `requirements.txt`. Dans `ai-service/` et `healthai_etl/`, installer `requirements-dev.txt`. Lancer `python -m pytest -q` dans chacun des trois dossiers.
Node.js 22. Dans `frontend/`, lancer `npm ci`, `npm test` et `npm run build`.

Sur la pile Docker testée, l’API accepte la connexion fictive, puis la récupération du profil renvoie HTTP 500. Le parcours complet a été vérifié avec SQLite.
Les imports ETL nécessitent des jeux de données fournis séparément. L’analyse réelle des photos dépend d’un fournisseur de vision configuré. Les estimations et suggestions servent au suivi du bien-être dans un cadre pédagogique.

## Équipe

Projet de formation réalisé en groupe avec `stifounakima`, `mruss` et `aaljene`.

## Ma contribution

J’ai corrigé le backend et l’authentification, ajouté les migrations Alembic, mis les services en conteneurs avec Docker Compose et intégré le service IA en faisant passer les photos par le backend et en raccordant l’écran d’analyse de repas. J’ai aussi corrigé et testé les ETL, dont les modules d’origine sont d’`aaljene`. J’ai utilisé des assistants de code.
