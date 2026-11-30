> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Rapport de validation

30 novembre 2026, Europe/Paris. Audit en lecture seule. Le blocage TLS initial a été levé par l’autorisation explicite de l’utilisateur d’utiliser une connexion sans validation du certificat API dans cette sandbox. La connexion a réussi avec le compte admin. Le token est absent du dépôt.

## Vérifications réalisées

- **PASS** : authentification administrateur et droit global cluster-admin vérifiés.
- **PASS** : OpenShift 4.20.46, RHOAI 3.5.4, RHCL 1.4.4 identifiés ; DSC/DSCI Ready ; 34 ClusterOperators sans indisponibilité ou dégradation observée.
- **PASS** : inventaire des modèles, gateways, politiques, subscriptions, identité et observabilité.
- **PASS** : CRDs MaaS lues et comparées à oc explain. MaaSModelRef ne prend pas directement InferenceService.
- **PASS** : vrai Llama chargé ; GET /health, /v1/models et /openapi.json HTTP 200 ; identifiant llama-32-3b-instruct ; méthode POST /v1/chat/completions exposée. Aucun POST envoyé.
- **PASS** : /maas-api/v1/tenants HTTP 200 via le compte admin ; découverte hostname fonctionnelle dans cette topologie avec LoadBalancer.
- **PASS** : /maas-api/v1/models HTTP 200 avec liste vide pour le compte admin ; ne pas extrapoler à la visibilité du catalogue dans toutes les pages du dashboard.
- **PASS** : maas-gateway-auth et maas-trlp-demo-llm Accepted/Enforced ; quotas existants 50/1m et 2000/1m.
- **PASS** : données historiques Limitador, vLLM et Istio consultées via Prometheus.
- **FAIL** : disponibilité de séries Limitador avec label user non vide pour les requêtes du dashboard observé ; vecteur vide. Le rendu UI reste NOT TESTED.
- **PASS** : aucun Secret demandé, aucune ressource distante modifiée ; use case prédictif toujours Ready lors de sa vérification.

## Critères d’acceptation de la démonstration

| Critère | Statut | Preuve / élément manquant |
|---|---|---|
| Login réel non-administrateur | BLOCKED | Compte demo-user existant, mais pas de session navigateur authentifiée disponible. |
| Comportement sans subscription | BLOCKED | demo-user possède déjà deux subscriptions ; nouveau compte nécessaire ; message exact non capturé. |
| Attribution depuis dashboard admin | NOT TESTED | Page SSO atteinte ; aucune session admin UI utilisée. |
| Création et inspection de nouvelles MaaSAuthPolicy/MaaSSubscription | NOT TESTED | Ressources existantes inspectées seulement. |
| Politiques Kuadrant de la nouvelle démo | NOT TESTED | Politiques existantes vérifiées, nouvelle gouvernance non créée. |
| Catalogue et subscriptions utilisateur | NOT TESTED | Pas de login utilisateur effectif dans l’UI. |
| Clé avec expiration et scoping visibles | NOT TESTED | Aucune clé créée. |
| Inférence réelle réussie de bout en bout MaaS | BLOCKED | Llama compatible découvert, mais non publié ; modèle actuellement publié = simulateur. |
| Quota et consommation observables | NOT TESTED | Infrastructure et compteurs historiques vérifiés ; nouvelle démo et affichage utilisateur non testés ; label user absent. |
| HTTP 429 contrôlé | NOT TESTED | Refus historiques visibles, aucun 429 déclenché par cet audit. |
| Rejet après révocation | NOT TESTED | Aucune clé révoquée ni réutilisée. |
| Nouvelle clé fonctionnelle | NOT TESTED | Aucune rotation réalisée. |
| Dépôt de démonstration complet et reproductible | BLOCKED | Dépôt d’audit réel créé ; raccordement modèle et comptes à finaliser avant scripts de démonstration. |
| Aucun changement sur les workloads existants | PASS | Opérations de lecture, accès API GET et tunnels locaux uniquement ; aucun apply, patch, delete ou rollout. |

## Validation locale et exécution des scripts

Le script preflight.sh a été exécuté sur la sandbox avec le serveur attendu et l’exception TLS autorisée. Il termine avec code 2 et **une commande non aboutie** : LokiStack absent du cluster. Ce résultat est conservé, et non présenté comme une exécution sans avertissement.

La syntaxe des scripts est vérifiée par bash -n. Le garde-fou a déjà refusé un contexte visant une autre sandbox. Le dépôt Git est local, sans commit ni remote ; .env, kubeconfig, certificats et preuves brutes sont ignorés. Une recherche de motifs de tokens et clés privées ne remplace pas une revue avant publication.

Aucun server-side dry-run de manifest : aucun manifest de modification n’a encore été finalisé. Aucun screenshot de parcours authentifié ; aucune validation officielle Red Hat revendiquée.

## Preuves et suite

Preuves locales : evidence/audit-readonly.json, evidence/http-metrics-readonly.json, evidence/preflight-readonly.txt. Les noms internes et routes qui y figurent doivent être relus avant partage. Le tableau de santé complet est dans audit.md ; les options de préparation dans proposed-changes.md.
