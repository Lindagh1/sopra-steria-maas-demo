# Retrouver les ressources YAML dans OpenShift

Cette fiche sert pendant la démonstration. **Compte admin, console OpenShift, lecture seule.** Les liens ciblent **sandbox182** depuis le 8 décembre 2026. Les captures restent des illustrations de sandbox203 ; si l'adresse du cluster change, utiliser les mêmes noms dans la recherche.

## Le geste commun, sans commande

1. Ouvrir [la console OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com).
2. Cliquer **Home → Search**.
3. En haut, choisir le **Project** indiqué ci-dessous. Au besoin, commencer par **All projects**.
4. Ouvrir le sélecteur **Resources / Type to filter**, saisir le type exact et le cocher. Décocher le type précédent pour garder une liste simple.
5. Cliquer le **nom de l’objet**, puis l’onglet **YAML**.
6. Utiliser l’icône **Toggle fullscreen mode** si nécessaire. Chercher visuellement `spec`, puis `status` ; laisser `managedFields` replié. Ne pas enregistrer de modification.

`spec` décrit ce que l’on demande. `status` décrit ce que les contrôleurs ont constaté. Une condition `False` n’est pas toujours une panne : `Degraded = False` est généralement une bonne nouvelle. Lire le nom de la condition.

![YAML de l’abonnement dans OpenShift](screenshots/14-yaml-abonnement.jpg)

## 1. Le serveur natif

**Projet :** `sopra-maas-models` · **Type :** `LLMInferenceService` · **Nom :** `sopra-qwen-05b`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/serving.kserve.io~v1alpha2~LLMInferenceService/sopra-qwen-05b/yaml)

**Montrer :** `spec.model.uri`, `spec.baseRefs[].name: sopra-qwen-05b`, `spec.router.gateway.refs`, puis `Ready = True`.

**Dire :** « Cet objet décrit le serveur qui fait tourner le nouveau modèle. »

## 2. Sa publication MaaS

**Projet :** `sopra-maas-models` · **Type :** `MaaSModelRef` · **Nom :** `sopra-qwen-05b`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/maas.opendatahub.io~v1alpha1~MaaSModelRef/sopra-qwen-05b/yaml)

**Montrer :** `spec.modelRef.kind: LLMInferenceService` et le nom du modèle.

**Dire :** « Cette référence raccorde le serveur natif au service MaaS. »

## 3. Le serveur déjà disponible

**Projet :** `sopra-maas-models` · **Type :** `ExternalProvider` · **Nom :** `sopra-llama-provider`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/inference.opendatahub.io~v1alpha1~ExternalProvider/sopra-llama-provider/yaml)

**Montrer :** `spec.endpoint`, `spec.provider`, `spec.auth.secretRef.name`. Ne pas ouvrir le Secret.

**Dire :** « Le provider indique comment joindre le backend existant. »

## 4. Le modèle choisi chez ce provider

**Projet :** `sopra-maas-models` · **Type :** `ExternalModel` · **Nom :** `sopra-llama-external`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/inference.opendatahub.io~v1alpha1~ExternalModel/sopra-llama-external/yaml)

**Montrer :** `spec.modelName`, `externalProviderRefs[].ref.name`, `targetModel`, `path` et `apiFormat`.

**Dire :** « Nous choisissons le modèle à exposer et le format de requête accepté. »

## 5. La publication externe MaaS

**Projet :** `sopra-maas-models` · **Type :** `MaaSModelRef` · **Nom :** `sopra-llama-external`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/maas.opendatahub.io~v1alpha1~MaaSModelRef/sopra-llama-external/yaml)

**Montrer :** `spec.modelRef.kind: ExternalModel` et son nom.

**Dire :** « Le natif et l’externe rejoignent le même mécanisme MaaS. »

## 6. Les personnes autorisées

**Projet :** `models-as-a-service` · **Type :** `MaaSAuthPolicy` · **Nom :** `sopra-demo-standard-policy`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/models-as-a-service/maas.opendatahub.io~v1alpha1~MaaSAuthPolicy/sopra-demo-standard-policy/yaml)

**Montrer :** `spec.subjects.groups` et `spec.modelRefs`.

**Dire :** « Cette policy autorise le groupe à accéder aux modèles. »

## 7. L’offre et ses limites

**Projet :** `models-as-a-service` · **Type :** `MaaSSubscription` · **Nom :** `sopra-demo-standard`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/models-as-a-service/maas.opendatahub.io~v1alpha1~MaaSSubscription/sopra-demo-standard/yaml)

**Montrer :** `spec.owner.groups`, `spec.modelRefs`, `tokenRateLimits`, `priority` et l’état Active/Ready.

**Dire :** « Cet abonnement attribue les modèles et leurs limites au groupe. »

## 8. La règle de limitation générée

**Projet :** `sopra-maas-models` · **Type :** `TokenRateLimitPolicy` · **Nom :** `maas-trlp-sopra-qwen-05b`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/kuadrant.io~v1alpha1~TokenRateLimitPolicy/maas-trlp-sopra-qwen-05b/yaml)

**Montrer :** `spec.targetRef`, puis `status.conditions` : Accepted et Enforced à True.

**Dire :** « Le contrôleur a traduit l’abonnement en règle appliquée. On modifie l’abonnement source, pas cette règle générée. »

## 9. Le service de compteurs

**Projet :** `kuadrant-system` · **Type :** `Limitador` · **Nom :** `limitador`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/kuadrant-system/limitador.kuadrant.io~v1alpha1~Limitador/limitador/yaml)

**Montrer :** Le nom et `Ready = True`.

**Dire :** « Limitador tient les compteurs utilisés pour les limites. »

## 10. Le tenant

**Projet :** `ai-tenants` · **Type :** `AITenant` · **Nom :** `models-as-a-service`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/ai-tenants/maas.opendatahub.io~v1alpha1~AITenant/models-as-a-service/yaml)

**Montrer :** `status.tenantNamespace` et la référence de gateway dans le statut.

**Dire :** « Le tenant relie un périmètre de gouvernance à son point d’entrée. »

## 11. La porte d’entrée

**Projet :** `openshift-ingress` · **Type :** `Gateway` · **Nom :** `maas-default-gateway`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/openshift-ingress/gateway.networking.k8s.io~v1~Gateway/maas-default-gateway/yaml)

**Montrer :** `spec.listeners[].hostname`, le listener HTTPS, `allowedRoutes` et Programmed = True.

**Dire :** « La gateway expose les modèles et accepte les routes des namespaces sélectionnés. »

## 12. La télémétrie du tenant

**Projet :** `models-as-a-service` · **Type :** `MaasTenantConfig` · **Nom :** `default-tenant`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/models-as-a-service/maas.opendatahub.io~v1alpha1~MaasTenantConfig/default-tenant/yaml)

**Montrer :** `spec.telemetry.enabled` et `spec.telemetry.metrics.captureUser`.

**Dire :** « La télémétrie peut rattacher la consommation à l’utilisateur. »

## 13. Le stockage des journaux d’usage

**Projet :** `redhat-ods-monitoring` · **Type :** `LokiStack` · **Nom :** `usage`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/redhat-ods-monitoring/loki.grafana.com~v1~LokiStack/usage/yaml)

**Montrer :** La condition Ready. Lire aussi les éventuels avertissements, sans promettre une plateforme sans alerte.

**Dire :** « Loki conserve les événements sur lesquels reposent les vues Usage (logs). »

## 14. La configuration vLLM CPU du modèle

**Projet :** `sopra-maas-models` · **Type :** `LLMInferenceServiceConfig` · **Nom :** `sopra-qwen-05b`.

[Ouvrir directement le YAML](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com/k8s/ns/sopra-maas-models/serving.kserve.io~v1alpha2~LLMInferenceServiceConfig/sopra-qwen-05b/yaml)

**Montrer :** l'annotation `openshift.io/display-name: Sopra — vLLM CPU`, `opendatahub.io/template-name: sopra-vllm-cpu`, puis l'image CPU et la commande `vllm.entrypoints.openai.api_server` dans `spec.template.containers`.

**Dire :** « Le profil matériel indique les CPU et la mémoire. Cette configuration indique le logiciel qui sert le modèle. Ici, c'est vLLM sur CPU. Le nom de cette copie locale correspond à la référence baseRefs du modèle. »

Le template global reste disponible sous `redhat-ods-applications/sopra-vllm-cpu`. La phase d'installation prépare automatiquement la copie locale à partir de ce template.

## Si une ressource n’apparaît pas

Vérifier le compte admin, le projet, le type sélectionné et le filtre de nom. Une ressource absente dans un namespace ne signifie pas qu’elle a disparu du cluster. Pour AITenant, le projet est **ai-tenants**, même si son nom et son namespace de service sont **models-as-a-service**.

Les pages YAML ne sont pas un formulaire utilisateur. Ne pas ouvrir les valeurs de Secrets, ne pas importer un deuxième exemplaire d’un objet déjà présent et ne pas cliquer Save pour une simple démonstration. Les fichiers réutilisables du dépôt sont expliqués dans [le guide YAML détaillé](yaml-explained.md).
