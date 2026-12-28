# Reproduire sur une nouvelle plateforme

[Accueil](../README.md) · [Guide produit Red Hat 3.5](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index) · [Dépôt compagnon](https://github.com/rh-aiservices-bu/rhoai-maas-guide) · [Installation automatisée](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/quick-start.html) · [Modèles CPU](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/05-maas-models.html)

## 1. Choisir le mode

- **Sandbox vierge dédiée**. Utiliser install sur un OpenShift provisionné. Le socle amont peut créer des opérateurs, des secrets, une base, des ressources réseau et modifier la configuration de la plateforme. Lire ses scripts au préalable. Pas de suppression automatique.
- **Socle déjà administré**. Utiliser plan et faire relire les YAML. Sur un environnement partagé, intégrer les seuls objets autorisés via GitOps avec les noms du client. Ne pas lancer install. Le mode deploy suppose un tenant de labo par défaut, des groupes et namespaces réservés et l’autorisation d’écrire une DestinationRule dans openshift-ingress.
- **Ancienne sandbox déjà peuplée**. Ne pas adopter ni supprimer les objets existants. Rejouer le guide de démo sur place. Les noms identiques sans label de propriété arrêtent le nouveau script.

## 2. Contrôler avant de lancer

1. Vérifier la [matrice OpenShift AI](https://access.redhat.com/articles/rhoai-supported-configs), les droits de téléchargement et le canal du correctif 3.5. Prévoir un administrateur pour le socle, puis des comptes non administrateurs pour la recette. Utiliser un contexte oc dédié, sans jeton dans un fichier versionné.
2. Prévoir des nœuds x86_64 compatibles avec le moteur vLLM CPU. Le labo réservait 4 CPU et 12 Gio pour Qwen, 2 CPU et 6 Gio pour SmolLM2. La variante du guide peut demander 4 à 8 CPU et 16 Gio pour Qwen. Ajouter les opérateurs, la base, les collecteurs, le Workbench et les Playgrounds. Contrôler les ressources disponibles par nœud, les quotas, une StorageClass dynamique et l’espace PVC. Aucun GPU requis.
3. Vérifier DNS, HTTPS, CA, accès à registry.redhat.io et aux poids Hugging Face, accès GitHub et PyPI ou miroirs. Valider les licences des modèles. Pour un site déconnecté, remplacer les URI et images et adapter l’installation, qui nécessite ici un réseau connecté.
4. Disposer de Bash, Git, oc avec kustomize et droits suffisants, curl, jq, openssl, envsubst, Python 3.10+ et PyYAML. Installer les dépendances dans un environnement isolé si besoin.
5. Connecter les comptes admin, user1, user2, user3 et user4 via le fournisseur d’identité du cluster. Avec Keycloak, choisir le realm lié à OpenShift, Users → Create user, saisir le nom, enregistrer puis Credentials → Set password hors partage. Avec Entra ID, faire confirmer par l’équipe IAM les claims de nom, groupes, audience et leur synchronisation. Les groupes OpenShift ne créent pas les comptes IdP. Vérifier que les utilisateurs ont accès au dashboard RHOAI et que user1 n’hérite d’aucune souscription globale.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
oc whoami
oc whoami --show-server
bash run.sh plan
git -C .guide rev-parse HEAD
less generated/plan.yaml
```

Le premier lancement clone le guide courant. Conserver la révision relue. Pour une nouvelle copie du dossier, définir GUIDE_REV avec le SHA approuvé avant le premier plan. Si .guide existe, il reste sur sa révision. Contrôler aussi les images et versions des opérateurs, car le SHA ne fige pas les catalogues OLM. Le plan du socle se consulte séparément dans .guide avec `bash scripts/setup-maas.sh --rhoai-version 3.5 --skip-models --skip-verify --with-observability --to-phase 7 --dry-run`.

## 3. Comprendre les étapes de la commande

1. Le guide installe notamment RHOAI, Red Hat Connectivity Link 1.4.x, cert-manager et Leader Worker Set. Vérifier les CSV Succeeded, le CR Kuadrant dans kuadrant-system et l’authentification de l’inférence distribuée llm-d. JobSet concernait Trainer dans le labo. Le GPU Operator ne fait pas partie du scénario CPU.
2. Contrôler GatewayClass openshift-default, Gateway maas-default-gateway dans openshift-ingress, listener HTTPS 443 avec hostname DNS explicite et certificat adapté. Attendre Programmed, Accepted, ResolvedRefs. La sélection des namespaces doit correspondre au label maas.opendatahub.io/gateway-access=true pour le projet modèle et les namespaces de routes nécessaires, notamment redhat-ods-applications si requis. Éviter from All. Sans LB, vérifier le routage public, le DNS et le certificat avant l’API. Ne pas contourner TLS.
3. PostgreSQL 14+ doit être joignable depuis maas-api sur TCP 5432 avec TLS. Vérifier le Secret maas-db-config dans le namespace renvoyé par status.infraNamespace du MaasTenantConfig, souvent redhat-ai-gateway-infra. Pour un client, définir sauvegarde, rotation et restauration. Limiter le réseau à la source nécessaire.
4. Dans DataScienceCluster, vérifier spec.components.aigateway.managementState et aigateway.modelsAsAService.managementState à Managed. Pour le Playground, activer ogx. Dans OdhDashboardConfig, vérifier modelAsService, genAiStudio, maasAuthPolicies et externalModels sous spec.dashboardConfig. Ne pas écraser le DSC entier.
5. L’atelier exclut les modèles, offres globales et vérifications génériques de l’amont. Il sélectionne le LLMInferenceService du modèle qwen3-06b et adapte ses noms. Relire les arguments, image, profils, routes, nom servi et API réellement proposée par le cluster. Pour une variante différente, arrêter avant apply et adapter native() dans demo.py. Le script ne reprend pas les règles system:authenticated du guide.
6. Les fichiers 01-modele, 04-tls, 02-externe publient SmolLM2. Le service OpenShift émet un certificat pour le nom court .svc. La DestinationRule valide cette identité avec la CA de service montée dans le proxy. Vérifier le chemin, la présence du label du pod Gateway, le sélecteur du pod KServe et les NetworkPolicy existantes, qui sont additives. La clé factice est réservée au serveur local sans clé amont. Pour une API tierce, fournir un vrai Secret hors dépôt et gérer la rotation. Tester le refus d’un accès direct depuis un autre projet ainsi que l’absence de contournement du modèle natif.
7. Le script applique la référence native, les autorisations et abonnements du tenant models-as-a-service. Il utilise un dry-run serveur par objet juste avant écriture. Une erreur peut donc laisser une installation partielle. Reprendre après correction sur ce même labo. Le label de propriété protège les ressources applicatives homonymes, pas les ressources que l’installateur amont gère lui-même.

## 4. Recette et fin d’atelier

Exécuter `bash run.sh verify`, contrôler les conditions Ready et les HTTPRoutes attachées. Suivre [les quatre comptes](DEMO.md) puis [Usage](USAGE.md). Pour une organisation avec plusieurs tenants, revoir les namespaces, l’identité et les passerelles selon le chapitre 1.20 de la documentation. Ne jamais appliquer le plan du tenant par défaut tel quel.

Révoquer les clés de test, fermer les noyaux et arrêter les Workbenches. Sur une sandbox jetable, utiliser la procédure de destruction de l’environnement. Si elle doit être conservée, faire inventorier par l’administrateur les ressources marquées atelier.maas.example/owner=lab-cpu-v1 et les dépendances créées après déploiement. Retirer les droits avant les modèles, puis les projets uniquement après sauvegarde. Ne jamais supprimer des opérateurs partagés pour nettoyer l’exercice.
