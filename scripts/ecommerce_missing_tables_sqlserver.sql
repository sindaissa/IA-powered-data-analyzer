USE ecommerce_db;
GO

IF OBJECT_ID('approvisionnements','U') IS NOT NULL DROP TABLE approvisionnements;
IF OBJECT_ID('fournisseurs','U') IS NOT NULL DROP TABLE fournisseurs;
IF OBJECT_ID('avis','U') IS NOT NULL DROP TABLE avis;
IF OBJECT_ID('retours','U') IS NOT NULL DROP TABLE retours;
IF OBJECT_ID('tickets_support','U') IS NOT NULL DROP TABLE tickets_support;
IF OBJECT_ID('historique_prix','U') IS NOT NULL DROP TABLE historique_prix;
GO

CREATE TABLE fournisseurs (
    id_fournisseur INT IDENTITY(1,1) PRIMARY KEY,
    nom            NVARCHAR(150) NOT NULL,
    contact        NVARCHAR(100),
    email          NVARCHAR(150),
    telephone      NVARCHAR(30),
    id_pays        NCHAR(2),
    actif          BIT NOT NULL DEFAULT 1,
    FOREIGN KEY (id_pays) REFERENCES pays(code_iso)
);
GO

INSERT INTO fournisseurs (nom,contact,email,telephone,id_pays) VALUES
(N'Tech Distribution Europe',N'Jean-Marc Rivière',N'jm.riviere@techde.eu',N'+33144556677',N'FR'),
(N'Samsung France SAS',N'Park Hyun-soo',N'contact@samsung.fr',N'+33155667788',N'FR'),
(N'Apple Premium Reseller',N'Thomas Cook',N'thomas.cook@applepr.eu',N'+33166778899',N'GB'),
(N'Sony Europe BV',N'Maria Schmidt',N'm.schmidt@sony.eu',N'+49302345678',N'DE'),
(N'Nike Wholesale Europe',N'Carlos Mendez',N'wholesale@nike.eu',N'+31204567890',N'NL'),
(N'Adidas AG Distribution',N'Hans Becker',N'h.becker@adidas.de',N'+49214890000',N'DE'),
(N'IKEA Supply AG',N'Ingrid Larsson',N'supply@ikea.com',N'+46812345678',N'SE'),
(N'Nestlé Trade FR',N'Sophie Blanc',N's.blanc@nestle.fr',N'+33388990011',N'CH'),
(N'Danone Distribution',N'Pierre Dubois',N'p.dubois@danone.fr',N'+33155001122',N'FR'),
(N'Lego Group DK',N'Lars Nielsen',N'wholesale@lego.dk',N'+4579502300',N'DK'),
(N'Microsoft Licensing',N'Emily Johnson',N'emily.j@microsoft.com',N'+33144332211',N'US'),
(N'Dell Technologies FR',N'Marc Antoine',N'm.antoine@dell.com',N'+33144556600',N'FR'),
(N'Philips Consumer',N'Jan de Vries',N'j.devries@philips.com',N'+31204445566',N'NL'),
(N'L''Oréal Wholesale',N'Isabelle Morin',N'i.morin@loreal.com',N'+33147563214',N'FR'),
(N'Chanel Distribution',N'Claire Petit',N'c.petit@chanel.com',N'+33144001122',N'FR'),
(N'Dyson Direct',N'Oliver Brown',N'o.brown@dyson.com',N'+441332000000',N'GB'),
(N'Garmin Europe',N'Tobias Wolf',N't.wolf@garmin.eu',N'+41315670000',N'CH'),
(N'Decathlon Supply',N'Jean Lefort',N'supply@decathlon.com',N'+33320204040',N'FR'),
(N'Lacoste International',N'Henri Moreau',N'h.moreau@lacoste.com',N'+33144778800',N'FR'),
(N'GoPro EMEA',N'Anna Kovac',N'a.kovac@gopro.eu',N'+31207654321',N'NL');
GO

CREATE TABLE approvisionnements (
    id_appro           INT IDENTITY(1,1) PRIMARY KEY,
    id_fournisseur     INT NOT NULL,
    id_produit         INT NOT NULL,
    quantite           INT NOT NULL,
    prix_unitaire_ht   DECIMAL(10,2) NOT NULL,
    date_commande      DATE NOT NULL,
    date_livr_prevue   DATE,
    date_livr_reelle   DATE,
    statut             NVARCHAR(20) NOT NULL DEFAULT N'commandé' CHECK (statut IN (N'commandé',N'en_transit',N'reçu',N'annulé')),
    notes              NVARCHAR(MAX),
    FOREIGN KEY (id_fournisseur) REFERENCES fournisseurs(id_fournisseur),
    FOREIGN KEY (id_produit) REFERENCES produits(id_produit)
);
GO

INSERT INTO approvisionnements (id_fournisseur,id_produit,quantite,prix_unitaire_ht,date_commande,date_livr_prevue,date_livr_reelle,statut) VALUES
(2,1,200,520.00,'2024-01-02','2024-01-15','2024-01-14',N'reçu'),
(3,2,150,620.00,'2024-01-05','2024-01-20','2024-01-19',N'reçu'),
(4,3,300,190.00,'2024-01-08','2024-01-22','2024-01-21',N'reçu'),
(4,4,80,850.00,'2024-01-10','2024-01-25','2024-01-24',N'reçu'),
(5,5,400,95.00,'2024-02-01','2024-02-15','2024-02-14',N'reçu'),
(6,6,350,120.00,'2024-02-05','2024-02-18','2024-02-17',N'reçu'),
(7,9,50,140.00,'2024-02-10','2024-02-28','2024-02-27',N'reçu'),
(13,10,150,150.00,'2024-02-15','2024-03-01','2024-02-28',N'reçu'),
(14,13,500,18.00,'2024-03-01','2024-03-15','2024-03-14',N'reçu'),
(15,14,100,95.00,'2024-03-05','2024-03-20','2024-03-19',N'reçu'),
(8,15,1000,1.80,'2024-03-10','2024-03-20','2024-03-19',N'reçu'),
(9,16,800,2.50,'2024-03-12','2024-03-22','2024-03-21',N'reçu'),
(10,17,200,38.00,'2024-03-15','2024-04-01','2024-03-30',N'reçu'),
(11,18,300,65.00,'2024-04-01','2024-04-15','2024-04-14',N'reçu'),
(12,19,30,980.00,'2024-04-05','2024-04-20','2024-04-19',N'reçu'),
(16,29,60,420.00,'2024-04-10','2024-04-25',NULL,N'en_transit'),
(17,32,100,470.00,'2024-05-01','2024-05-15',NULL,N'en_transit'),
(18,35,300,8.50,'2024-05-05','2024-05-18',NULL,N'commandé'),
(19,36,200,58.00,'2024-05-10','2024-05-25',NULL,N'commandé'),
(20,33,80,290.00,'2024-05-15','2024-05-30',NULL,N'commandé');
GO

CREATE TABLE avis (
    id_avis      INT IDENTITY(1,1) PRIMARY KEY,
    id_client    INT NOT NULL,
    id_produit   INT NOT NULL,
    id_commande  INT NOT NULL,
    note         TINYINT NOT NULL CHECK (note BETWEEN 1 AND 5),
    titre        NVARCHAR(150),
    commentaire  NVARCHAR(MAX),
    date_avis    DATETIME2 NOT NULL DEFAULT GETDATE(),
    valide       BIT NOT NULL DEFAULT 1,
    FOREIGN KEY (id_client)   REFERENCES clients(id_client),
    FOREIGN KEY (id_produit)  REFERENCES produits(id_produit),
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande)
);
GO

INSERT INTO avis (id_client,id_produit,id_commande,note,titre,commentaire,date_avis) VALUES
(1,1,1,5,N'Excellent smartphone',N'Très satisfait, écran superbe et batterie longue durée.','2024-01-15 10:30:00'),
(2,3,2,4,N'Bon casque audio',N'Qualité sonore remarquable, réduction de bruit efficace.','2024-01-20 14:00:00'),
(3,6,3,5,N'Parfait pour le running',N'Légères et confortables, je recommande vivement.','2024-01-25 09:15:00'),
(4,4,4,4,N'Très belle TV',N'Image OLED magnifique, installation facile.','2024-01-28 16:30:00'),
(5,3,5,3,N'Bon mais cher',N'Qualité correcte mais le prix est élevé.','2024-02-05 11:00:00'),
(6,7,6,4,N'Blazer de qualité',N'Coupe parfaite, tissu agréable.','2024-02-10 13:45:00'),
(7,17,7,5,N'Super jeu de société',N'Toute la famille adore, excellente qualité.','2024-02-12 15:00:00'),
(8,2,8,5,N'iPhone parfait',N'Meilleur téléphone que j''ai eu.','2024-02-18 10:00:00'),
(9,5,9,4,N'Bonnes chaussures',N'Confortables et belles, taille conforme.','2024-02-22 12:30:00'),
(10,14,10,5,N'Parfum magnifique',N'Senteur envoûtante, tient toute la journée.','2024-02-25 09:00:00'),
(11,10,11,4,N'Friteuse efficace',N'Cuisine rapide et sans huile, très pratique.','2024-03-05 14:15:00'),
(12,19,12,5,N'PC portable haut de gamme',N'Performances excellentes pour le travail.','2024-03-10 11:30:00'),
(13,40,13,4,N'Sweat confortable',N'Belle qualité, coupe moderne.','2024-03-08 16:00:00'),
(14,33,14,3,N'Caméra correcte',N'Bonne qualité vidéo mais interface complexe.','2024-03-12 10:45:00'),
(15,8,15,5,N'Robe magnifique',N'Exactement comme sur la photo, très joli tissu.','2024-03-18 13:00:00'),
(16,26,16,4,N'Bon casque',N'Son de qualité, confortable pour de longues sessions.','2024-03-22 15:30:00'),
(17,11,17,4,N'Perceuse performante',N'Puissante et maniable, batterie durable.','2024-03-28 09:30:00'),
(18,32,18,5,N'Montre GPS top',N'Précision GPS remarquable, design élégant.','2024-04-05 11:00:00'),
(19,29,19,4,N'Aspirateur efficace',N'Aspiration puissante, détecte bien la poussière.','2024-04-08 14:00:00'),
(20,42,20,5,N'Tablette parfaite',N'Écran superbe, très fluide pour tous usages.','2024-04-12 10:30:00'),
(21,43,21,4,N'Apple Watch pratique',N'Suivi santé complet, autonomie correcte.','2024-04-18 13:45:00'),
(22,30,22,5,N'Xiaomi excellent',N'Rapport qualité-prix imbattable.','2024-04-22 09:15:00'),
(23,13,23,3,N'Sérum correct',N'Légère amélioration, mais résultats lents.','2024-04-28 16:00:00'),
(24,21,24,4,N'Bon PC portable',N'Performances solides pour le prix.','2024-05-05 11:30:00'),
(25,31,25,5,N'Oppo Find X6 Pro',N'Appareil photo exceptionnel, écran sublime.','2024-05-10 14:00:00'),
(26,7,26,4,N'Blazer élégant',N'Bonne qualité, parfait pour le bureau.','2024-05-14 10:00:00'),
(27,36,27,4,N'Jean bien coupé',N'Taille fidèle, jeans confortable.','2024-05-18 13:30:00'),
(28,27,28,5,N'Enceinte puissante',N'Son incroyable, portable et résistante.','2024-05-22 15:00:00'),
(29,5,29,4,N'Chaussures confortables',N'Légères et respirantes pour courir.','2024-05-28 09:45:00'),
(30,24,30,5,N'Canon EOS 90D',N'Photos nettes et détaillées, autofocus rapide.','2024-06-05 11:00:00');
GO

CREATE TABLE retours (
    id_retour          INT IDENTITY(1,1) PRIMARY KEY,
    id_commande        INT NOT NULL,
    id_produit         INT NOT NULL,
    quantite           INT NOT NULL DEFAULT 1,
    motif              NVARCHAR(20) NOT NULL CHECK (motif IN (N'défectueux',N'non_conforme',N'changement_avis',N'erreur_commande',N'autre')),
    description        NVARCHAR(MAX),
    statut             NVARCHAR(20) NOT NULL DEFAULT N'demandé' CHECK (statut IN (N'demandé',N'approuvé',N'reçu',N'remboursé',N'refusé')),
    date_demande       DATETIME2 NOT NULL DEFAULT GETDATE(),
    date_traitement    DATETIME2,
    montant_rembourse  DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande),
    FOREIGN KEY (id_produit)  REFERENCES produits(id_produit)
);
GO

INSERT INTO retours (id_commande,id_produit,quantite,motif,description,statut,date_demande,date_traitement,montant_rembourse) VALUES
(40,22,1,N'défectueux',N'PC portable ne démarre plus après 2 jours',N'remboursé','2024-07-18 10:00:00','2024-07-22 14:00:00',1558.80),
(39,14,1,N'changement_avis',N'N''en ai pas besoin finalement',N'approuvé','2024-07-12 09:00:00','2024-07-14 11:00:00',539.99),
(5,3,1,N'non_conforme',N'Le casque reçu est une couleur différente',N'remboursé','2024-01-25 15:00:00','2024-01-28 10:00:00',335.99),
(8,2,1,N'défectueux',N'Ecran avec des pixels morts',N'approuvé','2024-02-10 11:00:00','2024-02-12 14:00:00',1079.00),
(15,8,1,N'erreur_commande',N'J''ai commandé la mauvaise taille',N'remboursé','2024-03-15 09:30:00','2024-03-17 11:00:00',41.99),
(20,42,1,N'changement_avis',N'Finalement j''en avais déjà une',N'demandé','2024-04-12 10:00:00',NULL,0),
(30,24,1,N'défectueux',N'Objectif rayé à la réception',N'approuvé','2024-06-02 09:00:00','2024-06-05 14:00:00',1619.00),
(12,19,1,N'non_conforme',N'Caractéristiques différentes de la fiche produit',N'remboursé','2024-03-05 11:00:00','2024-03-08 10:00:00',1799.00),
(22,30,1,N'défectueux',N'Problème de son sur une oreille',N'approuvé','2024-04-22 14:00:00','2024-04-25 11:00:00',1138.80),
(28,27,1,N'erreur_commande',N'Mauvais produit commandé',N'remboursé','2024-05-20 10:00:00','2024-05-22 15:00:00',358.80);
GO

CREATE TABLE tickets_support (
    id_ticket       INT IDENTITY(1,1) PRIMARY KEY,
    id_client       INT NOT NULL,
    id_commande     INT,
    sujet           NVARCHAR(200) NOT NULL,
    description     NVARCHAR(MAX),
    statut          NVARCHAR(20) NOT NULL DEFAULT N'ouvert' CHECK (statut IN (N'ouvert',N'en_cours',N'résolu',N'fermé')),
    priorite        NVARCHAR(10) NOT NULL DEFAULT N'normale' CHECK (priorite IN (N'basse',N'normale',N'haute',N'urgente')),
    date_creation   DATETIME2 NOT NULL DEFAULT GETDATE(),
    date_resolution DATETIME2,
    FOREIGN KEY (id_client)   REFERENCES clients(id_client),
    FOREIGN KEY (id_commande) REFERENCES commandes(id_commande)
);
GO

INSERT INTO tickets_support (id_client,id_commande,sujet,description,statut,priorite,date_creation,date_resolution) VALUES
(1,1,N'Suivi de livraison introuvable',N'Mon numéro de suivi ne fonctionne pas.',N'résolu',N'normale','2024-01-10 09:00:00','2024-01-11 14:00:00'),
(2,2,N'Produit endommagé',N'Le casque Sony est arrivé avec la boîte abîmée.',N'résolu',N'haute','2024-01-16 11:00:00','2024-01-18 10:00:00'),
(3,3,N'Remboursement non reçu',N'Ma demande de remboursement date de 10 jours.',N'résolu',N'urgente','2024-02-05 14:00:00','2024-02-07 16:00:00'),
(4,4,N'Facture incorrecte',N'Le montant sur la facture ne correspond pas.',N'résolu',N'normale','2024-01-22 10:00:00','2024-01-24 11:00:00'),
(5,5,N'Retard de livraison',N'Ma commande est en retard de 5 jours.',N'résolu',N'haute','2024-02-02 09:30:00','2024-02-04 14:00:00'),
(6,NULL,N'Question sur le retour',N'Comment procéder pour retourner un article ?',N'fermé',N'basse','2024-02-10 15:00:00','2024-02-10 17:00:00'),
(7,7,N'Code promo refusé',N'Mon code FRAIS0 n''est pas accepté.',N'résolu',N'normale','2024-02-05 11:00:00','2024-02-06 10:00:00'),
(8,8,N'Mauvaise adresse',N'J''ai mis une mauvaise adresse de livraison.',N'résolu',N'urgente','2024-02-06 08:00:00','2024-02-06 09:00:00'),
(9,NULL,N'Problème de connexion',N'Impossible de me connecter à mon compte.',N'résolu',N'haute','2024-02-12 13:00:00','2024-02-12 15:00:00'),
(10,10,N'Produit non reçu',N'Ma commande indique livrée mais rien reçu.',N'résolu',N'urgente','2024-02-22 10:00:00','2024-02-23 11:00:00'),
(11,11,N'Garantie produit',N'Quelles sont les conditions de garantie ?',N'fermé',N'basse','2024-03-01 14:00:00','2024-03-01 16:00:00'),
(12,12,N'Erreur de paiement',N'J''ai été débité deux fois.',N'résolu',N'urgente','2024-02-25 09:00:00','2024-02-25 14:00:00'),
(13,NULL,N'Modification adresse livraison',N'Puis-je modifier l''adresse après commande ?',N'fermé',N'normale','2024-03-05 11:00:00','2024-03-05 13:00:00'),
(14,14,N'Article manquant',N'Il manque un accessoire dans ma commande.',N'résolu',N'haute','2024-03-10 10:00:00','2024-03-12 14:00:00'),
(15,15,N'Taille incorrecte',N'J''ai reçu une taille S au lieu de M.',N'résolu',N'normale','2024-03-15 09:00:00','2024-03-16 11:00:00'),
(16,NULL,N'Délai de livraison',N'Quels sont les délais pour la Belgique ?',N'fermé',N'basse','2024-03-20 14:00:00','2024-03-20 16:00:00'),
(17,17,N'Pièce manquante',N'La perceuse est livrée sans le chargeur.',N'résolu',N'haute','2024-03-25 10:00:00','2024-03-27 14:00:00'),
(18,18,N'Erreur de référence',N'J''ai reçu le mauvais modèle de montre.',N'résolu',N'haute','2024-03-30 09:00:00','2024-04-01 11:00:00'),
(19,19,N'Accessoire défectueux',N'Le chargeur livré ne fonctionne pas.',N'en_cours',N'normale','2024-04-05 11:00:00',NULL),
(20,20,N'Retour non pris en compte',N'J''ai demandé un retour il y a 3 jours sans réponse.',N'ouvert',N'haute','2024-04-14 14:00:00',NULL);
GO

CREATE TABLE historique_prix (
    id_historique   INT IDENTITY(1,1) PRIMARY KEY,
    id_produit      INT NOT NULL,
    prix_ht_ancien  DECIMAL(10,2) NOT NULL,
    prix_ht_nouveau DECIMAL(10,2) NOT NULL,
    date_changement DATETIME2 NOT NULL DEFAULT GETDATE(),
    motif           NVARCHAR(100),
    FOREIGN KEY (id_produit) REFERENCES produits(id_produit)
);
GO

INSERT INTO historique_prix (id_produit,prix_ht_ancien,prix_ht_nouveau,date_changement,motif) VALUES
(1,799.99,749.99,'2024-01-01',N'Baisse tarifaire début année'),
(2,949.00,899.00,'2024-01-01',N'Baisse tarifaire début année'),
(3,299.99,279.99,'2024-02-01',N'Promotion hiver'),
(4,1299.00,1199.00,'2024-03-01',N'Soldes printemps'),
(5,159.99,149.99,'2024-04-01',N'Promo running'),
(6,199.99,189.99,'2024-04-01',N'Promo running'),
(19,1599.00,1499.00,'2024-03-15',N'Ajustement marché'),
(22,1349.00,1299.00,'2024-04-01',N'Soldes gaming'),
(24,1399.00,1349.00,'2024-02-15',N'Concurrence'),
(26,349.99,329.99,'2024-05-01',N'Promo audio'),
(29,679.00,649.00,'2024-04-15',N'Réajustement'),
(30,999.00,949.00,'2024-05-01',N'Promo smartphone'),
(31,1149.00,1099.00,'2024-05-01',N'Promo smartphone'),
(32,729.99,699.99,'2024-04-01',N'Promo gaming'),
(33,449.00,369.00,'2024-03-01',N'Déstockage'),
(1,749.99,769.99,'2024-06-01',N'Hausse composants'),
(2,899.00,919.00,'2024-06-01',N'Hausse composants'),
(14,149.00,139.00,'2024-06-15',N'Promo parfums'),
(38,89.99,79.99,'2024-07-01',N'Soldes été'),
(39,159.00,149.00,'2024-07-01',N'Soldes été');
GO
