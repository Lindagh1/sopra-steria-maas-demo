# Comparer les solutions avec le même trafic

[Accueil](../README.md) · [Installation](INSTALLATION.md) · [Diagnostic](USAGE.md)

## 45–47 min • Comment les trois solutions gèrent-elles les accès ?

Demande quels fournisseurs sont obligatoires et quelle API l’application utilise. Pour chacun, tester appels simples, streaming, erreurs et remontée des tokens. Ne pas confondre prise en charge d’un format et couverture de toutes ses options.

| Critère | RHOAI MaaS 3.5 | LiteLLM Proxy | LiteMaaS + Proxy |
| --- | --- | --- | --- |
| Routage | llm-d et API externes en TP, dont Bedrock | Adaptateurs OpenAI, Anthropic et Bedrock | Routage du proxy, catalogue du portail |
| Clés | Par souscription, expiration et révocation | Clés virtuelles par modèle ou équipe, durée et rotation | Clés multi-modèles en libre-service, rotation à vérifier |
| Identité | OpenShift OAuth, OIDC à configurer | SSO admin ou clés API selon usage et édition | OIDC via Keycloak documenté, Entra à tester |

**À dire**   « LiteLLM Proxy assure le routage. LiteMaaS ajoute un portail au-dessus du proxy. Pour isoler la valeur du portail, il faut lui faire utiliser les mêmes fournisseurs et les mêmes modèles que le proxy seul. »

## 47–49 min • Comment limiter et attribuer les dépenses ?

Comparer deux clés du même utilisateur et deux utilisateurs du même groupe. Mesurer aussi la remise à zéro, les réponses longues et le streaming. TP signifie Technology Preview.

| Critère | RHOAI MaaS 3.5 | LiteLLM Proxy | LiteMaaS + Proxy |
| --- | --- | --- | --- |
| Limites | Tokens par utilisateur et modèle, fenêtre définie dans l’offre | Tokens ou requêtes/min, budgets par clé ou équipe | Budgets clés, utilisateurs et équipes via le proxy |
| Isolation | AITenant en TP, passerelle dédiée et RBAC | Équipes et projets logiques, réseau à isoler | Droits du portail et du proxy à aligner |
| Mesure | Prometheus et Usage admin en TP, export CSV | Dépenses, journaux et intégrations Prometheus | Vues d’usage et de budget à rapprocher du proxy |

**À dire**   « Un plafond de tokens par minute protège la capacité. Un budget financier limite une dépense sur une période. Une facture demande encore un tarif, des règles d’imputation et des données réconciliées. »

## 49–52 min • Quelles tâches restent à la charge de l’équipe ?

Vérifier les droits RHCL pour l’usage MaaS dans le contrat Red Hat AI. Pour LiteLLM, vérifier les fonctions réservées à Enterprise. Pour LiteMaaS, identifier le propriétaire des correctifs et des migrations. Rejouer un 429 et noter le temps de diagnostic.

| Critère | RHOAI MaaS 3.5 | LiteLLM Proxy | LiteMaaS + Proxy |
| --- | --- | --- | --- |
| Installation | Gateway API, RHCL, PostgreSQL, opérateurs | Proxy, base pour clés et budgets, cache selon HA | Proxy, interface, API et base à maintenir |
| Extensions | CRD, GitOps, API externes | Adaptateurs, callbacks et webhooks | Portail modifiable et extensions du proxy |
| Support | Matrice OCP/RHOAI et contrat. TP hors SLA | Version à figer, support selon contrat | Projet présenté comme preuve de concept |
| Coût | Plateforme, exploitation et inférence | Édition, haute disponibilité et exploitation | Coût du proxy et maintenance du portail |

**À dire**   « Pour chiffrer le coût total, retenons le même trafic et la même disponibilité. Multiplions les heures d’exploitation par le coût chargé et ajoutons licences, infrastructure, stockage, trafic et inférence. Les tarifs contractuels ne sont pas connus ici. »

## 52–55 min • Quel pilote lancer dans votre organisation ?

Choisissez ensemble un critère éliminatoire. Exemple, un modèle externe doit être couvert par un SLA, ou le développeur doit voir sa dépense en autonomie. Nommez un responsable plateforme et un responsable métier pour la recette.

| Champ | Valeur ou résultat |
| --- | --- |
| Plateforme OpenShift | Mesurer le délai entre la demande d’accès et le premier appel autorisé. |
| Fournisseurs multiples | Comparer formats, coûts et refus avec les mêmes identités et les mêmes questions. |
| Portail développeur | Mesurer l’autonomie réelle pour demander l’accès, gérer une clé et suivre le budget. |

**À dire**   « Je commencerais par le parcours natif pour établir une référence sur OpenShift. En parallèle, je testerais votre endpoint existant et un fournisseur externe avec LiteLLM. J’ajouterais LiteMaaS seulement si le portail apporte un gain mesurable aux développeurs. »

## Sources et périmètre

Les fonctions peuvent dépendre de la version et de l’édition. LiteMaaS est présenté par ses auteurs comme une preuve de concept. En 3.5, les modèles externes, le multi-tenant et Usage relèvent de Technology Preview. Les SLA et coûts doivent être vérifiés contractuellement.

- https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index
- https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/index.html
- https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/release_notes/index
- https://docs.redhat.com/ja/documentation/red_hat_openshift_ai_self-managed/3.5/html/3.6_early_access_release_notes/release-notes-3-6-ea_release-notes-3-6-ea
- https://docs.litellm.ai/docs/simple_proxy/
- https://docs.litellm.ai/docs/proxy/virtual_keys
- https://github.com/rh-aiservices-bu/litemaas
