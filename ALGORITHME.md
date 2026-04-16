# Documentation de l'Algorithme de Planification - HospiPlan

## 🧠 Approche : Heuristique de Priorité (Most Constrained First)

Pour résoudre le problème complexe de l'affectation du personnel hospitalier, nous sommes passés d'une approche "gloutonne séquentielle" à une **heuristique de priorité**.

### 1. Le Problème (CSP)
La planification hospitalière est un *Constraint Satisfaction Problem* (CSP). Nous devons satisfaire des **contraintes dures** (repos légal, certifications, non-chevauchement) tout en optimisant des **contraintes molles** (préférences, équité).

### 2. Logique de Priorisation
L'algorithme ne traite plus les jours les uns après les autres. Il traite les **besoins par ordre de difficulté**.

L'ordre de remplissage des créneaux (Shifts) est défini par les critères suivants (décroissants) :
1.  **Exigence de Certification :** Un créneau demandant une certification rare (ex: SAMU/Urgences) est rempli AVANT les créneaux polyvalents. Cela évite de "gaspiller" un expert là où une personne sans certification pourrait travailler.
2.  **Criticité du Service :** En cas d'égalité, les unités ayant le plus haut niveau de criticité (défini dans le modèle `Service`) sont prioritaires.
3.  **Antériorité Chronologique :** À difficulté égale, on remplit le début de semaine en premier pour stabiliser les repos de 11h.

### 3. Sélection du Candidat (Fonction de Pénalité)
Pour chaque créneau, l'algorithme évalue tous les soignants disponibles. Il calcule un **Score de Pénalité** pour chacun :
*   **Équité de Charge (+2 par heure travaillée) :** On favorise systématiquement celui qui a le moins d'heures au compteur cette semaine.
*   **Respect des Préférences (+50 si non respectée) :** Pénalité si on affecte une nuit à quelqu'un qui a déclaré ne pas les aimer.
*   **Heures Supplémentaires (+10 par heure > 35h) :** Forte pénalité pour éviter le dépassement légal.

Le candidat ayant la **pénalité la plus faible** est choisi.

### 4. Optimisations Techniques
Pour garantir une réponse en moins de 2 secondes malgré la complexité :
*   **Prefetching & Caching :** Chargement massif des profils, contrats et certifications en mémoire au début du processus (réduction de 90% des requêtes SQL).
*   **Transactions Atomiques :** Utilisation de `transaction.atomic` pour accélérer les écritures et garantir l'intégrité des données en cas d'erreur.
