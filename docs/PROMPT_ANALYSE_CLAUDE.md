# Prompt d'analyse et d'optimisation — Projet GDP (Gestion des Présences RH)

## Contexte du projet

Tu analyses un tableau de bord RH de gestion des présences, développé en Python avec Streamlit.
Le projet est **fonctionnel et déployé en production**.
Toute la UI et la documentation sont en **français**.

### Structure des fichiers actifs
```
app.py          — Application Streamlit principale (~1 005 lignes, 6 pages)
db.py           — Couche d'accès SQLite (~309 lignes)
parser.py       — Parseur XLS/CSV (~350 lignes)
rapport_pdf.py  — Génération de rapports PDF ReportLab (~380 lignes)
schema.sql      — Schéma SQLite (~120 lignes)
requirements.txt
.streamlit/config.toml
docs/AUDIT.md   — Audit technique du 17 juin 2026 (lire en priorité)
docs/MANUEL_UTILISATEUR.md
legacy/         — 4 modules dépréciés (ne pas analyser)
```

### Stack technique
- **Python 3.11+**, Streamlit 1.58.0, Plotly 6.8.0
- **SQLite 3** (fichier local `presences_rh.db`)
- **pandas**, openpyxl, xlrd 1.2.0, ReportLab
- Pas de tests automatisés (couverture = 0 %)

---

## Ce que tu dois faire

### Étape 1 — Lire et comprendre
1. Lire `docs/AUDIT.md` en entier pour connaître les 3 problèmes encore ouverts.
2. Lire `schema.sql` pour comprendre le modèle de données.
3. Lire `db.py` puis `parser.py` puis `rapport_pdf.py` puis `app.py` dans cet ordre.

### Étape 2 — Analyse critique
Pour chaque fichier actif, évaluer :
- **Corrections de bugs** : erreurs silencieuses, cas limites non gérés, logique incorrecte
- **Performance** : requêtes N+1, chargements inutiles, recalculs répétés dans la session
- **Robustesse** : gestion d'erreurs manquante aux frontières (upload, parsing, DB)
- **Qualité du code** : fonctions trop longues (>50 lignes), duplication, nommage incohérent
- **Sécurité** : validation des fichiers uploadés, chemins, types MIME
- **UX Streamlit** : spinners manquants, messages d'erreur inexistants pour l'utilisateur final

### Étape 3 — Résoudre les 3 problèmes ouverts de l'audit
L'audit mentionne 3 problèmes non résolus. Les identifier dans `AUDIT.md` et les corriger directement dans le code.

### Étape 4 — Optimisations prioritaires à implémenter
Implémenter dans l'ordre de priorité :

#### A. Cache des requêtes DB (priorité haute)
- Utiliser `@st.cache_data(ttl=300)` sur les fonctions de `db.py` appelées à chaque rerender
- Identifier quelles fonctions dans `app.py` appellent la DB sans mise en cache

#### B. Validation des fichiers uploadés (priorité haute)
- Dans `parser.py` : vérifier l'extension ET le contenu MIME avant parsing
- Limiter la taille à 10 MB
- Retourner des messages d'erreur explicites (pas de stack traces brutes)

#### C. Gestion des erreurs utilisateur (priorité moyenne)
- Dans `app.py` : entourer tous les blocs critiques (import, génération PDF, export) avec `try/except` et afficher `st.error(...)` lisibles
- Remplacer les `print()` restants par `logging` dans tous les fichiers

#### D. Refactoring app.py (priorité moyenne)
- `app.py` fait 1 005 lignes dans un seul fichier. Découper en modules par page :
  - `pages/import.py`, `pages/dashboard.py`, `pages/retards.py`, etc.
  - Ou au minimum extraire les fonctions de rendu dans des fonctions nommées
- Identifier et éliminer le code dupliqué entre les pages

#### E. Tests unitaires minimaux (priorité basse)
- Créer `tests/test_parser.py` avec des cas de test pour `parse_xls()` et `parse_csv()`
- Créer `tests/test_db.py` avec une DB SQLite en mémoire (`:memory:`)
- Utiliser `pytest`

### Étape 5 — Nouvelles fonctionnalités à évaluer (suggérer, ne pas implémenter sans confirmation)
Donner une estimation effort/valeur (Faible/Moyen/Élevé) pour chaque idée :
1. **Authentification simple** — login par département (pour un déploiement multi-RH)
2. **Alertes automatiques** — email ou notification Streamlit si le taux de présence < seuil configurable
3. **Import automatisé** — watcher de dossier qui importe les nouveaux fichiers XLS déposés
4. **Comparaison inter-mois** — vue côte-à-côte de 2 mois sélectionnés
5. **Export Word** — rapport narratif `.docx` en plus du PDF (python-docx)
6. **Migration PostgreSQL** — pour dépasser la limite SQLite si >500 employés
7. **API REST** — exposer les données via FastAPI pour intégration externe

---

## Format de réponse attendu

### Section 1 — Bugs trouvés
Pour chaque bug : `fichier:ligne — description — correction proposée`

### Section 2 — Corrections des 3 problèmes ouverts de l'audit
Code corrigé avec explication.

### Section 3 — Code des optimisations A à D
Fournir le code complet modifié (ou les diffs clairs) pour chaque optimisation implémentée.

### Section 4 — Tests créés
Contenu complet des fichiers de test.

### Section 5 — Tableau des nouvelles fonctionnalités
| Fonctionnalité | Effort | Valeur métier | Recommandation |
|---|---|---|---|

### Section 6 — Résumé des changements
Liste bullet de tout ce qui a été modifié/créé/supprimé.

---

## Contraintes à respecter

- **Ne pas casser la compatibilité** avec les fichiers XLS existants (format pointeuse août 2025)
- **Ne pas changer le schéma SQL** sans prévoir une migration
- **Conserver le français** dans tous les textes UI et messages d'erreur
- **Ne pas ajouter de dépendances lourdes** sans justification (le projet doit rester déployable sur une machine sans Docker)
- **Signaler** toute ligne de code suspecte ou logique ambiguë dans `parser.py` (le parseur est le composant le plus fragile)