# Vérifier la consommation et comprendre les refus

[Accueil](../README.md) · [Recette](DEMO.md) · [Télémétrie et configuration produit](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index)

## Valider chaque niveau

1. OpenShift → Workloads → ConfigMaps → openshift-monitoring → cluster-monitoring-config. Conserver les réglages existants et vérifier enableUserWorkload: true dans config.yaml. Dans openshift-user-workload-monitoring, rechercher Prometheus et Thanos Ruler en état Running.
2. Contrôler le CR Kuadrant et la collecte de Limitador. OpenShift → Observe → Metrics. Exécuter séparément `authorized_calls` et `limited_calls`. Grouper par route avec `sum by (limitador_namespace) (increase(limited_calls[10m]))`. Ces compteurs ne mesurent pas les tokens. Vérifier les cibles et les ServiceMonitor ou PodMonitor en cas de résultat vide.
3. Vérifier la phase observabilité du guide amont puis la pile de monitoring RHOAI sur la version installée. Le labo a utilisé Cluster Observability Operator 1.5.8 et Red Hat build of OpenTelemetry 0.158.0. Contrôler le stockage et la rétention dans DSCInitialization, les collecteurs maas-telemetry, Prometheus, Thanos, Perses, les sources et tableaux de bord dans redhat-ods-monitoring. Vérifier le paramètre observabilityDashboard dans OdhDashboardConfig. La phase amont seule ne garantit pas la vue Usage.
4. Si la collecte nominative est autorisée, vérifier le MaasTenantConfig default-tenant du namespace models-as-a-service. Le paramètre spec.telemetry.enabled doit être actif et spec.telemetry.metrics.captureUser à true. Ne pas confondre cet objet avec l’AITenant. Documenter la finalité, la rétention et l’accès aux données avant activation. Les séries antérieures ne sont pas enrichies rétroactivement.
5. Avec user2, exécuter une inférence et conserver l’heure et le champ usage. Avec admin, Observe & monitor → Dashboard → Usage → Last 30 minutes → User user2 → Subscription sopra-standard. Actualiser après collecte. Vérifier la ligne par modèle. Recommencer avec user4 et le refus. En 3.5 cette vue admin est en Technology Preview. Pour l’utilisateur, distinguer la limite de l’offre, les tokens par appel et le solde de la fenêtre, qui n’est pas affiché dans cette démo.

## Diagnostic rapide

| Symptôme | Action |
|---|---|
| Aucune offre | Si user1, résultat attendu. Sinon comparer identité, groupes, owner, subjects, namespace, référence et tenant effectif. Ready et HTTP 200 avec une liste vide ne prouvent pas l’attribution. |
| Aucun projet dans Playground | Sélectionner le projet personnel et vérifier le RoleBinding. La page Subscriptions reste un test indépendant. |
| 401 ou 403 | Vérifier expiration, révocation, accès au modèle et autorisations Authorino. Rejouer la cellule 4 avec la même clé et le même noyau. Si 200 persiste, documenter le délai et l’identité avant toute conclusion. |
| 429 | Déplier le détail de Server error. Attendre une nouvelle fenêtre, ouvrir un nouveau chat, puis envoyer un prompt court. |
| 503 ou cluster_not_found | Vérifier le listener, ses routes, les EndpointSlices, le port 443, la CA de service et le SAN court .svc. Pour une adresse non découverte, comparer hostname, DNS et certificat, notamment sans LB. |
| Admission COO refusée | Lire le compte, le verbe, la ressource et le namespace dans Events. Faire revoir les droits locaux par le responsable sécurité. Ne pas désactiver la protection. Les exceptions Perses ou ServiceMonitor du labo ne sont pas installées par défaut. |
| Usage vide | Distinguer une cible absente, une collecte non nominative, un filtre trop précis et une source Perses indisponible. Comparer les journaux du proxy Gateway, de maas-api et des collecteurs depuis Workloads → Pods → Logs sur la même période. Masquer clés, en-têtes et contenu des requêtes. |

Pour facturer, rapprocher identifiant de requête, horodatage, statut, modèle, utilisateur, souscription et tokens d’entrée et de sortie. Appliquer les tarifs correspondants, traiter les doublons, les erreurs, les tentatives et les valeurs manquantes avant toute imputation.
