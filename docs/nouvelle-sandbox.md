# Rejouer la démo sur une nouvelle sandbox

**Une nouvelle sandbox ne suffit pas à elle seule.** Le kit est réutilisable sur un environnement préparé comme ci-dessous. Il n'installe pas OpenShift, RHOAI, le fournisseur d'identité ni le modèle KServe utilisé comme backend externe. L'installation de la démo et sa relance sur une seconde sandbox préparée ont été [vérifiées sur sandbox182 le 8 décembre 2026](deploiement-sandbox182.md), après adaptation de la version RHCL et de l'ordre des attentes.

- **Sandbox OpenShift seule :** préparer d'abord RHOAI, le serving, les accès et le backend externe.
- **Sandbox RHOAI avec un modèle KServe prêt :** c'est le cas prévu par le kit, sous réserve de vérifier les versions, les ressources et les paramètres.
- **Environnement Sopra Steria déjà équipé :** suivre la [fiche client](prerequis-sopra-steria.md). La préparation de laboratoire complète ne doit pas remplacer leur infrastructure existante.

« Idempotent » signifie que l'on peut réappliquer les mêmes paramètres sur une installation gérée par le kit sans créer de doublons. Cela ne garantit pas la compatibilité avec tout nouveau cluster.

**Parcours de relance :** sélectionner le kubeconfig et la configuration de la nouvelle sandbox, lancer `./scripts/setup.sh --check`, puis `./scripts/setup.sh --apply`. Pour les relances, conserver cette configuration et le dossier privé `.state/`. Chaque UID de cluster possède son propre journal, ses paramètres et ses résultats. Le contrôle `python3 scripts/check_idempotence.py --apply` réapplique les sept phases et compare les objets avant/après, y compris les empreintes des secrets.

La préparation des chiffres d'observabilité est séparée : `setup.sh` n'envoie aucun appel d'inférence. `prepare_usage.py` mémorise le nom de séance pour empêcher de rejouer une série déjà terminée ou interrompue ; voir [la procédure](installation-technique.md#préparer-les-compteurs-une-fois-par-séance).

## 1. Ce qui doit être prêt avant le lancement

Ces contrôles sont réalisés par l'équipe plateforme avant la séance.

- [ ] **OpenShift AI et KServe prêts.** Référence testée : RHOAI **3.5.4**, OpenShift **4.20.46**. Une autre combinaison demande une validation, même si les numéros sont proches.
- [ ] `DataScienceCluster/default-dsc`, `DSCInitialization/default-dsci` et `redhat-ods-applications/OdhDashboardConfig/odh-dashboard-config` existent. Ces noms sont utilisés directement par les scripts ; des noms différents demandent une adaptation.
- [ ] Le serving fournit **LLMInferenceService**, ses configurations et ses contrôleurs. L'infrastructure **Gateway API/OpenShift Gateway Controller** est disponible. Créer une GatewayClass ne suffit pas à installer son contrôleur.
- [ ] Le monitoring RHOAI reste en gestion `Managed` dans DSCI ; les phases `operators` et `monitoring` préparent COO et la pile RHOAI. Le kit vérifie ensuite `MonitoringStackAvailable`. La pile OpenShift User Workload Monitoring est distincte et n'est pas exigée par ce parcours RHOAI 3.5 ; voir [la précision de version](prerequis-sopra-steria.md#1-plateforme-et-version--responsable-plateforme). Vérifier aussi les composants du catalogue et le parcours **Gen AI studio** avec un compte non administrateur.
- [ ] Les catalogues offrent les bundles épinglés dans `manifests/00-platform/operators/`, compatibles avec les dépendances déjà installées. Une sélection par cluster peut être indiquée dans `operator_csvs` avant l'installation ; voir [l'exemple RHCL/Authorino](installation-technique.md#installer-puis-rejouer). Le kit ne choisit pas silencieusement une nouvelle version.
- [ ] Accès aux images **registry.redhat.io**, **quay.io/rh-aiservices-bu**, aux poids Hugging Face et à leurs redirections. En environnement déconnecté, préparer les miroirs et adapter les URI/images.
- [ ] Capacité disponible sur un nœud compatible avec l'image CPU : Qwen demande **2 CPU / 6 GiB**, avec limites à **4 CPU / 12 GiB**. Prévoir en plus les opérateurs, la gateway, la base, l'observabilité et le modèle externe ; ces chiffres ne représentent pas la capacité totale du cluster.
- [ ] Une StorageClass dynamique **par défaut** fonctionne pour le stockage de métriques. `storage_class: auto` sélectionne cette classe pour Loki et les nouveaux PVC PostgreSQL/MinIO ; un nom explicite permet d'en choisir une autre. Le kit conserve le choix enregistré pour ce cluster et la classe des PVC existants.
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
2. Copier `config/demo.yaml` dans un fichier local et définir `DEMO_CONFIG` avec son chemin absolu, ou modifier le fichier par défaut avant la première application. Adapter les projets, modèles/backend, `group`, `username`, `witness_username`, le stockage et les quotas. Après la première application, les noms et le choix de stockage sont conservés dans `.state/<UID>/parameters.json` ; un changement est refusé pour éviter de créer une seconde installation par erreur. Les quotas restent modifiables.
3. Conserver le tenant par défaut pour ce scénario : `models-as-a-service`, gateway `openshift-ingress/maas-default-gateway`. Un tenant dédié demande une adaptation supplémentaire.
4. Préparer un admin, un consommateur et un témoin sans abonnement. `identity.py` attend le fournisseur **rhbk/Keycloak** et le Secret `keycloak/keycloak-initial-admin` ; il n'installe pas Keycloak. `--prepare-browser` dépend aussi du fixture `KeycloakRealmImport/sso` et de son compte admin.
5. Pour Azure AD ou un autre IdP, utiliser ses comptes dans `username` et `witness_username`. Pour un groupe existant, définir `manage_group: false` : le kit référence ce groupe sans modifier ses membres. Le contrôle préalable vérifie qu'il contient le consommateur et exclut le témoin. Pour un groupe dédié créé par le kit, garder `manage_group: true`. Voir la [fiche client](prerequis-sopra-steria.md).

Les accès de l'ancienne sandbox ne sont pas réutilisés. Ne pas copier son journal dans le dossier du nouveau cluster. Conserver le journal du nouveau cluster pour ses propres relances. La fiche privée `ACCES-PRIVES.md` du présentateur doit être préparée séparément ; `setup.sh` ne la génère pas.

## 4. Ce que l'installation prépare et ses limites

Les sept phases préparent les dépendances RHCL/observabilité, la gateway, PostgreSQL, les paramètres MaaS, Qwen CPU, la publication du backend existant, le stockage de logs et la gouvernance.

Le domaine ingress des Routes et, par défaut, le stockage sont découverts automatiquement. Les noms des composants partagés restent imposés ; les comptes sont paramétrables, les liens du conducteur restent à adapter.

Lancer `./scripts/setup.sh --check` : ce contrôle bloquant en lecture seule vérifie la cible, les droits de préparation, les objets RHOAI attendus, les API de serving/gateway, le stockage, la gestion du monitoring RHOAI, le backend prêt, les CSV épinglés dans leurs canaux et les collisions de propriété connues. Il ne prouve pas l'accès aux images, la capacité disponible, la résolution DNS/TLS externe ni la compatibilité complète des dépendances OLM. L'[inventaire technique détaillé](../scripts/preflight.sh) reste disponible pour le diagnostic.

Les scripts refusent d'adopter un objet préexistant qu'ils ne gèrent pas. Avec `manage_group: false`, le groupe IAM est seulement référencé. Sur une plateforme déjà équipée, sélectionner et adapter les phases utiles avec son responsable.

Les commandes sont dans [Installation et maintenance](installation-technique.md). `setup.sh` sans argument affiche seulement l'ordre des phases. `--apply` exécute d'abord les contrôles de `--check`. Une erreur pendant l'installation arrête la suite mais ne retire pas les ressources déjà créées : corriger sa cause puis relancer avec les mêmes paramètres. Ne pas supprimer `.state/` pour contourner un arrêt.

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

Préparer une copie du conducteur avec les deux URL de consoles, les liens YAML, les projets, les modèles, le fournisseur de connexion et les comptes correspondants. Le [conducteur actif](conducteur-demo-sandbox182.md) et les fiches de connexion/YAML ciblent **sandbox182**. Le conducteur sandbox203 et ses captures restent historiques. Les scripts ne réécrivent pas automatiquement ces documents pour le prochain cluster.

La répétition technique peut utiliser un terminal ou le client du kit. **La présentation reste dans les deux consoles**, avec les résultats réellement collectés en amont et datés. Les anciennes captures ne prouvent pas le fonctionnement du nouveau cluster.
