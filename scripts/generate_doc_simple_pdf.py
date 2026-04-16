"""Génère la documentation métier simple en PDF."""
from fpdf import FPDF

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=20)
pdf.add_page()

# Titre
pdf.set_font("Helvetica", "B", 22)
pdf.cell(0, 15, "Documentation Metier", ln=True, align="C")
pdf.set_font("Helvetica", "B", 16)
pdf.cell(0, 10, "Base de Donnees Olist E-Commerce", ln=True, align="C")
pdf.set_font("Helvetica", "", 11)
pdf.cell(0, 8, "AI-Powered Data Analyzer - Talan | PFE 2025-2026", ln=True, align="C")
pdf.ln(10)

def section_title(title):
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_fill_color(41, 98, 255)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, f"  {title}", ln=True, fill=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

def subtitle(text):
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, text, ln=True)
    pdf.ln(1)

def body(text):
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, text)
    pdf.ln(2)

def bullet(text):
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(5)
    pdf.multi_cell(0, 6, f"- {text}")
    pdf.ln(1)

# ── Section 1 ──
section_title("1. Definitions des tables")

tables = [
    ("orders", "Table centrale contenant toutes les commandes passees par les clients. Chaque ligne represente une commande unique."),
    ("customers", "Les clients de la marketplace. Un client est identifie par customer_unique_id (identifiant permanent). customer_id change a chaque commande."),
    ("order_items", "Le detail de chaque article dans une commande. Une commande peut contenir plusieurs articles de differents vendeurs."),
    ("products", "Le catalogue de produits avec leurs caracteristiques physiques (poids, dimensions) et leur categorie."),
    ("sellers", "Les vendeurs tiers inscrits sur la marketplace Olist."),
    ("order_reviews", "Les avis laisses par les clients apres livraison. Note de 1 (mauvais) a 5 (excellent)."),
    ("order_payments", "Les paiements associes a chaque commande. Une commande peut avoir plusieurs lignes de paiement."),
    ("category_translation", "Table de correspondance entre le nom de categorie en portugais et en anglais."),
    ("geolocation", "Correspondance entre les codes postaux bresiliens et les coordonnees GPS."),
    ("weather_cities", "Les 20 principales villes bresiliennes avec leurs coordonnees."),
    ("weather_daily", "Releves meteo quotidiens (temperature, precipitations, vent) pour chaque ville."),
    ("economic_indicators", "Les 5 indicateurs macroeconomiques suivis (PIB, inflation, chomage, taux de change, population)."),
    ("economic_data", "Les valeurs annuelles de chaque indicateur economique (2015-2023)."),
]

for name, desc in tables:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(5)
    pdf.cell(0, 6, f"- {name}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(10)
    pdf.multi_cell(0, 5, desc)
    pdf.ln(1)

# ── Section 2 ──
pdf.add_page()
section_title("2. Definitions des colonnes importantes")

columns = [
    ("order_status", "Statut de la commande. Valeurs possibles : created, approved, processing, shipped, delivered, canceled, unavailable."),
    ("review_score", "Note de satisfaction du client, de 1 a 5. Le score moyen global est d'environ 4.1 sur 5."),
    ("price", "Prix unitaire de l'article en BRL (Real Bresilien)."),
    ("freight_value", "Cout de livraison facture au client pour un article specifique."),
    ("payment_type", "Moyen de paiement utilise. Valeurs : credit_card, boleto, voucher, debit_card."),
    ("payment_installments", "Nombre de mensualites. 0 signifie paiement comptant."),
    ("product_category_name", "Nom de la categorie du produit en portugais. Utiliser category_translation pour obtenir le nom en anglais."),
]

for name, desc in columns:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(5)
    pdf.cell(0, 6, f"- {name}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(10)
    pdf.multi_cell(0, 5, desc)
    pdf.ln(1)

# ── Section 3 ──
pdf.ln(4)
section_title("3. Formules et regles metier")

formules = [
    "Chiffre d'affaires (CA) = SUM(price + freight_value) sur les commandes dont order_status = 'delivered'.",
    "Delai de livraison = order_delivered_customer_date - order_purchase_timestamp, exprime en jours.",
    "Seules les commandes avec order_status = 'delivered' generent du revenu. Les commandes annulees (canceled) ne comptent pas.",
    "Le panier moyen = chiffre d'affaires total / nombre de commandes livrees.",
    "Taux de satisfaction = pourcentage de commandes avec review_score >= 4.",
    "Notes 1-2 : commandes problematiques (retard, produit non conforme).",
    "Notes 4-5 : commandes satisfaisantes (environ 75% du total).",
]

for f in formules:
    bullet(f)

# ── Section 4 ──
pdf.add_page()
section_title("4. Glossaire")

glossaire = [
    ("Marketplace", "Plateforme mettant en relation des vendeurs tiers et des acheteurs."),
    ("Boleto", "Moyen de paiement bresilien, bon imprimable payable en banque ou loterie."),
    ("BRL", "Real Bresilien, monnaie officielle du Bresil."),
    ("NPS", "Net Promoter Score, indicateur de satisfaction client base sur les avis."),
    ("Estado", "Division administrative du Bresil, equivalent d'une region ou departement."),
    ("FK (Foreign Key)", "Cle etrangere, colonne qui fait le lien entre deux tables."),
]

for terme, definition in glossaire:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(5)
    pdf.cell(0, 6, f"- {terme}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(10)
    pdf.multi_cell(0, 5, definition)
    pdf.ln(1)

# ── Section 5 ──
pdf.ln(4)
section_title("5. Jointures principales pour l'analyse")

jointures = [
    "Chiffre d'affaires : orders JOIN order_items sur order_id.",
    "CA par categorie : order_items JOIN products JOIN category_translation.",
    "CA par region : orders JOIN customers JOIN order_items.",
    "Satisfaction par categorie : order_reviews JOIN orders JOIN order_items JOIN products.",
    "Performance vendeur : order_items JOIN sellers JOIN orders.",
]

for j in jointures:
    bullet(j)

# Sauvegarder
output_path = "data/docs/documentation_metier_simple.pdf"
pdf.output(output_path)
print(f"PDF genere : {output_path}")
