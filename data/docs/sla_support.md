# SLA Support et escalade

## Niveaux de priorité
- **P1 (Critique)** : client `Platinum` avec `support_tickets >= 30` — réponse cible < 2h.
- **P2 (Élevé)** : client `Gold` ou `Silver` avec `support_tickets >= 20` — réponse cible < 8h.
- **P3 (Standard)** : autres cas — réponse cible < 24h.

## Règle d'ancrage
- En l'absence de règle explicite dans la documentation, l'assistant doit retourner `insufficient_evidence` et ne jamais inventer un délai de SLA.
