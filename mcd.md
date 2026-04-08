1. Pôle Ressources Humaines
   * Personnel (Soignant) : L'entité centrale (médecins, infirmiers, aides-soignants, stagiaires).
   * Contrat : Gère la temporalité des engagements (CDI, CDD, Intérim) et les quotas d'heures.
   * Spécialité : Les compétences métiers (ex: Cardiologie, Pédiatrie) avec une structure hiérarchique.
   * Certification : Les habilitations critiques (ex: Réanimation Cardio-pulmonaire) avec dates d'expiration.
   * Grade : Définit la hiérarchie et les responsabilités (peut être un attribut ou une entité liée au Personnel).
   * Convention_Pret** : Formalise le prêt d'un soignant à un autre service (dates, services prêteur/emprunteur) pour le suivi et la   facturation    │
│    interne. 


  2. Pôle Organisationnel
   * Service : Structure administrative globale (ex: Pôle Urgences).
   * Unité de Soins : Structure opérationnelle géographique où s'effectue le soin.
   *Etat_Unite** : Trace les périodes de fermeture ou de sous-effectif critique d'une unité (avec dates de début et de   fin).                       


  3. Pôle Planification & Métier
   * Type de Garde : Définition des vacations (Jour, Nuit, Astreinte) avec leurs horaires.
   * Profil de Besoin : Définit les effectifs cibles nécessaires par unité, par jour et par type de garde.
   * Affectation (Garde) : Le planning réel liant un soignant à une unité sur un créneau précis.
   * Relève d'Occupation : Enregistre la charge patient réelle pour l'analyse de sur-activité.


  4. Pôle Contraintes & Qualité
   * Absence : Congés, maladies et autres indisponibilités.
   * Préférence (Désidérata) : Souhaits du personnel (Contraintes "molles" ou "dures").
   * Règle Métier : Paramétrage des seuils légaux (ex: 11h de repos, plafonds hebdomadaires).

  ------
les relations structurantes pour HospiPlan
------
1. Pôle Ressources Humaines (Le Personnel)


   * Appartenir : Personnel (1,1) ↔ (0,n) Grade (Un soignant a un seul grade).
   * Contractualiser : Personnel (1,n) ↔ (1,1) Contrat (Un soignant a un historique de contrats).
   * Posséder Spécialité : Personnel (0,n) ↔ (0,n) Spécialité (Relation N:M).
   * Détenir Certif : Personnel (0,n) ↔ (0,n) Certification (Relation N:M avec attributs : date_expiration).
   * Être Prêté : Personnel (0,n) ↔ (1,1) Convention_Pret ↔ (1,1) Service (Double relation pour identifier l'origine et la destination).

  2. Pôle Organisationnel (Les Lieux)


   * Contenir : Service (1,n) ↔ (1,1) Unité_Soins (Un service gère plusieurs unités).
   * Tracer État : Unité_Soins (0,n) ↔ (1,1) Etat_Unite (Historique des fermetures/sous-effectifs).

  3. Pôle Planification (L'Action)


   * Effectuer : Personnel (0,n) ↔ (1,1) Affectation (Un soignant réalise des gardes).
   * Localiser : Unité_Soins (0,n) ↔ (1,1) Affectation (Une garde a lieu dans une unité).
   * Qualifier : Type_Garde (0,n) ↔ (1,1) Affectation (Une garde est de type Jour/Nuit/Astreinte).
   * Quantifier Besoin : Unité_Soins (1,n) ↔ (1,1) Profil_Besoin ↔ (0,n) Type_Garde.

  4. Pôle Contraintes (La Qualité)


     * Déclarer Absence : Personnel (0,n) ↔ (1,1) Absence (Dates et motifs).
    * Exprimer Souhait : Personnel (0,n) ↔ (1,1) Préférence (Lien avec Type_Garde pour les refus de nuits par exemple).

  ---


  Zoom sur une relation complexe : Le Prêt Inter-service
  Pour gérer la règle F-09 (Prêts), la table Affectation possède une relation optionnelle :
   * Affectation (0,1) ↔ (0,n) Service : Si c'est un prêt, on enregistre le service_accueil_id. Cela permet de voir que l'infirmier du Service A travaille
     exceptionnellement pour le Service B.


  Ce qu'il faut retenir (Les Tables de Jointure)
  Dans votre base de données SQL, les relations N:M (plusieurs-à-plusieurs) vont devenir des tables physiques :
   1. Possede_Specialite (id_personnel, id_specialite)
   2. Detient_Certification (id_personnel, id_certification, date_obtention, date_expiration)