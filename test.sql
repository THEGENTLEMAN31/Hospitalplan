# Solutions des Requêtes SQL - Plateforme E-Commerce

Ce document contient les requêtes SQL optimisées pour PostgreSQL, avec lanalyse de complexité pour chaque cas.

---

## 🟢 Niveau 1 — Requêtes de Base (Sélection et Filtres)

### Requête 1 : Produits en stock
```sql
SELECT p.id, p.nom, p.prix_ht AS prix, s.quantite_dispo AS stock
FROM produits p
JOIN stocks s ON p.id = s.id_produit
WHERE s.quantite_dispo > 0
ORDER BY p.nom ASC;
```
*   **Complexité :** O(N log N) à cause du tri (`ORDER BY`). La jointure est de type O(N) car elle utilise la clé primaire.
*   **Justification :** Le filtre `stock > 0` réduit le volume de données avant le tri final.

### Requête 2 : Commandes en attente
```sql
SELECT c.id, c.id_utilisateur AS client_id, c.date_commande, e.label AS statut
FROM commandes c
JOIN etats_commande e ON c.id_etat = e.id
WHERE e.label = 'COMMANDE_CREEE' -- Correspond au statut 'En attente'
ORDER BY c.date_commande ASC;
```
*   **Complexité :** O(N log N).
*   **Justification :** Nécessite une jointure pour filtrer par le label du statut. Le tri sur `date_commande` est crucial pour la priorité métier.

### Requête 3 : Alerte de réapprovisionnement
```sql
SELECT p.id, p.nom, s.quantite_dispo AS stock, p.prix_ht AS prix
FROM produits p
JOIN stocks s ON p.id = s.id_produit
WHERE s.quantite_dispo < 10
ORDER BY s.quantite_dispo ASC;
```
*   **Complexité :** O(N log N).
*   **Index Bonus :** Un index sur `stocks(quantite_dispo)` permettrait à PostgreSQL de trouver immédiatement les lignes concernées sans scanner toute la table.

### Requête 4 : Annuaire clients
```sql
SELECT u.id, pc.nom, pc.prenom, u.email
FROM utilisateurs u
JOIN profils_clients pc ON u.id = pc.id_utilisateur
ORDER BY pc.nom ASC, pc.prenom ASC;
```
*   **Complexité :** O(N log N).
*   **Index Bonus :** Un index composite `(nom, prenom)` sur `profils_clients` est bénéfique pour accélérer le tri si la table contient des milliers de clients.

---

## 🟡 Niveau 2 — Jointures et Filtres (Intermédiaire)

### Requête 5 : Commandes enrichies
```sql
SELECT c.id AS commande_id, pc.nom, pc.prenom, u.email, c.date_commande, e.label AS statut
FROM commandes c
JOIN utilisateurs u ON c.id_utilisateur = u.id
JOIN profils_clients pc ON u.id = pc.id_utilisateur
JOIN etats_commande e ON c.id_etat = e.id
ORDER BY c.date_commande DESC;
```
*   **Jointure :** `INNER JOIN`. On utilise `INNER` car une commande doit obligatoirement être liée à un client et un statut.

### Requête 6 : Catalogue avec hiérarchie
```sql
SELECT p.nom AS produit, p.prix_ht AS prix, sc.nom AS sous_categorie, c.nom AS categorie
FROM produits p
JOIN categories sc ON p.id_categorie = sc.id
LEFT JOIN categories c ON sc.id_parent = c.id
ORDER BY categorie, sous_categorie, produit;
```
*   **Jointures :** 2 jointures. On utilise `LEFT JOIN` pour la catégorie parente au cas où certains produits seraient directement dans une catégorie racine.

### Requête 7 : Commandes avec statut de paiement
```sql
SELECT c.id, (pc.nom || ' ' || pc.prenom) AS client, e.label AS statut_cmd, 
       pay.methode, pay.statut_final AS statut_paiement, c.total_ttc AS montant
FROM commandes c
JOIN profils_clients pc ON c.id_utilisateur = pc.id_utilisateur
JOIN etats_commande e ON c.id_etat = e.id
LEFT JOIN paiements pay ON c.id = pay.id_commande
ORDER BY c.date_commande DESC;
```
*   **Justification :** Le `LEFT JOIN` est indispensable pour inclure les commandes qui n'ont pas encore fait l'objet d'une tentative de paiement (paniers abandonnés).

### Requête 8 : Expéditions par transporteur
```sql
SELECT t.nom AS transporteur, COUNT(e.id) AS total_expeditions,
       COUNT(CASE WHEN e.statut_logistique = 'LIVREE' THEN 1 END) AS livrees
FROM transporteurs t
LEFT JOIN expeditions e ON t.id = e.id_transporteur
GROUP BY t.id, t.nom
ORDER BY total_expeditions DESC;
```
*   **Expression :** L'agrégation conditionnelle `COUNT(CASE WHEN ...)` permet de filtrer au sein du groupe.

---

## 🟠 Niveau 3 — Agrégations et Sous-requêtes (Avancé)

### Requête 9 : Top 5 produits vendus 2024
```sql
SELECT p.nom AS produit, SUM(lc.quantite) AS total_vendu, SUM(lc.quantite * lc.prix_unitaire_achat) AS chiffre_affaires
FROM lignes_commande lc
JOIN produits p ON lc.id_produit = p.id
JOIN commandes c ON lc.id_commande = c.id
JOIN etats_commande e ON c.id_etat = e.id
WHERE e.label != 'ANNULEE' 
  AND c.date_commande BETWEEN '2024-01-01' AND '2024-12-31'
GROUP BY p.id, p.nom
ORDER BY total_vendu DESC
LIMIT 5;
```
*   **Interaction :** Le `LIMIT` s'applique après le `ORDER BY` sur le résultat agrégé.

### Requête 10 : Classement meilleurs clients
```sql
SELECT pc.nom, pc.prenom, COUNT(DISTINCT c.id) AS nb_commandes, SUM(c.total_ttc) AS montant_total
FROM profils_clients pc
JOIN commandes c ON pc.id_utilisateur = c.id_utilisateur
JOIN etats_commande e ON c.id_etat = e.id
LEFT JOIN retours r ON c.id = r.id_commande
WHERE e.label NOT IN ('ANNULEE') AND r.id IS NULL
GROUP BY pc.id_utilisateur, pc.nom, pc.prenom
ORDER BY montant_total DESC
LIMIT 10;
```
*   **Différence COUNT :** `COUNT(*)` compterait les lignes de jointure (potentiellement dupliquées par les lignes de commande), alors que `COUNT(DISTINCT c.id)` compte les commandes réelles uniques.

### Requête 11 : CA par catégorie
```sql
SELECT parent.nom AS categorie, SUM(lc.quantite * lc.prix_unitaire_achat) AS ca_total, COUNT(DISTINCT c.id) AS nb_commandes
FROM lignes_commande lc
JOIN produits p ON lc.id_produit = p.id
JOIN categories sub ON p.id_categorie = sub.id
JOIN categories parent ON COALESCE(sub.id_parent, sub.id) = parent.id
JOIN commandes c ON lc.id_commande = c.id
JOIN etats_commande e ON c.id_etat = e.id
WHERE e.label != 'ANNULEE'
GROUP BY parent.id, parent.nom
ORDER BY ca_total DESC;
```
*   **Chemin :** `lignes_commande` -> `produits` -> `categories (sub)` -> `categories (parent)`. 4 étapes.

---

## 🔴 Niveau 4 — Requêtes Analytiques (Expert)

### Requête 14 : Produits achetés ensemble
```sql
SELECT p1.nom AS produit_1, p2.nom AS produit_2, COUNT(*) AS nb_fois_ensemble
FROM lignes_commande lc1
JOIN lignes_commande lc2 ON lc1.id_commande = lc2.id_commande AND lc1.id_produit < lc2.id_produit
JOIN produits p1 ON lc1.id_produit = p1.id
JOIN produits p2 ON lc2.id_produit = p2.id
GROUP BY p1.id, p1.nom, p2.id, p2.nom
HAVING COUNT(*) >= 3
ORDER BY nb_fois_ensemble DESC
LIMIT 10;
```
*   **Complexité :** O(N² sur les lignes de commande). Cette requête est lourde et ne doit pas être exécutée en temps réel sur un site à fort trafic (préférer un traitement asynchrone).

### Requête 16 : Évolution mensuelle CA (LAG)
```sql
WITH CA_Mensuel AS (
    SELECT TO_CHAR(date_commande, 'YYYY-MM') AS mois, SUM(total_ttc) AS ca
    FROM commandes
    WHERE id_etat != (SELECT id FROM etats_commande WHERE label = 'ANNULEE')
    GROUP BY mois
)
SELECT mois, ca AS ca_mensuel,
       LAG(ca) OVER (ORDER BY mois) AS ca_precedent,
       ROUND(((ca - LAG(ca) OVER (ORDER BY mois)) / LAG(ca) OVER (ORDER BY mois)) * 100, 2) AS variation_pct
FROM CA_Mensuel
ORDER BY mois;
```
*   **Justification :** `LAG()` est plus efficace car elle ne nécessite qu'un seul scan de la table (O(N)), contrairement à une auto-jointure qui est en O(N²).

### Requête 17 : Classement analytique CTE
```sql
WITH Stats_Clients AS (
    SELECT pc.id_utilisateur, pc.nom, pc.prenom,
           COALESCE(SUM(c.total_ttc), 0) AS total_depense,
           COUNT(c.id) AS nb_commandes,
           COALESCE((SELECT SUM(points) FROM transactions_fidelite WHERE id_utilisateur = pc.id_utilisateur), 0) AS points_fidelite
    FROM profils_clients pc
    LEFT JOIN commandes c ON pc.id_utilisateur = c.id_utilisateur 
         AND c.id_etat = (SELECT id FROM etats_commande WHERE label = 'LIVREE')
    GROUP BY pc.id_utilisateur, pc.nom, pc.prenom
)
SELECT *, RANK() OVER (ORDER BY total_depense DESC) as rang
FROM Stats_Clients
LIMIT 20;
```
