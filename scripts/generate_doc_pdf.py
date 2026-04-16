"""
Génère la documentation métier PDF pour la base olist_db.
Usage : python scripts/generate_doc_pdf.py
"""

from fpdf import FPDF
from pathlib import Path

OUTPUT = Path(__file__).parent.parent / "docs" / "documentation_metier_olist.pdf"
OUTPUT.parent.mkdir(exist_ok=True)


class PDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(80, 80, 80)
        self.cell(0, 8, "AI-Powered Data Analyzer - Documentation Metier Olist", align="C")
        self.ln(4)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()} | Confidentiel - Talan", align="C")

    def chapter_title(self, title):
        self.set_font("Helvetica", "B", 14)
        self.set_fill_color(30, 100, 200)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, title, fill=True, ln=True)
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def section_title(self, title):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(30, 100, 200)
        self.cell(0, 8, title, ln=True)
        self.set_text_color(0, 0, 0)

    def body(self, text):
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 6, text)
        self.ln(2)

    def table_header(self, cols, widths):
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(220, 230, 245)
        self.set_text_color(30, 60, 120)
        for col, w in zip(cols, widths):
            self.cell(w, 7, col, border=1, fill=True)
        self.ln()
        self.set_text_color(0, 0, 0)

    def table_row(self, vals, widths, fill=False):
        self.set_font("Helvetica", "", 9)
        self.set_fill_color(245, 248, 255)
        for v, w in zip(vals, widths):
            self.cell(w, 6, str(v), border=1, fill=fill)
        self.ln()


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

# ─── PAGE DE GARDE ────────────────────────────────────────────────────────────
pdf.set_font("Helvetica", "B", 22)
pdf.set_text_color(30, 100, 200)
pdf.ln(20)
pdf.cell(0, 12, "Documentation Metier", align="C", ln=True)
pdf.cell(0, 12, "Base de Donnees Olist E-Commerce", align="C", ln=True)
pdf.set_font("Helvetica", "", 13)
pdf.set_text_color(80, 80, 80)
pdf.cell(0, 10, "AI-Powered Data Analyzer - Sprint 1", align="C", ln=True)
pdf.ln(5)
pdf.set_font("Helvetica", "I", 10)
pdf.cell(0, 8, "Talan | PFE 2025-2026", align="C", ln=True)
pdf.set_text_color(0, 0, 0)
pdf.ln(15)

pdf.set_font("Helvetica", "", 10)
pdf.set_fill_color(240, 244, 255)
pdf.set_draw_color(180, 200, 240)
pdf.rect(20, pdf.get_y(), 170, 50, "DF")
pdf.set_xy(25, pdf.get_y() + 5)
pdf.set_font("Helvetica", "B", 10)
pdf.cell(0, 7, "Contexte du projet", ln=True)
pdf.set_x(25)
pdf.set_font("Helvetica", "", 10)
pdf.multi_cell(160, 6,
    "Ce document decrit le schema de la base de donnees Olist utilisee dans le cadre "
    "du projet AI-Powered Data Analyzer. Il presente les tables, leurs colonnes, "
    "les relations entre elles, les regles metier et les indicateurs cles. "
    "Il sert de reference pour l'agent IA afin de generer des requetes SQL pertinentes "
    "et de repondre aux questions en langage naturel.")

# ─── SECTION 1 : VUE D'ENSEMBLE ───────────────────────────────────────────────
pdf.add_page()
pdf.chapter_title("1. Vue d'ensemble de la base de donnees")

pdf.body(
    "La base olist_db contient les donnees d'une marketplace bresilienne (Olist) enrichies "
    "avec des donnees meteorologiques (Open-Meteo) et des indicateurs economiques du Bresil "
    "(Banque Mondiale). Elle couvre la periode 2016-2018 avec pres de 100 000 commandes."
)

pdf.section_title("1.1 Statistiques globales")
stats = [
    ("orders",               "Commandes",                "99 441"),
    ("customers",            "Clients uniques",           "99 441"),
    ("order_items",          "Lignes de commande",        "112 650"),
    ("products",             "Produits references",       "32 951"),
    ("sellers",              "Vendeurs",                  "3 095"),
    ("order_reviews",        "Avis clients",              "99 224"),
    ("order_payments",       "Paiements",                 "103 886"),
    ("geolocation",          "Points de geolocalisation", "1 000 163"),
    ("weather_cities",       "Villes meteo",              "20"),
    ("weather_daily",        "Releves meteo quotidiens",  "15 840"),
    ("economic_indicators",  "Indicateurs economiques",   "5"),
    ("economic_data",        "Valeurs economiques",       "126"),
    ("category_translation", "Categories produits",       "71"),
]

pdf.table_header(["Table", "Description metier", "Nb lignes"], [60, 100, 30])
for i, (t, d, n) in enumerate(stats):
    pdf.table_row([t, d, n], [60, 100, 30], fill=(i % 2 == 0))
pdf.ln(5)

pdf.section_title("1.2 Sources de donnees")
pdf.body(
    "- Olist E-Commerce : donnees reelles anonymisees d'une marketplace bresilienne\n"
    "  Source : Kaggle - Brazilian E-Commerce Public Dataset by Olist\n\n"
    "- Open-Meteo : historique meteorologique des 20 principales villes bresiliennes\n"
    "  Variables : temperature (min/max/moy), precipitations, vitesse du vent\n\n"
    "- Banque Mondiale : indicateurs macroeconomiques du Bresil (2015-2023)\n"
    "  Variables : PIB, inflation, taux de chomage, taux de change, population"
)

# ─── SECTION 2 : SCHEMA DES TABLES ───────────────────────────────────────────
pdf.add_page()
pdf.chapter_title("2. Description detaillee des tables")

# --- orders ---
pdf.section_title("2.1 orders - Commandes")
pdf.body(
    "Table centrale du schema. Chaque ligne represente une commande passee par un client. "
    "Une commande peut contenir plusieurs articles (order_items) et plusieurs paiements (order_payments)."
)
cols_orders = [
    ("order_id",                      "VARCHAR", "PK", "Identifiant unique de la commande (UUID)"),
    ("customer_id",                   "VARCHAR", "FK", "Lien vers customers"),
    ("order_status",                  "VARCHAR", "",   "Statut : delivered, shipped, canceled, processing..."),
    ("order_purchase_timestamp",      "TIMESTAMP","",  "Date/heure d'achat"),
    ("order_approved_at",             "TIMESTAMP","",  "Date/heure d'approbation du paiement"),
    ("order_delivered_carrier_date",  "TIMESTAMP","",  "Date remise au transporteur"),
    ("order_delivered_customer_date", "TIMESTAMP","",  "Date de livraison effective"),
    ("order_estimated_delivery_date", "TIMESTAMP","",  "Date de livraison estimee"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_orders):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)

pdf.body(
    "Regles metier :\n"
    "- Le statut 'delivered' indique une commande finalisee avec succes\n"
    "- Le delai de livraison = order_delivered_customer_date - order_purchase_timestamp\n"
    "- Les annulations (canceled) ne generent pas de revenus"
)

# --- customers ---
pdf.ln(3)
pdf.section_title("2.2 customers - Clients")
pdf.body("Un client est unique par order_id. customer_unique_id permet d'identifier les clients multi-commandes.")
cols_cust = [
    ("customer_id",             "VARCHAR", "PK", "Identifiant par commande (pas unique par client)"),
    ("customer_unique_id",      "VARCHAR", "",   "Identifiant reel du client (unique)"),
    ("customer_zip_code_prefix","VARCHAR", "",   "Code postal (5 chiffres)"),
    ("customer_city",           "VARCHAR", "",   "Ville du client"),
    ("customer_state",          "CHAR",    "",   "Etat bresilien (ex: SP, RJ, MG)"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_cust):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)

# --- order_items ---
pdf.section_title("2.3 order_items - Lignes de commande")
pdf.body("Contient le detail de chaque article dans une commande. Une commande peut avoir N articles.")
cols_oi = [
    ("order_id",          "VARCHAR",   "FK", "Lien vers orders"),
    ("order_item_id",     "INTEGER",   "PK2","Numero de l'article dans la commande (1,2,3...)"),
    ("product_id",        "VARCHAR",   "FK", "Lien vers products"),
    ("seller_id",         "VARCHAR",   "FK", "Lien vers sellers"),
    ("shipping_limit_date","TIMESTAMP","",   "Date limite d'expedition par le vendeur"),
    ("price",             "NUMERIC",   "",   "Prix unitaire de l'article (BRL)"),
    ("freight_value",     "NUMERIC",   "",   "Cout de livraison pour cet article (BRL)"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_oi):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)
pdf.body("Calcul CA : SUM(price + freight_value) sur les commandes 'delivered'")

# --- products ---
pdf.add_page()
pdf.section_title("2.4 products - Produits")
pdf.body("Catalogue de 32 951 produits avec attributs physiques et categorie.")
cols_prod = [
    ("product_id",                 "VARCHAR", "PK", "Identifiant unique du produit"),
    ("product_category_name",      "VARCHAR", "FK", "Categorie (en portugais, lien category_translation)"),
    ("product_name_lenght",        "INTEGER", "",   "Longueur du nom (nb caracteres)"),
    ("product_description_lenght", "INTEGER", "",   "Longueur de la description"),
    ("product_photos_qty",         "INTEGER", "",   "Nombre de photos"),
    ("product_weight_g",           "NUMERIC", "",   "Poids en grammes"),
    ("product_length_cm",          "NUMERIC", "",   "Longueur en cm"),
    ("product_height_cm",          "NUMERIC", "",   "Hauteur en cm"),
    ("product_width_cm",           "NUMERIC", "",   "Largeur en cm"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_prod):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)

# --- sellers ---
pdf.section_title("2.5 sellers - Vendeurs")
pdf.body("Les vendeurs sont des marchands tiers sur la plateforme Olist (marketplace).")
cols_sel = [
    ("seller_id",              "VARCHAR","PK","Identifiant unique du vendeur"),
    ("seller_zip_code_prefix", "VARCHAR","",  "Code postal du vendeur"),
    ("seller_city",            "VARCHAR","",  "Ville du vendeur"),
    ("seller_state",           "CHAR",   "",  "Etat du vendeur"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_sel):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)

# --- order_reviews ---
pdf.section_title("2.6 order_reviews - Avis clients")
pdf.body(
    "Avis laisses par les clients apres livraison. Note de 1 a 5 etoiles. "
    "Le commentaire est optionnel (texte en portugais)."
)
cols_rev = [
    ("review_id",              "VARCHAR",  "PK", "Identifiant de l'avis"),
    ("order_id",               "VARCHAR",  "FK", "Lien vers orders"),
    ("review_score",           "SMALLINT", "",   "Note de 1 (mauvais) a 5 (excellent)"),
    ("review_comment_title",   "TEXT",     "",   "Titre du commentaire (optionnel)"),
    ("review_comment_message", "TEXT",     "",   "Corps du commentaire (optionnel)"),
    ("review_creation_date",   "TIMESTAMP","",   "Date de creation de l'avis"),
    ("review_answer_timestamp","TIMESTAMP","",   "Date de reponse du vendeur"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_rev):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)
pdf.body(
    "Indicateurs satisfaction :\n"
    "- Score moyen global : ~4.1/5\n"
    "- Notes 1-2 : commandes problematiques (retard, produit non conforme)\n"
    "- Notes 4-5 : commandes satisfaisantes (environ 75%% du total)"
)

# --- order_payments ---
pdf.ln(3)
pdf.section_title("2.7 order_payments - Paiements")
pdf.body(
    "Une commande peut avoir plusieurs lignes de paiement (ex: carte + voucher). "
    "payment_sequential = ordre des paiements."
)
cols_pay = [
    ("order_id",             "VARCHAR","FK","Lien vers orders"),
    ("payment_sequential",   "INTEGER","",  "Numero d'ordre du paiement (1,2...)"),
    ("payment_type",         "VARCHAR","",  "Type : credit_card, boleto, voucher, debit_card"),
    ("payment_installments", "INTEGER","",  "Nombre de mensualites (0 = paiement comptant)"),
    ("payment_value",        "NUMERIC","",  "Montant paye (BRL)"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_pay):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)
pdf.body(
    "Modes de paiement au Bresil :\n"
    "- boleto : bon de paiement bancaire bresilien (payable en agence)\n"
    "- credit_card : carte de credit (dominant, ~74%% des commandes)\n"
    "- voucher : bon de reduction/remboursement\n"
    "- debit_card : carte de debit"
)

# --- Donnees enrichies ---
pdf.add_page()
pdf.chapter_title("3. Donnees enrichies")

pdf.section_title("3.1 weather_cities et weather_daily - Meteo")
pdf.body(
    "Donnees meteorologiques historiques pour 20 grandes villes bresiliennes (2016-2018). "
    "Source : API Open-Meteo (historique gratuit)."
)
cols_wc = [
    ("city_id",   "INTEGER","PK","Identifiant de la ville"),
    ("city_name", "VARCHAR","",  "Nom de la ville (ex: Sao Paulo, Rio de Janeiro)"),
    ("state_code","CHAR",   "",  "Code etat (ex: SP, RJ)"),
    ("latitude",  "FLOAT",  "",  "Latitude GPS"),
    ("longitude", "FLOAT",  "",  "Longitude GPS"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_wc):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(3)

cols_wd = [
    ("id",               "INTEGER","PK","Identifiant du releve"),
    ("city_id",          "INTEGER","FK","Lien vers weather_cities"),
    ("date",             "DATE",   "",  "Date du releve"),
    ("temperature_max",  "NUMERIC","",  "Temperature maximale (Celsius)"),
    ("temperature_min",  "NUMERIC","",  "Temperature minimale (Celsius)"),
    ("temperature_mean", "NUMERIC","",  "Temperature moyenne (Celsius)"),
    ("precipitation_sum","NUMERIC","",  "Total precipitations (mm)"),
    ("windspeed_max",    "NUMERIC","",  "Vitesse max du vent (km/h)"),
]
pdf.table_header(["Colonne", "Type", "Cle", "Description"], [55, 22, 12, 101])
for i, r in enumerate(cols_wd):
    pdf.table_row(list(r), [55, 22, 12, 101], fill=(i % 2 == 0))
pdf.ln(4)

pdf.section_title("3.2 economic_indicators et economic_data - Indicateurs economiques")
pdf.body(
    "Indicateurs macroeconomiques du Bresil fournis par la Banque Mondiale (2015-2023)."
)
indicators = [
    ("NY.GDP.MKTP.CD", "PIB",              "USD courants"),
    ("FP.CPI.TOTL.ZG", "Inflation",        "% annuel"),
    ("SL.UEM.TOTL.ZS", "Taux de chomage", "% population active"),
    ("PA.NUS.FCRF",    "Taux de change",   "BRL/USD"),
    ("SP.POP.TOTL",    "Population",       "Habitants"),
]
pdf.table_header(["Code", "Indicateur", "Unite"], [50, 80, 60])
for i, r in enumerate(indicators):
    pdf.table_row(list(r), [50, 80, 60], fill=(i % 2 == 0))
pdf.ln(4)

pdf.section_title("3.3 geolocation - Geolocalisation")
pdf.body(
    "Table de correspondance code postal / coordonnees GPS pour les clients et vendeurs. "
    "1 million de points couvrant tout le territoire bresilien."
)

# ─── SECTION 4 : RELATIONS ────────────────────────────────────────────────────
pdf.add_page()
pdf.chapter_title("4. Relations entre tables (Foreign Keys)")

pdf.body(
    "Le schema suit un modele en etoile autour de la table orders (fait central). "
    "Voici les relations de cle etrangere implicites (les FK ne sont pas declarees "
    "physiquement dans la base mais sont semantiquement respectees) :"
)

relations = [
    ("orders",          "customer_id",         "customers",          "customer_id",         "N:1"),
    ("order_items",     "order_id",            "orders",             "order_id",             "N:1"),
    ("order_items",     "product_id",          "products",           "product_id",           "N:1"),
    ("order_items",     "seller_id",           "sellers",            "seller_id",            "N:1"),
    ("order_reviews",   "order_id",            "orders",             "order_id",             "N:1"),
    ("order_payments",  "order_id",            "orders",             "order_id",             "N:1"),
    ("products",        "product_category_name","category_translation","product_category_name","N:1"),
    ("weather_daily",   "city_id",             "weather_cities",     "city_id",              "N:1"),
    ("economic_data",   "indicator_id",        "economic_indicators","indicator_id",          "N:1"),
]

pdf.table_header(["Table source", "Colonne FK", "Table cible", "Colonne PK", "Card."],
                 [40, 38, 40, 38, 14])
for i, r in enumerate(relations):
    pdf.table_row(list(r), [40, 38, 40, 38, 14], fill=(i % 2 == 0))
pdf.ln(5)

pdf.body(
    "Jointures clés pour l'analyse :\n"
    "- Chiffre d'affaires : orders JOIN order_items (sur order_id)\n"
    "- CA par categorie : order_items JOIN products JOIN category_translation\n"
    "- CA par region : orders JOIN customers JOIN order_items\n"
    "- Satisfaction par categorie : order_reviews JOIN orders JOIN order_items JOIN products\n"
    "- Performance vendeur : order_items JOIN sellers JOIN orders"
)

# ─── SECTION 5 : REQUETES TYPES ───────────────────────────────────────────────
pdf.add_page()
pdf.chapter_title("5. Requetes metier de reference")

queries = [
    ("Chiffre d'affaires total",
     "SELECT ROUND(SUM(oi.price + oi.freight_value)::numeric, 2) AS ca\n"
     "FROM order_items oi JOIN orders o ON o.order_id = oi.order_id\n"
     "WHERE o.order_status = 'delivered'"),

    ("Top 10 categories par ventes",
     "SELECT ct.product_category_name_english, COUNT(*) AS nb, ROUND(SUM(oi.price)::numeric,2) AS ca\n"
     "FROM order_items oi JOIN products p ON p.product_id=oi.product_id\n"
     "JOIN category_translation ct ON ct.product_category_name=p.product_category_name\n"
     "GROUP BY 1 ORDER BY nb DESC LIMIT 10"),

    ("Distribution notes satisfaction",
     "SELECT review_score, COUNT(*) AS nb,\n"
     "ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER(), 1) AS pct\n"
     "FROM order_reviews GROUP BY review_score ORDER BY review_score DESC"),

    ("Delai de livraison moyen par etat",
     "SELECT c.customer_state,\n"
     "ROUND(AVG(EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp))/86400)::numeric,1) AS jours\n"
     "FROM orders o JOIN customers c ON c.customer_id=o.customer_id\n"
     "WHERE o.order_delivered_customer_date IS NOT NULL\n"
     "GROUP BY 1 ORDER BY jours"),

    ("Temperature moyenne vs ventes par ville",
     "SELECT wc.city_name, ROUND(AVG(wd.temperature_mean)::numeric,1) AS temp_moy,\n"
     "COUNT(DISTINCT o.order_id) AS nb_commandes\n"
     "FROM weather_cities wc JOIN weather_daily wd ON wd.city_id=wc.city_id\n"
     "JOIN customers c ON LOWER(c.customer_city)=LOWER(wc.city_name)\n"
     "JOIN orders o ON o.customer_id=c.customer_id\n"
     "GROUP BY wc.city_name ORDER BY nb_commandes DESC"),
]

for title, sql in queries:
    pdf.section_title(title)
    pdf.set_font("Courier", "", 8)
    pdf.set_fill_color(245, 245, 245)
    pdf.multi_cell(0, 5, sql, fill=True, border=1)
    pdf.ln(4)

# ─── SECTION 6 : GLOSSAIRE ────────────────────────────────────────────────────
pdf.add_page()
pdf.chapter_title("6. Glossaire metier")

glossaire = [
    ("Marketplace",      "Plateforme mettant en relation des vendeurs tiers et des acheteurs"),
    ("Boleto",           "Moyen de paiement bresilien : bon imprimable payable en banque ou loterie"),
    ("BRL",              "Real Bresilien - monnaie officielle du Bresil"),
    ("SKU",              "Stock Keeping Unit - reference unique d'un produit"),
    ("NPS",              "Net Promoter Score - indicateur de satisfaction client base sur les avis"),
    ("Freight value",    "Cout de livraison facture au client pour un article specifique"),
    ("order_status",     "Etats possibles : created, approved, processing, shipped, delivered, canceled, unavailable"),
    ("customer_unique_id","Identifiant permanent du client (customer_id change a chaque commande)"),
    ("Estado (etat)",    "Division administrative du Bresil, equivalent d'une region/departement"),
    ("IBGE",             "Institut Bresilien de Geographie et Statistique - source des codes postaux"),
]

pdf.table_header(["Terme", "Definition"], [50, 140])
for i, (t, d) in enumerate(glossaire):
    pdf.table_row([t, d], [50, 140], fill=(i % 2 == 0))

pdf.ln(8)
pdf.set_font("Helvetica", "I", 9)
pdf.set_text_color(120, 120, 120)
pdf.cell(0, 6, "Document genere automatiquement - AI-Powered Data Analyzer - Talan 2026", align="C")

# ─── EXPORT ───────────────────────────────────────────────────────────────────
pdf.output(str(OUTPUT))
print(f"PDF genere : {OUTPUT}")
