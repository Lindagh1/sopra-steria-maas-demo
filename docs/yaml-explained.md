# Lire, montrer et adapter les YAML

Le [conducteur](conducteur-demo-sandbox203.md) donne les clics et les phrases du présentateur. Ce guide explique les champs du dépôt. `config/demo.yaml` est le point de personnalisation avant la première installation.

## La chaîne exacte

`ExternalModel.spec.externalProviderRefs[].ref.name` référence le provider. `MaaSModelRef.spec.modelRef` référence ensuite cet ExternalModel. Pour le natif, ce dernier champ référence directement le LLMInferenceService. MaaSAuthPolicy et MaaSSubscription référencent chacune les MaaSModelRef par **nom et namespace** ; elles n'ont pas de pointeur obligatoire l'une vers l'autre.

La policy autorise le groupe ; l'abonnement attribue au groupe une offre comprenant les modèles et leurs limites. Le formulaire peut créer la policy automatiquement, mais les deux objets restent distincts. Cette distinction est décrite dans le [guide officiel MaaS, sections subscriptions et authorization policies](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service).

## Champs communs et organisation

- `apiVersion` / `kind` : version et type fournis par la CRD installée. Vérifier avec `oc explain` et la validation serveur.
- `metadata.name` : identifiant stable ; utiliser par exemple `<équipe>-<modèle>-<taille>` et `<équipe>-<offre>`.
- `metadata.namespace` : emplacement de l'objet ; distinguer le namespace tenant du namespace runtime.
- `openshift.io/display-name` et `openshift.io/description` : textes affichés dans le dashboard.
- `app.kubernetes.io/managed-by: sopra-maas-demo` : propriété contrôlée par les scripts. Un objet existant sans ce label n'est pas adopté automatiquement.
- `app.kubernetes.io/part-of` : regroupement des ressources de l'atelier.
- `status`, `uid`, `resourceVersion`, `managedFields` : informations générées, à retirer des templates rejouables.

`AITenant/models-as-a-service` réside dans `ai-tenants`. Son statut indique le namespace tenant `models-as-a-service` et la gateway. Policy, subscription et configuration de télémétrie sont dans le namespace tenant. Modèles, providers, Secrets backend et références MaaS sont dans `sopra-maas-models`. Le projet consommateur est `sopra-maas-consumer`. Le Llama original reste dans `my-first-model`.

Le label du namespace modèle `maas.opendatahub.io/gateway-access: "true"` satisfait `allowedRoutes` de la gateway. Il permet le rattachement de routes ; l'autorisation utilisateur reste traitée par MaaS. Cette démo utilise un seul tenant ; changer le nom du groupe ne crée pas un tenant isolé.

## Natif : `manifests/02-model/`

`namespace.yaml` crée le projet et son label de routage. `cpu-hardware-profile.yaml` rend les ressources CPU lisibles dans le dashboard. `cpu-runtime-config.yaml` fournit le modèle de configuration global `redhat-ods-applications/sopra-vllm-cpu`.

La phase `native` copie cette configuration dans le namespace du modèle, sous le même nom que le `LLMInferenceService` : **`sopra-maas-models/sopra-qwen-05b`**. Elle conserve le display-name **Sopra — vLLM CPU** et ajoute `opendatahub.io/template-name: sopra-vllm-cpu`. Le modèle utilise **`spec.baseRefs[].name: sopra-qwen-05b`**. L'API testée n'accepte pas de `namespace` dans cette référence.

Cette copie locale suit la convention du dashboard : il recherche une configuration du même nom que le déploiement, dans son namespace. Référencer directement la configuration globale faisait fonctionner l'inférence, mais l'UI affichait par défaut « Distributed inference with llm-d ». Ce libellé ne décrivait pas notre runtime. Le script génère la copie depuis le fichier global pour éviter deux versions divergentes du même template. Modifier `native_name` ou `model_namespace` dans `config/demo.yaml` adapte également cette copie.

Source de la convention : [recherche de la configuration dans le dashboard amont](https://github.com/opendatahub-io/odh-dashboard/blob/e0d3e98c05ca8abd303866160d7a6d3d26236dd3/packages/llmd-serving/src/deployments/useWatchDeployments.ts). Le code amont n'est pas à lui seul une garantie du comportement d'une version installée ; voir le [contrôle sur notre cluster](results/cpu-config-fix.json).

Dans `llminferenceservice.yaml` :

- `spec.model.name: sopra-qwen-05b` nomme le modèle.
- `spec.model.uri: hf://Qwen/Qwen2.5-0.5B-Instruct:<révision>` fixe les poids à une révision.
- `replicas: 1` limite les ressources du laboratoire.
- `router.gateway.refs` cible `openshift-ingress/maas-default-gateway` ; `router.route: {}` demande la route au contrôleur.
- `template.containers[].image` épingle le runtime Red Hat CPU par digest ; il ne consomme pas le GPU du Llama existant.
- `command: [python, -m, vllm.entrypoints.openai.api_server]` démarre vLLM ; `--model /mnt/models` utilise les poids montés.
- `--served-model-name` accepte le nom court et `publishers/sopra-maas-models/models/sopra-qwen-05b`, identifiant du catalogue MaaS.
- `--port 8000`, les chemins `--ssl-certfile` / `--ssl-keyfile` et les sondes HTTPS assurent un transport cohérent avec KServe.
- `--dtype float32`, `--max-model-len 2048`, `--max-num-seqs 2`, `--enforce-eager` bornent ce profil de laboratoire.
- `--no-enable-log-requests` désactive les logs de requêtes du runtime ; les compteurs MaaS restent disponibles.
- `HF_HOME=/tmp/huggingface` utilise un répertoire inscriptible ; `VLLM_CPU_KVCACHE_SPACE=1` réserve 1 GiB au cache. `OMP_NUM_THREADS=4`, `VLLM_CPU_OMP_THREADS_BIND=nobind` et `VLLM_CPU_NUM_OF_RESERVED_CPU=1` règlent ce runtime CPU.
- `resources.requests` réserve 2 CPU / 6 GiB ; `limits` plafonne à 4 CPU / 12 GiB. Ce n'est pas un dimensionnement universel.
- La sonde de démarrage laisse jusqu'à 90 périodes de 10 secondes ; la sonde de disponibilité conditionne le trafic.

Dans `maasmodelref.yaml`, `spec.modelRef.kind: LLMInferenceService` et `name: sopra-qwen-05b` raccordent le modèle à MaaS. Aucun sujet ni quota ne figure ici : ils appartiennent à la gouvernance.

## Externe : `manifests/02-external/`

`provider.yaml` décrit un backend compatible OpenAI. `spec.provider: openai` ne signifie pas un appel au service public OpenAI. Renseigner `endpoint` avec le **hostname seul**, puis `auth.type: apikey` et `secretRef.name: sopra-llama-provider-key`.

Le script remplace `apps.example.com` par le domaine réel. Il crée une clé backend stable dans un Secret avec entrée `api-key` et label `inference.llm-d.ai/ipp-managed: "true"`. Cette clé est différente de la clé consommateur.

`https-adapter.yaml` définit la façade. Son Secret Envoy et sa Route HTTPS sont générés par le script. Toutes les inférences exigent la clé backend ; seule `/healthz` est publique. Pour le Service headless du Llama, le script utilise le `targetPort` numérique, car le DNS pointe directement vers les pods. Une cible nommée non résolue provoque un arrêt explicite.

Dans `model.yaml` :

- `modelName: sopra-llama-external` est l'identifiant d'exposition.
- `externalProviderRefs[].ref.name: sopra-llama-provider` désigne le provider local.
- `targetModel: llama-32-3b-instruct` est le nom accepté par le backend.
- `apiFormat: openai-chat` sélectionne ce format ; `path: /v1/chat/completions` donne le chemin backend.
- `weight: 100` correspond à l'unique provider. Le basculement multi-provider n'a pas été testé.

La MaaSModelRef utilise `spec.modelRef.kind: ExternalModel` et le nom de cet ExternalModel. Une réponse peut mentionner le nom réel du backend, même si la requête utilisait l'alias externe.

## Autorisation : `manifests/03-governance/authpolicy.yaml`

`metadata.namespace: models-as-a-service` situe la policy chez le tenant. `spec.modelRefs` contient les deux références MaaS, avec leur namespace modèle. `spec.subjects.groups[].name: sopra-demo-users` définit le groupe autorisé. Ajouter un modèle complète cette liste ; ajouter un bénéficiaire modifie les sujets ou l'appartenance au groupe.

Le nom `sopra-demo-standard-policy` correspond à celui créé par la case **Create authorization policy** du formulaire d'abonnement. Éviter de dupliquer cette policy dans un autre namespace.

## Abonnement : `manifests/03-governance/subscription.yaml`

`spec.owner.groups[].name: sopra-demo-users` donne les bénéficiaires. Chaque `modelRefs` contient une référence MaaS et `tokenRateLimits: [{limit: 256, window: 1m}]`. C'est une limite de tokens par fenêtre, pas une facture ni un crédit monétaire. `priority: 5` sert à la sélection de subscription ; ce n'est pas une réservation GPU.

Le choix de subscription dans le formulaire de clé rend visibles modèles et limites. Le nom de clé et son expiration relèvent de l'API de clés, pas de la MaaSSubscription.

Le contrôleur génère notamment des `TokenRateLimitPolicy` Kuadrant. Les lire pour diagnostiquer ; changer la MaaSSubscription source pour modifier le quota, plutôt qu'un objet généré.

![Abonnement et quota en YAML](screenshots/14-yaml-abonnement.jpg)

## Droits : `manifests/01-identity/`

`group.yaml` place `sopra-demo-user` dans `sopra-demo-users`. Un groupe OpenShift ne crée pas de compte SSO ; le provisionnement Keycloak est distinct. Sur Azure AD, reprendre les identités et groupes validés par l'administrateur.

`consumer-project.yaml` attribue `view` au groupe et au témoin, seulement dans le projet consommateur. `genai-reader.yaml` y ajoute `get/list/watch` sur `ogxservers.ogx.io`, contrôle d'entrée du catalogue dans la version installée. Aucun serveur OGX n'est déployé pour cela. Le témoin partage la visibilité du projet mais n'a aucun abonnement MaaS.

## Plateforme et observabilité

Le script patche uniquement `DataScienceCluster/default-dsc.spec.components.aigateway` et son sous-composant `modelsAsAService` à `Managed`. Il ne remplace pas les autres composants DSC.

La gateway possède un hostname déclaré, des listeners HTTP/HTTPS, le certificat ingress et le sélecteur de namespaces autorisés. La Route transmet TLS à la gateway. PostgreSQL utilise un PVC et des credentials générés une fois. La connexion DB interne sans TLS et MinIO local sont des choix de laboratoire à remplacer en production.

La DSCI configure les métriques ; le tenant active la télémétrie et l'attribution utilisateur ; `Config/default.spec.usageLogging: true` active les logs d'usage. Loki et OpenTelemetry alimentent les vues de consommation. Voir [observability.md](observability.md).

## Où cliquer pour montrer le YAML

Console **OpenShift**, compte admin : **Home → Search**, choisir le namespace ou **All projects**, ouvrir le sélecteur de ressources, saisir le type (`MaaSSubscription`, `MaaSAuthPolicy`, `LLMInferenceService`…), cocher ce type, cliquer l'objet puis **YAML**. Agrandir l'éditeur et rechercher `spec`. Aucun Secret n'a besoin d'être ouvert.

Le bouton **Create MaaSSubscription** de la liste permet la création YAML. Pour un objet existant, montrer le YAML puis annuler les éditions exploratoires. Pour rejouer, utiliser `demo.py`, qui prépare aussi les champs calculés et les secrets absents des templates.
