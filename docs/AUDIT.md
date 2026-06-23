# Audit technique — Projet RH Présences

> **Date :** 17 juin 2026  
> **Périmètre :** Analyse des présences — module autonome  
> **Fichiers audités :** `app.py`, `db.py`, `parser.py`, `rapport_pdf.py`, `schema.sql`  
> **Statut global : ✅ Fonctionnel — ✅ Corrections appliquées le 17/06/2026**

---

## Historique des corrections

| Date | Corrections appliquées |
|---|---|
| 17/06/2026 | Restriction accès réseau · Table config · Context managers SQLite · timeout · upsert_recap heures · HEURE_DEBUT supprimée · importlib.reload supprimé · requirements.txt créé |

---

## 1. Vue d'ensemble

| Composant | Fichier | Lignes | Rôle |
|---|---|---|---|
| Interface utilisateur | `app.py` | ~1 005 | Dashboard Streamlit 6 pages |
| Base de données | `db.py` | ~270 | Accès SQLite, toutes requêtes |
| Parseur fichiers | `parser.py` | 341 | Lecture XLS et CSV |
| Générateur PDF | `rapport_pdf.py` | 380 | Rapport mensuel ReportLab |
| Schéma données | `schema.sql` | ~120 | 6 tables (dont config), 2 vues |
| Dépendances | `requirements.txt` | 6 | Versions fixées |
| **TOTAL** | | **~2 120** | |

**Stack technique :** Python 3.11 · Streamlit 1.58 · Plotly 6.8 · SQLite · xlrd 1.2 · ReportLab 4.5 · pandas · openpyxl

---

## 2. Architecture

### Points forts
- **Séparation claire des responsabilités** : `parser.py` transforme, `db.py` persiste, `app.py` affiche. Chaque module peut évoluer indépendamment.
- **Schéma normalisé** : 6 tables bien structurées avec clés étrangères, contraintes UNIQUE et upsert idempotent — un même fichier peut être reimporté sans doublon.
- **Vues SQL** : `v_retards_mensuels` et `v_dashboard_mensuel` centralisent la logique d'agrégation et simplifient les requêtes applicatives.
- **Format agnostique** : le parseur retourne un dict standardisé quelle que soit la source (XLS ou CSV), `save_parsed_data()` ne connaît pas le format d'origine.

### Problèmes identifiés

#### ~~🔴 Critique — Heure de début codée en dur dans `parser.py`~~ ✅ CORRIGÉ
~~La constante `HEURE_DEBUT = (9, 30)` était figée dans le parseur.~~

**Correction appliquée :** La constante a été supprimée. La fonction `_get_debut_min()` lit désormais la valeur depuis la table `config` en base de données. `parser.py` et la page ⚙️ Paramètres partagent la même source de vérité.

#### ~~🔴 Critique — `importlib.reload()` sur chaque requête Streamlit~~ ✅ CORRIGÉ
~~`importlib.reload(db/ps/rpdf)` était appelé à chaque interaction utilisateur.~~

**Correction appliquée :** Les trois appels `importlib.reload()` ont été supprimés de `app.py`. Le serveur est désormais redémarré proprement via `taskkill` pour éviter les processus fantômes.

#### ~~🟡 Moyen — Connexions SQLite non gérées par context manager~~ ✅ CORRIGÉ
~~`conn.close()` n'était jamais appelé en cas d'exception.~~

**Correction appliquée :** Toutes les fonctions de `db.py` utilisent désormais `with get_conn() as conn:` — la fermeture est garantie même en cas d'erreur.

#### ~~🟡 Moyen — `get_conn()` ne configure pas le timeout~~ ✅ CORRIGÉ
~~Risque de `OperationalError: database is locked` en multi-onglets.~~

**Correction appliquée :** `sqlite3.connect(DB_PATH, timeout=10)` ajouté dans `get_conn()`.

#### ~~🟡 Moyen — `upsert_recap` n'inclut pas `heures_requises`/`heures_reelles` dans le DO UPDATE~~ ✅ CORRIGÉ
~~Un reimport ne mettait pas à jour ces deux colonnes si l'entrée existait déjà.~~

**Correction appliquée :** `heures_requises=excluded.heures_requises, heures_reelles=excluded.heures_reelles` ajoutés dans la clause `ON CONFLICT DO UPDATE`.

#### 🟡 Moyen — `recalculer_retards()` charge tous les pointages en mémoire
```python
# db.py — N UPDATE individuels
rows = conn.execute("SELECT id, heure_arrivee FROM presences WHERE ...").fetchall()
for row in rows:
    conn.execute("UPDATE presences SET retard_min=? WHERE id=?", ...)
```
Pour 10 000+ pointages, cela représente N requêtes UPDATE individuelles. Une seule requête SQL suffirait :
```sql
UPDATE presences SET retard_min = MAX(0,
    (CAST(SUBSTR(heure_arrivee,1,2) AS INT)*60 + CAST(SUBSTR(heure_arrivee,4,2) AS INT)) - ?
)
WHERE statut='present' AND heure_arrivee IS NOT NULL
  AND CAST(SUBSTR(heure_arrivee,1,2) AS INT) < 12
```

#### 🟢 Mineur — `import db` dans `save_parsed_data()`
```python
# parser.py ligne 308
def save_parsed_data(parsed: dict):
    import db   # import local dans la fonction
```
L'import local fonctionne mais est inhabituel. Un import en haut du fichier serait plus lisible.

#### 🟢 Mineur — `app.py` : calcul de tendance mensuelle dupliqué
Le bloc de calcul de la tendance mensuelle est répété dans la page Tableau de bord ET dans la page Évolution mensuelle. Ce code devrait être une fonction commune.

---

## 3. Qualité du code

| Critère | Note | Commentaire |
|---|---|---|
| Lisibilité | ✅ Bon | Nommage clair, sections bien délimitées par commentaires |
| Modularité | ✅ Bon | 4 modules avec rôles distincts |
| Gestion des erreurs | ⚠️ Partiel | `try/except` présent dans le parseur, absent dans `db.py` |
| Sécurité SQL | ✅ Bon | Requêtes paramétrées partout, pas d'injection possible |
| Idempotence imports | ✅ Bon | Upsert sur toutes les tables, reimport sans doublon |
| Tests automatisés | ❌ Absent | Aucun fichier de test |
| Logging | ❌ Absent | Pas de module `logging`, erreurs silencieuses en production |
| Documentation code | ⚠️ Partiel | Docstrings sur les fonctions principales uniquement |

---

## 4. Schéma de données

### Points forts
- Contraintes `UNIQUE` bien définies empêchent les doublons
- `PRAGMA foreign_keys = ON` activé : intégrité référentielle garantie
- Vues SQL réduisent la complexité applicative

### Problèmes identifiés

#### 🟡 Moyen — Données calculées stockées en double
Les colonnes `taux_presence`, `taux_absenteisme`, `moy_retard_min` dans `recaps_mensuels` sont des dérivées calculables depuis les autres colonnes. Elles pourraient être produites dans la vue pour éviter toute désynchronisation.

#### ~~🟢 Mineur — Pas de table de configuration~~ ✅ CORRIGÉ
~~Le paramètre `heure_debut` était perdu à chaque redémarrage (`st.session_state` éphémère).~~

**Correction appliquée :** Table `config` ajoutée dans `schema.sql` avec `INSERT OR IGNORE INTO config VALUES ('heure_debut','09:30')`. Fonctions `db.get_heure_debut()` et `db.set_heure_debut()` créées. La valeur est désormais persistante entre les redémarrages.

---

## 5. Parseur XLS

### Points forts
- Détection correcte des colonnes AM/PM avec gestion du cas ambigu (PM_in peut contenir une heure matin ou après-midi)
- Logique `pm_in_est_matin` documentée et correcte
- Upsert idempotent via `save_parsed_data()`

### Problèmes identifiés

#### 🟡 Moyen — Détection du département depuis Summary fragile
```python
# parser.py
dept = str(sh.cell_value(4, 2)).strip() if sh.nrows > 4 else "DEPT"
```
La ligne et colonne sont codées en dur (ligne 4, colonne 2). Si la structure du fichier XLS change, le département sera mal détecté silencieusement.

#### 🟡 Moyen — Aucune validation du nombre d'employés attendu
Si un fichier XLS est tronqué ou corrompu, le parseur continue sans avertissement et importe des données incomplètes.

#### 🟢 Mineur — `hm()` ne gère pas les formats avec secondes
```python
# hm("09:30:00") fonctionne (lit [0] et [1]) mais ce comportement n'est pas documenté
```

---

## 6. Sécurité

| Point | Statut | Détail |
|---|---|---|
| Injection SQL | ✅ Sécurisé | Requêtes paramétrées (`?`) partout |
| Validation entrées | ⚠️ Partiel | Validation HH:MM dans Paramètres, pas de limite taille fichier upload |
| Données sensibles | ✅ OK | Pas de mots de passe, données RH locales |
| Accès réseau | ✅ Corrigé | `address = "localhost"` dans `config.toml` — accès restreint à la machine locale |
| Fichiers uploadés | ⚠️ Partiel | Pas de vérification de la taille maximale |

#### ~~🔴 Critique — Pas d'authentification (exposition réseau)~~ ✅ PARTIELLEMENT CORRIGÉ
~~L'application était accessible à quiconque sur le réseau local.~~

**Correction appliquée :** `address = "localhost"` ajouté dans `.streamlit/config.toml` — l'application n'est plus accessible depuis d'autres machines du réseau.

**Reste à faire :** Ajouter une authentification par login/mot de passe (`streamlit-authenticator`) si plusieurs personnes partagent la même machine.

---

## 7. Performance

| Scénario | Évaluation |
|---|---|
| 1 département, 1 mois, ~25 employés | ✅ Rapide |
| 5 départements, 12 mois, ~150 employés | ⚠️ Acceptable |
| 20+ départements, 36 mois, 500+ employés | ❌ Non testé — risque de lenteur |

### Goulots potentiels
- **Page Évolution mensuelle** : boucle Python sur toutes les périodes (N requêtes SQL au lieu d'une jointure)
- **Page Tableau de bord** : calcul tendance recharge toutes les périodes à chaque interaction
- **`recalculer_retards()`** : N UPDATE individuels au lieu d'un UPDATE en masse *(non corrigé)*

---

## 8. Maintenabilité

### Ce qui est bien fait
- Les 6 pages sont des blocs `elif` indépendants, faciles à modifier sans impacter les autres
- Les helpers `df_to_csv_bytes()`, `df_to_excel_bytes()`, `download_buttons()` évitent la répétition
- Le schéma SQL est dans un fichier séparé (`schema.sql`), versionnable et lisible

### Ce qui manque
- **Aucun test** : une modification du parseur ou de `db.py` peut introduire une régression invisible
- **Pas de `.gitignore`** : la base de données (`presences_rh.db`) et les fichiers temporaires seraient committés dans un dépôt Git

---

## 9. Récapitulatif des problèmes par priorité

| # | Sévérité | Fichier | Problème | Statut |
|---|---|---|---|---|
| 1 | 🔴 Critique | `app.py` / `config.toml` | Exposition réseau — données RH accessibles | ✅ Corrigé |
| 2 | 🔴 Critique | `parser.py` | `HEURE_DEBUT` codée en dur, désynchronisée | ✅ Corrigé |
| 3 | 🔴 Critique | `app.py` | `importlib.reload()` à chaque run Streamlit | ✅ Corrigé |
| 4 | 🟡 Moyen | `db.py` | Connexions sans context manager | ✅ Corrigé |
| 5 | 🟡 Moyen | `db.py` | Pas de `timeout` SQLite | ✅ Corrigé |
| 6 | 🟡 Moyen | `db.py` | `upsert_recap` manquait heures dans DO UPDATE | ✅ Corrigé |
| 7 | 🟡 Moyen | `schema.sql` | Pas de table `config` — `heure_debut` éphémère | ✅ Corrigé |
| 8 | 🟢 Mineur | Projet | Pas de `requirements.txt` | ✅ Corrigé |
| 9 | 🟡 Moyen | `db.py` | `recalculer_retards()` : N UPDATE au lieu d'un seul | ⏳ En attente |
| 10 | 🟡 Moyen | `parser.py` | Détection département fragile (position codée en dur) | ⏳ En attente |
| 11 | 🟢 Mineur | `app.py` | Code tendance mensuelle dupliqué | ⏳ En attente |
| 12 | 🟢 Mineur | Projet | Aucun test automatisé | ⏳ En attente |

---

## 10. Recommandations restantes

### Moyen terme (qualité)

1. **Optimiser `recalculer_retards()`** — remplacer la boucle Python par un seul UPDATE SQL :
   ```sql
   UPDATE presences SET retard_min = MAX(0,
       (CAST(SUBSTR(heure_arrivee,1,2) AS INT)*60 +
        CAST(SUBSTR(heure_arrivee,4,2) AS INT)) - ?
   )
   WHERE statut='present' AND heure_arrivee IS NOT NULL
     AND CAST(SUBSTR(heure_arrivee,1,2) AS INT) < 12
   ```

2. **Robustifier la détection du département** dans `parser.py` — scanner plusieurs cellules candidates plutôt qu'une position fixe.

3. **Factoriser le calcul de tendance mensuelle** en une fonction commune appelée par le Tableau de bord et la page Évolution.

### Long terme (robustesse)

1. **Écrire des tests** sur `parser.py` (cas nominal, absence, PM_in ambigu, fichier tronqué)
2. **Ajouter un module `logging`** pour tracer les imports et erreurs en production
3. **Ajouter une authentification** via `streamlit-authenticator` si la machine est partagée

---

*Audit initial : 17 juin 2026 · Corrections appliquées : 17 juin 2026*
