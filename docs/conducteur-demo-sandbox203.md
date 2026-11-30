# Conducteur de démonstration — 60 minutes

**Répété sur RHOAI 3.5.4 / OpenShift 4.20.46, le 30 novembre 2026.** Ce document décrit les écrans réellement parcourus. Les preuves sont dans `screenshots/` et le bilan dans [validation-report.md](validation-report.md). Le client `dps-demo` est en 3.5.0 : les différences de version doivent être annoncées au début.

## Avant l'arrivée des participants

L'installation, le téléchargement des poids, le provisionnement SSO et la mise en route des métriques se font hors des 60 minutes. Exécuter les vérifications du README. Les deux modèles doivent être Ready et un appel doit réussir avec une clé consommateur récente.

Préparer trois profils de navigateur : `admin`, `sopra-demo-user`, `sopra-no-access`. Le premier administre, le deuxième appartient au groupe `sopra-demo-users`, le troisième n'a aucun accès MaaS. Les deux derniers ont seulement la lecture du même projet consommateur : cela permet de comparer les droits MaaS sans changer de projet. Les identifiants privés sont dans `.state/<UID>/keycloak-users.credentials.json`, jamais dans le support projeté.

Si un seul profil est disponible, déconnecter **le SSO puis le dashboard**. Sinon, le SSO peut reconnecter automatiquement l'identité précédente. Toujours lire le nom en haut à droite avant une manipulation. Sur cette sandbox, le fournisseur est `rhbk` (Keycloak/OpenShift OAuth), pas Azure AD. Le scénario Azure AD doit reprendre les comptes/groupes du client et être validé sur son IdP.

Ouvrir à l'avance : RHOAI, la console OpenShift, ce dépôt dans un éditeur, un terminal administrateur avec kubeconfig dédié, un terminal consommateur ne contenant que le chemin d'une clé. Utiliser les noms affichés dans les fichiers si `config/demo.yaml` n'a pas été personnalisé.

Pour montrer une création d'abonnement en direct, lancer `python scripts/lifecycle.py reset-access --apply` avant l'atelier. Cela retire seulement les deux objets de gouvernance de la démo. Si l'on conserve l'installation prête, montrer le refus avec `sopra-no-access`, puis ouvrir l'abonnement existant en lecture/édition et **annuler**. Ne pas tenter de créer un doublon sous le même nom.

## 00–05 min — Expliquer la chaîne et les namespaces

**Dire :** « Un provider décrit comment joindre un backend. Un modèle externe décrit quel modèle de ce provider publier. MaaSModelRef est le point commun des deux parcours. L'autorisation et l'abonnement s'appliquent ensuite au même modèle et aux mêmes bénéficiaires. »

Afficher ce schéma :

```text
Externe : ExternalProvider ← ExternalModel ← MaaSModelRef
Natif   : LLMInferenceService             ← MaaSModelRef
                                              ↑       ↑
                                   MaaSAuthPolicy   MaaSSubscription
                                   sujets autorisés bénéficiaires + limites
```

Les flèches indiquent ici les références dans les manifestes. L'ordre pratique de création est provider, modèle, référence, puis gouvernance. Il n'existe pas de pointeur systématique `MaaSAuthPolicy → MaaSSubscription`. Les deux ressources doivent correspondre par leurs modèles et leurs sujets/bénéficiaires. La console peut créer les deux à partir d'un seul formulaire, ce qui explique leur proximité dans l'interface.

**Dire :** « `subjects` répond à qui est autorisé ; `owner` et `tokenRateLimits` répondent à qui bénéficie de l'abonnement et selon quelles limites. Un abonnement n'est pas une facture : les compteurs peuvent alimenter une imputation ou une facturation externe. »

Montrer les namespaces :

- `ai-tenants` contient l'objet `AITenant/models-as-a-service`.
- Son **statut** annonce `tenantNamespace: models-as-a-service` et la gateway `openshift-ingress/maas-default-gateway`.
- `models-as-a-service` contient la policy, la subscription et `MaasTenantConfig/default-tenant`.
- `sopra-maas-models` contient les deux publications et le nouveau runtime CPU.
- `sopra-maas-consumer` est le projet de l'application consommatrice ; il ne contient pas le runtime.
- `my-first-model` conserve le backend Llama existant.

**Montrer en terminal :**

```bash
oc get aitenant -A
oc get aitenant models-as-a-service -n ai-tenants -o yaml
oc get maasmodelref -n sopra-maas-models
```

**Point pédagogique :** un groupe OpenShift n'est pas un tenant. La présente démo prouve le filtrage par groupe/utilisateur dans un tenant. Elle ne prétend pas tester l'isolation de deux tenants distincts. Pour ce second test, prévoir deux AITenant, deux gateways distinctes, des clés et des contrôles réseau adaptés.

## 05–15 min — Modèle externe : console, puis YAML

**Compte : admin.** Dans RHOAI : **AI hub → Models → Deployments → External models (Tech Preview)**. Choisir le projet **Sopra — MaaS natif**, puis développer la flèche à gauche de **Sopra — Llama existant via ExternalModel**.

Montrer l'état Ready et les colonnes : provider, URL, chemin, authentification, nom du Secret, format, modèle cible et poids. Cliquer `View URL` et `View path` pour rendre les valeurs visibles. Cet écran est une consultation ; il ne propose pas de formulaire de création du provider.

**Dire :** « Externe signifie externe au mécanisme de déploiement MaaS. Ici les poids et le serveur Llama restent dans notre cluster. MaaS les consomme comme une API. »

![Détail du provider](screenshots/06-external-provider.jpg)

Ouvrir les fichiers `manifests/02-external/provider.yaml`, `model.yaml`, `maasmodelref.yaml`. Expliquer chaque valeur :

1. Provider `metadata.name = sopra-llama-provider`, `namespace = sopra-maas-models` : identité Kubernetes et périmètre des références.
2. `spec.provider = openai` : adaptateur de protocole ; cela n'implique pas un appel au service public OpenAI.
3. `spec.endpoint = sopra-llama-backend.<domaine-ingress>` : **hostname seul**, sans `https://` ni chemin. Le script remplace le domaine d'exemple.
4. `spec.auth.type = apikey`, `secretRef.name = sopra-llama-provider-key` : credential du **backend**, différent de la clé MaaS du consommateur. Montrer la référence, jamais le contenu du Secret.
5. Le Secret contient une entrée `api-key` et le label `inference.llm-d.ai/ipp-managed: "true"`. Sans ce label, notre premier appel a renvoyé HTTP 500 « credentials not found ».
6. ExternalModel `modelName = sopra-llama-external` : identifiant publié ; `externalProviderRefs[].ref.name = sopra-llama-provider` ; `targetModel = llama-32-3b-instruct` : identifiant réellement servi par vLLM ; `apiFormat = openai-chat` ; `path = /v1/chat/completions` ; `weight = 100` pour l'unique provider.
7. MaaSModelRef `spec.modelRef.kind = ExternalModel`, `name = sopra-llama-external` : raccordement à MaaS.

**Particularité testée :** le contrôleur installé génère HTTPS/443 pour le provider et n'a pas appliqué les annotations de port/TLS essayées pour joindre directement le backend HTTP. Le kit ajoute donc une petite façade HTTPS **authentifiée**, sans modifier le Llama original. Le Service KServe est aussi headless : son DNS pointe sur les pods ; le script utilise alors le `targetPort` 8080, et non le port virtuel 80. L'expliquer comme adaptation de laboratoire, pas comme template certifié Red Hat.

La création équivalente se fait par `python scripts/demo.py external --apply`, ou par import des objets rendus dans OpenShift. Les Secrets et le domaine sont préparés par le script. **Ne pas appliquer le provider d'exemple contenant `apps.example.com` tel quel.**

**Preuve :** montrer `Ready`, puis rappeler que l'appel réel sera fait avec une clé utilisateur à la séquence 35–48 min. Un état Ready seul ne prouve pas que le backend répond.

## 15–25 min — Modèle natif : formulaire et YAML

**Compte : admin.** RHOAI : **Projects → Sopra — MaaS natif → Deployments**. Montrer le modèle Ready et le profil **Sopra — CPU démo**. Menu `⋮ → Edit` pour parcourir les valeurs ; cette visite n'a pas besoin de créer un deuxième serveur.

Dans **Model details** :

- `Model location` : choisir **URI**.
- `URI` : `hf://Qwen/Qwen2.5-0.5B-Instruct:7ae557604adf67be50417f59c2c2f167def9a775`.
- `Create a connection to this location` : décocher pour ce parcours de consultation ; la source est déjà dans le YAML.
- `Model type` : **Generative AI model**.
- Cliquer **Next**.

Dans **Model deployment** :

- `Project` : `sopra-maas-models` ; `Model deployment name` : **Sopra — Qwen 0.5B natif CPU** ; `Resource name` : `sopra-qwen-05b`.
- `Deployment method` : **LLM inference service**. Le type ne se change pas sur le déploiement existant.
- `Hardware profile` : **Sopra — CPU démo** ; CPU request 2, limit 4 ; mémoire request 6 GiB, limit 12 GiB ; aucun GPU.
- `Replica count` : **1**.
- Le champ `Accelerator configuration` de l'édition observée affiche un libellé générique « Distributed inference with llm-d ». Il ne restitue pas fidèlement tout le runtime CPU personnalisé. **Ne pas valider une modification graphique de ce modèle.**

Dans **Advanced settings** :

- `Add as AI asset endpoint` : coché.
- `Publish as MaaS` : coché. Lire le texte qui explique l'exposition via la gateway.
- `Token authentication` est désactivé dans ce parcours ; cela ne désactive pas l'authentification MaaS sur la gateway.
- Montrer les variables CPU déjà définies. Les arguments, certificats et ressources de référence sont détaillés dans [yaml-explained.md](yaml-explained.md).
- **Next → Review**, puis **Cancel → Discard**, sans `Update deployment`.

![Publication native](screenshots/05-publication-native.jpg)

Ouvrir `manifests/02-model/llminferenceservice.yaml` : `kind: LLMInferenceService`, image vLLM CPU, poids épinglés, `--model /mnt/models`, deux noms servis dont l'alias MaaS, gateway et sondes HTTPS. Montrer ensuite `maasmodelref.yaml` avec `kind: LLMInferenceService`.

**Dire :** « Le parcours de publication est plus direct : plus de provider, d'adaptateur externe ou de modèle externe à écrire. Le déploiement natif et la référence MaaS restent nécessaires, ainsi que la gouvernance commune. »

Le déploiement reproductible utilise `python scripts/demo.py native --apply`. Dans OpenShift, **Home → Search** permet d'ouvrir le LLMInferenceService puis l'onglet YAML ; l'import YAML permet aussi de le créer. Ne pas annoncer que notre configuration CPU avancée est entièrement éditable par le formulaire RHOAI.

## 25–35 min — Refus sans abonnement, puis attribution admin

**Compte consommateur sans abonnement après reset, ou compte témoin.** **Gen AI studio → API keys → Create API key**. Montrer le message « No subscriptions available » et la demande de contacter un administrateur. Le sélecteur Subscription et la création sont bloqués. Annuler.

![Sans abonnement](screenshots/01-sans-abonnement.jpg)

**Dire :** « L'utilisateur ne peut pas s'accorder un abonnement. La procédure interne est de demander au responsable MaaS l'ajout du groupe au modèle et à l'offre de consommation. »

**Compte admin.** **Settings → MaaS governance → Subscriptions → Create subscription**. Sur un état remis à zéro, remplir :

1. `Name` : **sopra-demo-standard**. Vérifier le resource name proposé ; conserver le même pour le replay YAML.
2. `Description` : **Atelier Sopra : deux modèles, 256 tokens par minute et par modèle.**
3. `Priority` : **5**. Expliquer qu'il s'agit d'une priorité de sélection de subscription, pas d'une priorité GPU.
4. `Groups` : choisir **sopra-demo-users**. Ne pas sélectionner `rhods-admins` ni le compte témoin.
5. `Add models` : ajouter **Sopra — Qwen 0.5B natif CPU** et **sopra-llama-external**, puis **Add models**.
6. Pour chaque ligne : **Add token limit**, remplacer **1000** par **256**, conserver **1**, changer **hour** en **minute**, puis **Save**.
7. `Create authorization policy` : laisser coché. Expliquer que cette case crée **un second objet**, avec les mêmes groupes et modèles.
8. Cliquer **Create subscription**. Attendre la réconciliation, puis ouvrir le détail et constater **Ready**. Un état transitoire ne doit pas être présenté comme un échec définitif.

![Abonnement prêt](screenshots/04-abonnement-ready.jpg)

Ouvrir l'onglet **Authorization policies** : l'objet créé automatiquement est **sopra-demo-standard-policy**. Dans OpenShift ou au terminal :

```bash
oc get maasauthpolicy sopra-demo-standard-policy -n models-as-a-service -o yaml
oc get maassubscription sopra-demo-standard -n models-as-a-service -o yaml
```

Comparer `subjects.groups` de la policy avec `owner.groups` de la subscription et les deux listes `modelRefs`. Les YAML correspondants sont dans `manifests/03-governance/`. Pour la procédure interne indépendante de l'UI, appliquer ces deux fichiers via la phase `governance`. Si la policy existe déjà et est gérée séparément, décocher sa création automatique dans le formulaire pour éviter un doublon.

Après une recréation UI consécutive au reset du kit, exécuter `python scripts/lifecycle.py adopt-governance --apply`. La commande vérifie les deux spécifications et l'historique avant de remettre le label de gestion ; la prochaine application YAML peut alors reprendre ces mêmes objets. Si les valeurs diffèrent, corriger le formulaire ou adapter explicitement le scénario : l'adoption est refusée.

Le contrôle testé refuse au consommateur la création de MaaSSubscription, la modification du modèle et la lecture du Secret provider. La lecture du projet consommateur comprend une petite Role sur `ogxservers.ogx.io`, requise par le contrôle d'accès du catalogue dans cette version. Le namespace du modèle n'est pas partagé avec lui.

## 35–48 min — Catalogue, clé, deux inférences, révocation

**Compte : sopra-demo-user.** Recharger **Gen AI studio → AI asset endpoints**, projet **Sopra — Application consommatrice**. Montrer les deux lignes Ready et l'identifiant complet du natif `publishers/sopra-maas-models/models/sopra-qwen-05b`.

![Catalogue filtré](screenshots/09-catalogue-utilisateur.jpg)

Cliquer **View** sur le natif : montrer l'URL externe et le sélecteur d'abonnement. Le bouton **Generate API key** de cette fenêtre produit une clé temporaire. Pour démontrer explicitement nom, date et scope, fermer la fenêtre et utiliser le menu **Gen AI studio → API keys**. Le lien de la fenêtre pointait vers l'ancien chemin `/maas/tokens` ; privilégier le menu actuel `/maas/keys-and-subs`.

Cliquer **Create API key** :

- `Name` : **sopra-atelier-01** (ou un nom daté si une clé homonyme existe déjà).
- `Description` : **Clé utilisateur pour la répétition et le test de révocation.**
- `Subscription` : **sopra-demo-standard**. Montrer immédiatement les deux modèles et leurs limites : c'est le scope visible de la clé.
- `Expiration` : **On date** ; choisir **demain**, selon l'horloge de la séance. Lors du test : 1 décembre 2026. Ne pas recopier cette date lors d'un atelier ultérieur.
- Cliquer **Create API key**, copier la clé une seule fois dans un fichier privé, puis fermer. Ne jamais projeter `Show API key` ni enregistrer un secret dans une capture.

![Scope et expiration](screenshots/07-cle-scope-expiration.jpg)

Dans le terminal **utilisateur**, utiliser les commandes `client.py models`, puis `chat` du README. Montrer les réponses HTTP 200, le texte généré et `usage.prompt_tokens`, `completion_tokens`, `total_tokens`. Le premier appel natif a produit « Hello! How can I assist you today? » et 46 tokens au total ; l'externe « Hello. » et 45 tokens. Ces valeurs sont des preuves de répétition, pas une promesse de réponse identique sur toute version.

Le script utilise `curl` et l'API OpenAI Chat Completions. Il n'utilise aucun jeton admin. Son URL est `/v1/chat/completions`, son champ `model` vient du catalogue, ses `messages` portent un rôle `user`, `max_tokens` borne la réponse, `stream` vaut false pour faciliter la lecture du compteur final.

Révocation : menu `⋮` de **sopra-atelier-01 → Revoke**, retaper **sopra-atelier-01**, puis **Revoke**. Refaire exactement l'appel avec le même fichier : **HTTP 403 observé**. Créer **sopra-atelier-02**, même abonnement et expiration ; enregistrer dans un nouveau fichier ; refaire l'appel : **HTTP 200 observé**. `Clear all filters` permet de revoir la clé `Revoked`, masquée par le filtre initial.

![Rotation](screenshots/11-rotation-cles.jpg)

## 48–55 min — Quota et observabilité

Commencer une fenêtre de consommation fraîche. Lancer la commande `client.py rate-limit` sur le natif. Elle est bornée et imprime les statuts. Montrer **200 → 429 → attente → 200**. Le comptage dépend des tokens effectivement retournés ; un petit dépassement peut être constaté avant le rejet de la requête suivante. Cela ne constitue pas un plafond de facturation instantané garanti.

**Compte consommateur : Observe & monitor → Dashboard → Usage (logs)**. Choisir **Last 30 minutes**, puis **Refresh**. Garder Subscription/Model sur **All**, ou sélectionner l'abonnement et le modèle. Lire **Total tokens**, **Total requests**, **Total rate limited**, **Success rate**. Le screenshot de répétition montre 367 tokens, 11 requêtes et 1 limitation ; les erreurs rencontrées pendant la préparation expliquent le taux de succès inférieur à 100 %.

![Usage personnel](screenshots/08-consommation-utilisateur.jpg)

Ouvrir **API keys → Subscriptions → sopra-demo-standard** pour les limites configurées. **Dire :** « Nous voyons notre consommation et les limites. Cette vue ne fournit pas ici un compteur garanti de tokens restants dans la fenêtre en cours. » Aucun en-tête `Retry-After` ou `RateLimit-*` n'a été reçu dans nos tests ; ne pas promettre ces en-têtes.

**Compte témoin :** même projet, catalogue vide, API de catalogue `data: []`, **Usage (logs)** à zéro. Montrer la capture si le changement de profil dépasse le timing. Le message vide du catalogue suggère de déployer un modèle : c'est une incohérence UX à signaler au client, distincte du message clair des clés.

**Compte admin :** **Observe & monitor → Dashboard → All usage (logs)**. Choisir **Last 6 hours** pour couvrir la répétition, puis montrer les filtres **User**, **Subscription**, **Model**, **View by**. La capture administrateur présente 413 tokens, 13 requêtes, 1 limitation et 1 utilisateur actif. L'onglet **Usage (logs)** reste la vue personnelle, même pour un admin ; **Usage** est une autre vue fondée sur les métriques. Au terminal, montrer les ressources Kuadrant/Limitador générées :

```bash
oc get tokenratelimitpolicy -n sopra-maas-models
oc get tokenratelimitpolicy maas-trlp-sopra-qwen-05b -n sopra-maas-models -o yaml
oc get limitador -n kuadrant-system
oc get opentelemetrycollector,persesdashboard,lokistack -n redhat-ods-monitoring
```

Expliquer le chemin : gateway → contrôle Kuadrant/Authorino → compteurs Limitador ; logs structurés d'usage → collecteur OpenTelemetry → Loki → dashboard filtré par l'identité. Le total utilisateur validé provient des logs d'usage, pas de simples logs de démarrage vLLM. Le kit n'active pas la journalisation des prompts du nouveau runtime.

## 55–60 min — Limites, support et prochaines étapes

Afficher [known-limitations.md](known-limitations.md). Répondre explicitement :

- RHOAI de la démo : **3.5.4** ; client : **3.5.0**. Rejouer sur sa version avant de conclure à un comportement identique.
- Mémoire : montrer les requests/limits réels et distinguer gateway, traitement du payload, backend et observabilité. Les valeurs du kit sont celles d'un laboratoire mono-nœud, pas un dimensionnement de production.
- Hostname : la gateway MaaS est exposée par une Route HTTPS et un hostname déclaré. Le cluster a un ingress avec LB ; le cas d'un cluster entièrement sans LB externe n'a pas été reproduit.
- Les références de bugs de mémoire/hostname et leur cible supposée 3.5.1 demandent une confirmation de livraison. Au 30 novembre 2026, 3.5.1 n'est plus une version future. Ne pas annoncer une roadmap à sa place.
- Les cases **04541689** et **04541847** restent à rapprocher des réponses privées du support. Aucun accès à ces cases n'a été utilisé.
- Les manifestes livrés sont adaptés et testés, **pas certifiés ni validés par le support Red Hat**.

Terminer en indiquant les trois fichiers à utiliser : README pour rejouer, ce conducteur pour présenter, YAML expliqués pour adapter. Les critères satisfaits et les limites restantes sont explicitement consignés dans le rapport de validation.

## Geste commun : consulter ou créer un YAML dans OpenShift

Avec l'admin, **Home → Search**. Dans le sélecteur de ressources `Type to filter`, taper le kind exact, cocher la ressource, fermer le sélecteur. Choisir le projet en haut ou garder All Projects ; cliquer le nom de l'objet, puis **YAML**. Le parcours a été vérifié avec `MaaSSubscription/sopra-demo-standard`.

Répéter pour `ExternalProvider`, `ExternalModel`, `MaaSModelRef`, `LLMInferenceService`, `MaaSAuthPolicy`, `AITenant` et `Gateway`, en choisissant le namespace indiqué dans ce document. Pour créer : bouton **Create <kind>** de la recherche, ou import YAML de la console. Renseigner `apiVersion`, `kind`, `metadata.name`, `metadata.namespace` et `spec` à partir du fichier rendu ; ne pas recopier `status`, UID, resourceVersion ou managedFields d'un export brut.

Pour une ressource déjà créée, montrer le YAML sans cliquer Save. Pour une création réelle, utiliser le nom exact du scénario et importer une seule fois ; au replay, les scripts convergent vers les mêmes objets. Ne jamais ouvrir la valeur d'un Secret pendant le partage d'écran.
