# Conducteur de 60 minutes — uniquement les deux consoles — sandbox182

**Sandbox active : sandbox182, installée et validée le 8 décembre 2026.** Les liens ci-dessous ciblent ce cluster. Les captures restent celles des répétitions de sandbox203 ; elles illustrent le parcours RHOAI 3.5.4. Les preuves API et les compteurs récents de sandbox182 sont dans [le rapport du 8 décembre](deploiement-sandbox182.md). Le parcours navigateur complet n’a pas été rejoué lors de cette installation.

**Tu présentes depuis le navigateur, sans terminal.** Le cluster est déjà préparé. Tu montres ce qui existe dans **OpenShift AI**, puis les objets correspondants dans **OpenShift**. Tu changes ensuite de compte pour jouer le data scientist.

Les clics ci-dessous viennent de la répétition sur **RHOAI 3.5.4 / OpenShift 4.20.46**. Le client a décrit son environnement en 3.5.0 : l'annoncer dès le début. Les inférences, le rejet 429 et le rejet d'une clé révoquée sont montrés à partir de **preuves déjà obtenues**, pas comme des appels exécutés pendant cette séance.

**Les trois fiches à garder ouvertes :** [connexion et mots de passe](connexion-et-acces.md), [ouvrir chaque ressource YAML](ressources-console-openshift.md), [observabilité pas à pas](observability.md).

## Avant la séance — préparer tes fenêtres, pas le cluster

1. Ouvrir la fiche privée **ACCES-PRIVES.md** hors partage d'écran : [où la trouver](connexion-et-acces.md#1-récupérer-les-mots-de-passe-avant-le-partage-décran). Récupérer les mots de passe admin, data scientist et témoin.
2. Dans une **fenêtre normale**, se connecter avec **admin**. Ouvrir deux onglets : [OpenShift AI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com) et [OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com).
3. Garder une **fenêtre privée** pour le compte **sopra-demo-user**. Ce sera ton data scientist ; ce n'est pas un changement de perspective du compte admin.
4. Dans OpenShift AI, vérifier que les deux modèles et l'abonnement **sopra-demo-standard** sont prêts. L'abonnement existe déjà : cette version du conducteur le consulte sans le supprimer ni en créer un doublon.
5. Garder les [résultats du 8 décembre](deploiement-sandbox182.md#ce-qui-a-été-vérifié) et les captures historiques accessibles. Ils servent pour les inférences et si les compteurs ont quitté la période de rétention.

Pendant la séance, tu ne réinstalles rien. Les scripts et commandes restent dans [l'annexe de l'équipe plateforme](installation-technique.md).

## 00–05 min — Poser le décor et expliquer les deux consoles

**Compte : admin.**

**Où cliquer**

1. Afficher l'onglet **OpenShift AI** et le nom de l'admin en haut à droite.
2. Afficher ensuite l'onglet **OpenShift**, puis **Home → Search**.

**Quoi montrer**

OpenShift AI est l'écran de travail des utilisateurs et des responsables de modèles. OpenShift montre les ressources techniques qui mettent ce service en œuvre.

**Quoi dire**

> « Nous allons regarder le même service sous deux angles. OpenShift AI sert à publier, accorder et consommer des modèles. OpenShift permet de voir précisément quels objets sont créés derrière ces écrans. Ensuite, je me connecterai avec un utilisateur sans droits administrateur. »

> « La démo utilise RHOAI 3.5.4. Votre cluster est annoncé en 3.5.0 ; je signalerai les limites et les différences à confirmer avec le support. »

**Le vocabulaire, en une phrase par objet**

- **LLMInferenceService** : le déploiement natif qui fait tourner notre nouveau modèle.
- **ExternalProvider** : l'adresse et le mode de connexion d'un serveur de modèles déjà disponible.
- **ExternalModel** : le modèle que l'on choisit sur ce serveur.
- **MaaSModelRef** : le raccordement de l'un ou l'autre modèle au service MaaS.
- **MaaSAuthPolicy** : qui est autorisé à accéder à quels modèles.
- **MaaSSubscription** : l'abonnement dont bénéficie le groupe, avec ses modèles et limites de tokens.

Ne pas lire toutes les lignes YAML. Pour chaque ressource, montrer son **nom**, son **namespace**, deux ou trois champs de **spec**, puis son **status**.

## 05–15 min — Montrer le modèle natif

### A. Dans OpenShift AI

**Où cliquer**

1. **Projects → Sopra — MaaS natif → Deployments**.
2. Repérer **Sopra — Qwen 0.5B natif CPU** et son état **Ready**.
3. Ouvrir son menu **⋮ → Edit** pour expliquer le formulaire. Cette visite se termine par **Cancel → Discard**.

**Quoi montrer / quoi saisir si le formulaire le demande**

Dans **Model details**, choisir **URI** pour la source et **Generative AI model** pour le type. Si le champ URI est vide lors de cette visite, la valeur du modèle est :

`hf://Qwen/Qwen2.5-0.5B-Instruct:7ae557604adf67be50417f59c2c2f167def9a775`

Décocher **Create a connection to this location**, puis **Next** pour continuer la visite sans créer de connexion.

Dans **Model deployment**, lire : nom **Sopra — Qwen 0.5B natif CPU**, nom de ressource **sopra-qwen-05b**, méthode **LLM inference service**, profil **Sopra — CPU démo**, configuration **Sopra — vLLM CPU**, **1** réplique. Le runtime utilise 2 CPU / 6 GiB réservés, avec limites à 4 CPU / 12 GiB, sans GPU.

Dans **Advanced settings**, montrer **Add as AI asset endpoint** et **Publish as MaaS**, cochés. Terminer par **Cancel → Discard**, pas par une mise à jour.

**À connaître :** le champ conserve le titre générique **Accelerator configuration**, même pour notre configuration CPU. Sa valeur doit maintenant être **Sopra — vLLM CPU**. L'ancien affichage « Distributed inference with llm-d » a été corrigé le 1 décembre 2026 en ajoutant la copie locale de configuration attendue par le dashboard. Si une ancienne page d'édition est encore ouverte, l'annuler, actualiser la liste puis rouvrir **Edit**. La source URI peut toujours demander à être renseignée ; cette visite ne valide pas un enregistrement complet du formulaire.

![Configuration vLLM CPU corrigée](screenshots/16-configuration-vllm-cpu.png)

**Quoi dire**

> « Ce modèle est déployé nativement avec LLMInferenceService. Il fait une vraie génération de texte sur CPU. La publication MaaS permet ensuite de le proposer aux utilisateurs avec des droits et des limites. »

> « Hardware profile décrit les CPU et la mémoire. Accelerator configuration décrit ici le runtime vLLM CPU. Nous avons choisi LLM inference service simple ; ce modèle n'utilise pas le mode de serving distribué llm-d. »

![Publication MaaS du natif](screenshots/05-publication-native.jpg)

### B. Dans la console OpenShift : le serveur, puis son raccordement

**Où cliquer**

1. **Home → Search** ; sélectionner le projet **sopra-maas-models**.
2. Dans le sélecteur **Resources / Type to filter**, rechercher et cocher **LLMInferenceService**.
3. Cliquer **sopra-qwen-05b → YAML**.
4. Montrer `kind: LLMInferenceService`, `spec.model.uri`, `spec.baseRefs[].name: sopra-qwen-05b`, `spec.router.gateway.refs` et `status.conditions` avec **Ready = True**. Pour expliquer le runtime, ouvrir aussi **LLMInferenceServiceConfig → sopra-qwen-05b → YAML**, dans le même projet : voir [la fiche de configuration CPU](ressources-console-openshift.md#14-la-configuration-vllm-cpu-du-modèle).
5. Revenir à **Home → Search**. Décocher le type précédent, sélectionner **MaaSModelRef** et ouvrir **sopra-qwen-05b → YAML**.
6. Montrer `spec.modelRef.kind: LLMInferenceService` et `name: sopra-qwen-05b`.

Les [liens directs vers les YAML](ressources-console-openshift.md) évitent de refaire la recherche si le temps manque. Ne pas cliquer **Save** pendant cette lecture.

**Quoi dire**

> « Le premier objet fait tourner le modèle. Le deuxième le référence dans MaaS. Dans ce parcours natif, je n'ai pas à décrire un provider externe. Les droits et les quotas viendront ensuite. »

## 15–25 min — Montrer le modèle existant exposé comme externe

### A. Dans OpenShift AI

**Compte : admin. Où cliquer**

1. **AI hub → Models → Deployments → External models (Tech Preview)**.
2. Choisir le projet **Sopra — MaaS natif** (`sopra-maas-models`). Ce projet contient nos deux publications, malgré son libellé.
3. Développer la flèche à gauche de **Sopra — Llama existant via ExternalModel**.
4. Montrer **Ready**, le provider, **View URL**, **View path**, le format et le modèle cible. Laisser la valeur du Secret cachée.

**Quoi dire**

> « Externe veut dire que MaaS consomme un serveur déjà disponible. Ici, le serveur Llama reste dans notre cluster. Nous le publions comme une API, sans redéployer son modèle. »

![Publication externe](screenshots/06-external-provider.jpg)

### B. Dans OpenShift : lire les trois objets créés

Utiliser **Home → Search**, projet **sopra-maas-models**, puis ouvrir chaque type et son onglet **YAML**.

**1. ExternalProvider → sopra-llama-provider**

Montrer `provider: openai`, `endpoint` et `auth.secretRef.name: sopra-llama-provider-key`.

> « Ce provider décrit comment joindre le serveur. OpenAI désigne ici le format d'API. La référence au Secret est l'identifiant utilisé entre la plateforme et le backend ; ce n'est pas la clé du data scientist. »

**2. ExternalModel → sopra-llama-external**

Montrer `modelName: sopra-llama-external`, `externalProviderRefs[].ref.name: sopra-llama-provider`, `targetModel: llama-32-3b-instruct`, `path: /v1/chat/completions`, `apiFormat: openai-chat` et `weight: 100`.

> « Je choisis un modèle précis chez ce provider. L'alias présenté au consommateur peut être différent du nom réellement servi par le backend. »

**3. MaaSModelRef → sopra-llama-external**

Montrer `spec.modelRef.kind: ExternalModel` et `name: sopra-llama-external`.

> « Nous retrouvons le même point d'entrée MaaS que pour le natif. À partir de là, nous appliquons les mêmes principes de droits et de limites. »

**Si on te demande pourquoi l'endpoint est HTTPS :** une façade HTTPS authentifiée a été ajoutée pour ce laboratoire, car le contrôleur testé attendait ce transport. Le Llama original n'a pas été modifié. Les détails sont dans [les limites](known-limitations.md).

## 25–35 min — Expliquer l'autorisation et l'abonnement

### A. Dans OpenShift AI : qui peut utiliser quoi ?

**Compte : admin. Où cliquer**

1. **Settings → MaaS governance → Subscriptions**.
2. Cliquer **sopra-demo-standard**.
3. Montrer le groupe **sopra-demo-users**, les **deux modèles**, la limite **256 tokens / 1 minute** de chacun et l'état prêt.
4. Revenir à la gouvernance et ouvrir **Authorization policies**, puis **sopra-demo-standard-policy**.
5. Montrer les mêmes modèles et le même groupe.

**Quoi dire**

> « La policy autorise le groupe à accéder aux modèles. L'abonnement lui attribue une offre et des limites d'utilisation. Il faut que les bénéficiaires et les modèles soient cohérents dans les deux objets. L'abonnement n'est pas une facture : la consommation peut servir ensuite à l'imputation des coûts. »

![Abonnement prêt](screenshots/04-abonnement-ready.jpg)

### B. Dans OpenShift : comparer les deux YAML

**Où cliquer**

1. **Home → Search**, projet **models-as-a-service**.
2. Type **MaaSAuthPolicy**, objet **sopra-demo-standard-policy → YAML** : montrer `spec.subjects.groups` et `spec.modelRefs`.
3. Type **MaaSSubscription**, objet **sopra-demo-standard → YAML** : montrer `spec.owner.groups`, `spec.modelRefs`, `tokenRateLimits.limit: 256`, `window: 1m` et `priority: 5`.

**Quoi dire**

> « Nous voyons deux objets séparés. Ils référencent les mêmes modèles et le même groupe ; ils ne forment pas une chaîne où la policy pointerait obligatoirement vers l'abonnement. La priorité concerne la sélection d'abonnement, pas la puissance du GPU. »

![Quota dans le YAML OpenShift](screenshots/14-yaml-abonnement.jpg)

### C. Expliquer le formulaire d'attribution sans toucher à la démo prête

Si tu veux montrer **où remplir**, ouvrir **Subscriptions → Create subscription**, parcourir le formulaire, puis **Cancel**. L'abonnement du scénario existe déjà : ne pas valider une création homonyme.

Les valeurs du scénario sont :

1. **Name / Resource name** : `sopra-demo-standard`.
2. **Description** : `Atelier Sopra : deux modèles, 256 tokens par minute et par modèle.`
3. **Priority** : `5`.
4. **Groups** : `sopra-demo-users`.
5. **Add models** : ajouter le Qwen natif et `sopra-llama-external`.
6. Pour chaque modèle, **Add token limit** : `256`, `1`, **minute**, puis **Save** dans cette petite fenêtre.
7. **Create authorization policy** : coché ; expliquer que cela crée aussi le deuxième objet.
8. Pour cette visite de formulaire : **Cancel**. Dans une vraie procédure d'attribution d'une nouvelle offre avec un nom libre : **Create subscription**, puis vérifier les deux objets prêts.

Pour donner accès à un nouveau modèle à un groupe dans une offre existante, l'admin doit vérifier **les deux ressources** : autoriser le modèle dans la policy et l'ajouter avec sa limite dans la subscription. La case de création automatique ne doit pas être présentée comme une synchronisation permanente de leurs modifications.

## 35–45 min — Se connecter comme data scientist et créer une clé

### A. Changer réellement d'identité

**Où cliquer**

1. Passer à la **fenêtre privée** préparée pour le data scientist.
2. Si nécessaire, ouvrir OpenShift AI, choisir **rhbk**, saisir **sopra-demo-user** et son mot de passe depuis la fiche privée.
3. Vérifier **sopra-demo-user** en haut à droite.
4. **Gen AI studio → AI asset endpoints** ; projet **Sopra — Application consommatrice**.
5. Montrer les deux modèles. Cliquer **View** sur le natif pour montrer l'URL et le nom complet du modèle, puis fermer la fenêtre.

**Quoi dire**

> « Je suis maintenant le consommateur. Je vois les modèles qui me sont accordés. Je n'ai pas besoin d'accéder au namespace où tourne le serveur ni de connaître son mot de passe backend. »

![Catalogue du consommateur](screenshots/09-catalogue-utilisateur.jpg)

### B. Créer une clé depuis le bon écran

**Où cliquer et quoi remplir**

1. **Gen AI studio → API keys → Create API key**. Utiliser ce menu, plutôt que le lien ancien éventuellement présent dans la fenêtre d'endpoint.
2. **Name** : `sopra-atelier-JJMMAAAA-01`, en remplaçant la date pour la séance. Ajouter un suffixe si ce nom existe déjà.
3. **Description** : `Démonstration utilisateur MaaS`.
4. **Subscription** : `sopra-demo-standard`. Montrer les deux modèles et les limites qui apparaissent.
5. **Expiration** : **On date**, puis **demain** dans le calendrier. Ne pas reprendre la date du screenshot de novembre 2026.
6. **Create API key**. Hors projection de la valeur, utiliser le bouton de copie si tu souhaites la conserver dans ton espace privé, puis fermer. Ne pas activer **Show API key** pendant le partage.
7. Montrer dans la liste le nom de la clé, son état, son abonnement et son expiration.

**Quoi dire**

> « Mon mot de passe m'a permis d'entrer dans la console. Cette clé sert à l'application qui appelle les modèles. Elle est rattachée à l'abonnement sélectionné et a sa propre expiration. Je conserve sa valeur au moment de la création. »

![Abonnement, modèles et expiration de la clé](screenshots/07-cle-scope-expiration.jpg)

### C. Montrer les résultats d'inférence déjà obtenus

Ouvrir les [réponses du 8 décembre sur sandbox182](results/sandbox182-usage-20261208.json), préparées dans la documentation, sans lancer de commande.

> « Pour cette présentation, nous restons dans les deux consoles. Voici les résultats de la répétition : une vraie requête avec une clé non administrateur a répondu en 200 sur chaque modèle. Je ne suis pas en train de déclencher un nouvel appel. »

Montrer **200**, le texte généré et les tokens du premier appel réussi de chaque modèle : **100** pour le natif, **106** pour le Llama externe. Ces réponses sont volontairement limitées à 48 tokens de sortie. Un badge Ready est utile, mais c'est cette réponse qui prouve qu'une génération a eu lieu.

### D. Révoquer la clé créée pendant la séance

Dans **API keys**, menu **⋮ → Revoke** de la clé de cette séance. Retaper son nom exact, puis **Revoke**. Si la ligne disparaît, **Clear all filters** permet de revoir les clés révoquées. Créer au besoin une nouvelle clé suffixée `-02` avec le même abonnement et une nouvelle date adaptée.

> « Je peux retirer un accès applicatif sans modifier mon compte de connexion. Pendant la répétition, l'ancienne clé a été rejetée en 403 et la nouvelle acceptée en 200. Ici, nous montrons la révocation dans l'interface et la preuve historique du test. »

Afficher la [preuve de révocation du 8 décembre](results/sandbox182-access-and-rotation-20261208.json) : `revoked_key_request.http_status = 403` et `replacement_key_request.http_status = 200`.

## 45–53 min — Montrer l'observabilité avec le bon compte

### A. Data scientist : sa consommation

**Où cliquer**

1. Dans la fenêtre **sopra-demo-user**, **Observe & monitor → Dashboard**.
2. Ouvrir **Usage (logs)**.
3. En haut, choisir **Last 6 hours**, puis **Refresh**, si la répétition est encore dans cette plage.
4. Garder **Subscription = All**, **Model = All**, **View by = By model** pour commencer. Montrer ensuite comment filtrer l'abonnement ou un modèle.
5. Lire **Total tokens**, **Total requests**, **Total rate limited**, **Success rate**.

**Quoi dire**

> « Cette vue montre mon usage, avec les limites rencontrées. Les tokens sont une unité de consommation du modèle, pas un montant facturé. Les valeurs correspondent à la période choisie. »

Les appels du **8 décembre vers 10:37–10:41 à Paris** totalisent **870 tokens, 11 requêtes et 2 limitations**, [confirmés dans Loki](results/sandbox182-usage-final-20261208.json). Si les compteurs sont vides, vérifier la période et la rétention ; aucun nouvel appel n'est lancé dans cette séance. La capture ci-dessous reste celle de sandbox203 : **367 tokens, 11 requêtes, 1 limitation**. Elle illustre l'écran et ne représente pas les totaux de sandbox182.

![Consommation personnelle enregistrée pendant la répétition](screenshots/08-consommation-utilisateur.jpg)

Ouvrir **Gen AI studio → API keys → Subscriptions** et l'abonnement pour retrouver **256 tokens / minute**.

> « Je peux voir la limite configurée et ma consommation. Cette interface ne fournit pas ici un compteur garanti de tokens restants dans la minute courante. »

### B. Admin : l'ensemble des consommateurs

Revenir à la **fenêtre normale admin**, OpenShift AI → **Observe & monitor → Dashboard → All usage (logs)**. Choisir une période couvrant les appels, puis montrer les filtres **User**, **Subscription**, **Model**. Choisir `sopra-demo-user` dans User si cette valeur est disponible dans la plage.

> « L'administrateur peut analyser l'usage de l'ensemble des consommateurs. L'utilisateur retrouve sa vue personnelle. Attention : l'onglet Usage (logs) reste personnel même pour l'admin ; pour la vue globale, je choisis All usage (logs). »

### C. OpenShift : où sont la limite et les composants ?

Dans **Home → Search**, projet **sopra-maas-models**, ouvrir **TokenRateLimitPolicy → maas-trlp-sopra-qwen-05b → YAML**. Montrer `status.conditions` : **Accepted = True** et **Enforced = True**.

> « L'abonnement est traduit en une règle technique appliquée à la gateway. Kuadrant porte cette règle et Limitador gère les compteurs. »

Passer au projet **kuadrant-system**, type **Limitador**, objet **limitador** ; puis au projet **redhat-ods-monitoring**, type **LokiStack**, objet **usage**. Montrer leur état, sans lire toute leur configuration.

> « Ces composants assurent le comptage et la conservation des événements d'usage. Les journaux des pods servent au diagnostic technique ; le dashboard sert à lire la consommation attribuée aux utilisateurs. »

Montrer la séquence **200 → 429 → attente → 200** dans les [réponses du 8 décembre](results/sandbox182-usage-20261208.json). Pour les journaux de pods et les autres écrans : [fiche observabilité détaillée](observability.md).

## 53–57 min — Montrer le témoin et la gouvernance du tenant

### A. Un utilisateur sans abonnement

Finir les opérations du data scientist, puis fermer **toutes** les fenêtres privées. En ouvrir une nouvelle et se connecter avec **sopra-no-access** ([procédure](connexion-et-acces.md#4-passer-au-compte-témoin-sans-accès)).

1. **Gen AI studio → AI asset endpoints**, même projet consommateur : catalogue vide.
2. **Gen AI studio → API keys → Create API key** : message **No subscriptions available**, avec demande de contacter un admin. Annuler.
3. **Observe & monitor → Dashboard → Usage (logs)** : aucune consommation pour ce compte témoin pendant la répétition.

> « Voir le projet ne donne pas automatiquement accès aux modèles. Cet utilisateur doit demander un abonnement à l'administrateur. Le formulaire de clé l'explique ; le message du catalogue vide est moins clair et suggère de déployer un modèle. »

![Création de clé bloquée sans abonnement](screenshots/01-sans-abonnement.jpg)

### B. Tenant et gateway dans OpenShift, avec l'admin

Dans la fenêtre admin OpenShift :

1. **Home → Search**, projet **ai-tenants**, type **AITenant**, objet **models-as-a-service → YAML**.
2. Montrer dans `status` le `tenantNamespace: models-as-a-service` et la gateway associée.
3. Projet **openshift-ingress**, type **Gateway**, objet **maas-default-gateway → YAML** : montrer le hostname, les listeners HTTPS et `allowedRoutes`.

> « Le tenant organise la gouvernance du service. Son namespace contient les accès et abonnements ; les modèles tournent dans un namespace applicatif distinct. La gateway est leur porte d'entrée. Cette démo valide deux utilisateurs dans un seul tenant : elle ne prouve pas l'isolation de deux tenants différents. »

## 57–60 min — Répondre clairement et conclure

**Quoi dire**

> « Le natif raccourcit l'onboarding : un LLMInferenceService et sa référence MaaS. Pour le serveur existant, nous ajoutons un provider et un modèle externe. Les deux partagent ensuite l'autorisation, l'abonnement et l'observabilité. »

> « Les preuves montrent deux inférences réelles, une limite appliquée et une révocation effective. Notre visite d'aujourd'hui se fait uniquement dans les consoles ; les appels sont ceux de la répétition documentée. »

> « Pour vos incidents 3.5.0 de mémoire et de hostname, nous ne déduisons pas un correctif de cette démo 3.5.4. Les cases 04541689 et 04541847 restent les références pour confirmer la version corrigée. Une cible 3.5.1 annoncée n'est pas une preuve de livraison. »

À remettre aux équipes : ce conducteur, [les YAML à retrouver dans OpenShift](ressources-console-openshift.md), [le guide de connexion](connexion-et-acces.md) et [les limites documentées](known-limitations.md). Les manifestes sont adaptés et testés dans ce laboratoire, sans certification annoncée du support Red Hat.
