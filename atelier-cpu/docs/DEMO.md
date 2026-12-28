# Animer la démonstration

[Accueil](../README.md) · [Installation](INSTALLATION.md) · [Diagnostic](USAGE.md)

Préparer cinq profils de navigateur distincts, un par compte. Vérifier le nom connecté à chaque changement. Prévoir 6 minutes pour introduire la passerelle, 14 pour la console admin, 20 pour les quatre utilisateurs, 15 pour les limites et le comparatif et 5 pour les questions. Dans le kit, le projet de service porte le nom Model serving. Les mesures citées décrivent une répétition et peuvent varier.

**Avant la séance** · Dans le projet Standard, Workbenches → Create workbench → sopra-maas-developer → Jupyter Data Science CPU Python 3.12 → default-profile si présent → Create. Attendre Ready, ouvrir le nom et charger generated/MaaS-user2.ipynb avec Upload Files. Pour les deux autres projets, ouvrir Playground → Create playground, choisir les modèles autorisés, puis Create. Vérifier les réponses avant le direct.

## 06–08 min • Deux modèles CPU sont prêts dans le même projet

Projects → Model serving → Deployments. Déplie les deux lignes. Si SmolLM2 indique Unknown dans Deployment resource, ouvre son InferenceService dans OpenShift. Ne clique pas sur Stop.


**À dire**   « Je suis maintenant administratrice. Qwen suit le parcours llm-d. SmolLM2 tourne déjà sous KServe. Les deux lignes sont vertes. Cela prouve que les services sont prêts, mais il nous faut encore tester le trajet complet avec une identité de développeur. »

## 08–10 min • Publier Qwen depuis la console

Projects → Deployments → Deploy model. Désactive Use legacy deployment method si visible. Utilise un nom libre pour le brouillon. Sélectionne une connexion compatible si le champ URI refuse hf://. Dans la répétition, Edit n’a pas restauré l’URI. Annule avant de créer un doublon.

| Champ | Valeur ou résultat |
| --- | --- |
| Model details | Generative AI model • URI ou connexion vers hf://Qwen/Qwen3-0.6B |
| Model deployment | qwen3-06b-cpu • Distributed inference with llm-d • 1 réplique, 4 CPU et 12 Gio dans le labo |
| Advanced settings | Model availability → Publish as MaaS |
| Review | Vérifier la configuration avant de cliquer sur Deploy model. |

**À dire**   « Je vous montre les champs dans un brouillon. Le profil CPU et l’image du labo nécessitent une configuration spécifique. Si le formulaire ne les propose pas, on applique le manifeste et on vérifie le résultat dans la console. »

## 10–12 min • Raccorder SmolLM2 sans le redéployer

OpenShift → Home → Search → sopra-models. Ouvre successivement ces trois objets, onglet YAML. Pour les deux premiers, choisis inference.opendatahub.io/v1alpha1. Si la liste est vide, vérifie le groupe API. Montre le nom du Secret, jamais sa valeur.

| Champ | Valeur ou résultat |
| --- | --- |
| ExternalProvider | sopra-kserve-local cible smollm2-https.sopra-models.svc.cluster.local en HTTPS sur le port 443. |
| ExternalModel | smollm2-external associe la cible smollm2-cpu au format openai-chat et au chemin /v1/chat/completions. |
| MaaSModelRef | La référence smollm2-external pointe vers un objet de type ExternalModel dans sopra-models. |

**À dire**   « Le fournisseur décrit comment joindre le serveur et avec quelle identité technique. Le modèle indique quelle requête envoyer. La clé du développeur authentifie uniquement son appel à la passerelle. »

## 12–14 min • Qui peut appeler Qwen et à quel rythme ?

Montre à gauche subjects.groups puis owner.groups. Les deux ressources ciblent le même couple namespace et nom. Le contrôleur traduit les règles. À droite, Authorino vérifie les droits et Limitador contrôle le débit. Ne modifie pas les objets générés.

**À dire**   « MaaSAuthPolicy associe un sujet et des modèles autorisés. MaaSSubscription définit les bénéficiaires, les modèles couverts et leurs limites. Pour cet appel, les deux doivent correspondre. La souscription ne calcule aucun prix en euros. »

## 14–15 min • Où placer les ressources Kubernetes ?

Montre sopra-models, models-as-a-service et sopra-developer-standard. Adopte un préfixe par équipe, un nom stable par offre et des namespaces distincts par environnement. Vérifie le couple namespace/name plutôt que le seul libellé de la console.

**À dire**   « On conserve le modèle et sa référence dans le projet de l’équipe qui le sert. On place l’autorisation et la souscription dans l’espace de gouvernance du tenant. Le notebook du développeur peut rester dans un troisième projet. »

## 15–16 min • Quand faut-il créer un autre tenant ?

Vérifie pour chaque tenant la Gateway, le namespace, maas-api et les règles d’identité. Demande une preuve de refus entre tenants. Vérifie séparément NetworkPolicy, accès direct au moteur, RBAC et ressources de calcul partagées.

**À dire**   « Nos quatre comptes partagent un tenant. Pour séparer des offres, les groupes suffisent ici. Si deux entités doivent séparer identité, domaine d’entrée et gouvernance, AITenant permet de définir un périmètre par entité en Technology Preview. »

## 16–17 min • Comment raccorder Microsoft Entra ID ?

OpenShift → User Management → Groups. Montre user2 dans sopra-standard. Pour Entra, tester issuer, audience, claim de groupe et synchronisation. Ne promets pas qu’une connexion réussie transmet les groupes. Le labo utilise Keycloak.

**À dire**   « Dans cette démo, le navigateur utilise OpenShift OAuth. La clé MaaS sert ensuite au notebook. Avec Entra ID, anciennement Azure AD, il faut vérifier le nom effectivement reçu et les groupes. L’OIDC direct de l’API constitue un autre parcours à qualifier. »

## 17–18 min • L’administratrice prépare trois offres

Settings → MaaS governance → Subscriptions → sopra-standard. Repère le groupe, le modèle et la fenêtre. Ouvre Authorization policies dans un autre onglet et retrouve le même groupe.


**À dire**   « Les cinq lignes incluent deux souscriptions de test pour l’administratrice. Pour les développeurs, nous avons Standard, Premium et Limité. J’ouvre Standard pour voir précisément ce que user2 recevra. »

## 18–20 min • Accorder l’accès Standard à une équipe

Dans Settings → MaaS governance, ouvre les formulaires de création ou les détails existants. Pour éviter les doublons, montre les valeurs puis annule. Si la console impose une souscription avant la politique, commence par celle-ci et contrôle les deux objets après enregistrement.

| Champ | Valeur ou résultat |
| --- | --- |
| Groupe OpenShift | sopra-standard contient user2. |
| Authorization policies | Sélectionner le groupe sopra-standard et le modèle sopra-models / qwen3-06b-cpu. |
| Create subscription | Nom et groupe sopra-standard, modèle Qwen, limite de 1 000 tokens par utilisateur sur 1 minute. |
| Vérification | Attendre Ready puis consulter les droits avec user2. |

**À dire**   « Voici la procédure pour un nouvel arrivant. Si les deux règles existent, l’administrateur des identités ajoute la personne au groupe. Pour ouvrir un nouveau modèle, on doit vérifier les deux listes de modèles. »

## 20–21 min • Quatre comptes pour quatre tests

Prépare quatre profils navigateur distincts. Deux fenêtres privées du même profil peuvent partager la session. À chaque changement, lis le nom en haut à droite.

| Compte | Souscription | Modèles | Résultat recherché |
| --- | --- | --- | --- |
| user1 | Aucune | Aucun droit attendu | Création de clé bloquée |
| user2 | sopra-standard | Qwen | 1 000 tokens/min |
| user3 | sopra-premium | Qwen et SmolLM2 | 5 000 par modèle/min |
| user4 | sopra-limite | Qwen | 100 tokens/min, puis 429 |

**À dire**   « Nous gardons le même modèle et changeons de compte. Vous pouvez donc distinguer un problème de droit, un choix d’offre et une limite de débit. »

## 21–23 min • Se connecter ne suffit pas pour créer une clé

Gen AI studio → API keys → Subscriptions. Montrer Request a subscription puis Who’s my administrator? Revenir à API keys. Si une offre apparaît déjà, vérifier les groupes génériques et arrêter ce test.

| Champ | Valeur ou résultat |
| --- | --- |
| Connexion | OpenShift OAuth accepte user1. |
| Subscriptions | Le tableau propose de demander une souscription. |
| API keys | Le bouton Create API key reste désactivé. |
| Demande interne | Indiquer l’équipe, le modèle, le volume, la durée et le responsable qui valide l’accès. |

**À dire**   « Je me suis authentifiée. Je peux entrer dans la console, mais je n’ai aucune offre. Le message m’oriente vers un administrateur. Chez vous, où faudrait-il ouvrir cette demande ? »

## 23–25 min • Créer une clé pour une seule offre

Gen AI studio → API keys → Subscriptions. Déplie sopra-standard puis reviens à API keys → Create API key. Coupe le partage avant la création et garde le notebook ouvert. Vérifie que le sélecteur a bien retenu la souscription.

| Champ | Valeur ou résultat |
| --- | --- |
| Name | sopra-demo-api, ou un nom unique si la clé existe déjà |
| Subscription | sopra-standard • 1 model • qwen3-06b-cpu |
| Expiration | On date → choisir le lendemain de la démo |
| Create API key | Copier la valeur une fois, hors partage d’écran, puis fermer la fenêtre. |

**À dire**   « Je vérifie d’abord ce que l’offre couvre. La clé sera liée à Standard. Comme cette offre ne contient que Qwen, l’application ne devrait voir que Qwen. Je choisis une échéance courte. »

## 25–28 min • L’application appelle Qwen avec la clé MaaS

Projects → Sopra Developer Standard → Workbenches → sopra-maas-developer. Ouvre le notebook. Maj + Entrée sur les cellules 1, 2 et 3. Colle la clé brute uniquement dans l’invite masquée sous la cellule 2. Marque une pause avant la cellule 4.

| Champ | Valeur ou résultat |
| --- | --- |
| GET /v1/models | Le catalogue renvoie un seul identifiant pour Qwen. |
| POST /v1/chat/completions | Le client demande la capitale de la France. Qwen répond « Paris » avec le statut HTTP 200. |
| 30 tokens | Le champ usage indique 24 tokens en entrée et 6 en sortie pour cet appel. |

**À dire**   « Le notebook est un client. Il demande au catalogue le véritable identifiant du modèle, puis envoie une question via le SDK OpenAI. Il ne faut pas copier l’identifiant interne du Playground dans ce code. »

## 28–31 min • La même clé finit par recevoir deux refus HTTP 403

API keys → ⋮ de la clé de démo → Revoke. Saisis son nom et confirme. Filtre Status → Revoked. Retourne au même noyau, cellule 4, saisis OUI. Si 200, passe à user3 et rejoue seulement la cellule 4. Un 429 ne valide rien. Après les deux refus, cellule 5 puis Kernel → Shut Down Kernel.

| Champ | Valeur ou résultat |
| --- | --- |
| Inférence | HTTP 200 avant la révocation, puis HTTP 403 lors du dernier essai. |
| Catalogue | GET /v1/models renvoie également HTTP 403 avec cette clé. |
| Rotation planifiée | Créer une seconde clé, tester le nouveau client, basculer l’application puis révoquer l’ancienne clé. |

**À dire**   « Nous gardons exactement le même programme et la même clé. Je la révoque dans la console. Au premier essai, les deux appels renvoyaient encore 200. En rejouant plus tard, nous avons obtenu 403 sur les deux. Nous n’avons pas mesuré un délai garanti. »

## 31–34 min • Deux modèles répondent dans le Playground

API keys → Subscriptions → Model view. Dans le projet Sopra Developer Premium, ouvre Gen AI studio → AI asset endpoints → View puis Add to playground. Settings → Model et Subscription → sopra-premium. Choisis Qwen puis SmolLM2 dans un nouveau chat. Prépare le Playground avant la séance.

| Champ | Valeur ou résultat |
| --- | --- |
| Qwen3 0.6B | What is the capital of France? Reply with one word. /no_think |
| SmolLM2 360M | What is the capital of France? Reply with one word. |
| Résultat du labo | Les deux modèles ont répondu « Paris ». Leurs chemins de publication sont différents. |

**À dire**   « Premium permet d’utiliser un modèle déployé nativement et un modèle raccordé. Je pose la même question aux deux. La réponse démontre leur accessibilité, sans permettre de comparer leur qualité. »

## 34–37 min • Que se passe-t-il après 100 tokens ?

Gen AI studio → Playground → sopra-dev-limite. Choisis Qwen et sopra-limite. Colle le texte long du guide. Dès la réponse, envoie Encore OK. /no_think puis déplie Server error. Si le premier essai est trop lent, recommence dans un nouveau chat sur une fenêtre libre.

| Champ | Valeur ou résultat |
| --- | --- |
| 1er échange | Le Playground affiche 188 tokens et répond « OK ». |
| 12 secondes après | L’appel suivant affiche Server error. Le détail indique HTTP 429. |
| Après environ 69 s | Dans New chat, un message court reçoit à nouveau « OK ». |

**À dire**   « Nous avons envoyé un texte assez long pour dépasser la limite. Le premier échange a abouti. La requête suivante a été refusée. Ce test montre qu’il ne faut pas promettre un arrêt de la réponse au centième token. »

Texte à copier dans le premier message de user4

```text
Réponds uniquement par OK. Ignore le texte suivant qui sert à mesurer le quota de la démonstration. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. Le projet utilise un modèle déployé sur OpenShift AI. /no_think
```

Après plus d’une minute, New chat → Réponds uniquement par OK. /no_think

## 37–39 min • Où retrouver les appels de user2 ?

Observe & monitor → Dashboard → Usage. Time period → Last 30 minutes. User → user2. Laisse les autres filtres sur All puis lis la ligne sopra-standard. Retire le filtre avant de passer à user4.


**À dire**   « Nous avons changé de fenêtre. L’administratrice voit les requêtes attribuées à user2 pendant trente minutes. Les 183 tokens agrègent plusieurs appels. Les 30 tokens du notebook concernaient une seule réponse. »

## 39–40 min • Que peut vérifier le développeur ?

Dans OpenShift → Observe → Metrics, lance authorized_calls et limited_calls. Regarde limitador_namespace et l’intervalle. Pour enquêter, rapproche l’heure, la route, le statut HTTP et les journaux de la passerelle sans journaliser les clés.

| Champ | Valeur ou résultat |
| --- | --- |
| Souscription | Le développeur voit le plafond de son offre dans API keys → Subscriptions. |
| Réponse | Le champ usage indique les tokens de l’appel lorsque le moteur les fournit. |
| Tableau Usage | L’administrateur filtre par utilisateur, offre et modèle. Les compteurs de Limitador aident à examiner les refus. |

**À dire**   « Dans cette configuration, user2 voit Models, sans onglet Usage. Je peux lui montrer le plafond et le coût en tokens d’une réponse. Je ne peux pas lui montrer un solde en temps réel. En Premium, quatre essais ont donné une seule requête visible sur la fenêtre étudiée. L’écart reste à expliquer. »

## Sources et périmètre

Les fonctions peuvent dépendre de la version et de l’édition. LiteMaaS est présenté par ses auteurs comme une preuve de concept. En 3.5, les modèles externes, le multi-tenant et Usage relèvent de Technology Preview. Les SLA et coûts doivent être vérifiés contractuellement.

- https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index
- https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/index.html
- https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/release_notes/index
- https://docs.redhat.com/ja/documentation/red_hat_openshift_ai_self-managed/3.5/html/3.6_early_access_release_notes/release-notes-3-6-ea_release-notes-3-6-ea
- https://docs.litellm.ai/docs/simple_proxy/
- https://docs.litellm.ai/docs/proxy/virtual_keys
- https://github.com/rh-aiservices-bu/litemaas
