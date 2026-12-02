# Prérequis pour rejouer l'atelier dans l'environnement Sopra Steria

**Objectif : préparer les deux parcours MaaS avant l'atelier, puis les présenter en une heure dans OpenShift AI et OpenShift, sans terminal côté présentateur.** Cette fiche décrit les besoins de ce scénario, les adaptations du kit et les preuves à obtenir chez Sopra Steria.

Le cluster client `dps-demo` a été annoncé en **RHOAI 3.5.0**. Notre répétition a été faite en **3.5.4 / OpenShift 4.20.46**. Le dépôt n'a pas été exécuté sur leur cluster ; les prérequis restent à confirmer avec leur équipe plateforme. Ils ne constituent pas une certification Red Hat de nos manifestes.

## 1. Plateforme et version — responsable plateforme

- [ ] Confirmer les versions exactes OpenShift, RHOAI, RHCL/Kuadrant et des opérateurs d'observabilité. Comparer les CRD et leurs champs avec les [versions testées](../config/versions-tested.json).
- [ ] Confirmer la disponibilité du serving **LLMInferenceService** et d'un backend **InferenceService** pour les deux parcours. Le modèle natif du kit est un Qwen CPU personnalisé ; remplacer ce profil par un déploiement adapté au matériel client si nécessaire.
- [ ] Confirmer que le tenant MaaS choisi, sa gateway et ses contrôleurs sont prêts. Les scripts actuels utilisent le tenant par défaut. Un tenant Sopra dédié nécessite une adaptation et des essais d'isolation distincts.
- [ ] Confirmer l'accès au catalogue utilisateur, aux clés API, à l'administration des abonnements et à l'observabilité. Les écrans et options peuvent différer entre 3.5.0 et 3.5.4.
- [ ] Rapprocher les cases **04541689** et **04541847** des réponses support concernant la mémoire et le hostname. Leur résolution n'a pas été vérifiée par ce kit ; un succès en 3.5.4 ne prouve pas une correction en 3.5.0.

Vérifier RHCL/Kuadrant, la Gateway API avec TLS, PostgreSQL et les flags du dashboard dans le [guide officiel MaaS](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service), selon la version installée. Les parcours vLLM MaaS, modèles externes et multi-tenant ont un périmètre Technology Preview à faire confirmer pour leur version et leur usage.

**Monitoring, précision vérifiée le 2 décembre :** le guide officiel consulté mentionne User Workload Monitoring. Le [guide technique des auteurs des exemples, pour RHOAI 3.5](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/07-observability.html) décrit une pile COO/MonitoringStack pilotée par DSCI et indique qu'UWM n'est plus nécessaire à ce parcours. Notre sandbox 3.5.4 utilise cette pile, avec `MonitoringStackAvailable=True`, sans ConfigMap `openshift-monitoring/cluster-monitoring-config`. Le kit contrôle cette architecture ; confirmer celle du client et les exigences support de sa version avant d'y transposer le scénario.

## 2. Accès et identité — responsables IAM et plateforme

- [ ] Un administrateur prépare les ressources et peut consulter leurs YAML dans OpenShift. L'équipe habilitée réalise les changements sur les opérateurs, la gateway et l'observabilité.
- [ ] Un **consommateur non administrateur** ouvre OpenShift AI, consulte le catalogue autorisé, crée/révoque ses clés et consulte sa consommation.
- [ ] Un **témoin sans abonnement MaaS** se connecte au même dashboard pour montrer le cas sans accès aux modèles.
- [ ] Les noms exacts des utilisateurs et du groupe bénéficiaire sont connus **tels qu'OpenShift les voit**. Pour Azure AD/Entra ID, vérifier la fédération et la correspondance des groupes ; cette intégration n'a pas été testée dans notre répétition Keycloak.
- [ ] Le consommateur n'a pas de droits de gestion des abonnements, de modification des modèles ou de lecture du Secret provider. Ses droits de consultation du projet consommateur sont vérifiés.
- [ ] Une durée de validité de clé et un canal privé de remise des accès sont convenus. Le présentateur récupère ses accès avant le partage d'écran.

**Adaptation aux comptes client :** ne pas exécuter `identity.py` pour Azure AD. Renseigner `username`, `witness_username` et `group` dans la configuration. Avec un groupe d'entreprise déjà synchronisé, définir `manage_group: false` pour le référencer sans réappliquer sa liste de membres. Le contrôle préalable exige que le consommateur appartienne au groupe et que le témoin en soit exclu. `manage_group: true` reste réservé à un groupe dédié géré par le kit.

## 3. Les deux modèles — responsable serving

### Modèle natif

- [ ] Un projet autorisé à héberger le modèle et à rattacher ses routes à la gateway MaaS.
- [ ] Des ressources disponibles pour le profil retenu. Le **Qwen CPU du kit seul** réserve 2 CPU et 6 GiB, avec limites à 4 CPU et 12 GiB. La plateforme, l'observabilité et le second modèle consomment en plus ; aucun sizing global client n'est déduit de ces valeurs.
- [ ] Accès à l'image runtime épinglée et aux poids, ou miroirs internes équivalents validés. Confirmer l'architecture des nœuds, les quotas, le placement et les politiques de sécurité.

### Modèle existant publié comme externe

- [ ] Un backend prêt, son namespace, son Service, son port, son protocole, son chemin Chat Completions et l'identifiant OpenAI attendu dans `model`.
- [ ] Son mode d'authentification et les références des Secrets à utiliser, communiqués séparément des valeurs secrètes.
- [ ] Une connectivité effective depuis le chemin d'inférence MaaS, pas seulement depuis le poste administrateur.

Le raccordement automatisé actuel attend un **InferenceService interne avec Service `<legacy_name>-predictor`, HTTP, `/v1/chat/completions`, identifiant servi égal à `legacy_name` et sans authentification amont supplémentaire**. Il crée ensuite une façade HTTPS authentifiée dédiée au workshop. Un endpoint client déjà en HTTPS, protégé par une clé ou publié sous un autre chemin demande une adaptation du provider et du raccordement. Ne pas transposer automatiquement cette façade de laboratoire à leur architecture.

## 4. Réseau, stockage et observabilité — responsables plateforme et exploitation

- [ ] URL des deux consoles et du point d'entrée MaaS, DNS et certificat HTTPS utilisables depuis les postes ; méthode d'exposition de la gateway confirmée, y compris sans LoadBalancer externe.
- [ ] Flux réseau autorisés : gateway vers authentification et quotas, gateway vers modèles, API MaaS vers PostgreSQL, collecteurs vers stockage de logs ; accès aux registres et aux poids, ou miroirs disponibles.
- [ ] PostgreSQL et le Secret de connexion MaaS prêts, gérés selon les pratiques client. Ne pas remplacer leur base par le PostgreSQL de laboratoire du kit.
- [ ] Classe de stockage et capacités disponibles. Le kit demande un PVC de 5 GiB pour PostgreSQL, un de 5 GiB pour MinIO et un stockage de métriques configuré à 5 GiB ; Loki et d'autres composants créent du stockage supplémentaire. Ces chiffres ne sont pas une estimation totale.
- [ ] Pour les scripts de laboratoire : une StorageClass par défaut est nécessaire au stockage de métriques. `storage_class: auto` sélectionne cette classe pour Loki et les nouveaux PVC PostgreSQL/MinIO ; un nom explicite permet d'en choisir une autre. Le kit conserve le choix par cluster et la classe des PVC existants.
- [ ] Pour **Usage (logs)** : collecte et stockage opérationnels, attribution à l'utilisateur activée selon leur politique, rétention et plage temporelle adaptées. Un quota visible dans un abonnement ne prouve pas que la collecte fonctionne.

Les phases `platform`, `monitoring` et `usage` modifient des composants partagés. Chez Sopra Steria, l'équipe plateforme prépare l'équivalent avec ses services existants et examine les adaptations. **Ne pas lancer les sept phases globales sans cette revue.** Les manifests MinIO/PostgreSQL du dépôt sont des choix de laboratoire.

## 5. Informations à renseigner avant la répétition

Copier cette liste dans leur espace interne et la compléter. Ne pas mettre les réponses internes, mots de passe, tokens ou clés sur le dépôt public.

- Responsable plateforme et créneau de préparation : **à renseigner**.
- Versions OpenShift / RHOAI / RHCL / observabilité : **à renseigner**.
- URL console OpenShift / OpenShift AI / MaaS : **à renseigner**.
- Tenant, namespace de gouvernance et gateway retenus : **à renseigner**.
- Projet modèle / projet consommateur / conventions de nommage internes : **à renseigner**.
- Compte admin / consommateur / témoin / fournisseur de connexion / groupe bénéficiaire : **à renseigner, sans mots de passe**.
- Modèle natif, runtime, emplacement des poids et ressources disponibles : **à renseigner**.
- Backend externe : namespace, InferenceService, Service, port, HTTP ou HTTPS, chemin, identifiant OpenAI, authentification : **à renseigner**.
- StorageClass par défaut / StorageClass Loki / base et stockage de logs disponibles : **à renseigner**.
- DNS, certificats, proxy, miroirs et restrictions réseau : **à renseigner**.
- Quota / fenêtre de limitation / expiration de clé / rétention : **à renseigner**.
- Réponses des cases support et écarts 3.5.0 à traiter : **à renseigner**.

Les paramètres directement modifiables sont dans [config/demo.yaml](../config/demo.yaml), avec une copie par environnement sélectionnable par `DEMO_CONFIG`. Certains noms de composants partagés et le raccordement externe ont les contraintes précisées ci-dessus ; cette liste n'est pas un fichier automatiquement consommé par les scripts.

## 6. Critères pour annoncer « prêt pour la démo chez Sopra Steria »

Sur leur environnement, vérifier avant la séance : les deux modèles Ready, le catalogue filtré, une clé créée par le consommateur, une inférence réelle par modèle, le refus par quota puis la reprise, la consommation personnelle, la révocation et une nouvelle clé fonctionnelle. Vérifier aussi l'absence d'accès du témoin et de privilèges administrateur chez le consommateur.

Réappliquer ensuite **les seuls objets de démonstration retenus** et comparer leur état. Le contrôle global `check_idempotence.py` relance toutes les phases du laboratoire ; il n'est pas adapté tel quel à une plateforme client dont les composants partagés ont un autre propriétaire.

Préparer un conducteur local avec les URL et noms client et les preuves de cette répétition. Pendant l'atelier, le présentateur reste dans les deux consoles et montre les résultats obtenus en amont. Les captures du dépôt sont des preuves de notre laboratoire ; elles ne valident pas le cluster client.

Pour les commandes, voir [Installation et maintenance](installation-technique.md). Pour le périmètre réellement validé, voir [le rapport de répétition](validation-report.md).
