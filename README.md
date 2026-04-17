# HospiPlan - Système de Gestion de Planning Hospitalier

HospiPlan est une application de gestion de ressources humaines et de planification optimisée pour les établissements de santé. Ce projet répond aux exigences complexes de gestion des contraintes légales (repos, certifications, temps de travail) via un moteur d'IA performant.

## 🚀 Fonctionnalités Clés

### 🧠 Moteur de Génération IA (Phase 3+)
*   **Algorithme "Most Constrained First" :** Planification intelligente priorisant les unités critiques et les compétences rares.
*   **Performance Turbo :** Génération complète du planning en **~8 secondes** (incluant le rendu graphique), avec un cœur de calcul tournant en moins de 0.5s grâce au mode **In-Memory Tracking**.
*   **Indice de Qualité Dynamique :** Score sur 100 calculé en temps réel basé sur le taux de remplissage et le respect des préférences soignants.

### 🖥️ Interface Utilisateur Moderne
*   **Vue "Staff-Centric" :** Planning organisé par soignant avec colonnes fixes (Sticky) pour une lisibilité maximale.
*   **Réactivité Alpine.js :** Gestion des détails et suppressions via des modales fluides, sans rechargement de page.
*   **Code Couleur Ergonomique :** Identification immédiate des shifts (Bleu = Matin, Vert = Après-midi, Indigo = Nuit).

### ⚖️ Moteur de Contraintes Dures
*   Respect automatique du **repos de 11h** après une nuit.
*   Interdiction des chevauchements de gardes.
*   Vérification stricte de la validité des certifications par unité.
*   Contrôle de l'éligibilité aux nuits selon le type de contrat.

## 🛠️ Stack Technique
*   **Backend :** Django (Python) avec transactions atomiques.
*   **Frontend :** Tailwind CSS + Alpine.js (pour une UX type "SPA").
*   **Données :** PostgreSQL avec prefetching massif pour la performance.

## 📖 En savoir plus
*   [Détails de l'Algorithme](ALGORITHME.md) - Analyse de complexité et logique de tri.
