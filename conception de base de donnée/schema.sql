-- =============================================================================
-- NOM DU PROJET : HospiPlan (Hôpital Al Amal)
-- VERSION : 1.0
-- CIBLE : PostgreSQL
-- DESCRIPTION : Schéma complet de la base de données (Phase 01)
-- =============================================================================

-- Extension pour la génération d'UUID
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================================================
-- 1. PÔLE RESSOURCES HUMAINES (HIÉRARCHIE ET COMPÉTENCES)
-- =============================================================================

CREATE TABLE grade (
    id SERIAL PRIMARY KEY,
    libelle VARCHAR(100) NOT NULL,
    niveau_responsabilite INT NOT NULL DEFAULT 1,
    taux_horaire_base DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE specialite (
    id SERIAL PRIMARY KEY,
    libelle VARCHAR(100) NOT NULL,
    parent_id INT REFERENCES specialite(id) ON DELETE SET NULL, -- Pattern Adjacency List (F-01)
    description TEXT
);

CREATE TABLE certification (
    id SERIAL PRIMARY KEY,
    libelle VARCHAR(150) NOT NULL,
    description TEXT,
    duree_validite_mois INT NOT NULL -- Utilisé pour calculer l'expiration (F-03)
);

-- =============================================================================
-- 2. PÔLE ORGANISATIONNEL (STRUCTURE ADMINISTRATIVE ET PHYSIQUE)
-- =============================================================================

CREATE TABLE service (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    code_analytique VARCHAR(20) UNIQUE, -- Pour la facturation (F-04)
    responsable_id UUID, -- FK vers personnel (définie plus bas)
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE unite_soins (
    id SERIAL PRIMARY KEY,
    service_id INT NOT NULL REFERENCES service(id) ON DELETE CASCADE,
    nom VARCHAR(100) NOT NULL,
    capacite_lits INT,
    criticite VARCHAR(20) CHECK (criticite IN ('BASSE', 'NORMALE', 'CRITIQUE', 'REANIMATION')),
    est_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE etat_unite (
    id SERIAL PRIMARY KEY,
    unite_id INT NOT NULL REFERENCES unite_soins(id),
    etat VARCHAR(20) NOT NULL CHECK (etat IN ('OUVERT', 'FERME', 'CRITIQUE', 'SOUS_EFFECTIF')),
    date_debut TIMESTAMP NOT NULL DEFAULT NOW(),
    date_fin TIMESTAMP,
    motif TEXT,
    CONSTRAINT chk_dates_etat CHECK (date_fin IS NULL OR date_fin > date_debut)
);

-- PRÉREQUIS : Table de liaison pour les exigences de certification par unité
-- (Nécessaire pour valider les habilitations critiques par poste)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS certification_unite (
    unite_id INT REFERENCES unite_soins(id),
    certification_id INT REFERENCES certification(id),
    PRIMARY KEY (unite_id, certification_id)
);

-- =============================================================================
-- 3. GESTION DU PERSONNEL ET CONTRATS
-- =============================================================================

CREATE TABLE personnel (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    telephone VARCHAR(20),
    grade_id INT NOT NULL REFERENCES grade(id),
    service_origine_id INT NOT NULL REFERENCES service(id),
    est_actif BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Ajout de la clé étrangère pour le responsable de service (référence circulaire)
ALTER TABLE service ADD CONSTRAINT fk_service_responsable 
FOREIGN KEY (responsable_id) REFERENCES personnel(id) ON DELETE SET NULL;

CREATE TABLE contrat (
    id SERIAL PRIMARY KEY,
    personnel_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE,
    type_contrat VARCHAR(20) NOT NULL CHECK (type_contrat IN ('CDI', 'CDD', 'INTERIM', 'STAGIAIRE')),
    date_debut DATE NOT NULL,
    date_fin DATE, -- Nullable pour CDI (F-02)
    quota_heures_mensuel DECIMAL(6, 2) NOT NULL DEFAULT 151.67,
    droit_garde_nuit BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT chk_dates_contrat CHECK (date_fin IS NULL OR date_fin > date_debut)
);

CREATE TABLE obtention_certif (
    personnel_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE,
    certification_id INT NOT NULL REFERENCES certification(id) ON DELETE CASCADE,
    date_obtention DATE NOT NULL,
    date_expiration DATE NOT NULL,
    PRIMARY KEY (personnel_id, certification_id),
    CONSTRAINT chk_dates_certif CHECK (date_expiration > date_obtention)
);

CREATE TABLE convention_pret (
    id SERIAL PRIMARY KEY,
    personnel_id UUID NOT NULL REFERENCES personnel(id),
    service_preteur_id INT NOT NULL REFERENCES service(id),
    service_emprunteur_id INT NOT NULL REFERENCES service(id),
    date_debut DATE NOT NULL,
    date_fin DATE NOT NULL,
    commentaire TEXT,
    CONSTRAINT chk_dates_pret CHECK (date_fin >= date_debut),
    CONSTRAINT chk_services_differents CHECK (service_preteur_id <> service_emprunteur_id)
);

-- =============================================================================
-- 4. PLANIFICATION ET MÉTIER
-- =============================================================================

CREATE TABLE type_garde (
    id SERIAL PRIMARY KEY,
    libelle VARCHAR(50) NOT NULL, -- ex: Matin, Soir, Nuit, Astreinte
    heure_debut TIME NOT NULL,
    heure_fin TIME NOT NULL,
    coefficient_penalite DECIMAL(3, 2) DEFAULT 1.0
);

CREATE TABLE affectation (
    id SERIAL PRIMARY KEY,
    personnel_id UUID NOT NULL REFERENCES personnel(id),
    unite_id INT NOT NULL REFERENCES unite_soins(id),
    type_garde_id INT NOT NULL REFERENCES type_garde(id),
    date_garde DATE NOT NULL,
    statut_affectation VARCHAR(20) DEFAULT 'PREVU' CHECK (statut_affectation IN ('PREVU', 'REALISE', 'ANNULE')),
    est_un_pret BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    -- Contrainte d'unicité : Un soignant ne peut pas être à deux endroits sur le même créneau
    UNIQUE(personnel_id, date_garde, type_garde_id)
);

CREATE TABLE profil_besoin (
    id SERIAL PRIMARY KEY,
    unite_id INT NOT NULL REFERENCES unite_soins(id),
    type_garde_id INT NOT NULL REFERENCES type_garde(id),
    jour_semaine INT NOT NULL CHECK (jour_semaine BETWEEN 0 AND 6), -- 0=Lundi, 6=Dimanche
    nb_soignants_min INT NOT NULL,
    nb_soignants_ideal INT,
    CONSTRAINT chk_besoin_coherence CHECK (nb_soignants_ideal >= nb_soignants_min)
);

CREATE TABLE releve_occupation (
    id SERIAL PRIMARY KEY,
    unite_id INT NOT NULL REFERENCES unite_soins(id),
    date_releve DATE NOT NULL DEFAULT CURRENT_DATE,
    nb_patients INT NOT NULL,
    charge_estimee VARCHAR(20) CHECK (charge_estimee IN ('FAIBLE', 'NORMALE', 'SURCHARGE', 'SATURATION'))
);

-- =============================================================================
-- 5. CONTRAINTES, PRÉFÉRENCES ET AUDIT
-- =============================================================================

CREATE TABLE absence (
    id SERIAL PRIMARY KEY,
    personnel_id UUID NOT NULL REFERENCES personnel(id),
    type_absence VARCHAR(30) NOT NULL CHECK (type_absence IN ('CONGE', 'MALADIE', 'FORMATION', 'R&T', 'AUTRE')),
    date_debut TIMESTAMP NOT NULL,
    date_fin_prevue TIMESTAMP NOT NULL,
    date_fin_reelle TIMESTAMP,
    statut VARCHAR(20) DEFAULT 'EN_ATTENTE' CHECK (statut IN ('EN_ATTENTE', 'VALIDE', 'REFUSE')),
    CONSTRAINT chk_dates_absence CHECK (date_fin_prevue > date_debut)
);

CREATE TABLE preference (
    id SERIAL PRIMARY KEY,
    personnel_id UUID NOT NULL REFERENCES personnel(id),
    type_pref VARCHAR(20) NOT NULL CHECK (type_pref IN ('SOUHAIT', 'INTERDICTION')),
    type_garde_id INT REFERENCES type_garde(id),
    jour_semaine INT CHECK (jour_semaine BETWEEN 0 AND 6),
    est_imperatif BOOLEAN DEFAULT FALSE, -- Distinction entre contrainte dure et molle (F-07)
    motif TEXT
);

CREATE TABLE regle_metier (
    id SERIAL PRIMARY KEY,
    code_regle VARCHAR(50) UNIQUE NOT NULL, -- ex: DUREE_MAX_HEBDO
    libelle VARCHAR(255),
    valeur DECIMAL(10, 2) NOT NULL,
    unite VARCHAR(20), -- ex: Heures, Jours
    est_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,
    table_referenced VARCHAR(50) NOT NULL,
    record_id UUID,
    action VARCHAR(10) NOT NULL, -- INSERT, UPDATE, DELETE
    old_data JSONB,
    new_data JSONB,
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT NOW()
);

-- =============================================================================
-- 6. INDEX DE PERFORMANCE RECOMMANDÉS (Q-01 à Q-07)
-- =============================================================================

CREATE INDEX idx_affectation_recherche ON affectation (date_garde, unite_id);
CREATE INDEX idx_absence_recherche ON absence (date_debut, date_fin_prevue) WHERE statut = 'VALIDE';
CREATE INDEX idx_personnel_actif ON personnel (id) WHERE est_actif IS TRUE;
CREATE INDEX idx_obtention_expiration ON obtention_certif (date_expiration);
CREATE INDEX idx_audit_table ON audit_log (table_referenced, changed_at);
