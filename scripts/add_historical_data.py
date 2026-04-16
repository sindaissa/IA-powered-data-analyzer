"""
Ajoute des données historiques réalistes :
- 2023 complet (12 mois) avec saisonnalité
- Oct-Déc 2024 (pic Black Friday / Noël)
Total : ~200 commandes supplémentaires
"""

import random
import sys
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db.connector import connect_database
from sqlalchemy import text

random.seed(42)

engine = connect_database('postgresql', 'localhost', 5433, 'ecommerce_db', 'ecommerce_user', 'ecommerce_pass')

# ── Saisonnalité : nb commandes par mois (indice multiplicateur) ──────────────
# Reflète la réalité e-commerce : pic Q4, creux été
MONTHLY_WEIGHTS = {
    1:  8,   # Janvier  — soldes d'hiver
    2:  6,   # Février  — Saint-Valentin
    3:  7,   # Mars     — printemps
    4:  6,   # Avril
    5:  7,   # Mai      — fête des mères
    6:  5,   # Juin     — début été (creux)
    7:  4,   # Juillet  — soldes été (creux)
    8:  4,   # Août     — creux vacances
    9:  7,   # Septembre — rentrée
    10: 9,   # Octobre  — pré-Black Friday
    11: 18,  # Novembre — BLACK FRIDAY pic max
    12: 15,  # Décembre — Noël
}

STATUTS_2023 = ['livrée', 'livrée', 'livrée', 'livrée', 'remboursée', 'annulée']
STATUTS_2024_Q4 = ['livrée', 'livrée', 'livrée', 'expédiée', 'annulée']
MOTIFS_RETOUR = ['défectueux', 'non_conforme', 'changement_avis', 'erreur_commande']
MOTIFS_SUPPORT = [
    'Suivi de livraison introuvable',
    'Produit endommage a la reception',
    'Remboursement non recu',
    'Erreur sur la commande',
    'Demande de retour',
]

def rand_datetime(year, month, hour_min=8, hour_max=22):
    """Génère un datetime aléatoire dans un mois donné."""
    import calendar
    max_day = calendar.monthrange(year, month)[1]
    day = random.randint(1, max_day)
    hour = random.randint(hour_min, hour_max)
    minute = random.randint(0, 59)
    return datetime(year, month, day, hour, minute)

def rand_montant(categorie_type='normal'):
    """Génère un montant HT réaliste selon le type."""
    if categorie_type == 'high':   # Électronique
        return round(random.uniform(200, 1200), 2)
    elif categorie_type == 'low':  # Accessoires
        return round(random.uniform(10, 80), 2)
    else:
        return round(random.uniform(30, 400), 2)

with engine.connect() as conn:

    # ── Récupérer les IDs existants ───────────────────────────────────────────
    clients = [r[0] for r in conn.execute(text('SELECT id_client FROM clients')).fetchall()]
    produits = conn.execute(text('SELECT id_produit, prix_ht, tva_pct FROM produits')).fetchall()
    adresses = [r[0] for r in conn.execute(text('SELECT id_adresse FROM adresses')).fetchall()]
    promos_ids = [r[0] for r in conn.execute(text('SELECT id_promo FROM promotions WHERE actif=true')).fetchall()]
    transporteurs = [r[0] for r in conn.execute(text('SELECT id_transporteur FROM transporteurs WHERE actif=true')).fetchall()]
    moyens_paiement = [r[0] for r in conn.execute(text('SELECT id_moyen_paiement FROM moyens_paiement WHERE actif=true')).fetchall()]

    max_cmd = conn.execute(text('SELECT MAX(id_commande) FROM commandes')).scalar() or 50
    max_ligne = conn.execute(text('SELECT MAX(id_ligne) FROM lignes_commande')).scalar() or 57
    max_paiement = conn.execute(text('SELECT MAX(id_paiement) FROM paiements')).scalar() or 50
    max_livraison = conn.execute(text('SELECT MAX(id_livraison) FROM livraisons')).scalar() or 50
    max_avis = conn.execute(text('SELECT MAX(id_avis) FROM avis')).scalar() or 30
    max_retour = conn.execute(text('SELECT MAX(id_retour) FROM retours')).scalar() or 10
    max_ticket = conn.execute(text('SELECT MAX(id_ticket) FROM tickets_support')).scalar() or 20

    cmd_id = max_cmd
    ligne_id = max_ligne
    paiement_id = max_paiement
    livraison_id = max_livraison
    avis_id = max_avis
    retour_id = max_retour
    ticket_id = max_ticket

    total_commandes = 0
    total_lignes = 0

    # ── Générer les données par période ──────────────────────────────────────
    periods = []

    # 2023 — année complète
    for month in range(1, 13):
        nb = MONTHLY_WEIGHTS[month]
        periods.append((2023, month, nb, STATUTS_2023))

    # 2024 Oct-Déc (compléter ce qui manque)
    for month in [10, 11, 12]:
        nb = MONTHLY_WEIGHTS[month]
        periods.append((2024, month, nb, STATUTS_2024_Q4))

    for (year, month, nb_cmd, statuts_list) in periods:

        for _ in range(nb_cmd):
            cmd_id += 1
            total_commandes += 1

            date_cmd = rand_datetime(year, month)
            client_id = random.choice(clients)
            adresse_id = random.choice(adresses)
            statut = random.choice(statuts_list)

            # Promo aléatoire (30% de chance)
            use_promo = random.random() < 0.30
            promo_id = random.choice(promos_ids) if use_promo else None
            remise = round(random.uniform(5, 50), 2) if use_promo else 0.00

            # Choisir 1-3 produits
            nb_produits = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
            selected = random.sample(produits, nb_produits)

            montant_ht = 0
            montant_tva = 0
            frais_livr = round(random.choice([0, 0, 5.99, 7.99]), 2)

            lignes_data = []
            for prod in selected:
                pid, prix_ht, tva_pct = prod
                qte = random.choices([1, 2, 3], weights=[70, 25, 5])[0]
                remise_ligne = round(random.choice([0, 0, 0, 5, 10, 15]), 2)
                ligne_ht = float(prix_ht) * qte
                ligne_tva = ligne_ht * float(tva_pct) / 100
                montant_ht += ligne_ht
                montant_tva += ligne_tva
                lignes_data.append((pid, qte, float(prix_ht), float(tva_pct), remise_ligne))

            montant_ht = round(montant_ht, 2)
            montant_tva = round(montant_tva, 2)
            montant_ttc = round(montant_ht + montant_tva + frais_livr - remise, 2)
            if montant_ttc < 0:
                montant_ttc = round(montant_ht + montant_tva + frais_livr, 2)
                remise = 0

            ref = f"CMD-{year}-{cmd_id:05d}"

            # INSERT commande
            conn.execute(text("""
                INSERT INTO commandes (id_commande, reference, id_client, id_adresse_livr, id_adresse_fact,
                    date_commande, statut, montant_ht, montant_tva, montant_ttc, frais_livraison,
                    id_promo, remise_montant)
                VALUES (:id, :ref, :client, :adr, :adr, :date, :statut, :ht, :tva, :ttc, :frais, :promo, :remise)
            """), {
                'id': cmd_id, 'ref': ref, 'client': client_id, 'adr': adresse_id,
                'date': date_cmd, 'statut': statut, 'ht': montant_ht, 'tva': montant_tva,
                'ttc': montant_ttc, 'frais': frais_livr, 'promo': promo_id, 'remise': remise
            })

            # INSERT lignes_commande
            for pid, qte, prix_u, tva_pct, remise_pct in lignes_data:
                ligne_id += 1
                total_lignes += 1
                conn.execute(text("""
                    INSERT INTO lignes_commande (id_ligne, id_commande, id_produit, quantite,
                        prix_unitaire_ht, tva_pct, remise_pct)
                    VALUES (:id, :cmd, :prod, :qte, :prix, :tva, :remise)
                """), {
                    'id': ligne_id, 'cmd': cmd_id, 'prod': pid,
                    'qte': qte, 'prix': prix_u, 'tva': tva_pct, 'remise': remise_pct
                })

            # INSERT paiement (sauf annulée)
            if statut != 'annulée':
                paiement_id += 1
                statut_paiement = 'capturé' if statut in ['livrée', 'expédiée'] else 'en_attente'
                if statut == 'remboursée':
                    statut_paiement = 'remboursé'
                # Validation: utiliser les valeurs exactes de la contrainte
                # paiements: en_attente, autorisé, capturé, refusé, remboursé
                conn.execute(text("""
                    INSERT INTO paiements (id_paiement, id_commande, id_moyen_paiement,
                        montant, devise, statut, date_paiement, reference_externe)
                    VALUES (:id, :cmd, :moyen, :montant, 'EUR', :statut, :date, :ref)
                """), {
                    'id': paiement_id, 'cmd': cmd_id,
                    'moyen': random.choice(moyens_paiement),
                    'montant': montant_ttc, 'statut': statut_paiement,
                    'date': date_cmd + timedelta(minutes=random.randint(1, 10)),
                    'ref': f"TXN-{year}-{paiement_id:06d}"
                })

            # INSERT livraison (livrée ou expédiée)
            if statut in ['livrée', 'expédiée', 'remboursée']:
                livraison_id += 1
                transporteur = random.choice(transporteurs)
                date_exped = date_cmd + timedelta(days=random.randint(1, 2))
                delai = random.randint(2, 7)
                date_prevue = (date_exped + timedelta(days=delai)).date()

                # Retard réaliste : 15% des livraisons
                en_retard = random.random() < 0.15
                if statut == 'livree':
                    delta_reel = delai + (random.randint(1, 3) if en_retard else random.randint(0, delai))
                    date_reelle = date_exped + timedelta(days=delta_reel)
                else:
                    date_reelle = None

                statut_livr = 'livré' if statut == 'livrée' else ('retour' if statut == 'remboursée' else 'expédié')
                conn.execute(text("""
                    INSERT INTO livraisons (id_livraison, id_commande, id_transporteur,
                        numero_suivi, statut, date_expedition, date_livraison_prevue, date_livraison_reelle, poids_reel_kg)
                    VALUES (:id, :cmd, :transp, :suivi, :statut, :exped, :prevue, :reelle, :poids)
                """), {
                    'id': livraison_id, 'cmd': cmd_id, 'transp': transporteur,
                    'suivi': f"{year}{livraison_id:010d}FR",
                    'statut': statut_livr,
                    'exped': date_exped, 'prevue': date_prevue,
                    'reelle': date_reelle,
                    'poids': round(random.uniform(0.1, 5.0), 2)
                })

            # Avis (40% des commandes livrées)
            if statut == 'livrée' and random.random() < 0.40:
                avis_id += 1
                note = random.choices([1, 2, 3, 4, 5], weights=[5, 8, 15, 35, 37])[0]
                date_avis = date_cmd + timedelta(days=random.randint(3, 20))
                prod_avis = lignes_data[0][0]
                conn.execute(text("""
                    INSERT INTO avis (id_avis, id_client, id_produit, id_commande,
                        note, titre, commentaire, date_avis, valide)
                    VALUES (:id, :client, :prod, :cmd, :note, :titre, :comm, :date, true)
                """), {
                    'id': avis_id, 'client': client_id, 'prod': prod_avis, 'cmd': cmd_id,
                    'note': note,
                    'titre': ['Excellent', 'Bien', 'Correct', 'Decu', 'A eviter'][note - 1],
                    'comm': ['Tres satisfait', 'Bon produit', 'Correct', 'Peut mieux faire', 'Mauvaise experience'][note - 1],
                    'date': date_cmd + timedelta(days=random.randint(3, 20))
                })

            # Retour (5% des livrées)
            if statut == 'livrée' and random.random() < 0.05:
                retour_id += 1
                date_retour = date_cmd + timedelta(days=random.randint(2, 14))
                conn.execute(text("""
                    INSERT INTO retours (id_retour, id_commande, id_produit, quantite,
                        motif, statut, date_demande, date_traitement, montant_rembourse)
                    VALUES (:id, :cmd, :prod, 1, :motif, 'remboursé', :date, :date2, :montant)
                """), {
                    'id': retour_id, 'cmd': cmd_id, 'prod': lignes_data[0][0],
                    'motif': random.choice(MOTIFS_RETOUR),
                    'date': date_retour,
                    'date2': date_retour + timedelta(days=random.randint(2, 5)),
                    'montant': round(montant_ttc * 0.9, 2)
                })

            # Ticket SAV (3% des commandes)
            if random.random() < 0.03:
                ticket_id += 1
                date_ticket = date_cmd + timedelta(days=random.randint(1, 10))
                conn.execute(text("""
                    INSERT INTO tickets_support (id_ticket, id_client, id_commande,
                        sujet, description, statut, priorite, date_creation, date_resolution)
                    VALUES (:id, :client, :cmd, :sujet, :desc, 'résolu', 'normale', :date, :date2)
                """), {
                    'id': ticket_id, 'client': client_id, 'cmd': cmd_id,
                    'sujet': random.choice(MOTIFS_SUPPORT),
                    'desc': 'Demande client generee automatiquement.',
                    'date': date_ticket,
                    'date2': date_ticket + timedelta(days=random.randint(1, 3))
                })

    conn.commit()

    # ── Stats finales ─────────────────────────────────────────────────────────
    total = conn.execute(text('SELECT COUNT(*) FROM commandes')).scalar()
    total_l = conn.execute(text('SELECT COUNT(*) FROM lignes_commande')).scalar()
    min_d = conn.execute(text('SELECT MIN(date_commande) FROM commandes')).scalar()
    max_d = conn.execute(text('SELECT MAX(date_commande) FROM commandes')).scalar()

    print(f'Commandes inserees : {total_commandes}')
    print(f'Lignes inserees    : {total_lignes}')
    print(f'Total commandes    : {total}')
    print(f'Total lignes       : {total_l}')
    print(f'Periode            : {min_d} → {max_d}')

    # Distribution par mois
    print()
    print('Distribution mensuelle :')
    dist = conn.execute(text("""
        SELECT TO_CHAR(date_commande, 'YYYY-MM') AS mois, COUNT(*) AS nb,
               ROUND(SUM(montant_ttc)::numeric, 0) AS ca
        FROM commandes WHERE statut != 'annulee'
        GROUP BY mois ORDER BY mois
    """)).fetchall()
    for row in dist:
        bar = '█' * (row[1] // 2)
        print(f"  {row[0]}  {bar:<15} {row[1]:3d} cmd  CA={row[2]:>8} EUR")
