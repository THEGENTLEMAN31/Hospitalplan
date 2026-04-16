# HospiPlan - Système de Gestion de Planning Hospitalier

HospiPlan est une application de gestion de ressources humaines et de planification optimisée pour les établissements de santé. Ce projet a été développé pour répondre aux exigences de gestion complexe des contraintes légales et opérationnelles en milieu hospitalier.

## 🚀 Fonctionnalités Clés

### Phase 1 & 2 : Fondations et Gestion Manuelle
*   **Gestion du Personnel :** Suivi des soignants, de leurs contrats et de leurs certifications.
*   **Structure Hospitalière :** Gestion des services et des unités de soins.
*   **Contraintes Dures :** Moteur de validation en temps réel interdisant les chevauchements, le non-respect du repos légal (11h après une nuit) et les absences.
*   **Planning Interactif :** Grille hebdomadaire permettant l'affectation manuelle et la suppression de gardes.

### Phase 3 : Intelligence et Automatisation (Nouveau)
*   **Génération Automatique :** Algorithme de planification "Least-Loaded" optimisant l'équité entre les soignants.
*   **Optimisation des Contraintes Molles :**
    *   Prise en compte des **préférences personnelles** (ex: refus des nuits).
    *   Limitation des **nuits consécutives**.
    *   Équité des **week-ends travaillés**.
    *   Équilibrage de la charge horaire hebdomadaire.
*   **Indice de Qualité :** Calcul d'un score sur 100 pour chaque planning généré, permettant d'évaluer son niveau d'optimisation.
*   **Export PDF :** Génération de rapports de planning prêts à l'impression via `xhtml2pdf`.

## 🛠️ Installation

1.  **Cloner le projet :**
    ```bash
    git clone [url-du-repo]
    cd HospitalPlan
    ```

2.  **Préparer l'environnement :**
    ```bash
    # Utiliser l'environnement virtuel existant ou en créer un
    source my_env/bin/activate
    pip install -r requirements.txt # Ou manuellement: pip install django xhtml2pdf
    ```

3.  **Lancer le serveur :**
    ```bash
    cd HospiPlan
    python manage.py migrate
    python manage.py runserver
    ```

## 📊 Algorithme de Planification
L'application intègre un moteur de génération basé sur une **heuristique de priorité (Most Constrained First)**. Contrairement à une approche séquentielle, notre algorithme identifie les postes les plus difficiles à combler (exigeant des certifications spécifiques ou dans des unités critiques) et les traite en priorité.

Pour plus de détails techniques, consultez la [Documentation de l'Algorithme](ALGORITHME.md).

### Points forts du moteur :
*   **Garantie des contraintes dures :** Aucun planning ne peut enfreindre le repos légal ou les exigences de sécurité.
*   **Optimisation multicritère :** Minimisation des pénalités liées aux préférences personnelles et aux heures supplémentaires.
*   **Performance :** Traitement optimisé via prefetching et transactions atomiques (réponse < 2s).
