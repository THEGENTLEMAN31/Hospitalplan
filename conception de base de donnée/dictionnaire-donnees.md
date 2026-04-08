# Dictionnaire de Données - HospiPlan

Ce document détaille les attributs de chaque entité du système HospiPlan, en respectant les standards de nommage `snake_case` et les principes de normalisation.

## 1. Pôle Ressources Humaines

### Personnel
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID / INT | PK, NOT NULL | Identifiant unique du soignant. |
| `nom` | VARCHAR(100) | NOT NULL | Nom de famille. |
| `prenom` | VARCHAR(100) | NOT NULL | Prénom. |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Adresse email professionnelle. |
| `telephone` | VARCHAR(20) | | Numéro de contact. |
| `grade_id` | INT | FK, NOT NULL | Lien vers l'entité Grade. |
| `service_origine_id` | INT | FK, NOT NULL | Service administratif de rattachement. |
| `est_actif` | BOOLEAN | DEFAULT TRUE | Permet de désactiver un compte sans le supprimer. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Date de création du profil. |
| `updated_at` | TIMESTAMP | | Date de dernière modification. |

### Contrat
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | Identifiant du contrat. |
| `personnel_id` | INT | FK, NOT NULL | Soignant concerné. |
| `type_contrat` | ENUM | CDI, CDD, INTERIM | Nature de l'engagement. |
| `date_debut` | DATE | NOT NULL | Date de prise d'effet. |
| `date_fin` | DATE | | Date de fin (nullable pour CDI). |
| `quota_heures_mensuel`| DECIMAL | NOT NULL | Nombre d'heures contractuelles (ex: 151.67). |
| `droit_garde_nuit` | BOOLEAN | DEFAULT TRUE | Autorisation légale d'effectuer des nuits. |

### Convention_Pret
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | Identifiant de la convention. |
| `personnel_id` | INT | FK, NOT NULL | Soignant prêté. |
| `service_preteur_id` | INT | FK, NOT NULL | Service qui "donne" le soignant. |
| `service_emprunteur_id`| INT | FK, NOT NULL | Service qui "reçoit" le soignant. |
| `date_debut` | DATE | NOT NULL | Début de la période de prêt. |
| `date_fin` | DATE | NOT NULL | Fin de la période de prêt. |
| `commentaire` | TEXT | | Justification ou détails du prêt. |

### Grade / Spécialité / Certification
- **Grade** : `id`, `libelle`, `niveau_responsabilite` (INT), `taux_horaire_base`.
- **Spécialité** : `id`, `libelle`, `parent_id` (Auto-référence pour hiérarchie).
- **Certification** : `id`, `libelle`, `description`, `duree_validite_mois`.
- **Obtention_Certif** (Pivot) : `personnel_id`, `certification_id`, `date_obtention`, `date_expiration`.

---

## 2. Pôle Organisationnel

### Service / Unité_Soins
- **Service** : `id`, `nom`, `code_analytique` (Facturation), `responsable_id` (FK Personnel).
- **Unité_Soins** : `id`, `nom`, `service_id` (FK), `capacite_lits`, `criticite` (ENUM).

### Etat_Unite
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | |
| `unite_id` | INT | FK, NOT NULL | Unité concernée. |
| `etat` | ENUM | OUVERT, FERME, CRITIQUE | État opérationnel de l'unité. |
| `date_debut` | TIMESTAMP | NOT NULL | |
| `date_fin` | TIMESTAMP | | Fin de l'état (nullable si en cours). |
| `motif` | TEXT | | Ex: Travaux, manque de personnel. |

---

## 3. Pôle Planification & Métier

### Affectation (La Garde)
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | |
| `personnel_id` | INT | FK, NOT NULL | Soignant affecté. |
| `unite_id` | INT | FK, NOT NULL | Lieu de la garde. |
| `type_garde_id` | INT | FK, NOT NULL | Jour, Nuit ou Astreinte. |
| `date_garde` | DATE | NOT NULL | Journée concernée. |
| `statut_affectation` | ENUM | PREVU, REALISE, ANNULE | Cycle de vie de la garde. |
| `est_un_pret` | BOOLEAN | DEFAULT FALSE | Indicateur rapide de prêt. |

### Profil_Besoin
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | |
| `unite_id` | INT | FK, NOT NULL | |
| `type_garde_id` | INT | FK, NOT NULL | |
| `jour_semaine` | INT | 0-6 (Lun-Dim) | Récurrence hebdomadaire du besoin. |
| `nb_soignants_min` | INT | NOT NULL | Seuil de sécurité. |
| `nb_soignants_ideal` | INT | | Cible pour le confort. |

---

## 4. Pôle Contraintes & Qualité

### Absence / Préférence
- **Absence** : `id`, `personnel_id`, `type` (CONGE, MALADIE, FORMATION), `date_debut`, `date_fin_prevue`, `date_fin_reelle`, `statut` (VALIDE, EN_ATTENTE).
- **Préférence** : `id`, `personnel_id`, `type_pref` (SOUHAIT, INTERDICTION), `type_garde_id` (nullable), `jour_semaine` (nullable), `est_imperatif` (BOOL), `motif`.

### Règle_Métier
| Attribut | Type | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | INT | PK, NOT NULL | |
| `code_regle` | VARCHAR(50) | UNIQUE, NOT NULL | Ex: `DUREE_MAX_HEBDO`. |
| `libelle` | VARCHAR(255) | | Description lisible. |
| `valeur` | DECIMAL | NOT NULL | Valeur numérique du seuil. |
| `unite` | VARCHAR(20) | | Ex: "Heures", "Jours". |
| `est_active` | BOOLEAN | DEFAULT TRUE | |
