"""
Genere la documentation metier PDF pour la base ecommerce.
"""
from fpdf import FPDF
from pathlib import Path

OUT_PATH = Path(__file__).parent / "doc_metier_ecommerce.pdf"
W = 190  # largeur utile de la page


class DocPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_fill_color(37, 99, 235)
        self.set_text_color(255, 255, 255)
        self.cell(W, 9, "Documentation Metier - Plateforme E-Commerce", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(W, 10, f"Page {self.page_no()}", align="C")

    def section_title(self, title):
        self.ln(4)
        self.set_font("Helvetica", "B", 12)
        self.set_fill_color(239, 246, 255)
        self.set_draw_color(37, 99, 235)
        self.set_line_width(0.5)
        self.cell(W, 8, f"  {title}", fill=True, border="L", new_x="LMARGIN", new_y="NEXT")
        self.set_line_width(0.2)
        self.ln(2)

    def subsection(self, title):
        self.ln(2)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(37, 99, 235)
        self.cell(W, 6, title, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)

    def body(self, text):
        self.set_font("Helvetica", "", 9)
        self.multi_cell(W, 5, text)
        self.ln(1)

    def formula_box(self, name, formula, explanation=""):
        self.set_fill_color(248, 250, 252)
        self.set_draw_color(200, 210, 220)
        self.set_font("Helvetica", "B", 9)
        self.cell(W, 6, f"  {name}", fill=True, border=1, new_x="LMARGIN", new_y="NEXT")
        self.set_font("Courier", "", 9)
        self.set_fill_color(241, 245, 249)
        self.multi_cell(W, 5, f"  {formula}", fill=True, border="LRB")
        if explanation:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(80, 80, 80)
            self.multi_cell(W, 5, f"  => {explanation}")
            self.set_text_color(0, 0, 0)
        self.ln(2)

    def table_header(self, cols):
        self.set_font("Helvetica", "B", 8)
        self.set_fill_color(37, 99, 235)
        self.set_text_color(255, 255, 255)
        for label, w in cols:
            self.cell(w, 6, label, fill=True, border=1)
        self.ln()
        self.set_text_color(0, 0, 0)

    def table_row(self, values, widths, bold_first=False, fill=False):
        self.set_fill_color(248, 250, 252)
        for i, (val, w) in enumerate(zip(values, widths)):
            self.set_font("Helvetica", "B" if (bold_first and i == 0) else "", 8)
            self.cell(w, 5, val, border="B", fill=fill)
        self.ln()

    def rule_item(self, number, rule):
        self.set_font("Helvetica", "B", 9)
        x = self.get_x()
        self.cell(7, 5, f"{number}.")
        self.set_font("Helvetica", "", 9)
        self.multi_cell(W - 7, 5, rule)
        self.ln(1)


pdf = DocPDF()
pdf.set_auto_page_break(auto=True, margin=20)
pdf.add_page()

# ══════════════════════════════════════════════════════════
# 1. ABREVIATIONS & SYNONYMES
# ══════════════════════════════════════════════════════════
pdf.section_title("1. Abreviations, Termes & Synonymes")

pdf.subsection("1.1 Abreviations financieres")
cols_abbrev = [("Abreviation", 28), ("Signification complete", 80), ("Synonymes acceptes", 82)]
pdf.table_header(cols_abbrev)
rows_fin = [
    ("CA",        "Chiffre d'Affaires (montant_ttc total)",       "revenus, ventes totales, turnover, recettes"),
    ("CA HT",     "Chiffre d'Affaires Hors Taxes (montant_ht)",   "revenus HT, ventes HT, CA brut"),
    ("HT",        "Hors Taxes",                                    "avant taxe, sans TVA, prix net"),
    ("TTC",       "Toutes Taxes Comprises",                        "prix final, prix client, avec TVA"),
    ("TVA",       "Taxe sur la Valeur Ajoutee",                    "taxe, VAT, impot indirect"),
    ("marge",     "Marge brute = prix_vente_ht - prix_achat_ht",  "benefice, profit, gain"),
    ("taux marge","Marge / Prix vente HT x 100",                  "pourcentage marge, ratio marge"),
    ("panier",    "Panier moyen = CA / nb commandes",             "valeur moyenne commande, AOV, ticket moyen"),
    ("AOV",       "Average Order Value (panier moyen)",           "panier moyen, ticket moyen"),
    ("GMV",       "Gross Merchandise Value (CA brut total)",      "volume marchandise, total ventes brut"),
]
for i, row in enumerate(rows_fin):
    pdf.table_row(row, [28, 80, 82], bold_first=True, fill=(i % 2 == 0))
pdf.ln(3)

pdf.subsection("1.2 Abreviations logistiques & operationnelles")
pdf.table_header(cols_abbrev)
rows_log = [
    ("OTD",       "On-Time Delivery (livraison a temps)",         "taux ponctualite, livraison dans les delais"),
    ("SKU",       "Stock Keeping Unit (reference produit)",       "reference, code produit, article"),
    ("NPS",       "Net Promoter Score (satisfaction)",            "score satisfaction, rating moyen, note"),
    ("SAV",       "Service Apres-Vente (tickets_support)",        "support, reclamations, assistance client"),
    ("delai J+N", "Delai livraison en N jours",                   "jours, business days, lead time"),
    ("taux retour","Retours / Commandes livrees x 100",           "% retours, return rate, taux remboursement"),
    ("CTR",       "Click-Through Rate (taux de clic)",            "taux clic, conversion"),
    ("LTV",       "Lifetime Value (valeur client sur duree)",     "valeur vie client, revenu client total"),
]
for i, row in enumerate(rows_log):
    pdf.table_row(row, [28, 80, 82], bold_first=True, fill=(i % 2 == 0))
pdf.ln(3)

pdf.subsection("1.3 Synonymes des noms de tables / entites metier")
pdf.table_header([("Terme metier (table DB)", 50), ("Synonymes et variantes acceptees", 140)])
synonyms_table = [
    ("commandes",          "orders, achats, ventes, transactions, bons de commande"),
    ("lignes_commande",    "detail commande, articles achetes, items, contenu panier"),
    ("clients",            "acheteurs, customers, utilisateurs, membres, comptes"),
    ("produits",           "articles, items, references, SKU, marchandises"),
    ("categories",         "familles, rayons, segments, types produit, rubriques"),
    ("marques",            "brands, fabricants, editeurs, fournisseurs marque"),
    ("paiements",          "reglements, transactions financieres, encaissements, virements"),
    ("livraisons",         "expeditions, envois, colis, shipping, transport"),
    ("retours",            "remboursements, refunds, retours SAV, renvois, retractations"),
    ("avis",               "notes, evaluations, reviews, commentaires, ratings, feedback"),
    ("stocks",             "inventaire, disponibilite, quantites, niveaux stock"),
    ("promotions",         "codes promo, remises, reductions, discounts, coupons, offres"),
    ("tickets_support",    "reclamations, SAV, incidents, demandes support, litiges"),
    ("transporteurs",      "livreurs, carriers, prestataires livraison, courriers"),
    ("approvisionnements", "reappro, commandes fournisseur, achats fournisseur, entrees stock"),
    ("historique_prix",    "evolution prix, tarifs historiques, changements de prix, grille tarifaire"),
    ("moyens_paiement",    "modes paiement, methodes paiement, CB, PayPal, virement"),
    ("adresses",           "coordonnees, adresse livraison, adresse facturation"),
]
for i, (term, syns) in enumerate(synonyms_table):
    fill = i % 2 == 0
    pdf.set_fill_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(50, 5, term, border="B", fill=fill)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(140, 5, syns, border="B", fill=fill, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

# ══════════════════════════════════════════════════════════
# 2. FORMULES FINANCIERES
# ══════════════════════════════════════════════════════════
pdf.add_page()
pdf.section_title("2. Formules & Metriques Financieres")

pdf.formula_box(
    "Chiffre d'Affaires TTC (CA)",
    "CA = SUM(montant_ttc) FROM commandes WHERE statut != 'annulee'",
    "Inclure uniquement les commandes non annulees. Synonymes : revenus, ventes totales, turnover."
)
pdf.formula_box(
    "Chiffre d'Affaires Hors Taxes (CA HT)",
    "CA_HT = SUM(montant_ht) FROM commandes WHERE statut != 'annulee'",
    "Utiliser pour comparer entre pays (taux TVA differents). Synonymes : ventes HT, CA brut."
)
pdf.formula_box(
    "TVA collectee",
    "TVA = SUM(montant_tva) FROM commandes WHERE statut != 'annulee'",
    "= CA TTC - CA HT. Taux standard France : 20%. Alimentation/livres : 5.5%."
)
pdf.formula_box(
    "Panier Moyen (AOV - Average Order Value)",
    "Panier_moyen = SUM(montant_ttc) / COUNT(id_commande) FROM commandes",
    "Valeur moyenne d'une commande. Synonymes : ticket moyen, AOV, average order value."
)
pdf.formula_box(
    "Marge Brute par Produit (%)",
    "Marge% = (prix_ht - prix_achat_ht) / prix_ht * 100\n  prix_achat_ht vient de approvisionnements.prix_unitaire_ht",
    "Exprimee en %. Une marge > 30% est consideree bonne en e-commerce."
)
pdf.formula_box(
    "CA par Categorie",
    "SELECT c.nom, SUM(lc.quantite * lc.prix_unitaire_ht * (1 + lc.tva_pct/100)) AS ca\n  FROM lignes_commande lc JOIN produits p ON lc.id_produit=p.id_produit\n  JOIN categories c ON p.id_categorie=c.id_categorie GROUP BY c.nom",
    "Jointure obligatoire : lignes_commande -> produits -> categories."
)
pdf.formula_box(
    "Remise totale accordee",
    "Remise_totale = SUM(remise_montant) FROM commandes\n  Ou : SUM(prix_unitaire_ht * quantite * remise_pct / 100) FROM lignes_commande",
    "remise_pct = pourcentage de remise par ligne. remise_montant = remise globale commande."
)
pdf.formula_box(
    "Revenu net apres remises",
    "Revenu_net = SUM(montant_ttc) - SUM(remise_montant) FROM commandes",
    "CA reel encaisse apres toutes les remises et promotions."
)
pdf.formula_box(
    "Croissance CA (variation entre periodes)",
    "Croissance% = (CA_periode_N - CA_periode_N1) / CA_periode_N1 * 100",
    "Ex: CA jan 2025 vs jan 2024. Synonymes : evolution, variation, tendance, croissance."
)
pdf.formula_box(
    "Valeur Totale du Stock (valorisation)",
    "Valeur_stock = SUM(s.quantite * p.prix_ht)\n  FROM stocks s JOIN produits p ON s.id_produit = p.id_produit",
    "Prix de vente HT applique au stock disponible."
)

# ══════════════════════════════════════════════════════════
# 3. METRIQUES OPERATIONNELLES
# ══════════════════════════════════════════════════════════
pdf.add_page()
pdf.section_title("3. Metriques Operationnelles & Logistiques")

pdf.formula_box(
    "Delai de Livraison Moyen (en jours)",
    "Delai_moy = AVG(EXTRACT(DAY FROM date_livraison_reelle - date_expedition))\n  FROM livraisons WHERE statut = 'livre'",
    "Synonymes : lead time, temps livraison, delai expedition. Cible < 3 jours."
)
pdf.formula_box(
    "Taux de Livraison a Temps (OTD)",
    "OTD% = COUNT(*) FILTER(WHERE date_livraison_reelle <= date_livraison_prevue)\n  / COUNT(*) * 100 FROM livraisons WHERE statut = 'livre'",
    "On-Time Delivery. Cible : > 95%. Alerte si < 90%."
)
pdf.formula_box(
    "Retard moyen de livraison",
    "Retard_moy = AVG(EXTRACT(DAY FROM date_livraison_reelle - date_livraison_prevue))\n  FROM livraisons WHERE date_livraison_reelle > date_livraison_prevue",
    "En jours. Filtre uniquement les livraisons en retard."
)
pdf.formula_box(
    "Taux de Retour",
    "Taux_retour% = COUNT(DISTINCT r.id_commande) / COUNT(DISTINCT c.id_commande) * 100\n  FROM retours r, commandes c WHERE c.statut = 'livree'",
    "Alerte si > 5%. Motifs : defectueux, non conforme, changement d'avis, erreur commande."
)
pdf.formula_box(
    "Note Moyenne Satisfaction (NPS)",
    "Note_moy = AVG(note) FROM avis WHERE valide = TRUE",
    "Echelle 1-5. Synonymes : rating moyen, score satisfaction, avis clients. Cible : > 4.0."
)
pdf.formula_box(
    "Taux de Rupture de Stock",
    "Rupture% = COUNT(*) FILTER(WHERE quantite = 0) / COUNT(*) * 100 FROM stocks",
    "Synonymes : out-of-stock, disponibilite, taux indisponibilite. Cible : 0%."
)
pdf.formula_box(
    "Taux d'Utilisation des Promotions",
    "Taux_promo% = COUNT(*) FILTER(WHERE id_promo IS NOT NULL)\n  / COUNT(*) * 100 FROM commandes",
    "Part des commandes avec code promo. Normal : 10-30%. Signal d'alerte si > 50%."
)
pdf.formula_box(
    "Tickets SAV par commande",
    "Tickets_ratio = COUNT(t.id_ticket) / COUNT(DISTINCT c.id_commande) * 100\n  FROM tickets_support t, commandes c",
    "Cible < 3%. Signal qualite produit/service. Synonymes : taux reclamation, ratio SAV."
)

# ══════════════════════════════════════════════════════════
# 4. REGLES METIER
# ══════════════════════════════════════════════════════════
pdf.add_page()
pdf.section_title("4. Regles Metier")

pdf.subsection("4.1 Calcul du CA - Regles absolues")
pdf.rule_item(1, "Le CA officiel EXCLUT les commandes au statut 'annulee'. Statuts valides : 'livree', 'expediee', 'en_cours', 'payee'.")
pdf.rule_item(2, "CA TTC = montant_ht + montant_tva + frais_livraison - remise_montant.")
pdf.rule_item(3, "Pour comparer entre pays, utiliser montant_ht (hors TVA) car les taux varient.")
pdf.rule_item(4, "TVA standard France : 20%. Taux reduits : 5.5% (alimentation de base, livres), 10% (restauration).")
pdf.rule_item(5, "Le GMV (Gross Merchandise Value) inclut TOUTES les commandes, meme annulees.")

pdf.subsection("4.2 Gestion des stocks")
pdf.rule_item(1, "Alerte stock bas : quantite < quantite_min (seuil alerte reapprovisionnement).")
pdf.rule_item(2, "Rupture de stock : quantite = 0 (produit indisponible a la vente).")
pdf.rule_item(3, "Sur-stock : quantite > quantite_max (immobilisation de capital inutile).")
pdf.rule_item(4, "Taux rotation stock = CA_HT annuel / valeur_stock_moyen (plus c'est eleve, mieux c'est).")

pdf.subsection("4.3 Livraison et transporteurs")
pdf.rule_item(1, "Livraison en retard = date_livraison_reelle > date_livraison_prevue.")
pdf.rule_item(2, "Livraison gratuite si montant_ttc >= transporteur.gratuit_a_partir.")
pdf.rule_item(3, "Delai contractuel : entre delai_min_jours et delai_max_jours selon transporteur.")
pdf.rule_item(4, "Colissimo : 2-5 jours, gratuit des 49.99 EUR. Chronopost : 1-2 jours.")

pdf.subsection("4.4 Promotions")
pdf.rule_item(1, "Type 'pourcentage' : remise = montant_commande * valeur / 100.")
pdf.rule_item(2, "Type 'fixe' : remise = valeur (en euros, deduire du total).")
pdf.rule_item(3, "Promo active : actif=TRUE ET date_debut <= NOW() <= date_fin ET (nb_utilisations_actuel < nb_utilisations_max OU nb_utilisations_max IS NULL).")
pdf.rule_item(4, "Condition d'application : montant_ttc >= montant_min.")

pdf.subsection("4.5 Retours et remboursements")
pdf.rule_item(1, "Delai legal de retractation : 14 jours apres reception (directive europeenne 2011/83/UE).")
pdf.rule_item(2, "Retour rembourse : statut = 'rembourse'. Montant dans retours.montant_rembourse.")
pdf.rule_item(3, "Motifs : 'defectueux', 'non conforme', 'changement d'avis', 'erreur commande'.")
pdf.rule_item(4, "Un retour impacte le stock : la quantite doit etre reinjectee apres traitement.")

# ══════════════════════════════════════════════════════════
# 5. STATUTS ET VALEURS ENUMEREES
# ══════════════════════════════════════════════════════════
pdf.section_title("5. Statuts & Valeurs Enumerees")

pdf.subsection("5.1 Statuts des commandes")
pdf.body(
    "en_cours   : commande passee, paiement en attente\n"
    "payee      : paiement confirme, preparation en cours\n"
    "expediee   : colis remis au transporteur\n"
    "livree     : livraison confirmee au client\n"
    "annulee    : commande annulee -> EXCLURE du CA\n"
    "retournee  : retour total accepte"
)

pdf.subsection("5.2 Statuts des livraisons")
pdf.body(
    "en_preparation : picking/packing en entrepot\n"
    "expedie        : prise en charge transporteur\n"
    "en_transit     : colis en route\n"
    "livre          : livraison confirmee\n"
    "retourne       : colis retourne expediteur"
)

pdf.subsection("5.3 Statuts des paiements")
pdf.body(
    "capture    : paiement encaisse (etat normal)\n"
    "en_attente : autorisation recue, capture non faite\n"
    "rembourse  : suite a retour accepte\n"
    "echoue     : refuse par la banque"
)

pdf.subsection("5.4 Codes moyens de paiement")
pdf.body(
    "VISA / MASTERCARD / AMEX : cartes bancaires\n"
    "PAYPAL                   : portefeuille electronique\n"
    "VIREMENT                 : virement bancaire (B2B)\n"
    "CHEQUE                   : paiement par cheque\n"
    "CRYPTO                   : cryptomonnaie"
)

# ══════════════════════════════════════════════════════════
# 6. ANALYSE TEMPORELLE
# ══════════════════════════════════════════════════════════
pdf.add_page()
pdf.section_title("6. Formules d'Analyse Temporelle")

pdf.formula_box(
    "CA sur une periode donnee",
    "SELECT SUM(montant_ttc) FROM commandes\n  WHERE date_commande BETWEEN '2024-01-01' AND '2024-12-31'\n  AND statut != 'annulee'",
    "Toujours filtrer sur date_commande. Synonymes : revenus periode, ventes sur la periode."
)
pdf.formula_box(
    "Evolution mensuelle du CA",
    "SELECT DATE_TRUNC('month', date_commande) AS mois,\n  COUNT(*) AS nb_commandes, SUM(montant_ttc) AS ca\n  FROM commandes WHERE statut != 'annulee'\n  GROUP BY mois ORDER BY mois",
    "Pour analyser les tendances, saisonnalite, pics de vente."
)
pdf.formula_box(
    "Chute des ventes entre deux dates",
    "SELECT mois, nb_commandes, ca,\n  LAG(ca) OVER (ORDER BY mois) AS ca_mois_precedent,\n  ROUND((ca - LAG(ca) OVER (ORDER BY mois)) / LAG(ca) OVER (ORDER BY mois) * 100, 1) AS variation_pct\n  FROM (SELECT DATE_TRUNC('month', date_commande) mois, SUM(montant_ttc) ca, COUNT(*) nb_commandes\n  FROM commandes GROUP BY mois) t ORDER BY mois",
    "Utiliser LAG() pour comparer mois par mois. Variation negative = chute des ventes."
)
pdf.formula_box(
    "Comparaison annee N vs N-1",
    "SELECT EXTRACT(YEAR FROM date_commande) AS annee,\n  SUM(montant_ttc) AS ca, COUNT(*) AS nb_commandes\n  FROM commandes WHERE statut != 'annulee'\n  GROUP BY annee ORDER BY annee",
    "Synonym: comparaison YoY (Year over Year), evolution annuelle."
)
pdf.formula_box(
    "Nouveaux clients par mois",
    "SELECT DATE_TRUNC('month', date_inscription) AS mois,\n  COUNT(*) AS nouveaux_clients\n  FROM clients GROUP BY mois ORDER BY mois",
    "Mesure l'acquisition client. date_inscription dans la table clients."
)

pdf.section_title("7. Periodes Cles du Calendrier E-Commerce")
pdf.body(
    "Q1 (Janvier - Mars)    : soldes d'hiver, Saint-Valentin (14 fev)\n"
    "Q2 (Avril - Juin)      : printemps, fete des meres (dernier dim mai)\n"
    "Q3 (Juillet - Sept)    : soldes d'ete, rentree scolaire (aout-sept)\n"
    "Q4 (Octobre - Decembre): Black Friday + Cyber Monday + Noel -> PIC MAXIMAL\n"
    "Black Friday           : dernier vendredi de novembre\n"
    "Cyber Monday           : lundi apres Black Friday\n"
    "Soldes France          : 2 fois/an, 4 semaines (janvier et juillet)"
)

# ══════════════════════════════════════════════════════════
# 8. KPIs DE PILOTAGE
# ══════════════════════════════════════════════════════════
pdf.add_page()
pdf.section_title("8. Tableau de Bord des KPIs")

kpis = [
    ("CA Mensuel",         "SUM(montant_ttc) / mois",                "Revenus",         "> N-1"),
    ("Panier Moyen",       "CA / nb commandes",                       "Valeur client",   "> 80 EUR"),
    ("Taux Retour",        "Retours / Livrees x 100",                 "Qualite produit", "< 5%"),
    ("Delai Livraison",    "AVG(livree - expediee)",                  "Logistique",      "< 3 jours"),
    ("OTD",                "Livrees a temps / Total x 100",           "Ponctualite",     "> 95%"),
    ("Note Moyenne",       "AVG(note) avis valides",                  "Satisfaction",    "> 4.0/5"),
    ("Stock Rupture",      "COUNT(stocks WHERE qte=0)",               "Disponibilite",   "= 0"),
    ("Tickets SAV",        "Tickets / Commandes x 100",               "Service client",  "< 3%"),
    ("Taux Promo",         "Commandes avec promo / Total x 100",      "Promotions",      "10-30%"),
    ("Marge Moyenne",      "(prix_vente - prix_achat) / prix_vente",  "Rentabilite",     "> 30%"),
    ("Nouveaux Clients",   "COUNT(clients inscrits / mois)",          "Acquisition",     "croissance"),
    ("LTV Client",         "CA total / nb clients actifs",            "Fidelisation",    "Max"),
]

pdf.table_header([("KPI", 42), ("Formule / Source", 68), ("Domaine", 38), ("Cible", 42)])
for i, (kpi, formula, domaine, cible) in enumerate(kpis):
    fill = i % 2 == 0
    pdf.set_fill_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(42, 5, kpi, border="B", fill=fill)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(68, 5, formula, border="B", fill=fill)
    pdf.cell(38, 5, domaine, border="B", fill=fill)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(37, 99, 235)
    pdf.cell(42, 5, cible, border="B", fill=fill, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

pdf.output(str(OUT_PATH))
print(f"PDF genere : {OUT_PATH}")
