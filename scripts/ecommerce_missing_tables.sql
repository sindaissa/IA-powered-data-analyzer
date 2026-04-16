-- ============================================================
--  E-COMMERCE — 6 tables manquantes (communes à tous les SGBD)
--  Compatible PostgreSQL (version ci-dessous)
-- ============================================================

-- 15. FOURNISSEURS
DROP TABLE IF EXISTS approvisionnements CASCADE;
DROP TABLE IF EXISTS fournisseurs CASCADE;

CREATE TABLE fournisseurs (
    id_fournisseur SERIAL PRIMARY KEY,
    nom            VARCHAR(150) NOT NULL,
    contact        VARCHAR(100),
    email          VARCHAR(150),
    telephone      VARCHAR(30),
    id_pays        CHAR(2),
    actif          BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (id_pays) REFERENCES pays(code_iso)
);

INSERT INTO fournisseurs (nom, contact, email, telephone, id_pays) VALUES
('Tech Distribution Europe','Jean-Marc Rivière','jm.riviere@techde.eu','+33144556677','FR'),
('Samsung France SAS','Park Hyun-soo','contact@samsung.fr','+33155667788','FR'),
('Apple Premium Reseller','Thomas Cook','thomas.cook@applepr.eu','+33166778899','GB'),
('Sony Europe BV','Maria Schmidt','m.schmidt@sony.eu','+49302345678','DE'),
('Nike Wholesale Europe','Carlos Mendez','wholesale@nike.eu','+31204567890','NL'),
('Adidas AG Distribution','Hans Becker','h.becker@adidas.de','+49214890000','DE'),
('IKEA Supply AG','Ingrid Larsson','supply@ikea.com','+46812345678','SE'),
('Nestlé Trade FR','Sophie Blanc','s.blanc@nestle.fr','+33388990011','CH'),
('Danone Distribution','Pierre Dubois','p.dubois@danone.fr','+33155001122','FR'),
('Lego Group DK','Lars Nielsen','wholesale@lego.dk','+4579502300','DK'),
('Microsoft Licensing','Emily Johnson','emily.j@microsoft.com','+33144332211','US'),
('Dell Technologies FR','Marc Antoine','m.antoine@dell.com','+33144556600','FR'),
('Philips Consumer','Jan de Vries','j.devries@philips.com','+31204445566','NL'),
('L''Oréal Wholesale','Isabelle Morin','i.morin@loreal.com','+33147563214','FR'),
('Chanel Distribution','Claire Petit','c.petit@chanel.com','+33144001122','FR'),
('Dyson Direct','Oliver Brown','o.brown@dyson.com','+441332000000','GB'),
('Garmin Europe','Tobias Wolf','t.wolf@garmin.eu','+41315670000','CH'),
('Decathlon Supply','Jean Lefort','supply@decathlon.com','+33320204040','FR'),
('Lacoste International','Henri Moreau','h.moreau@lacoste.com','+33144778800','FR'),
('GoPro EMEA','Anna Kovac','a.kovac@gopro.eu','+31207654321','NL');

-- 16. APPROVISIONNEMENTS
CREATE TABLE approvisionnements (
    id_appro           SERIAL PRIMARY KEY,
    id_fournisseur     INT NOT NULL,
    id_produit         INT NOT NULL,
    quantite           INT NOT NULL,
    prix_unitaire_ht   DECIMAL(10,2) NOT NULL,
    date_commande      DATE NOT NULL,
    date_livr_prevue   DATE,
    date_livr_reelle   DATE,
    statut             VARCHAR(20) NOT NULL DEFAULT 'commandé' CHECK (statut IN ('commandé','en_transit','reçu','annulé')),
    notes              TEXT,
    FOREIGN KEY (id_fournisseur) REFERENCES fournisseurs(id_fournisseur),
    FOREIGN KEY (id_produit) REFERENCES produits(id_produit)
);

INSERT INTO approvisionnements (id_fournisseur,id_produit,quantite,prix_unitaire_ht,date_commande,date_livr_prevue,date_livr_reelle,statut) VALUES
(2,1,200,520.00,'2024-01-02','2024-01-15','2024-01-14','reçu'),
(3,2,150,620.00,'2024-01-05','2024-01-20','2024-01-19','reçu'),
(4,3,300,190.00,'2024-01-08','2024-01-22','2024-01-21','reçu'),
(4,4,80,850.00,'2024-01-10','2024-01-25','2024-01-24','reçu'),
(5,5,400,95.00,'2024-02-01','2024-02-15','2024-02-14','reçu'),
(6,6,350,120.00,'2024-02-05','2024-02-18','2024-02-17','reçu'),
(7,9,50,140.00,'2024-02-10','2024-02-28','2024-02-27','reçu'),
(13,10,150,150.00,'2024-02-15','2024-03-01','2024-02-28','reçu'),
(14,13,500,18.00,'2024-03-01','2024-03-15','2024-03-14','reçu'),
(15,14,100,95.00,'2024-03-05','2024-03-20','2024-03-19','reçu'),
(8,15,1000,1.80,'2024-03-10','2024-03-20','2024-03-19','reçu'),
(9,16,800,2.50,'2024-03-12','2024-03-22','2024-03-21','reçu'),
(10,17,200,38.00,'2024-03-15','2024-04-01','2024-03-30','reçu'),
(11,18,300,65.00,'2024-04-01','2024-04-15','2024-04-14','reçu'),
(12,19,30,980.00,'2024-04-05','2024-04-20','2024-04-19','reçu'),
(16,29,60,420.00,'2024-04-10','2024-04-25',NULL,'en_transit'),
(17,32,100,470.00,'2024-05-01','2024-05-15',NULL,'en_transit'),
(18,35,300,8.50,'2024-05-05','2024-05-18',NULL,'commandé'),
(19,36,200,58.00,'2024-05-10','2024-05-25',NULL,'commandé'),
(20,33,80,290.00,'2024-05-15','2024-05-30',NULL,'commandé');

-- 17. AVIS
DROP TABLE IF EXISTS avis CASCADE;

CREATE TABLE avis (
    id_avis      SERIAL PRIMARY KEY,
    id_client    INT NOT NULL,
    id_produit   INT NOT NULL,
    id_commande  INT NOT NULL,
    note         SMALLINT NOT NULL CHECK (note BETWEEN 1 AND 5),
    titre        VARCHAR(150),
    commentaire  TEXT,
    date_avis    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valide       BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (id_client)   REFERENCES clients(id_client),
    FOREIGN KEY (id_produit)  REFERENCES produits(id_produit),
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande)
);

INSERT INTO avis (id_client,id_produit,id_commande,note,titre,commentaire,date_avis) VALUES
(1,1,1,5,'Excellent smartphone','Très satisfait, écran superbe et batterie longue durée.','2024-01-15 10:30:00'),
(2,3,2,4,'Bon casque audio','Qualité sonore remarquable, réduction de bruit efficace.','2024-01-20 14:00:00'),
(3,6,3,5,'Parfait pour le running','Légères et confortables, je recommande vivement.','2024-01-25 09:15:00'),
(4,4,4,4,'Très belle TV','Image OLED magnifique, installation facile.','2024-01-28 16:30:00'),
(5,3,5,3,'Bon mais cher','Qualité correcte mais le prix est élevé.','2024-02-05 11:00:00'),
(6,7,6,4,'Blazer de qualité','Coupe parfaite, tissu agréable.','2024-02-10 13:45:00'),
(7,17,7,5,'Super jeu de société','Toute la famille adore, excellente qualité.','2024-02-12 15:00:00'),
(8,2,8,5,'iPhone parfait','Meilleur téléphone que j''ai eu.','2024-02-18 10:00:00'),
(9,5,9,4,'Bonnes chaussures','Confortables et belles, taille conforme.','2024-02-22 12:30:00'),
(10,14,10,5,'Parfum magnifique','Senteur envoûtante, tient toute la journée.','2024-02-25 09:00:00'),
(11,10,11,4,'Friteuse efficace','Cuisine rapide et sans huile, très pratique.','2024-03-05 14:15:00'),
(12,19,12,5,'PC portable haut de gamme','Performances excellentes pour le travail.','2024-03-10 11:30:00'),
(13,40,13,4,'Sweat confortable','Belle qualité, coupe moderne.','2024-03-08 16:00:00'),
(14,33,14,3,'Caméra correcte','Bonne qualité vidéo mais interface complexe.','2024-03-12 10:45:00'),
(15,8,15,5,'Robe magnifique','Exactement comme sur la photo, très joli tissu.','2024-03-18 13:00:00'),
(16,26,16,4,'Bon casque','Son de qualité, confortable pour de longues sessions.','2024-03-22 15:30:00'),
(17,11,17,4,'Perceuse performante','Puissante et maniable, batterie durable.','2024-03-28 09:30:00'),
(18,32,18,5,'Montre GPS top','Précision GPS remarquable, design élégant.','2024-04-05 11:00:00'),
(19,29,19,4,'Aspirateur efficace','Aspiration puissante, détecte bien la poussière.','2024-04-08 14:00:00'),
(20,42,20,5,'Tablette parfaite','Écran superbe, très fluide pour tous usages.','2024-04-12 10:30:00'),
(21,43,21,4,'Apple Watch pratique','Suivi santé complet, autonomie correcte.','2024-04-18 13:45:00'),
(22,30,22,5,'Xiaomi excellent','Rapport qualité-prix imbattable.','2024-04-22 09:15:00'),
(23,13,23,3,'Sérum correct','Légère amélioration, mais résultats lents.','2024-04-28 16:00:00'),
(24,21,24,4,'Bon PC portable','Performances solides pour le prix.','2024-05-05 11:30:00'),
(25,31,25,5,'Oppo Find X6 Pro','Appareil photo exceptionnel, écran sublime.','2024-05-10 14:00:00'),
(26,7,26,4,'Blazer élégant','Bonne qualité, parfait pour le bureau.','2024-05-14 10:00:00'),
(27,36,27,4,'Jean bien coupé','Taille fidèle, jeans confortable.','2024-05-18 13:30:00'),
(28,27,28,5,'Enceinte puissante','Son incroyable, portable et résistante.','2024-05-22 15:00:00'),
(29,5,29,4,'Chaussures confortables','Légères et respirantes pour courir.','2024-05-28 09:45:00'),
(30,24,30,5,'Canon EOS 90D','Photos nettes et détaillées, autofocus rapide.','2024-06-05 11:00:00');

-- 18. RETOURS
DROP TABLE IF EXISTS retours CASCADE;

CREATE TABLE retours (
    id_retour          SERIAL PRIMARY KEY,
    id_commande        INT NOT NULL,
    id_produit         INT NOT NULL,
    quantite           INT NOT NULL DEFAULT 1,
    motif              VARCHAR(50) NOT NULL CHECK (motif IN ('défectueux','non_conforme','changement_avis','erreur_commande','autre')),
    description        TEXT,
    statut             VARCHAR(20) NOT NULL DEFAULT 'demandé' CHECK (statut IN ('demandé','approuvé','reçu','remboursé','refusé')),
    date_demande       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_traitement    TIMESTAMP,
    montant_rembourse  DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande),
    FOREIGN KEY (id_produit)  REFERENCES produits(id_produit)
);

INSERT INTO retours (id_commande,id_produit,quantite,motif,description,statut,date_demande,date_traitement,montant_rembourse) VALUES
(40,22,1,'défectueux','PC portable ne démarre plus après 2 jours','remboursé','2024-07-18 10:00:00','2024-07-22 14:00:00',1558.80),
(39,14,1,'changement_avis','N''en ai pas besoin finalement','approuvé','2024-07-12 09:00:00','2024-07-14 11:00:00',539.99),
(5,3,1,'non_conforme','Le casque reçu est une couleur différente','remboursé','2024-01-25 15:00:00','2024-01-28 10:00:00',335.99),
(8,2,1,'défectueux','Ecran avec des pixels morts','approuvé','2024-02-10 11:00:00','2024-02-12 14:00:00',1079.00),
(15,8,1,'erreur_commande','J''ai commandé la mauvaise taille','remboursé','2024-03-15 09:30:00','2024-03-17 11:00:00',41.99),
(20,42,1,'changement_avis','Finalement j''en avais déjà une','demandé','2024-04-12 10:00:00',NULL,0),
(30,24,1,'défectueux','Objectif rayé à la réception','approuvé','2024-06-02 09:00:00','2024-06-05 14:00:00',1619.00),
(12,19,1,'non_conforme','Caractéristiques différentes de la fiche produit','remboursé','2024-03-05 11:00:00','2024-03-08 10:00:00',1799.00),
(22,30,1,'défectueux','Problème de son sur une oreille','approuvé','2024-04-22 14:00:00','2024-04-25 11:00:00',1138.80),
(28,27,1,'erreur_commande','Mauvais produit commandé','remboursé','2024-05-20 10:00:00','2024-05-22 15:00:00',358.80);

-- 19. TICKETS SUPPORT
DROP TABLE IF EXISTS tickets_support CASCADE;

CREATE TABLE tickets_support (
    id_ticket       SERIAL PRIMARY KEY,
    id_client       INT NOT NULL,
    id_commande     INT,
    sujet           VARCHAR(200) NOT NULL,
    description     TEXT,
    statut          VARCHAR(20) NOT NULL DEFAULT 'ouvert' CHECK (statut IN ('ouvert','en_cours','résolu','fermé')),
    priorite        VARCHAR(10) NOT NULL DEFAULT 'normale' CHECK (priorite IN ('basse','normale','haute','urgente')),
    date_creation   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_resolution TIMESTAMP,
    FOREIGN KEY (id_client)   REFERENCES clients(id_client),
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande)
);

INSERT INTO tickets_support (id_client,id_commande,sujet,description,statut,priorite,date_creation,date_resolution) VALUES
(1,1,'Suivi de livraison introuvable','Mon numéro de suivi ne fonctionne pas sur le site Colissimo.','résolu','normale','2024-01-10 09:00:00','2024-01-11 14:00:00'),
(2,2,'Produit endommagé','Le casque Sony est arrivé avec la boîte abîmée.','résolu','haute','2024-01-16 11:00:00','2024-01-18 10:00:00'),
(3,3,'Remboursement non reçu','Ma demande de remboursement date de 10 jours.','résolu','urgente','2024-02-05 14:00:00','2024-02-07 16:00:00'),
(4,4,'Facture incorrecte','Le montant sur la facture ne correspond pas.','résolu','normale','2024-01-22 10:00:00','2024-01-24 11:00:00'),
(5,5,'Retard de livraison','Ma commande est en retard de 5 jours.','résolu','haute','2024-02-02 09:30:00','2024-02-04 14:00:00'),
(6,NULL,'Question sur le retour','Comment procéder pour retourner un article ?','fermé','basse','2024-02-10 15:00:00','2024-02-10 17:00:00'),
(7,7,'Code promo refusé','Mon code FRAIS0 n''est pas accepté.','résolu','normale','2024-02-05 11:00:00','2024-02-06 10:00:00'),
(8,8,'Mauvaise adresse','J''ai mis une mauvaise adresse de livraison.','résolu','urgente','2024-02-06 08:00:00','2024-02-06 09:00:00'),
(9,NULL,'Problème de connexion','Impossible de me connecter à mon compte.','résolu','haute','2024-02-12 13:00:00','2024-02-12 15:00:00'),
(10,10,'Produit non reçu','Ma commande indique livrée mais rien reçu.','résolu','urgente','2024-02-22 10:00:00','2024-02-23 11:00:00'),
(11,11,'Garantie produit','Quelles sont les conditions de garantie ?','fermé','basse','2024-03-01 14:00:00','2024-03-01 16:00:00'),
(12,12,'Erreur de paiement','J''ai été débité deux fois.','résolu','urgente','2024-02-25 09:00:00','2024-02-25 14:00:00'),
(13,NULL,'Modification adresse livraison','Puis-je modifier l''adresse après commande ?','fermé','normale','2024-03-05 11:00:00','2024-03-05 13:00:00'),
(14,14,'Article manquant','Il manque un accessoire dans ma commande.','résolu','haute','2024-03-10 10:00:00','2024-03-12 14:00:00'),
(15,15,'Taille incorrecte','J''ai reçu une taille S au lieu de M.','résolu','normale','2024-03-15 09:00:00','2024-03-16 11:00:00'),
(16,NULL,'Délai de livraison','Quels sont les délais pour la Belgique ?','fermé','basse','2024-03-20 14:00:00','2024-03-20 16:00:00'),
(17,17,'Pièce manquante','La perceuse est livrée sans le chargeur.','résolu','haute','2024-03-25 10:00:00','2024-03-27 14:00:00'),
(18,18,'Erreur de référence','J''ai reçu le mauvais modèle de montre.','résolu','haute','2024-03-30 09:00:00','2024-04-01 11:00:00'),
(19,19,'Accessoire défectueux','Le chargeur livré ne fonctionne pas.','en_cours','normale','2024-04-05 11:00:00',NULL),
(20,20,'Retour non pris en compte','J''ai demandé un retour il y a 3 jours sans réponse.','ouvert','haute','2024-04-14 14:00:00',NULL);

-- 20. HISTORIQUE PRIX
DROP TABLE IF EXISTS historique_prix CASCADE;

CREATE TABLE historique_prix (
    id_historique  SERIAL PRIMARY KEY,
    id_produit     INT NOT NULL,
    prix_ht_ancien DECIMAL(10,2) NOT NULL,
    prix_ht_nouveau DECIMAL(10,2) NOT NULL,
    date_changement TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motif          VARCHAR(100),
    FOREIGN KEY (id_produit) REFERENCES produits(id_produit)
);

INSERT INTO historique_prix (id_produit,prix_ht_ancien,prix_ht_nouveau,date_changement,motif) VALUES
(1,799.99,749.99,'2024-01-01 00:00:00','Baisse tarifaire début année'),
(2,949.00,899.00,'2024-01-01 00:00:00','Baisse tarifaire début année'),
(3,299.99,279.99,'2024-02-01 00:00:00','Promotion hiver'),
(4,1299.00,1199.00,'2024-03-01 00:00:00','Soldes printemps'),
(5,159.99,149.99,'2024-04-01 00:00:00','Promo running'),
(6,199.99,189.99,'2024-04-01 00:00:00','Promo running'),
(19,1599.00,1499.00,'2024-03-15 00:00:00','Ajustement marché'),
(22,1349.00,1299.00,'2024-04-01 00:00:00','Soldes gaming'),
(24,1399.00,1349.00,'2024-02-15 00:00:00','Concurrence'),
(26,349.99,329.99,'2024-05-01 00:00:00','Promo audio'),
(29,679.00,649.00,'2024-04-15 00:00:00','Réajustement'),
(30,999.00,949.00,'2024-05-01 00:00:00','Promo smartphone'),
(31,1149.00,1099.00,'2024-05-01 00:00:00','Promo smartphone'),
(32,729.99,699.99,'2024-04-01 00:00:00','Promo gaming'),
(33,449.00,369.00,'2024-03-01 00:00:00','Déstockage'),
(1,749.99,769.99,'2024-06-01 00:00:00','Hausse composants'),
(2,899.00,919.00,'2024-06-01 00:00:00','Hausse composants'),
(14,149.00,139.00,'2024-06-15 00:00:00','Promo parfums'),
(38,89.99,79.99,'2024-07-01 00:00:00','Soldes été'),
(39,159.00,149.00,'2024-07-01 00:00:00','Soldes été');
