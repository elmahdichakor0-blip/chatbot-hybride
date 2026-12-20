# Politique de rétention client (E-commerce)

## Règles par segment d'abonnement (`subscription_type`)
- **Basic** : relance automatisée à J+30 d'inactivité (`last_purchase_days_ago >= 30`). Bon d'achat de 5 % uniquement si `total_orders >= 10`.
- **Silver** : conseiller dédié à partir de 15 tickets (`support_tickets >= 15`). Remise fidélité de 10 % si `tenure_months >= 24`.
- **Gold** : revue trimestrielle du compte. Offre de rétention prioritaire (15 % ou livraison offerte) si `churn = 1` ou `last_purchase_days_ago >= 90`.
- **Platinum** : escalade immédiate vers un Account Manager dès `support_tickets >= 25` ou baisse du panier moyen (`avg_order_value`).

## Critères de non-éligibilité
- Aucune remise automatique n'est accordée sans vérification préalable du dossier client via l'outil structuré.
