# Rejouer la démo sur une nouvelle sandbox

**Une nouvelle sandbox ne suffit pas à elle seule.** Le kit est réutilisable sur un environnement préparé comme ci-dessous. Il n'installe pas OpenShift, RHOAI, le fournisseur d'identité ni le modèle KServe utilisé comme backend externe. Une installation complète sur un deuxième cluster n'a pas encore été testée.

- **Sandbox OpenShift seule :** préparer d'abord RHOAI, le serving, les accès et le backend externe.
- **Sandbox RHOAI avec un modèle KServe prêt :** c'est le cas prévu par le kit, sous réserve de vérifier les versions, les ressources et les paramètres.
- **Environnement Sopra Steria déjà équipé :** suivre la [fiche client](prerequis-sopra-steria.md). La préparation de laboratoire complète ne doit pas remplacer leur infrastructure existante.

« Idempotent » signifie que l'on peut réappliquer les mêmes paramètres sur une installation gérée par le kit sans créer de doublons. Cela ne garantit pas la compatibilité avec tout nouveau cluster.

## 1. Ce qui doit être prêt avant le lancement

Ces contrôles sont réalisés par l'équipe plateforme avant la séance.

- [ ] **OpenShift AI et KServe prêts.** Référence testée : RHOAI **3.5.4**, OpenShift **4.20.46**. Une autre combinaison demande une validation, même si les numéros sont proches.
- [ ] `DataScienceCluster/default-dsc`, `DSCInitialization/default-dsci` et `redhat-ods-applications/OdhDashboardConfig/odh-dashboard-config` existent. Ces noms sont utilisés directement par les scripts ; des noms différents demandent une adaptation.
- [ ] Le serving fournit **LLMInferenceService**, ses configurations et ses contrôleurs. L'infrastructure **Gateway API/OpenShift Gateway Controller** est disponible. Créer une GatewayClass ne suffit pas à installer son contrôleur.
- [ ] Le monitoring des projets utilisateurs et les composants nécessaires au catalogue utilisateur sont disponibles. La phase `monitoring` configure la pile RHOAI ; elle n'installe pas toutes les dépendances OpenShift. Vérifier le parcours **Gen AI studio** avec un compte non administrateur.
- [ ] Les catalogues offrent les bundles épinglés dans `manifests/00-platform/operators/`, ou des versions de remplacement ont été choisies et revalidées. Le kit ne choisit pas silencieusement une nouvelle version.
- [ ] Accès aux images **registry.redhat.io**, **quay.io/rh-aiservices-bu**, aux poids Hugging Face et à leurs redirections. En environnement déconnecté, préparer les miroirs et adapter les URI/images.
- [ ] Capacité disponible sur un nœud compatible avec l'image CPU : Qwen demande **2 CPU / 6 GiB**, avec limites à **4 CPU / 12 GiB**. Prévoir en plus les opérateurs, la gateway, la base, l'observabilité et le modèle externe ; ces chiffres ne représentent pas la capacité totale du cluster.
- [ ] Une StorageClass dynamique **par défaut** fonctionne pour les PVC PostgreSQL/MinIO et le stockage de métriques. `storage_class` dans les paramètres configure Loki. Sans classe par défaut, adapter aussi les autres demandes de stockage.
- [ ] Le DNS et les certificats permettent d'exposer `maas.<domaine-ingress>` et `sopra-llama-backend.<domaine-ingress>` en HTTPS, depuis le poste de préparation et le navigateur. Les flux internes gateway, authentification, quotas, backend et stockage sont autorisés.
- [ ] Un administrateur peut préparer la plateforme. Le consommateur présenté ensuite n'a pas ces privilèges.

L'activation du composant installe les API MaaS/ExternalModel ; elles doivent être disponibles et prêtes avant les phases modèles et gouvernance. Voir [les versions effectivement testées](../config/versions-tested.json).

## 2. Le modèle externe doit déjà exister

Le kit crée **Qwen CPU**. Pour le second parcours, il raccorde un backend existant ; il ne crée pas Llama.

Dans [config/demo.yaml](../config/demo.yaml), renseigner `legacy_namespace` et `legacy_name`. Les valeurs de répétition sont `my-first-model` et `llama-32-3b-instruct`.

Le raccordement actuel suppose un Service **`<legacy_name>-predictor`**, un backend accessible en HTTP depuis le cluster, sans authentification amont supplémentaire, et l'API **`/v1/chat/completions`** avec un identifiant OpenAI égal à `legacy_name`. Le kit ajoute sa propre façade HTTPS authentifiée. Un Service headless avec un `targetPort` numérique est pris en charge.

Si le nom du Service, l'identifiant OpenAI, le chemin, TLS ou l'authentification diffèrent, adapter le raccordement. Changer les deux noms ne suffit pas pour un fournisseur arbitraire.

**Sans backend externe prêt, le scénario complet à deux modèles ne fonctionne pas.** Omettre uniquement `external` ne suffit pas : l'abonnement et la vérification finale attendent aussi les deux modèles.

## 3. Paramètres et comptes à préparer

1. Utiliser un kubeconfig privé propre au nouveau cluster et son URL dans `EXPECTED_SERVER`. Le kit vérifie la cible et range son journal sous l'UID du cluster.
2. Adapter les namespaces des projets, les noms de modèles/backend, le groupe, l'utilisateur, le stockage et les quotas dans `config/demo.yaml`, avant la première application.
3. Conserver le tenant par défaut pour ce scénario : `models-as-a-service`, gateway `openshift-ingress/maas-default-gateway`. Un tenant dédié demande une adaptation supplémentaire.
4. Préparer un admin, un consommateur et un témoin sans abonnement. `identity.py` attend le fournisseur **rhbk/Keycloak** et le Secret `keycloak/keycloak-initial-admin` ; il n'installe pas Keycloak. `--prepare-browser` dépend aussi du fixture `KeycloakRealmImport/sso` et de son compte admin.
5. Pour Azure AD ou un autre IdP, utiliser ses comptes. Le témoin `sopra-no-access` figure encore dans les manifestes de droits ; adapter son nom si nécessaire. Pour un groupe existant, lire la [fiche client](prerequis-sopra-steria.md).

Les accès de l'ancienne sandbox ne sont pas réutilisés. Ne pas copier son journal dans le dossier du nouveau cluster. Conserver le journal du nouveau cluster pour ses propres relances. La fiche privée `ACCES-PRIVES.md` du présentateur doit être préparée séparément ; `setup.sh` ne la génère pas.

## 4. Ce que l'installation prépare et ses limites

Les sept phases préparent les dépendances RHCL/observabilité, la gateway, PostgreSQL, les paramètres MaaS, Qwen CPU, la publication du backend existant, le stockage de logs et la gouvernance.

Le domaine ingress des Routes est découvert automatiquement. Les noms des composants partagés, les comptes et les liens du conducteur ne le sont pas tous.

Faire d'abord l'[inventaire technique](../scripts/preflight.sh). **Il collecte des informations ; ce n'est pas un verdict automatique de compatibilité.** Les scripts refusent d'adopter un objet préexistant qu'ils ne gèrent pas, y compris un groupe ou une GatewayClass. Sur une plateforme déjà équipée, sélectionner et adapter les phases utiles avec son responsable.

Les commandes sont dans [Installation et maintenance](installation-technique.md). `setup.sh` sans argument affiche seulement l'ordre des phases ; il ne teste pas les prérequis. Une erreur pendant `--apply` arrête la suite mais ne retire pas les ressources déjà créées.

## 5. Quand peut-on dire que la nouvelle sandbox fonctionne ?

Obtenir sur **ce nouveau cluster**, avant la séance :

- [ ] Deux modèles publiés et prêts, autorisation et abonnement actifs.
- [ ] Connexion des comptes admin, consommateur et témoin, avec leurs droits distincts.
- [ ] Catalogue autorisé pour le consommateur et absence d'accès MaaS pour le témoin.
- [ ] Clé créée par le consommateur, puis **inférence réelle réussie sur les deux modèles**.
- [ ] Limitation **200 → 429 → 200** sur une fenêtre connue et consommation visible pour le bon utilisateur.
- [ ] Rejet d'une clé révoquée et succès avec sa remplaçante.
- [ ] Relance des phases retenues sans doublon ni changement inattendu.

`lifecycle.py verify` couvre des états et droits cluster ; il ne remplace pas les appels ni le parcours navigateur. `check_idempotence.py` réapplique les sept phases : le réserver à un laboratoire entièrement géré par le kit. Les preuves existantes sont décrites dans [le rapport](validation-report.md).

Préparer une copie locale du conducteur avec les deux URL de consoles, les liens YAML, les projets, les modèles, le fournisseur de connexion et les comptes correspondants. Les liens et captures du dépôt sont ceux de **sandbox203** : ils ne sont pas réécrits automatiquement.

La répétition technique peut utiliser un terminal ou le client du kit. **La présentation reste dans les deux consoles**, avec les résultats réellement collectés en amont et datés. Les anciennes captures ne prouvent pas le fonctionnement du nouveau cluster.
