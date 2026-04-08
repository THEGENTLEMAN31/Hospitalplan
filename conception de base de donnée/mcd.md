# Modélisation Conceptuelle des Données (MCD) - HospiPlan

## Liste des Entités

### 1. Pôle Ressources Humaines
*   **Personnel (Soignant)** : L'entité centrale (médecins, infirmiers, aides-soignants, stagiaires).
*   **Contrat** : Gère la temporalité des engagements (CDI, CDD, Intérim) et les quotas d'heures.
*   **Convention_Pret** : Formalise le prêt d'un soignant à un autre service (dates, services prêteur/emprunteur) pour le suivi et la facturation interne.
*   **Spécialité** : Les compétences métiers (ex: Cardiologie, Pédiatrie) avec une structure hiérarchique.
*   **Certification** : Les habilitations critiques (ex: Réanimation Cardio-pulmonaire) avec dates d'expiration.
*   **Grade** : Définit la hiérarchie et les responsabilités au sein du personnel.

### 2. Pôle Organisationnel
*   **Service** : Structure administrative globale (ex: Pôle Urgences).
*   **Unité de Soins** : Structure opérationnelle géographique où s'effectue le soin.
*   **Etat_Unite** : Trace les périodes de fermeture ou de sous-effectif critique d'une unité (avec dates de début et de fin).

### 3. Pôle Planification & Métier
*   **Type de Garde** : Définition des vacations (Jour, Nuit, Astreinte) avec leurs horaires.
*   **Profil de Besoin** : Définit les effectifs cibles nécessaires par unité, par jour et par type de garde.
*   **Affectation (Garde)** : Le planning réel liant un soignant à une unité sur un créneau précis.
*   **Relève d'Occupation** : Enregistre la charge patient réelle pour l'analyse de sur-activité.

### 4. Pôle Contraintes & Qualité
*   **Absence** : Congés, maladies et autres indisponibilités.
*   **Préférence (Désidérata)** : Souhaits du personnel (Contraintes "molles" ou "dures") incluant récurrence et motif.
*   **Règle Métier** : Paramétrage des seuils légaux (ex: 11h de repos, plafonds hebdomadaires) configurables.
