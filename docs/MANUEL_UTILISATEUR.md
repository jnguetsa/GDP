# Manuel d'utilisation — Tableau de bord RH Présences

> **Destinataires :** Service des Ressources Humaines  
> **Application :** RH Présences — Analyse mensuelle multi-départements  
> **Accès :** http://localhost:8501  

---

## Table des matières

1. [Présentation générale](#1-présentation-générale)
2. [Démarrage de l'application](#2-démarrage-de-lapplication)
3. [Navigation et barre latérale](#3-navigation-et-barre-latérale)
4. [Page — Import fichiers](#4-page----import-fichiers)
5. [Page — Tableau de bord](#5-page----tableau-de-bord)
6. [Page — Récap retards](#6-page----récap-retards)
7. [Page — Fiche employé](#7-page----fiche-employé)
8. [Page — Évolution mensuelle](#8-page----évolution-mensuelle)
9. [Page — Paramètres](#9-page----paramètres)
10. [Téléchargement des documents](#10-téléchargement-des-documents)
11. [Cycle de travail mensuel recommandé](#11-cycle-de-travail-mensuel-recommandé)
12. [Questions fréquentes](#12-questions-fréquentes)

---

## 1. Présentation générale

Le tableau de bord **RH Présences** est un outil de suivi et d'analyse de la présence du personnel. Il permet de :

- Importer les fichiers de pointage de chaque département (format XLS ou CSV)
- Calculer automatiquement les taux de présence, d'absentéisme et les retards
- Visualiser les données sous forme de graphiques clairs
- Identifier les alertes RH (absences prolongées, retards répétés)
- Exporter les rapports en **CSV**, **Excel** et **PDF**

> **Important :** Ce module couvre uniquement l'**analyse des présences**. La gestion de la paie et des congés est traitée dans des modules séparés qui utilisent les données produites ici.

---

## 2. Démarrage de l'application

L'application est lancée par le service informatique. Une fois démarrée, ouvrez votre navigateur et accédez à :

```
http://localhost:8501
```

Si la page ne s'affiche pas, contactez votre administrateur système.

---

## 3. Navigation et barre latérale

La barre latérale à gauche est présente sur toutes les pages. Elle contient :

### Sélection de la période
Le menu **Période** vous permet de choisir le mois et l'année à analyser parmi les données déjà importées.

> Si aucune période n'est disponible, importez d'abord les fichiers de pointage (voir section 4).

### Sélection du département
Le menu **Département** permet de filtrer les analyses :

| Choix | Résultat |
|---|---|
| **Tous** | Affiche l'ensemble des départements importés pour ce mois |
| **DEPT1 — Fondation** | Affiche uniquement ce département |

### Menu de navigation
Cliquez sur l'une des 6 pages :

| Icône | Page | Utilité |
|---|---|---|
| 📥 | Import fichiers | Charger les données du mois |
| 🏠 | Tableau de bord | Vue synthétique du mois |
| ⏰ | Récap retards | Analyse des retards |
| 👤 | Fiche employé | Historique d'un employé |
| 📈 | Évolution mensuelle | Tendances sur plusieurs mois |
| ⚙️ | Paramètres | Configuration et base de données |

---

## 4. Page — 📥 Import fichiers

### À quoi ça sert ?
C'est la **première étape** chaque mois. Vous chargez ici les fichiers de pointage de chaque département avant de pouvoir consulter les analyses.

### Formats acceptés

| Format | Extension | Utilisation |
|---|---|---|
| Fichier pointeuse | `.xls` | Le département et le mois sont détectés **automatiquement** |
| Tableur exporté | `.xlsx` | Idem |
| Fichier tabulaire | `.csv` | Le département doit être saisi manuellement |

### Comment importer un fichier XLS (pointeuse)

1. Cliquez sur la zone **"Fichiers XLS / CSV"** ou faites glisser votre fichier dedans
2. Vous pouvez sélectionner **plusieurs fichiers en même temps** (un par département)
3. Cliquez sur le bouton **🚀 Importer**
4. Un message vert confirme le succès : `✅ fondation.XLS : Août 2025 — DEPT1 — 24 employés importés`

> En cas d'erreur ❌, le message indique la cause. Vérifiez que le fichier n'est pas ouvert dans Excel en même temps.

### Comment importer un fichier CSV

Si votre fichier est au format CSV, remplissez les champs supplémentaires **avant** d'importer :

| Champ | Exemple | Description |
|---|---|---|
| Code département | `COMPTA` | Identifiant court du département |
| Nom département | `Comptabilité` | Nom complet |
| Année | `2025` | Année du mois concerné |
| Mois | `Août` | Mois du fichier |

### Historique des imports
En bas de la page, un tableau liste tous les fichiers déjà importés avec leur date d'import. Si vous importez à nouveau le même mois pour le même département, les données sont **mises à jour** (pas de doublon).

---

## 5. Page — 🏠 Tableau de bord

### À quoi ça sert ?
C'est la **vue principale** du mois sélectionné. Elle donne en un coup d'œil l'état de la présence de l'ensemble du personnel (ou d'un département si filtré).

### Indicateurs clés (haut de page)

| Indicateur | Signification |
|---|---|
| 👥 **Employés** | Nombre d'employés analysés ce mois |
| ✅ **Taux présence** | Moyenne du taux de présence sur tous les employés |
| ❌ **Taux absentéisme** | Moyenne du taux d'absence |
| 🔴 **Absents tout le mois** | Employés sans aucun jour de présence enregistré |
| ⏱️ **Total retards** | Cumul de toutes les minutes de retard du mois |

### Graphique — Taux de présence par employé
Barres horizontales classées du moins présent au plus présent.

| Couleur | Signification |
|---|---|
| 🟢 Vert | Présence ≥ 70 % — satisfaisant |
| 🟡 Orange | Présence entre 40 % et 69 % — à surveiller |
| 🔴 Rouge | Présence < 40 % — situation critique |

Les deux lignes pointillées indiquent les seuils 70 % et 40 %.

### Graphique — Répartition de l'assiduité
Camembert montrant combien d'employés sont dans chaque catégorie (assidus, moyens, critiques, absents tout le mois).

### Graphique — Comparaison par département
*(Visible uniquement si plusieurs départements sont chargés pour ce mois)*  
Barres groupées côte à côte : taux de présence (bleu) vs taux d'absentéisme (rouge) pour chaque département. La ligne verte à 70 % est l'objectif.

### Section — Tendance mensuelle
*(Visible si des données existent sur plusieurs mois)*  
Affiche l'évolution dans le temps avec :
- **4 indicateurs comparatifs** : valeur du mois en cours avec la flèche de tendance vs le mois précédent
- **Graphique barres groupées** : présence et absentéisme mois par mois
- **Mini tableau récapitulatif** avec code couleur

### Tableau — Données complètes
Tableau de tous les employés avec leurs chiffres détaillés. Les colonnes `% Présence` et `% Absence` sont colorées automatiquement (vert à rouge).

### Bouton — Rapport PDF mensuel
En bas de page, un bouton **⬇️ Télécharger le rapport PDF** génère automatiquement un rapport complet comprenant :
- Les indicateurs clés mis en forme
- Le tableau de tous les employés avec code couleur
- Le graphique de présence
- La répartition de l'assiduité
- Les **alertes RH** (absents, présences très faibles, retards répétés)
- Le détail jour par jour de chaque retard

> Ce PDF est prêt à être imprimé ou transmis à la direction.

---

## 6. Page — ⏰ Récap retards

### À quoi ça sert ?
Analyse spécifique des retards : qui est en retard, combien de fois, et de combien de minutes.

### En-tête
L'heure de début officielle (ex : `09:30`) est rappelée. Un retard est calculé par rapport à cette heure. Pour la modifier, rendez-vous dans ⚙️ Paramètres.

### Indicateurs clés

| Indicateur | Signification |
|---|---|
| 👥 **Employés analysés** | Total du périmètre sélectionné |
| ⚠️ **Avec retards** | Nombre d'employés ayant au moins 1 retard |
| ⏱️ **Total minutes retard** | Cumul global |
| 📊 **Moy. retard/employé** | Moyenne sur l'ensemble (même ceux sans retard) |

### Graphiques
- **Top retardataires** : barres horizontales triées par cumul de minutes, colorées par département
- **Retards par département** : comparaison des totaux entre services

### Tableau récapitulatif

Tous les employés y figurent, y compris ceux sans retard (valeur 0).

| Code couleur | Condition |
|---|---|
| 🔴 Fond rouge | 5 retards ou plus dans le mois |
| 🟡 Fond jaune | 2 à 4 retards |
| Blanc | 0 ou 1 retard |

### Détail des pointages en retard
Tableau jour par jour de chaque arrivée en retard avec :
- Le nom et le département
- Le jour concerné
- L'heure d'arrivée réelle
- Le nombre de minutes de retard (avec dégradé rouge : plus c'est foncé, plus le retard est important)

### Téléchargement
Deux boutons permettent d'exporter le récapitulatif et le détail en **CSV** ou **Excel**.

---

## 7. Page — 👤 Fiche employé

### À quoi ça sert ?
Consulter l'**historique complet** d'un employé sur tous les mois importés.

### Sélection de l'employé
Utilisez le menu déroulant pour choisir un employé. Le format affiché est `NOM [MATRICULE]`.

### Indicateurs personnels

| Indicateur | Signification |
|---|---|
| 📅 **Mois de données** | Nombre de mois pour lesquels des données existent |
| ✅ **Présence moyenne** | Moyenne sur tous les mois |
| ❌ **Absence moyenne** | Moyenne sur tous les mois |
| ⏱️ **Total retards** | Cumul de toutes les minutes + nombre d'occurrences |

### Graphiques selon la situation

**Si un seul mois est disponible :**
- **Anneau** présent / absent avec le pourcentage au centre
- **Barres** : nombre de jours présents, absents, et occurrences de retard

**Si plusieurs mois sont disponibles :**
- **Courbe de présence** (zone bleue) et d'absentéisme (zone rouge pointillée) dans le temps — la ligne verte indique l'objectif 70 %
- **Barres retards** : cumul de minutes par mois, colorées selon la gravité (vert < 30 min, orange 30–60 min, rouge > 60 min)

### Tableau historique
Détail mois par mois avec code couleur sur la colonne présence et retards.

### Téléchargement
Bouton d'export de la fiche individuelle en **CSV** ou **Excel**.

---

## 8. Page — 📈 Évolution mensuelle

### À quoi ça sert ?
Analyser les **tendances** sur plusieurs mois pour l'ensemble de l'entreprise ou par département.

> Cette page est pertinente à partir du deuxième mois d'utilisation.

### Indicateurs comparatifs
Si au moins deux mois sont disponibles, des métriques avec flèches de tendance sont affichées :
- Taux de présence du dernier mois avec comparaison au mois précédent (▲ hausse = bon signe)
- Taux d'absentéisme (▲ hausse = signal négatif)
- Nombre de retards (▲ hausse = signal négatif)
- Total minutes de retard (▲ hausse = signal négatif)

### Graphique — Répartition Présents / Absents par mois
Barres **100 % horizontales** : chaque ligne représente un mois, la barre entière = 100 % des jours.
- Zone bleue = part des jours présents
- Zone rouge = part des jours absents
- La ligne verticale verte indique l'objectif 70 % de présence
- Le pourcentage est affiché directement dans chaque zone

> **Comment lire ce graphique :** Plus la zone bleue est grande (à gauche de la ligne verte), meilleure est la situation.

### Graphique — Jours d'absence par mois
Barres classées par mois avec code couleur automatique :
- 🔴 Rouge : au-dessus de la moyenne des mois
- 🟡 Orange : dans la moyenne
- 🔵 Bleu : bien en dessous de la moyenne (bonne performance)

### Graphique — Minutes de retard par mois
- 🟢 Vert : moins de 30 minutes cumulées
- 🟡 Orange : entre 30 et 120 minutes
- 🔴 Rouge : plus de 2 heures

Les durées sont affichées au format `1h30` quand elles dépassent 60 minutes.

### Comparaison par département
*(Visible si plusieurs départements sont chargés)*  
Deux onglets :
- **Taux de présence** : courbes par département dans le temps
- **Minutes de retard** : barres groupées par département

### Tableau récapitulatif
Synthèse mensuelle exportable avec toutes les métriques.

---

## 9. Page — ⚙️ Paramètres

### À quoi ça sert ?
Configurer l'application et consulter les informations sur la base de données.

### Heure de début officielle

C'est l'heure de référence à partir de laquelle un retard est comptabilisé.

**Pour modifier l'heure :**
1. Saisissez la nouvelle heure au format `HH:MM` (exemple : `08:00`)
2. Cliquez sur **🔄 Recalculer tous les retards**
3. Tous les retards sont recalculés instantanément pour **tous les mois et tous les départements**

> **Attention :** Cette action modifie les données de tous les mois déjà importés. Prévenez vos collègues si vous changez ce paramètre.

### Informations sur la base de données

Tableau de bord technique affichant :

| Indicateur | Signification |
|---|---|
| 🏢 Départements | Nombre de départements enregistrés |
| 👥 Employés actifs | Nombre total d'employés en base |
| 📅 Périodes | Nombre de mois importés |
| 📋 Pointages | Nombre total de lignes de présence |
| 💾 Taille DB | Taille du fichier de données sur disque |

### Départements enregistrés
Liste de tous les départements créés automatiquement lors des imports, avec leur code et leur nom.

---

## 10. Téléchargement des documents

Chaque page propose des boutons de téléchargement. Trois formats sont disponibles :

| Format | Bouton | Utilisation recommandée |
|---|---|---|
| **CSV** | ⬇️ ... — CSV | Import dans Excel, traitement par un autre outil |
| **Excel** | ⬇️ ... — Excel | Rapport formaté prêt à l'emploi avec en-têtes colorés |
| **PDF** | ⬇️ Télécharger le rapport PDF | Impression, envoi à la direction, archivage |

### Fichiers générés

| Page | Fichier CSV/Excel | Fichier PDF |
|---|---|---|
| Tableau de bord | `presences_2025_08.csv/.xlsx` | `rapport_2025_08_TOUS.pdf` |
| Récap retards | `retards_2025_08.csv/.xlsx` | — |
| Récap retards (détail) | `pointages_retards_2025_08.csv/.xlsx` | — |
| Fiche employé | `fiche_MAT001.csv/.xlsx` | — |
| Évolution mensuelle | `evolution_mensuelle.csv/.xlsx` | — |

---

## 11. Cycle de travail mensuel recommandé

Voici le processus à suivre chaque mois, de la réception des fichiers à l'archivage du rapport.

```
DÉBUT DE MOIS
     │
     ▼
1. Réceptionner les fichiers de pointage de chaque département
     │
     ▼
2. Ouvrir l'application → Page 📥 Import fichiers
   └─ Glisser tous les fichiers XLS/CSV
   └─ Cliquer 🚀 Importer
   └─ Vérifier que tous les imports sont ✅
     │
     ▼
3. Sélectionner le mois dans la barre latérale
     │
     ▼
4. Page 🏠 Tableau de bord
   └─ Vérifier les KPIs globaux
   └─ Identifier les employés en rouge (présence < 40 %)
   └─ Télécharger le rapport PDF → archiver / transmettre à la direction
     │
     ▼
5. Page ⏰ Récap retards
   └─ Identifier les retardataires récurrents (≥ 3 fois)
   └─ Exporter le récap Excel pour le dossier disciplinaire si nécessaire
     │
     ▼
6. Page 👤 Fiche employé (si besoin)
   └─ Consulter l'historique d'un employé spécifique
   └─ Exporter la fiche individuelle
     │
     ▼
7. Page 📈 Évolution mensuelle
   └─ Comparer la tendance avec les mois précédents
   └─ Alerter la direction si dégradation continue
     │
     ▼
FIN DE CYCLE
```

---

## 12. Questions fréquentes

**Q : Le mois que je veux analyser n'apparaît pas dans la barre latérale.**  
R : Les données n'ont pas encore été importées. Allez dans 📥 Import fichiers et chargez le fichier correspondant.

---

**Q : Le taux de présence affiché semble incorrect.**  
R : Vérifiez que le fichier importé couvre bien le bon mois. En cas de doute, réimportez le fichier — les données seront mises à jour sans doublon.

---

**Q : Tous les retards affichent 0 minute.**  
R : Deux causes possibles :
1. Les employés arrivent tous avant l'heure de début → c'est normal
2. L'heure de début configurée ne correspond pas à l'horaire réel → vérifiez dans ⚙️ Paramètres et cliquez "Recalculer"

---

**Q : Je vois des retards qui semblent incorrects (ex : 400 minutes).**  
R : Réimportez le fichier via 📥 Import — le correctif du parser est appliqué à chaque nouvel import.

---

**Q : Je veux analyser un seul département.**  
R : Utilisez le menu **Département** dans la barre latérale. Sélectionnez le département souhaité et toutes les pages se mettront à jour.

---

**Q : Le rapport PDF est vide ou incomplet.**  
R : Assurez-vous que des données ont bien été importées pour le mois et le département sélectionnés avant de générer le PDF.

---

**Q : Puis-je importer plusieurs mois en même temps ?**  
R : Oui. Vous pouvez glisser plusieurs fichiers en une seule fois dans la zone d'import, même s'ils couvrent des mois différents.

---

**Q : Les données de ce module sont-elles utilisées pour la paie ?**  
R : Ce module produit uniquement les données de présence. Le module de paie et le module de congés s'appuient sur ces données mais sont gérés séparément.

---

*Document interne — Service RH — Confidentiel*
