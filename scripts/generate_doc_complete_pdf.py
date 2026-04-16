"""Génère la documentation métier complète en PDF."""
from fpdf import FPDF
from fpdf.enums import XPos, YPos

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=20)

def add_title(text):
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(0, 15, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

def add_subtitle(text):
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

def section(text):
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_fill_color(41, 98, 255)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, f"  {text}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

def sub(text):
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)

def body(text):
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, text)
    pdf.ln(2)

def bullet(text):
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(5)
    pdf.multi_cell(0, 5.5, f"- {text}")
    pdf.ln(1)

def bold_bullet(bold, rest):
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(5)
    w = pdf.get_string_width(f"- {bold} : ")
    pdf.cell(w, 5.5, f"- {bold} : ")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, rest)
    pdf.ln(1)

# ── Page de titre ──
pdf.add_page()
pdf.ln(30)
add_title("Documentation Metier")
add_subtitle("Base de Donnees Olist E-Commerce")
pdf.ln(5)
pdf.set_font("Helvetica", "", 12)
pdf.cell(0, 8, "AI-Powered Data Analyzer - Sprint 1", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
pdf.ln(3)
pdf.set_font("Helvetica", "I", 11)
pdf.cell(0, 8, "Talan | PFE 2025-2026", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

# ── 1. Presentation ──
pdf.add_page()
section("1. Presentation generale")
body("La base olist_db contient les donnees d'une marketplace bresilienne (Olist) enrichies avec des donnees meteorologiques et des indicateurs economiques du Bresil. Elle couvre la periode 2016-2018 avec pres de 100 000 commandes.")
body("Les donnees proviennent de trois sources : Olist E-Commerce (Kaggle), Open-Meteo (API meteo historique), et la Banque Mondiale (indicateurs macroeconomiques).")
body("La marketplace Olist est une plateforme bresilienne qui met en relation des vendeurs tiers et des acheteurs. Les vendeurs publient leurs produits sur Olist et quand un client passe commande, le vendeur est notifie et expedie le produit directement au client.")

# ── 2. Tables ──
pdf.add_page()
section("2. Definitions detaillees des tables")

# orders
sub("2.1 orders - Commandes")
body("Table centrale contenant toutes les commandes passees par les clients. Chaque ligne represente une commande unique identifiee par order_id. Une commande peut contenir plusieurs articles et plusieurs paiements. Le cycle de vie d'une commande est : created -> approved -> processing -> shipped -> delivered. Une commande peut aussi etre annulee (canceled).")
bold_bullet("order_id", "Identifiant unique de la commande au format UUID. Cle primaire.")
bold_bullet("customer_id", "Identifiant du client pour cette commande. Cle etrangere vers customers. Un meme client peut avoir plusieurs customer_id.")
bold_bullet("order_status", "Statut de la commande : created, approved, processing, shipped, delivered, canceled, unavailable. Seul 'delivered' genere du revenu.")
bold_bullet("order_purchase_timestamp", "Date et heure de la commande. Point de depart pour le delai de livraison.")
bold_bullet("order_approved_at", "Date d'approbation du paiement.")
bold_bullet("order_delivered_carrier_date", "Date de remise au transporteur.")
bold_bullet("order_delivered_customer_date", "Date de reception par le client. Point d'arrivee pour le delai de livraison.")
bold_bullet("order_estimated_delivery_date", "Date de livraison estimee. Utile pour mesurer les retards.")

# customers
sub("2.2 customers - Clients")
body("Les clients de la marketplace. Un client physique est identifie par customer_unique_id, mais il peut avoir plusieurs customer_id car un nouveau est genere a chaque commande.")
bold_bullet("customer_id", "Identifiant par commande. Cle primaire. Pas unique par personne.")
bold_bullet("customer_unique_id", "Identifiant permanent du client. Utiliser pour compter les clients uniques.")
bold_bullet("customer_zip_code_prefix", "Code postal (5 chiffres). Lien avec geolocation.")
bold_bullet("customer_city", "Ville du client.")
bold_bullet("customer_state", "Etat bresilien (ex: SP, RJ, MG). Le Bresil compte 27 etats.")

# order_items
sub("2.3 order_items - Lignes de commande")
body("Detail de chaque article dans une commande. Table principale pour calculer le chiffre d'affaires car elle contient price et freight_value.")
bold_bullet("order_id", "Identifiant de la commande. Cle etrangere vers orders.")
bold_bullet("order_item_id", "Numero de l'article dans la commande (1, 2, 3...).")
bold_bullet("product_id", "Identifiant du produit. Cle etrangere vers products.")
bold_bullet("seller_id", "Identifiant du vendeur. Cle etrangere vers sellers.")
bold_bullet("price", "Prix unitaire en BRL. Ne comprend pas les frais de livraison.")
bold_bullet("freight_value", "Cout de livraison en BRL. Cout total = price + freight_value.")

# products
pdf.add_page()
sub("2.4 products - Produits")
body("Catalogue de 32 951 produits avec caracteristiques physiques et categorie. Les dimensions et le poids influencent les frais de livraison.")
bold_bullet("product_id", "Identifiant unique du produit. Cle primaire.")
bold_bullet("product_category_name", "Categorie en portugais. Joindre avec category_translation pour l'anglais.")
bold_bullet("product_weight_g", "Poids en grammes. Influence le cout de livraison.")
bold_bullet("product_length_cm / height_cm / width_cm", "Dimensions en centimetres.")
bold_bullet("product_photos_qty", "Nombre de photos. Plus de photos peut influencer les ventes.")

# sellers
sub("2.5 sellers - Vendeurs")
body("3 095 vendeurs tiers repartis sur tout le territoire bresilien. La localisation du vendeur impacte les delais et couts de livraison.")
bold_bullet("seller_id", "Identifiant unique du vendeur. Cle primaire.")
bold_bullet("seller_city / seller_state", "Localisation du vendeur.")

# order_reviews
sub("2.6 order_reviews - Avis clients")
body("Avis laisses apres livraison. Note de 1 a 5. Score moyen global : environ 4.1/5. Environ 75% des commandes recoivent 4 ou 5.")
bold_bullet("review_score", "Note de 1 (tres mauvais) a 5 (excellent). Notes 1-2 = probleme. Notes 4-5 = satisfait.")
bold_bullet("review_comment_title / message", "Commentaire optionnel en portugais.")
bold_bullet("review_creation_date", "Date de soumission de l'avis.")

# order_payments
sub("2.7 order_payments - Paiements")
body("Paiements associes a chaque commande. Une commande peut avoir plusieurs lignes de paiement (ex: carte + voucher).")
bold_bullet("payment_type", "credit_card (~74%), boleto (~19%), voucher (~5%), debit_card (~2%).")
bold_bullet("payment_installments", "Nombre de mensualites. 0 = paiement comptant.")
bold_bullet("payment_value", "Montant paye en BRL.")

# autres tables
sub("2.8 Autres tables")
bold_bullet("category_translation", "Correspondance nom de categorie portugais -> anglais.")
bold_bullet("geolocation", "Code postal -> coordonnees GPS. 1 million de points.")
bold_bullet("weather_cities", "20 villes bresiliennes avec coordonnees GPS.")
bold_bullet("weather_daily", "Releves meteo quotidiens : temperature, precipitations, vent.")
bold_bullet("economic_indicators", "5 indicateurs : PIB, inflation, chomage, taux de change, population.")
bold_bullet("economic_data", "Valeurs annuelles de chaque indicateur (2015-2023).")

# ── 3. Formules ──
pdf.add_page()
section("3. Formules et regles metier")

bold_bullet("Chiffre d'affaires (CA)", "SUM(price + freight_value) sur les commandes avec order_status = 'delivered'. Les commandes annulees ne comptent pas.")
bold_bullet("Delai de livraison", "order_delivered_customer_date - order_purchase_timestamp, en jours.")
bold_bullet("Panier moyen", "Chiffre d'affaires total / nombre de commandes livrees.")
bold_bullet("Taux de satisfaction", "Pourcentage de commandes avec review_score >= 4.")
bold_bullet("Clients uniques", "COUNT(DISTINCT customer_unique_id), pas COUNT(customer_id).")
bold_bullet("Taux de retention", "Pourcentage de clients ayant passe plus d'une commande.")
bold_bullet("Performance vendeur", "Nombre de commandes + CA + score moyen + delai moyen.")
bold_bullet("Impact livraison", "Retard (delivered > estimated) correle avec notes 1-2. Avance correllee avec notes 4-5.")

# ── 4. Relations ──
pdf.ln(4)
section("4. Relations entre tables (jointures)")

body("Le schema suit un modele en etoile avec orders comme table centrale.")
pdf.ln(2)

sub("Jointures simples :")
bullet("orders -> customers sur customer_id")
bullet("order_items -> orders sur order_id")
bullet("order_items -> products sur product_id")
bullet("order_items -> sellers sur seller_id")
bullet("order_reviews -> orders sur order_id")
bullet("order_payments -> orders sur order_id")
bullet("products -> category_translation sur product_category_name")
bullet("weather_daily -> weather_cities sur city_id")
bullet("economic_data -> economic_indicators sur indicator_id")

pdf.ln(2)
sub("Jointures complexes pour l'analyse :")
bullet("CA par categorie : order_items JOIN products JOIN category_translation")
bullet("CA par region : orders JOIN customers JOIN order_items")
bullet("Satisfaction par categorie : order_reviews JOIN orders JOIN order_items JOIN products")
bullet("Performance vendeur : order_items JOIN sellers JOIN orders")

# ── 5. Glossaire ──
pdf.add_page()
section("5. Glossaire complet")

termes = [
    ("Marketplace", "Plateforme mettant en relation des vendeurs tiers et des acheteurs."),
    ("Boleto", "Moyen de paiement bresilien. Bon imprimable payable en banque ou loterie. Delai 1-3 jours."),
    ("Credit card", "Moyen de paiement le plus utilise (~74%). Permet le paiement en mensualites."),
    ("Voucher", "Bon de reduction ou remboursement. Combinable avec un autre moyen de paiement."),
    ("BRL", "Real Bresilien, monnaie officielle du Bresil. Tous les montants sont en BRL."),
    ("USD", "Dollar americain. Le PIB est exprime en USD."),
    ("NPS", "Net Promoter Score. Indicateur de satisfaction client base sur les avis."),
    ("Estado", "Division administrative du Bresil (27 etats). Equivalent region/departement."),
    ("IBGE", "Institut Bresilien de Geographie et Statistique. Source des codes postaux."),
    ("FK (Foreign Key)", "Cle etrangere. Colonne qui reference la cle primaire d'une autre table."),
    ("PK (Primary Key)", "Cle primaire. Identifie de maniere unique chaque ligne d'une table."),
    ("UUID", "Identifiant universel unique. Format utilise pour order_id et product_id."),
    ("PIB (GDP)", "Produit Interieur Brut. Mesure la richesse produite par un pays."),
    ("Inflation", "Hausse generale des prix. Mesuree en % annuel."),
    ("Taux de chomage", "Pourcentage de la population active sans emploi."),
]

for terme, definition in termes:
    bold_bullet(terme, definition)

# ── 6. Exemples de questions ──
pdf.ln(4)
section("6. Exemples de questions metier")

sub("Ventes :")
bullet("Quel est le chiffre d'affaires total des commandes livrees ?")
bullet("Quelles sont les 10 categories les plus vendues ?")
bullet("Quel est le panier moyen par commande ?")
bullet("Evolution mensuelle du chiffre d'affaires ?")
bullet("Top 10 des etats bresiliens par volume de commandes ?")

sub("Satisfaction :")
bullet("Distribution des notes de satisfaction (1 a 5) ?")
bullet("Score moyen par categorie de produit ?")
bullet("Lien entre delai de livraison et note de satisfaction ?")
bullet("Vendeurs avec le plus d'avis negatifs ?")

sub("Vendeurs :")
bullet("Top 10 vendeurs par chiffre d'affaires ?")
bullet("Villes avec les meilleurs vendeurs ?")
bullet("Delai moyen de livraison par vendeur ?")

sub("Meteo et economie :")
bullet("Temperature moyenne par ville bresilienne ?")
bullet("Correlation entre meteo et volume de commandes ?")
bullet("Evolution du PIB du Bresil (2015-2023) ?")
bullet("Taux d'inflation annuel au Bresil ?")

# ── Footer ──
pdf.ln(10)
pdf.set_font("Helvetica", "I", 9)
pdf.cell(0, 5, "Document genere automatiquement - AI-Powered Data Analyzer - Talan 2026", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

# Sauvegarder
output = "data/docs/documentation_metier_complete.pdf"
pdf.output(output)
print(f"PDF genere : {output}")
