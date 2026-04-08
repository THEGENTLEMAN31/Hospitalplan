-- =============================================================================
-- PROJET : HospiPlan (Hôpital Al Amal)
-- OBJET : Requêtes Métier (Q-01 à Q-07)
-- CIBLE : PostgreSQL
-- =============================================================================

-- -----------------------------------------------------------------------------
-- PRÉREQUIS : Table de liaison pour les exigences de certification par unité
-- (Nécessaire pour valider les habilitations critiques par poste)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS certification_unite (
    unite_id INT REFERENCES unite_soins(id),
    certification_id INT REFERENCES certification(id),
    PRIMARY KEY (unite_id, certification_id)
);

-- -----------------------------------------------------------------------------
-- Q-01 : Soignants disponibles et qualifiés pour un créneau
-- Objectif : Lister les soignants sans absence, possédant les certifications
-- requises par l'unité, et dont celles-ci ne sont pas expirées.
-- -----------------------------------------------------------------------------
-- Variables à remplacer : :date_garde, :type_garde_id, :unite_id
SELECT p.id, p.nom, p.prenom
FROM personnel p
WHERE p.est_actif = TRUE
-- 1. Absence d'indisponibilité (Absences validées couvrant la date)
AND NOT EXISTS (
    SELECT 1 FROM absence a 
    WHERE a.personnel_id = p.id 
    AND a.statut = 'VALIDE'
    AND '2026-04-01' BETWEEN a.date_debut::date AND a.date_fin_prevue::date
)
-- 2. Détention de TOUTES les certifications requises par l'unité cible
AND NOT EXISTS (
    SELECT cu.certification_id FROM certification_unite cu 
    WHERE cu.unite_id = 1 -- Exemple : Unité de Réanimation
    EXCEPT
    SELECT oc.certification_id FROM obtention_certif oc 
    WHERE oc.personnel_id = p.id 
    AND oc.date_expiration >= '2026-04-01'
);

-- -----------------------------------------------------------------------------
-- Q-02 : Calcul des heures effectives vs Quota contractuel
-- Objectif : Calculer le volume horaire réalisé sur une période et comparer
-- au quota mensuel défini dans le contrat.
-- -----------------------------------------------------------------------------
SELECT 
    p.nom, p.prenom,
    SUM(EXTRACT(EPOCH FROM (CASE 
        WHEN tg.heure_fin < tg.heure_debut THEN (tg.heure_fin + interval '24 hours') - tg.heure_debut 
        ELSE tg.heure_fin - tg.heure_debut 
    END))/3600)::DECIMAL(10,2) as heures_travaillees,
    c.quota_heures_mensuel,
    ROUND((SUM(EXTRACT(EPOCH FROM (CASE WHEN tg.heure_fin < tg.heure_debut THEN (tg.heure_fin + interval '24 hours') - tg.heure_debut ELSE tg.heure_fin - tg.heure_debut END))/3600) / c.quota_heures_mensuel * 100)::numeric, 2) as pourcentage_realise
FROM personnel p
JOIN affectation aff ON p.id = aff.personnel_id
JOIN type_garde tg ON aff.type_garde_id = tg.id
JOIN contrat c ON p.id = c.personnel_id
WHERE aff.statut_affectation = 'REALISE'
AND aff.date_garde BETWEEN '2026-03-01' AND '2026-03-31'
GROUP BY p.id, p.nom, p.prenom, c.quota_heures_mensuel;

-- -----------------------------------------------------------------------------
-- Q-03 : Postes non couverts sur les 7 prochains jours
-- Objectif : Identifier les manques de personnel en comparant le Profil_Besoin
-- aux Affectations réelles pour un service donné.
-- -----------------------------------------------------------------------------
WITH planning_theorique AS (
    SELECT u.id as unite_id, u.nom as unite_nom, u.service_id, tg.id as tg_id, tg.libelle as garde, d.jour, pb.nb_soignants_min
    FROM unite_soins u
    CROSS JOIN (SELECT current_date + i as jour FROM generate_series(0,6) i) d
    JOIN profil_besoin pb ON u.id = pb.unite_id AND pb.jour_semaine = EXTRACT(DOW FROM d.jour)
    JOIN type_garde tg ON pb.type_garde_id = tg.id
    WHERE u.service_id = 1 -- Exemple : Service Urgences
),
presents AS (
    SELECT unite_id, type_garde_id, date_garde, COUNT(*) as nb
    FROM affectation WHERE statut_affectation != 'ANNULE'
    GROUP BY unite_id, type_garde_id, date_garde
)
SELECT pt.jour, pt.unite_nom, pt.garde, pt.nb_soignants_min, COALESCE(pres.nb, 0) as effectif_reel,
    CASE 
        WHEN COALESCE(pres.nb, 0) < pt.nb_soignants_min THEN 'SOUS-EFFECTIF'
        WHEN COALESCE(pres.nb, 0) = 0 THEN 'NON COUVERT'
        ELSE 'OK'
    END as statut
FROM planning_theorique pt
LEFT JOIN presents pres ON pt.unite_id = pres.unite_id AND pt.tg_id = pres.type_garde_id AND pt.jour = pres.date_garde
WHERE COALESCE(pres.nb, 0) < pt.nb_soignants_min;

-- -----------------------------------------------------------------------------
-- Q-04 : Rapport d'équité de charge par grade et service (Mensuel)
-- Objectif : Analyser la répartition des gardes, nuits et week-ends pour 
-- détecter les surcharges injustifiées via l'écart-type.
-- -----------------------------------------------------------------------------
SELECT 
    s.nom as service, g.libelle as grade,
    ROUND(AVG(nb_gardes), 2) as moy_gardes,
    ROUND(STDDEV(nb_gardes), 2) as ecart_type,
    SUM(nb_nuits) as total_nuits,
    SUM(nb_we) as total_weekends
FROM (
    SELECT p.id, p.grade_id, p.service_origine_id,
        COUNT(*) as nb_gardes,
        SUM(CASE WHEN tg.libelle ILIKE '%Nuit%' THEN 1 ELSE 0 END) as nb_nuits,
        SUM(CASE WHEN EXTRACT(DOW FROM aff.date_garde) IN (0, 6) THEN 1 ELSE 0 END) as nb_we
    FROM personnel p
    JOIN affectation aff ON p.id = aff.personnel_id
    JOIN type_garde tg ON aff.type_garde_id = tg.id
    WHERE aff.date_garde >= date_trunc('month', current_date)
    GROUP BY p.id
) stats
JOIN grade g ON stats.grade_id = g.id
JOIN service s ON stats.service_origine_id = s.id
GROUP BY s.nom, g.libelle;

-- -----------------------------------------------------------------------------
-- Q-05 : Alertes expirations certifications sur postes actifs
-- Objectif : Anticiper les pertes de qualification des soignants affectés
-- à des unités requérant ces certifications sous 30 jours.
-- -----------------------------------------------------------------------------
SELECT DISTINCT p.nom, p.prenom, c.libelle as certif, oc.date_expiration, u.nom as unite_affectee
FROM personnel p
JOIN obtention_certif oc ON p.id = oc.personnel_id
JOIN certification c ON oc.certification_id = c.id
JOIN affectation aff ON p.id = aff.personnel_id
JOIN unite_soins u ON aff.unite_id = u.id
JOIN certification_unite cu ON u.id = cu.unite_id AND oc.certification_id = cu.certification_id
WHERE oc.date_expiration BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '30 days'
AND aff.date_garde >= CURRENT_DATE;

-- -----------------------------------------------------------------------------
-- Q-06 : Analyse de sur-activité et affectations liées
-- Objectif : Identifier les jours de surcharge (taux d'occupation > seuil)
-- et lister les équipes mobilisées ces jours-là.
-- -----------------------------------------------------------------------------
WITH tx_occupation AS (
    SELECT u.service_id, ro.date_releve, 
           (SUM(ro.nb_patients)::float / NULLIF(SUM(u.capacite_lits), 0)) as taux
    FROM releve_occupation ro
    JOIN unite_soins u ON ro.unite_id = u.id
    GROUP BY u.service_id, ro.date_releve
)
SELECT tx.date_releve, s.nom as service, ROUND((tx.taux * 100)::numeric, 1) || '%' as taux_occ, 
       p.nom || ' ' || p.prenom as soignant, u_aff.nom as unite_travail
FROM tx_occupation tx
JOIN service s ON tx.service_id = s.id
JOIN affectation aff ON aff.date_garde = tx.date_releve
JOIN unite_soins u_aff ON aff.unite_id = u_aff.id AND u_aff.service_id = s.id
JOIN personnel p ON aff.personnel_id = p.id
WHERE tx.taux > 0.90 -- Seuil de 90% (peut être lié à la table regle_metier)
ORDER BY tx.date_releve DESC;

-- -----------------------------------------------------------------------------
-- Q-07 : Historique des prêts inter-services d'un soignant
-- Objectif : Tracer tous les détachements d'un soignant hors de son service
-- d'origine et cumuler les heures effectuées.
-- -----------------------------------------------------------------------------
SELECT 
    aff.date_garde,
    s_origine.nom as service_origine,
    s_accueil.nom as service_emprunteur,
    tg.libelle as type_garde,
    ROUND((EXTRACT(EPOCH FROM (CASE WHEN tg.heure_fin < tg.heure_debut THEN (tg.heure_fin + interval '24 hours') - tg.heure_debut ELSE tg.heure_fin - tg.heure_debut END))/3600)::numeric, 2) as heures
FROM affectation aff
JOIN personnel p ON aff.personnel_id = p.id
JOIN unite_soins u ON aff.unite_id = u.id
JOIN service s_accueil ON u.service_id = s_accueil.id
JOIN service s_origine ON p.service_origine_id = s_origine.id
JOIN type_garde tg ON aff.type_garde_id = tg.id
WHERE p.email = 'nom.prenom@hopital.ma' -- Identifiant du soignant
AND (aff.est_un_pret = TRUE OR u.service_id != p.service_origine_id)
ORDER BY aff.date_garde DESC;
