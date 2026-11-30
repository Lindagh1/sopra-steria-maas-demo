> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Observabilité vérifiée

Audit du 30 novembre 2026. Les données ci-dessous sont historiques et proviennent de la sandbox. Aucun appel d'inférence n'a été envoyé pendant cet audit.

## Chaîne disponible

Kuadrant a `spec.observability.enable:true`. Le MaasTenantConfig a `spec.telemetry.enabled:true`. La TelemetryPolicy `maas-telemetry` et l'objet Istio Telemetry `latency-per-subscription` sont présents dans openshift-ingress.

La pile RHOAI dispose de Prometheus, d'un collecteur OpenTelemetry, de Thanos et de Perses. Les monitors ciblent notamment Limitador, la gateway, maas-api et les runtimes. User Workload Monitoring est aussi activé. Aucun LokiStack ni TempoStack n'est installé selon les CRDs disponibles ; usageLogging=false.

Le guide compagnon décrit une collecte RHOAI 3.5 pilotée par Cluster Observability, tandis que la documentation produit MaaS indique encore UWM parmi les prérequis. Les deux sont présents ici : aucune désactivation ne peut être justifiée par cet audit. [Guide compagnon](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/07-observability.html), [documentation produit](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index).

## Mesures observées

| Mesure instantanée du compteur | Résultat | Portée |
|---|---:|---|
| authorized_hits_total, demo-low-quota | 55 | Simulation facebook/opt-125m ; compteur cumulatif, pas quota restant. |
| authorized_hits_total, demo-quota | 164 | Même simulation ; compteur cumulatif. |
| authorized_calls_total, demo-low-quota | 1 | Appels autorisés historiques. |
| authorized_calls_total, demo-quota | 4 | Appels autorisés historiques. |
| limited_calls_total, demo-low-quota | 2 | Refus historiques ; pas un test 429 exécuté par cet audit. |
| vllm:prompt_tokens_total, Llama réel | 129 | Compteur historique du runtime. |
| vllm:generation_tokens_total, Llama réel | 88 | Compteur historique ; aucune réponse générée capturée pendant l'audit. |

Les noms `authorized_hits`, `authorized_calls`, `limited_calls` sans suffixe existent aussi, ainsi que les variantes `_total`. Ne pas sommer les deux familles : cela pourrait compter deux fois la même activité.

Les séries Istio comprennent des réponses 200, 201, 401, 403, 404, 426 et 429. Leur somme globale n'isole ni la nouvelle démo ni un utilisateur. Une valeur historique 429 ne valide pas le scénario E.

## Limitation individuelle et dashboard

Le PersesDashboard `dashboard-3-maas-usage-admin` contient des requêtes filtrant `user!=""`. Or les séries `authorized_hits_total`, `authorized_calls_total` et `limited_calls_total` observées ne comportent pas de label user. La requête suivante a retourné un vecteur vide :

```promql
count(authorized_hits_total{user!=""})
```

Il existe donc un décalage entre les filtres du dashboard et les métriques disponibles. Cela explique pourquoi ces requêtes ne renvoient rien ; le rendu visuel du dashboard après login reste non testé. Ne pas promettre une consommation individuelle. Le fait que Limitador applique des compteurs par identité dans sa policy ne garantit pas la présence d'un label utilisateur dans les métriques exportées.

## PromQL adapté aux labels présents

Requêtes exécutées avec succès :

```promql
sum by (model, subscription) (authorized_hits_total)
sum by (subscription) (authorized_calls_total)
sum by (subscription) (limited_calls_total)
sum by (response_code) (istio_requests_total)
sum by (model_name) (vllm:prompt_tokens_total)
sum by (model_name) (vllm:generation_tokens_total)
```

Requêtes proposées pour une fenêtre de démonstration, construites à partir des séries vérifiées mais non exécutées pendant cet audit :

```promql
sum by (model, subscription) (
  increase(authorized_hits_total{subscription="sopra-demo-standard"}[5m])
)
sum by (subscription) (
  increase(limited_calls_total{subscription="sopra-demo-standard"}[5m])
)
```

L'abonnement sopra-demo-standard n'existe pas encore. Les requêtes seront donc vides avant création et consommation. `increase` est une estimation de variation tenant compte des réinitialisations ; ce n'est pas une facture ni un solde exact de quota.

Le quota configuré se lit dans MaaSSubscription. La consommation historique se lit dans les compteurs. Le quota restant en temps réel doit être vérifié dans les headers HTTP lorsqu'ils sont exposés ; aucun header X-RateLimit-* ou Retry-After n'a été capturé pendant cet audit. Son affichage dans l'UI n'est pas démontré.

## Vérifier sans modifier

```bash
oc get kuadrant kuadrant -n kuadrant-system -o yaml
oc get maastenantconfig default-tenant -n models-as-a-service -o yaml
oc get config.maas.opendatahub.io default -o yaml
oc get perses,persesdashboards -n redhat-ods-monitoring
oc get telemetrypolicy,telemetry -n openshift-ingress
oc get pods -n redhat-ods-monitoring
```

Pour une lecture API locale, le Service `data-science-monitoringstack-prometheus` expose HTTPS sur 9090. Pendant l'audit, un port-forward temporaire sur 127.0.0.1:19090 a été utilisé ; les tunnels sont fermés après collecte. Ne pas reprendre une URL HTTP sur ce port : elle retourne 400 « Client sent an HTTP request to an HTTPS server ».

Un réplica Alertmanager reste Pending à cause de l'anti-affinité sur le nœud disponible. L'autoscrape `prometheus-self` est down mais une cible `prometheus-self-fixed` est up. Ces constats n'empêchent pas la présence des séries vérifiées et n'ont pas été corrigés.
