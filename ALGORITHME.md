# Documentation de l'Algorithme de Planification - HospiPlan

## 🚀 Évolution : De l'approche DB-Heavy au "In-Memory Tracking"

Pour atteindre des performances professionnelles, l'algorithme a évolué d'une boucle séquentielle effectuant des milliers de requêtes SQL vers un moteur de calcul travaillant exclusivement en mémoire vive.

### 1. Stratégie de Priorisation (Heuristique)
L'algorithme utilise une heuristique de type **"Most Constrained First"** (Le plus contraint en premier) :
*   **Priorité aux Certifications :** Les postes exigeant des compétences rares (Urgences, Bloc) sont remplis en premier.
*   **Criticité des Services :** À compétence égale, les unités critiques sont prioritaires.
*   **Stabilité Temporelle :** Le début de semaine est planifié avant la fin pour garantir la chaîne des repos de 11h.

### 2. Optimisations de Performance (Le secret des 8 secondes)
Le passage de 60s à 8s repose sur trois piliers techniques :

*   **In-Memory State Tracking :** L'algorithme maintient un dictionnaire `schedule` en mémoire qui suit l'occupation de chaque soignant. Les vérifications de chevauchement et de repos légal ne consultent plus la base de données mais des listes Python ultra-rapides.
*   **Certification Mapping (Complexité O(1)) :** Les certifications sont converties en ensembles (`sets`) d'IDs. La vérification "Le soignant a-t-il toutes les compétences pour ce poste ?" se fait via une intersection d'ensembles, une opération mathématique quasi instantanée.
*   **Bulk Operations :** Au lieu de sauvegarder chaque affectation individuellement (déclenchant des validations SQL lourdes), le moteur valide tout en mémoire et effectue une insertion massive (`bulk_create`) en une seule transaction.

### 3. Analyse de la Complexité
La complexité globale est de **$O(N \cdot S \log S)$** :
*   **N** : Nombre de créneaux (shifts).
*   **S** : Nombre de soignants.
Le moteur de calcul pur traite 300 créneaux pour 36 soignants en moins de **0.5 seconde**. Les secondes restantes sont dédiées à la préparation des objets Django et au rendu graphique de la grille (plus de 750 cases HTML).

### 4. Calcul du Score de Qualité (Indice Dynamique)
Le score est désormais unifié entre le moteur et l'interface :
$$Score = \text{Taux de Couverture} - \text{Pénalités Qualité}$$
Les pénalités incluent le non-respect des préférences (nuits), le dépassement des 35h et l'accumulation de fatigue.
