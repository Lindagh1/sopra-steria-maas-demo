> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Audit en lecture seule

30 novembre 2026, Europe/Paris. Compte CLI : `admin`. Les états ci-dessous sont ceux observés pendant l'audit.

L'infrastructure MaaS est disponible. Deux écarts empêchent de déclarer la démonstration prête : le seul modèle publié est un simulateur et l'utilisateur existant possède déjà des abonnements. Le vrai LLM peut être conservé, mais le schéma installé ne permet pas de le référencer directement comme `InferenceService` dans un MaaSModelRef.

## Tableau de santé

| Élément | Statut | Preuve et conséquence |
|---|---|---|
| Connexion administrateur | OK | Login réussi ; `oc auth can-i '*' '*' --all-namespaces` = yes ; ClusterRoleBinding vers cluster-admin. |
| TLS API | Warning | Exception autorisée explicitement par l'utilisateur ; kubeconfig dédié hors dépôt ; contexte habituel conservé. |
| OpenShift | OK | 4.20.46 ; Available=True, Failing=False ; 34 ClusterOperators sans indisponibilité ou dégradation observée. |
| Mise à niveau OpenShift | Warning | Upgradeable=False, MissingRootCredential pour cloud-credential. Hors périmètre ; non modifié. |
| RHOAI | OK | CSV rhods-operator.3.5.4 Succeeded ; DSC et DSCI annoncent 3.5.4. Client annoncé en 3.5.0. |
| RHCL / Kuadrant | OK | RHCL 1.4.4 Succeeded ; Kuadrant Ready=True. |
| DataScienceCluster | OK | default-dsc Ready ; AI Gateway et aigateway.modelsAsAService Managed ; ModelsAsAServiceReady=True. |
| DSCInitialization | OK | default-dsci Ready ; monitoring Managed ; Prometheus/Thanos/Perses/OTel disponibles selon conditions. |
| Dashboard / Gen AI Studio | OK | Pods prêts ; genAiStudio=true, modelAsService=true. Parcours après login non testé. |
| OGX | OK | Managed, OGXReady=True ; opérateurs et pod de playground existant prêts. |
| GatewayClass / Gateway | OK | Trois classes Accepted ; data-science-gateway, openshift-ai-inference et maas-default-gateway Programmed=True. |
| HTTPRoute MaaS | OK | maas-demo/demo-llm-kserve-route résolue ; quotas Kuadrant Accepted=True et Enforced=True. |
| Découverte du hostname | OK | GET /maas-api/v1/tenants : HTTP 200, URL HTTPS ; deux listeners avec hostname explicite, chacun avec deux routes attachées. |
| Topologie sans LoadBalancer | Not tested | Gateway MaaS dotée d'un hostname ELB AWS ; topologie client non reproduite. |
| Modèle publié MaaS | Warning | maas-demo/demo-llm Ready ; llm-d-inference-sim:v0.7.1, mode random. Ce n'est pas une inférence réelle. |
| Véritable LLM | OK | my-first-model/llama-32-3b-instruct : InferenceService Standard Ready ; vLLM GPU ; GET /health, /v1/models et /openapi.json = HTTP 200. |
| Publication du vrai LLM | Blocked | Aucun MaaSModelRef pour Llama ; CRD limité aux kinds LLMInferenceService et ExternalModel. |
| Use case prédictif | OK | ventes-du-magasin/prevision-des-ventes Ready=True ; aucun changement effectué. |
| Utilisateur sans abonnement | Blocked | demo-user possède deux abonnements via demo-team et un rôle admin du projet maas-demo. |
| Fournisseur d'identité | OK | OpenShift OAuth → OpenID rhbk → realm Keycloak sso. Aucun Entra ID directement déclaré ; brokers éventuels derrière Keycloak non inspectés. |
| Login navigateur | Not tested | Page Keycloak « Sign in to your account » atteinte, lien Register visible ; aucune session authentifiée disponible. |
| Observabilité | OK | Prometheus, OTel, Perses, Thanos ; métriques Limitador, vLLM et Istio effectivement consultées. |
| Consommation individuelle | Warning | Label user absent des séries Limitador observées ; filtre user!="" du dashboard sans résultat. |
| Alertmanager / autoscrape | Warning | Un réplica Pending pour anti-affinité ; prometheus-self down mais prometheus-self-fixed up. Collecte MaaS présente. |
| Logs / traces | Warning | usageLogging=false ; CRDs LokiStack et TempoStack absents ; traces non configurées dans DSCI. |
| Inférence, 429, révocation | Not tested | Aucun appel de génération ni création/révocation de clé pendant cet audit. |

## Opérateurs installés

CSV uniques, tous Succeeded : RHOAI 3.5.4 ; RHCL 1.4.4 ; Authorino 1.4.4 ; Limitador 1.4.3 ; DNS 1.4.3 ; cert-manager 1.20.1 ; Cluster Observability 1.5.5 ; NVIDIA GPU 25.3.4 ; JobSet 1.0.1 ; NFD 4.20.0-202611041431 ; Pipelines 1.24.4 ; OpenTelemetry 0.158.0-202611041238 ; RHBK 26.4.18-opr.2 ; Serverless 1.37.3 ; packageserver 0.0.1-snapshot. Les copies de CSV dans les namespaces sont dédupliquées.

## Répartition des ressources

- models-as-a-service : gouvernance et MaasTenantConfig/default-tenant Active. L'absence de pods ici n'est pas une panne.
- redhat-ai-gateway-infra : maas-api et jobs de nettoyage des clés.
- redhat-ods-applications : contrôleur MaaS, dashboard et maas-ui.
- ai-tenants : infrastructure des tenants.
- maas-demo : simulateur, route, MaaSModelRef ; namespace autorisé sur la gateway.
- openshift-ingress : gateways, AuthPolicy commune, refus par défaut et traitement des payloads.
- kuadrant-system : Authorino, Limitador, Kuadrant.
- redhat-ods-monitoring : pile d'observabilité.

La policy `demo-access` autorise `demo-team` sur `maas-demo/demo-llm`. Les subscriptions `demo-low-quota` (50 tokens/1m, priorité 1) et `demo-quota` (2000 tokens/1m, priorité 10) couvrent ce même groupe et modèle. Toutes sont Active. Aucun sujet global `system:authenticated` n'y apparaît. Les permissions générales du dashboard ne constituent pas un abonnement MaaS.

`maas-gateway-auth`, gérée par maas-controller, cible la Gateway. Une AuthPolicy par MaaSAuthPolicy n'est pas observée. `maas-trlp-demo-llm` cible la HTTPRoute et agrège les deux quotas ; compteurs sur l'identité utilisateur et l'abonnement sélectionné ; Accepted=True et Enforced=True. `gateway-default-deny` existe également.

## Modèle réel candidat

Llama utilise `registry.redhat.io/rhaiis/vllm-cuda-rhel9:3.2.4` et le modelcar Llama 3.2 3B Instruct. Ressources : un GPU, mémoire demandée 6Gi, limite 16Gi. Le runtime lance `vllm.entrypoints.openai.api_server`. Identifiant retourné par /v1/models : `llama-32-3b-instruct`. OpenAPI expose POST /v1/chat/completions. Aucune génération testée.

La lecture HTTP a utilisé un tunnel local vers le pod, port 8080. Une première tentative de port-forward via le Service headless, port 80, a échoué ; cela ne démontre pas une panne du routage du Service dans le cluster.

## Identité : ce qui est prouvé

Avec impersonation CLI et groupes connus, demo-user ne peut pas administrer globalement le cluster ni créer de policy/subscription dans models-as-a-service, mais peut créer des Deployments dans maas-demo. Cela ne prouve pas une connexion navigateur ni les claims complets d'une session réelle.

Le lien Register suggère une possibilité d'inscription Keycloak ; l'inscription et l'accès d'un nouveau compte restent à vérifier. Ne pas retirer des droits à demo-user pour fabriquer le scénario sans abonnement.

## Preuves locales

Collectes ignorées par Git : evidence/audit-readonly.json, evidence/http-metrics-readonly.json et evidence/preflight-readonly.txt. Aucun objet Secret n'a été demandé. Aucune modification de ressource distante appliquée.
