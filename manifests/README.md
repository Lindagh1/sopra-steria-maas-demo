# Manifestes du scénario validé

Manifestes de la répétition du 30 novembre 2026 sur RHOAI 3.5.4, expliqués dans [le guide YAML](../docs/yaml-explained.md).

- `00-platform/` : dépendances, gateway et base MaaS, à préparer avant la séance.
- `01-identity/` : groupe et lecture du projet consommateur.
- `02-model/` : vrai Qwen CPU en LLMInferenceService et MaaSModelRef.
- `02-external/` : Llama existant publié via façade HTTPS authentifiée.
- `03-governance/` : autorisation et abonnement, identiques aux objets créés par la console.
- `04-observability/` : stockage de laboratoire et Loki.

Utiliser `scripts/demo.py` pour remplacer les paramètres, découvrir le domaine ingress et préparer les Secrets. **Ne pas appliquer le dossier récursivement** : le provider contient un domaine d'exemple, la gateway est un template, et les dépendances doivent être prêtes dans l'ordre.

`python scripts/lifecycle.py export` produit les objets installés dans `.rendered/`, sans Secrets. Cet export nécessite les credentials préparés par le script. Les fichiers sont testés par cet atelier ; ils ne sont pas certifiés par Red Hat.
