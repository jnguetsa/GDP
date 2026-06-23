# Guide de Formation — Tableau de bord RH Présences

> **À qui s'adresse ce guide ?** Tout collaborateur RH qui utilise l'application pour la première fois ou qui souhaite consolider sa maîtrise de l'outil.
>
> **Durée estimée de la formation :** 2 à 3 heures (lecture + exercices pratiques)
>
> **Pré-requis :** Savoir naviguer dans un navigateur web. Aucune compétence technique requise.

---

## Table des matières

1. [Comprendre l'application en 5 minutes](#1-comprendre-lapplication-en-5-minutes)
2. [Démarrer l'application](#2-démarrer-lapplication)
3. [Prendre en main l'interface](#3-prendre-en-main-linterface)
4. [Module 1 — Importer les fichiers de pointage](#module-1--importer-les-fichiers-de-pointage)
5. [Module 2 — Lire le Tableau de bord](#module-2--lire-le-tableau-de-bord)
6. [Module 3 — Analyser les retards](#module-3--analyser-les-retards)
7. [Module 4 — Qualifier les absences](#module-4--qualifier-les-absences)
8. [Module 5 — Consulter la fiche d'un employé](#module-5--consulter-la-fiche-dun-employé)
9. [Module 6 — Suivre l'évolution mensuelle](#module-6--suivre-lévolution-mensuelle)
10. [Module 7 — Paramétrer l'application](#module-7--paramétrer-lapplication)
11. [Exporter et partager les rapports](#exporter-et-partager-les-rapports)
12. [Procédure mensuelle pas à pas](#procédure-mensuelle-pas-à-pas)
13. [Résolution des problèmes courants](#résolution-des-problèmes-courants)
14. [Glossaire](#glossaire)

---

## 1. Comprendre l'application en 5 minutes

### Ce que fait l'application

Le tableau de bord **RH Présences** est votre outil central pour le suivi mensuel des présences du personnel. En important les fichiers issus de la pointeuse ou d'un tableur, vous obtenez automatiquement :

- Les **taux de présence et d'absentéisme** de chaque employé
- Le **détail des retards** (qui, quand, combien de minutes)
- Des **alertes visuelles** sur les situations à risque
- Des **rapports PDF** prêts à être transmis à la direction

### Ce que l'application ne fait PAS

| Hors périmètre | Outil concerné |
|---|---|
| Calcul des salaires | Module Paie |
| Gestion des demandes de congés | Module Congés |
| Planification des équipes | Module Planning |
| Dossiers disciplinaires | GED / Dossier RH |

> **Bon à savoir :** L'application ne modifie jamais vos fichiers sources. Elle lit les données et les stocke dans sa propre base. Vous pouvez réimporter un fichier corrigé à tout moment.

### Les 6 pages de l'application

```
📥 Import fichiers     → Charger les données chaque mois
🏠 Tableau de bord     → Vue synthétique du mois
⏰ Récap retards       → Analyse spécifique des retards
📋 Saisie absences     → Qualifier chaque absence (CP, maladie…)
👤 Fiche employé       → Historique individuel
📈 Évolution mensuelle → Tendances sur plusieurs mois
⚙️ Paramètres         → Configuration
```

---

## 2. Démarrer l'application

L'application est installée et lancée par votre service informatique. Une fois démarrée, ouvrez votre navigateur habituel (Chrome, Firefox, Edge) et saisissez l'adresse fournie par votre SI, généralement :

```
http://localhost:8501
```

> Si la page affiche une erreur ou ne se charge pas, contactez votre administrateur informatique. Ne tentez pas de relancer l'application vous-même.

### Premier écran

Lors du tout premier lancement, l'application est vide. La barre latérale indique **"Aucune donnée importée pour l'instant"**. C'est normal — commencez par le Module 1 (Import).

---

## 3. Prendre en main l'interface

### La barre latérale (colonne de gauche)

Elle est présente sur toutes les pages. C'est depuis ici que vous :
- **Changez de page** en cliquant sur un des 6 boutons de navigation
- **Sélectionnez le mois** à analyser dans le menu "Période"
- **Filtrez par département** dans le menu "Département"

```
┌─────────────────────────┐
│  📊 RH Présences        │
│                         │
│  Navigation             │
│  ○ 📥 Import fichiers   │
│  ● 🏠 Tableau de bord   │  ← page active
│  ○ ⏰ Récap retards     │
│  ○ 📋 Saisie absences   │
│  ○ 👤 Fiche employé     │
│  ○ 📈 Évolution mensuelle│
│  ○ ⚙️ Paramètres        │
│  ─────────────────────  │
│  Période : [Juin 2025 ▼]│
│  Département : [Tous  ▼]│
└─────────────────────────┘
```

### La zone principale (centre)

C'est là que s'affiche le contenu de la page sélectionnée : indicateurs, graphiques, tableaux.

### Les filtres sont globaux

Quand vous changez le mois ou le département dans la barre latérale, **toutes les pages sont mises à jour**. Vous n'avez pas besoin de resélectionner à chaque fois.

### Les codes couleur récurrents

| Couleur | Signification |
|---|---|
| Vert `#375623` | Bon niveau — objectif atteint |
| Orange | Niveau intermédiaire — à surveiller |
| Rouge | Niveau critique — action requise |
| Bleu | Données neutres / informatives |

---

## Module 1 — Importer les fichiers de pointage

### Objectif

Charger dans l'application les fichiers fournis par votre système de pointage, pour chaque département et chaque mois.

### Quand réaliser cette étape ?

Au **début de chaque mois**, dès réception des fichiers du mois précédent.

### Étape par étape

**1. Accédez à la page Import**

Cliquez sur **📥 Import fichiers** dans la barre latérale.

**2. Identifiez le type de vos fichiers**

| Votre fichier vient de… | Format attendu | Département détecté ? |
|---|---|---|
| Pointeuse Anviz / ZKTeco | `.xls` | Automatiquement ✅ |
| Export Excel manuel | `.xlsx` | Automatiquement ✅ |
| Export CSV d'un autre logiciel | `.csv` | À saisir manuellement |

**3a. Importer un fichier XLS (pointeuse) — le plus courant**

1. Faites glisser votre fichier dans la zone prévue, ou cliquez dessus pour parcourir vos dossiers
2. Vous pouvez sélectionner **plusieurs fichiers d'un coup** (un par département)
3. Vérifiez que vos fichiers apparaissent listés sous la zone
4. Cliquez sur le bouton **🚀 Importer**
5. Attendez les messages de confirmation

Un import réussi affiche :
```
✅ fondation_aout2025.XLS : Août 2025 — DEPT1 — 24 employés importés
```

Un import échoué affiche :
```
❌ fichier.xls : [description de l'erreur]
```

**3b. Importer un fichier CSV — uniquement si votre fichier est en CSV**

Avant de cliquer Importer, remplissez obligatoirement les champs en haut à gauche :

| Champ | Exemple | Pourquoi ? |
|---|---|---|
| Code département | `COMPTA` | Le CSV ne contient pas cette info |
| Nom département | `Comptabilité` | Affiché dans les rapports |
| Année | `2025` | Pour classer les données dans le temps |
| Mois | `Août` | Idem |

Puis faites glisser le fichier CSV et cliquez **🚀 Importer**.

**4. Vérifiez l'historique**

En bas de la page, le tableau **Historique des imports** liste tous vos imports réalisés avec leur date. Contrôlez que votre import apparaît bien.

### Points importants

> **Réimport :** Si vous recevez une version corrigée d'un fichier déjà importé, réimportez-la simplement. L'application **remplace** les données existantes sans créer de doublon.

> **Backup automatique :** À chaque import, l'application crée automatiquement une sauvegarde de la base. En cas de problème, votre responsable technique peut la restaurer.

> **Plusieurs départements :** Vous pouvez glisser les fichiers de tous vos départements en une seule fois. L'application les traitera l'un après l'autre.

### Exercice pratique — Module 1

1. Téléchargez un fichier XLS de test fourni par votre responsable
2. Allez sur la page Import
3. Importez le fichier
4. Vérifiez le message de confirmation
5. Vérifiez que le mois apparaît dans le menu "Période" de la barre latérale

---

## Module 2 — Lire le Tableau de bord

### Objectif

Obtenir une vue d'ensemble de la situation du mois en cours et identifier rapidement les points d'attention.

### Accès

Cliquez sur **🏠 Tableau de bord** dans la barre latérale. Sélectionnez le mois souhaité en haut.

### Les 5 indicateurs clés

En haut de page, 5 chiffres résument la situation du mois :

```
┌──────────┬──────────────┬───────────────┬─────────────────┬──────────────────┐
│ 👥 24    │ ✅ 78.3%     │ ❌ 21.7%      │ 🔴 1            │ ⏱️ 340 min       │
│ Employés │ Taux présence│ Taux absentéisme│ Absents/mois  │ Total retards    │
└──────────┴──────────────┴───────────────┴─────────────────┴──────────────────┘
```

| Indicateur | Ce qu'il mesure | Signal d'alerte |
|---|---|---|
| Employés | Nombre analysé ce mois | — |
| Taux présence | Moyenne de tous les employés | < 70 % |
| Taux absentéisme | Complément du taux de présence | > 15 % |
| Absents tout le mois | Employés à 0 jour de présence | > 0 |
| Total retards | Cumul de toutes les minutes | À apprécier selon l'effectif |

### Le graphique en barres horizontales

Chaque barre représente un employé. Les barres sont triées du **moins présent** (en haut) au **plus présent** (en bas).

**Comment lire ce graphique :**

```
Ibrahim FALL      ███░░░░░░░░░░░░░░░░░░  23%  ← situation critique
Marie DUPONT      ████████░░░░░░░░░░░░░  52%  ← à surveiller
Jean MARTIN       █████████████████░░░░  82%  ← satisfaisant
                  │                    │
                  0%    40%   70%      100%
                              ↑
                         objectif 70%
```

**Codes couleur des barres :**
- Barre **rouge** : taux < 40 % — situation critique, action RH requise
- Barre **orange** : taux entre 40 % et 70 % — à surveiller
- Barre **verte** : taux ≥ 70 % — objectif atteint

### Le graphique camembert

Il montre combien d'employés sont dans chaque catégorie. Utilisez-le pour avoir une photo de la répartition :
- "70% de mon effectif est assidu" = bonne situation
- "30% est en situation critique" = alerte à remonter

### La section "Répartition des types d'absence"

Ce graphique en anneau apparaît seulement si vous avez qualifié des absences (voir Module 4). Il montre la part de chaque type : congés payés, maladie, injustifiée, etc.

> **Absences "Non qualifiées"** : si le chiffre "Non qualifiées" est élevé, c'est un rappel de remplir la page **📋 Saisie absences**.

### La comparaison par département

Si plusieurs départements sont importés, un graphique à barres groupées compare :
- Barre bleue = taux de présence du département
- Barre rouge = taux d'absentéisme du département

La ligne verte à 70 % est l'objectif commun.

### La tendance mensuelle

Si des données existent sur plusieurs mois, une section "Tendance mensuelle" apparaît avec :
- Les **flèches de tendance** : ↑ vert = amélioration, ↑ rouge = dégradation
- Un graphique barres groupées mois par mois
- Un tableau récapitulatif coloré

### Le tableau "Données complètes"

Tous les employés avec leurs chiffres. Les colonnes `% Présence` et `% Absence` sont colorées automatiquement (rouge = bas, vert = bon). Vous pouvez trier par colonne en cliquant sur l'en-tête.

### Exercice pratique — Module 2

Après avoir importé des données :
1. Identifiez l'employé avec le taux de présence le plus bas
2. Combien d'employés sont en dessous de 40 % ?
3. Le taux moyen de l'entreprise est-il au-dessus ou en dessous de l'objectif ?
4. Téléchargez le rapport PDF et vérifiez qu'il correspond aux données affichées

---

## Module 3 — Analyser les retards

### Objectif

Identifier les employés qui arrivent régulièrement en retard et quantifier l'impact en minutes.

### Accès

Cliquez sur **⏰ Récap retards**. L'heure de début officielle est rappelée en haut de page (ex : `09:30`).

> Un retard est calculé par rapport à cette heure. Pour la modifier, rendez-vous dans ⚙️ Paramètres.

### Les 4 indicateurs

| Indicateur | Utilisation RH |
|---|---|
| Employés analysés | Vérifie que tout le périmètre est bien couvert |
| Avec retards | Combien sont concernés ce mois |
| Total minutes retard | Mesure de l'impact global |
| Moy. retard/employé | Indicateur de tendance (inclut les employés sans retard) |

### Le graphique "Top retardataires"

Barres horizontales classées par **cumul de minutes**. Les couleurs correspondent aux départements. Survolez une barre pour voir le détail.

> Ce graphique s'arrête aux 20 premiers. Tous les autres figurent dans le tableau en dessous.

### Le tableau récapitulatif

Il contient **tous** les employés, même ceux sans retard. Le code couleur vous aide à prioriser :

| Fond | Condition | Action recommandée |
|---|---|---|
| Rouge | ≥ 5 retards dans le mois | Entretien de recadrage à envisager |
| Jaune | 2 à 4 retards | À surveiller, rappel oral |
| Blanc | 0 ou 1 retard | Situation normale |

Les colonnes disponibles :
- **Nb retards** : nombre d'occurrences dans le mois
- **Total (min)** : cumul de toutes les minutes
- **Moy (min)** : durée moyenne par retard
- **Max (min)** : retard le plus long du mois

### Le détail des pointages

En bas de page, un second tableau liste **chaque journée** avec un retard :

```
Dept  | Nom          | Matricule | Jour       | Arrivée | Retard
------|--------------|-----------|------------|---------|-------
DEPT1 | Ibrahim FALL | DEPT1-003 | 03 Tu      | 09:52   | 22 min
DEPT1 | Ibrahim FALL | DEPT1-003 | 11 We      | 10:15   | 45 min
```

La colonne "Retard (min)" est colorée en dégradé rouge : plus c'est foncé, plus le retard est important.

### Cas d'usage RH

**Préparer un avertissement :** Exportez le tableau en Excel, filtrez sur l'employé concerné, et joignez le fichier au dossier disciplinaire.

**Analyser un département :** Sélectionnez le département dans la barre latérale — tous les chiffres se mettent à jour pour ce seul périmètre.

### Exercice pratique — Module 3

1. Qui est le plus grand retardataire du mois en minutes cumulées ?
2. Combien d'employés ont eu 3 retards ou plus ?
3. Exportez le tableau en Excel et filtrez les employés avec fond rouge

---

## Module 4 — Qualifier les absences

### Objectif

Indiquer la **raison de chaque absence** : congé payé, arrêt maladie, absence injustifiée, RTT, mission, autre. Cette qualification permet des statistiques précises et des rapports fiables.

### Accès

Cliquez sur **📋 Saisie absences**.

### Pourquoi qualifier les absences ?

À l'import, toutes les absences sont enregistrées comme **"Non qualifiées"**. Sans qualification :
- Le rapport PDF ne peut pas distinguer un congé d'une absence injustifiée
- La direction reçoit des statistiques incomplètes
- Vous ne pouvez pas suivre les tendances par type d'absence

> **Règle de bonne pratique :** Qualifiez les absences dans les premiers jours suivant l'import du mois.

### Les indicateurs en haut de page

| Indicateur | Ce qu'il mesure |
|---|---|
| Total jours absents | Nombre total de jours à qualifier |
| Qualifiées | Jours déjà traités |
| Non qualifiées | Jours restant à qualifier (signal orange si > 0) |

### Comment qualifier une absence

La page liste toutes les absences, regroupées par employé. Pour chaque ligne :

```
📅 03 Tu   [─── Absence injustifiée ▼]   ← menu déroulant   ⛔ Absence injustifiée
📅 08 Mo   [─── Congé payé         ▼]                        ✅ Congé payé
📅 15 Mo   [─── — Non qualifiée — ▼]                         🔘 Non qualifiée
```

1. Cliquez sur le menu déroulant à droite du jour concerné
2. Choisissez le type d'absence parmi :

| Option | Usage |
|---|---|
| — Non qualifiée — | Absence pas encore traitée |
| 🏖️ Congé payé | CP validé |
| 🏥 Arrêt maladie | Justificatif médical fourni |
| ⛔ Absence injustifiée | Pas de justificatif |
| 📅 RTT | Récupération de temps de travail |
| ✈️ Mission / déplacement | Absence autorisée hors bureau |
| 📌 Autre | Tout autre cas documenté |

3. Le bouton **💾 Enregistrer** apparaît automatiquement en bas dès qu'un changement est détecté
4. Cliquez sur ce bouton pour sauvegarder **toutes vos modifications d'un coup**

> **Astuce :** Utilisez la barre de recherche en haut pour filtrer par nom d'employé et travailler employé par employé.

### La répartition par type

En bas de page, un graphique en anneau affiche la répartition de toutes les absences qualifiées. Exportable en CSV ou Excel.

### Exercice pratique — Module 4

1. Accédez à la page Saisie absences
2. Recherchez un employé spécifique avec la barre de filtre
3. Qualifiez 3 absences différentes (une maladie, un CP, une injustifiée)
4. Enregistrez et vérifiez que le compteur "Non qualifiées" a diminué
5. Retournez sur le Tableau de bord et vérifiez que le graphique "Types d'absence" s'est mis à jour

---

## Module 5 — Consulter la fiche d'un employé

### Objectif

Obtenir le **profil complet** d'un employé sur tous les mois disponibles : présence, absences, retards, et calendrier visuel.

### Accès

Cliquez sur **👤 Fiche employé**. Sélectionnez l'employé dans le menu déroulant (format : `NOM [MATRICULE]`).

### Les indicateurs personnels

| Indicateur | Signification |
|---|---|
| Mois de données | Nombre de mois pour lesquels l'employé a des données |
| Présence moyenne | Calculée sur tous les mois disponibles |
| Absence moyenne | Calculée sur tous les mois disponibles |
| Total retards | Cumul depuis le premier mois importé |

### Les graphiques selon la situation

**Premier mois d'un employé (un seul mois disponible)**

Deux graphiques côte à côte :
- **Anneau** : présent / absent avec le pourcentage au centre en grand
- **Barres** : nombre de jours présents, absents, et occurrences de retard

**Employé avec plusieurs mois de données**

Deux graphiques côte à côte :
- **Courbe de présence** (zone bleue remplie) et d'absentéisme (zone rouge pointillée) dans le temps
  - La ligne horizontale verte = objectif 70 %
  - Si la courbe passe sous la ligne verte → situation dégradée
- **Barres de retard** par mois
  - Vert = moins de 30 min cumulées ce mois
  - Orange = 30 à 60 min
  - Rouge = plus de 60 min (plus d'1 heure de retard cumulé)

### Le tableau historique

Détail mois par mois avec toutes les métriques. La colonne `% Présence` est colorée (rouge à vert) pour repérer d'un coup d'œil les mois problématiques.

### Le calendrier mensuel

En bas de page, un **calendrier visuel** du mois sélectionné. Chaque case représente un jour de la semaine avec l'heure d'arrivée réelle.

**Légende du calendrier :**

| Couleur | Signification |
|---|---|
| Vert | Présent — heure d'arrivée affichée |
| Jaune | Présent mais en retard — durée du retard affichée en rouge |
| Rouge | Absent ce jour |
| Gris clair | Week-end |

> **Utilisation RH :** Le calendrier est idéal lors d'un entretien individuel. Imprimez la page ou partagez votre écran pour montrer concrètement les jours d'absence à l'employé.

### Exercice pratique — Module 5

1. Sélectionnez un employé avec plusieurs mois de données
2. Identifiez son mois le plus problématique sur la courbe
3. Naviguez vers ce mois dans le calendrier
4. Combien de jours était-il absent ? Tous sont-ils en rouge ?
5. Exportez sa fiche en Excel

---

## Module 6 — Suivre l'évolution mensuelle

### Objectif

Analyser les **tendances de l'entreprise** sur plusieurs mois, tous départements confondus.

> Cette page est pertinente à partir du **2e mois** d'utilisation. Elle n'affiche rien d'utile si un seul mois est chargé.

### Accès

Cliquez sur **📈 Évolution mensuelle**.

### Les indicateurs comparatifs

Quand au moins 2 mois sont disponibles, 4 métriques s'affichent avec des **flèches de tendance** :

```
✅ Présence — Août 2025    ❌ Absentéisme    ⚠️ Nb retards    ⏱️ Minutes retard
      78.3%                     21.7%              45               340 min
   +2.1% vs Juillet          -2.1%              +5              +42 min
      ↑ bon signe             ↑ bon signe       ↑ signal négatif  ↑ signal négatif
```

> **Règle de lecture des flèches :**
> - Pour la **présence** : flèche verte vers le haut = amélioration
> - Pour l'**absentéisme**, les **retards** et les **minutes** : flèche rouge vers le haut = dégradation

### Le graphique 100 % — Présents / Absents

Chaque ligne = un mois. La barre entière représente 100 % des jours travaillés de ce mois.

```
Juin 2025  █████████████████░░░░░░  72% / 28%
Juil 2025  ████████████████░░░░░░░░  76% / 24%
Août 2025  ██████████████████░░░░░  78% / 22%
           |────────────|
                70% (objectif)
```

**Comment lire ce graphique :**
- Plus la zone bleue dépasse la ligne verte, mieux c'est
- Si la zone bleue ne dépasse pas la ligne, le mois est sous l'objectif
- Repérez les mois où la zone rouge est anormalement grande

### Jours d'absence et minutes de retard par mois

Deux graphiques en barres côte à côte permettent de voir s'il y a des pics inhabituels.

**Codes couleur automatiques des absences :**
- Rouge : ce mois est au-dessus de la moyenne des autres mois
- Orange : dans la moyenne
- Bleu : bien en dessous de la moyenne (performance)

**Codes couleur retards :**
- Vert : moins de 30 minutes cumulées
- Orange : 30 à 120 minutes
- Rouge : plus de 2 heures

### Comparaison inter-départements

Si plusieurs départements sont chargés, deux onglets apparaissent :
- **Taux de présence** : courbes séparées par département pour voir lequel progresse ou régresse
- **Minutes de retard** : barres groupées pour comparer les départements

> Utile pour identifier si un problème est généralisé ou propre à un seul service.

### Export multi-mois

En bas de page, un outil permet d'exporter les données de **tous les employés** sur une plage de mois choisie. Pratique pour les bilans annuels ou semestriels.

1. Choisissez le mois de début
2. Choisissez le mois de fin
3. Cliquez sur le bouton d'export CSV ou Excel

### Exercice pratique — Module 6

1. Quel mois a eu le taux d'absentéisme le plus élevé ?
2. La tendance globale est-elle à la hausse ou à la baisse sur les 3 derniers mois ?
3. Y a-t-il un département qui se démarque (positivement ou négativement) ?
4. Exportez un bilan sur les 6 derniers mois en Excel

---

## Module 7 — Paramétrer l'application

### Objectif

Configurer les règles de calcul et gérer les données de la base.

### Accès

Cliquez sur **⚙️ Paramètres**.

### Heure de début officielle

C'est l'heure à partir de laquelle un retard est comptabilisé.

**Pour modifier l'heure :**

1. Saisissez la nouvelle heure au format `HH:MM` (exemple : `08:30`)
2. Cliquez sur **🔄 Recalculer tous les retards**
3. Tous les retards de **tous les mois importés** sont recalculés immédiatement

> **Attention :** Cette action est rétroactive. Si vous changez l'heure de 09:30 à 08:00, les employés qui arrivaient entre 08:00 et 09:30 seront maintenant considérés à l'heure. Toutes les statistiques de retards seront modifiées.
>
> Informez votre responsable et vos collègues avant de changer ce paramètre.

### Seuils d'alerte RH

Deux seuils pilotent les couleurs affichées dans tous les graphiques et rapports :

| Seuil | Valeur par défaut | Effet |
|---|---|---|
| Seuil présence objectif | 70 % | En dessous = barre orange ou rouge |
| Seuil retards répétés | 3 occurrences | À partir de ce nombre = signal dans les rapports |

Pour les modifier : changez les valeurs et cliquez **💾 Sauvegarder les seuils**.

> Les seuils modifiés s'appliquent immédiatement à tous les affichages.

### Informations base de données

Un tableau de bord affiche l'état de la base :

| Indicateur | Utilisation |
|---|---|
| Départements | Vérifier que tous les départements sont bien enregistrés |
| Employés actifs | Cohérence avec les effectifs réels |
| Périodes | Nombre de mois importés |
| Pointages | Volume total de données |
| Taille DB | Surveiller si la base grossit anormalement |

### Suppression d'une période

Si un mois a été importé par erreur (mauvais fichier, mauvais mois), vous pouvez le supprimer :

1. Sélectionnez la période dans le menu
2. Cochez la case de confirmation
3. Cliquez **🗑️ Supprimer cette période**

> **Important :** La suppression est **définitive**. Un backup automatique est créé avant la suppression, mais sa restauration nécessite l'intervention du service informatique. Ne supprimez une période que si vous en êtes certain.

### Gestion des employés

Un tableau liste tous les employés (actifs et anciens). Deux actions sont possibles :

- **Désactiver** un employé qui a quitté l'entreprise : il disparaît des listes mais ses données historiques sont conservées
- **Réactiver** un employé qui revient

---

## Exporter et partager les rapports

### Les formats disponibles

| Format | Bouton | Quand l'utiliser |
|---|---|---|
| **CSV** | ⬇️ ... — CSV | Pour retraiter les données dans Excel ou les transmettre à un autre outil |
| **Excel (.xlsx)** | ⬇️ ... — Excel | Rapport formaté avec en-têtes colorés, prêt à l'impression |
| **PDF** | ⬇️ Télécharger le rapport PDF | Rapport officiel pour la direction ou l'archivage |

### Où trouver les boutons de téléchargement

| Page | Ce que vous pouvez exporter |
|---|---|
| Tableau de bord | Données complètes (CSV/Excel) + Rapport mensuel complet (PDF) |
| Récap retards | Récapitulatif retards + Détail des pointages (CSV/Excel) |
| Saisie absences | Répartition par type d'absence (CSV/Excel) |
| Fiche employé | Historique individuel (CSV/Excel) |
| Évolution mensuelle | Récapitulatif mensuel + Export multi-mois détaillé (CSV/Excel) |

### Le rapport PDF mensuel

C'est le document officiel à transmettre à la direction. Il contient :
- En-tête avec le mois, le département, la date de génération
- Les 5 indicateurs clés
- Le graphique de présence par employé
- La répartition de l'assiduité
- Le tableau complet des employés avec code couleur
- Les **alertes RH** automatiques (employés absents, taux critiques, retardataires récurrents)
- Le détail de tous les pointages en retard

**Pour générer le PDF :**
1. Allez sur **🏠 Tableau de bord**
2. Sélectionnez le bon mois et le bon département
3. Faites défiler jusqu'en bas de page
4. Cliquez **📄 Générer le rapport PDF**
5. Attendez quelques secondes
6. Cliquez **⬇️ Télécharger le rapport PDF**

---

## Procédure mensuelle pas à pas

Voici le cycle de travail recommandé à effectuer chaque mois.

### Calendrier type

| Moment | Action | Durée estimée |
|---|---|---|
| J+1 à J+3 après la fin du mois | Import des fichiers + qualification des absences | 30 à 60 min |
| J+3 à J+5 | Analyse des alertes + génération du rapport PDF | 20 à 30 min |
| J+5 à J+10 | Transmissions à la direction et suivi des cas individuels | Variable |

### Checklist mensuelle

```
□ 1. IMPORT
     □ Réceptionner les fichiers de pointage de tous les départements
     □ Ouvrir l'application → 📥 Import fichiers
     □ Importer tous les fichiers (XLS ou CSV)
     □ Vérifier que tous les imports sont ✅ (aucun ❌)
     □ Contrôler l'historique en bas de page

□ 2. VÉRIFICATION
     □ Sélectionner le mois dans la barre latérale
     □ Aller sur 🏠 Tableau de bord
     □ Vérifier le nombre d'employés : correspond-il à l'effectif réel ?
     □ Vérifier que les KPIs semblent cohérents

□ 3. ABSENCES
     □ Aller sur 📋 Saisie absences
     □ Qualifier toutes les absences non qualifiées
     □ Enregistrer les modifications
     □ Vérifier que le compteur "Non qualifiées" est à 0

□ 4. ANALYSE
     □ Tableau de bord : identifier les employés sous 40 %
     □ Récap retards : identifier les retardataires récurrents (≥ 3 fois)
     □ Évolution mensuelle : comparer la tendance aux mois précédents

□ 5. ACTIONS RH
     □ Lister les employés nécessitant un suivi individuel
     □ Consulter les fiches concernées (👤 Fiche employé)
     □ Documenter les éventuelles actions (entretiens, avertissements)

□ 6. RAPPORTS
     □ Générer et télécharger le rapport PDF
     □ Transmettre à la direction
     □ Archiver le PDF dans le dossier du mois

□ 7. CLÔTURE
     □ Exporter le récapitulatif Excel si nécessaire
     □ Prévenir si un changement de paramètre est nécessaire (heure, seuil)
```

---

## Résolution des problèmes courants

### L'application ne s'ouvre pas

**Symptôme :** La page du navigateur affiche une erreur ou reste blanche.

**Cause probable :** L'application n'est pas démarrée.

**Solution :** Contactez votre service informatique. Ne tentez pas de relancer l'application vous-même.

---

### Aucune donnée n'apparaît après l'import

**Symptôme :** Import réussi (message ✅) mais la barre latérale n'affiche toujours pas de période.

**Solution :** Actualisez la page de votre navigateur (touche `F5`). La barre latérale devrait se mettre à jour.

---

### Le mois que je cherche n'est pas dans la liste

**Symptôme :** Le menu "Période" ne contient pas le mois souhaité.

**Cause :** Ce mois n'a pas encore été importé.

**Solution :** Retournez sur **📥 Import fichiers** et importez le fichier correspondant.

---

### Les taux de présence semblent incohérents

**Symptôme :** Un employé a un taux de 0 % alors qu'il était présent, ou un taux anormalement bas.

**Causes possibles :**
- Le fichier source contient des erreurs
- Le mauvais mois a été sélectionné

**Solution :** Vérifiez le mois sélectionné dans la barre latérale. Réimportez le fichier source si besoin.

---

### Tous les retards affichent 0 minute

**Cause 1 :** Les employés arrivent tous avant l'heure de début configurée → normal.

**Cause 2 :** L'heure de début dans les paramètres ne correspond pas à l'horaire réel de l'entreprise.

**Solution :** Allez dans **⚙️ Paramètres**, vérifiez l'heure de début et corrigez-la, puis cliquez "Recalculer".

---

### Le bouton "Générer le rapport PDF" ne produit rien

**Cause :** Aucune donnée chargée pour le mois et département sélectionnés.

**Solution :** Assurez-vous que des données sont bien importées pour ce mois. Vérifiez les filtres dans la barre latérale.

---

### Un employé n'apparaît plus dans les listes

**Cause :** L'employé a été désactivé dans les paramètres.

**Solution :** Allez dans **⚙️ Paramètres** → section "Gestion des employés" → réactivez l'employé.

---

### Un import renvoie une erreur ❌

**Message courant :** `"Le fichier est ouvert par un autre processus"`

**Solution :** Fermez le fichier dans Excel avant de l'importer.

**Message courant :** `"Impossible de détecter l'année/mois"`

**Solution :** Pour un CSV, remplissez les champs Année et Mois manuellement avant d'importer. Pour un XLS, vérifiez que le fichier est bien au format pointeuse standard.

---

## Glossaire

| Terme | Définition |
|---|---|
| **Taux de présence** | Rapport entre jours présents et jours ouvrés du mois, exprimé en pourcentage. Formule : (jours présents / jours ouvrés) × 100 |
| **Taux d'absentéisme** | Complément du taux de présence. Formule : 100 − taux de présence |
| **Jours ouvrés** | Jours travaillés théoriques du mois (hors week-ends et jours fériés selon le calendrier de pointage) |
| **Retard** | Arrivée après l'heure de début officielle configurée dans les Paramètres |
| **Cumul retard (min)** | Somme de toutes les minutes de retard d'un employé sur le mois |
| **Département** | Unité organisationnelle identifiée par un code (ex : `COMPTA`) et un nom (ex : `Comptabilité`) |
| **Période** | Combinaison mois + année + département. Un import crée une période. |
| **Matricule** | Identifiant unique de l'employé, généré automatiquement à l'import (ex : `DEPT1-001`) |
| **Absence qualifiée** | Absence dont le type a été renseigné dans la page Saisie absences (CP, maladie, etc.) |
| **Absence non qualifiée** | Absence enregistrée mais dont la raison n'a pas encore été saisie |
| **CP** | Congé Payé |
| **RTT** | Réduction du Temps de Travail |
| **Seuil présence** | Taux en dessous duquel un employé est signalé (défaut : 70 %) |
| **Seuil retards** | Nombre d'occurrences à partir duquel un employé est signalé (défaut : 3) |
| **Backup** | Sauvegarde automatique de la base de données créée avant chaque import ou suppression |
| **KPI** | Key Performance Indicator — indicateur clé de performance |

---

## Notes et bonnes pratiques

### Confidentialité

Les données de présence sont des **données personnelles** au sens du RGPD. Assurez-vous que :
- Seules les personnes habilitées ont accès à l'application
- Les exports (CSV, Excel, PDF) sont stockés dans des dossiers sécurisés
- Les rapports transmis par e-mail sont chiffrés ou envoyés via une messagerie sécurisée

### Cohérence des données

- Importez les données **dès réception** des fichiers, sans attendre
- Qualifiez les absences **dans les 5 jours** suivant l'import
- Ne modifiez jamais les fichiers sources avant de les importer

### En cas de doute

Si les chiffres vous semblent incohérents, ne transmettez pas le rapport à la direction sans avoir vérifié. Réimportez le fichier source et comparez.

---

*Document interne — Service Ressources Humaines*
*Version 1.0 — Juin 2026*
*Confidentiel — Ne pas diffuser en dehors du service RH*
