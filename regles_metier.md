# Référentiel des Règles Métier - HospiPlan

Ce document centralise toutes les contraintes, règles de validation et seuils légaux qui doivent être appliqués par le **Backend (Django)** et vérifiés par le **Frontend (React)**.

## 1. Contraintes "Dures" (Blocantes)
*Toute affectation (`POST /affectations/`) doit obligatoirement valider ces points.*

| Règle | Code | Description | Table Source |
| :--- | :--- | :--- | :--- |
| **Non-chevauchement** | `RULE_NO_OVERLAP` | Un soignant ne peut pas avoir deux gardes sur le même créneau (date + type_garde). | `affectation (UNIQUE)` |
| **Certifications Valides** | `RULE_CERTIF_REQ` | Le soignant doit posséder toutes les certifications requises par l'unité de soins. | `certification_unite`, `obtention_certif` |
| **Non-expiration** | `RULE_CERTIF_EXP` | Les certifications requises ne doivent pas être expirées au jour de la garde. | `obtention_certif` |
| **Priorité Absence** | `RULE_ABSENCE_PRIO` | Interdiction d'affecter un soignant dont l'absence est validée (`statut = 'VALIDE'`). | `absence` |
| **Repos Minimal** | `RULE_MIN_REST` | Un repos de **11h** est obligatoire après une garde de nuit avant la suivante. | `type_garde`, `regle_metier` |
| **Admissibilité Contrat**| `RULE_CONTRACT_ELIG`| Ex: Interdiction des nuits pour les stagiaires (`droit_garde_nuit = FALSE`). | `contrat` |
| **Seuil de Sécurité** | `RULE_MIN_STAFF` | On ne peut pas annuler/supprimer une affectation si l'effectif tombe sous le `nb_soignants_min`. | `profil_besoin` |
| **Interdiction (F-07)** | `RULE_FORBIDDEN` | Respect des préférences déclarées comme impératives (`est_imperatif = TRUE`). | `preference` |

## 2. Seuils et Paramètres (Configurables)
*Ces valeurs sont stockées dans la table `regle_metier`.*

| Code Règle | Valeur par défaut | Unité | Description |
| :--- | :--- | :--- | :--- |
| `DUREE_MAX_HEBDO` | 48.00 | Heures | Temps de travail maximum par semaine glissante. |
| `SEUIL_SURACTIVITE` | 0.90 | Ratio | Seuil d'occupation (90%) déclenchant une alerte. |
| `DELAI_ALERTE_CERTIF` | 30 | Jours | Délai avant expiration pour envoyer une alerte RH. |

## 3. Contraintes "Molles" (Optimisation)
*Utilisées par l'algorithme de planification automatique (Phase 03) pour minimiser la pénalité.*

1. **Équité de Charge :** Minimiser l'écart-type (`STDDEV`) des heures par grade/service.
2. **Nuits Consécutives :** Éviter plus de 2 nuits de suite (Pénalité exponentielle).
3. **Stabilité :** Favoriser le maintien du soignant dans son service d'origine.
4. **Désidérata :** Respecter les souhaits (`type_pref = 'SOUHAIT'`) quand c'est possible.
5. **Continuité :** Préférer affecter le même soignant sur plusieurs jours consécutifs dans la même unité.

## 4. Logique de Calcul des Heures
*   **Heures Normales :** Basées sur `type_garde (heure_debut, heure_fin)`.
*   **Heures de Nuit :** Tout créneau incluant la tranche 21h-06h (ou selon `type_garde`).
*   **Prêts :** Une affectation est un prêt si `service_origine_id != service_unite_id` ou `est_un_pret = TRUE`.
