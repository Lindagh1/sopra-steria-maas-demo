> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Préparation proposée après audit

Ces changements ne sont pas appliqués. Ils préservent les déploiements Llama, prédictif et de simulation, ainsi que les abonnements existants.

## Compte utilisateur

Créer ou utiliser un compte Keycloak distinct, par exemple sopra-demo-user, puis réaliser un véritable login RHOAI. Conserver l'IdP existant. Créer le groupe OpenShift sopra-demo-users contenant ce compte, sans lui attribuer d'administration du cluster, de projet ou de MaaS. Un objet Kubernetes User seul ne crée pas de credential Keycloak.

Documenter le parcours sans subscription avant de créer la gouvernance. Le lien Register existe dans Keycloak, mais l'inscription n'a pas été testée.

## Modèle

Option recommandée à étudier : conserver le serveur vLLM existant et le raccorder via ExternalProvider / ExternalModel, puis un MaaSModelRef dédié. Ce serait une inférence réelle via le parcours des modèles externes, pas un nouveau LLMInferenceService natif.

Cette option exige une validation complémentaire : ExternalProvider impose auth et secretRef dans le schéma, alors que Llama n'exige pas de clé actuellement. Il faut vérifier ce cas, le routage et l'accès réseau avant de générer des manifests exécutables. Les deux groupes d'API ExternalModel coexistent ; ne pas retenir l'ancienne API seulement parce qu'elle existe.

Si le parcours natif LLMInferenceService est indispensable, l'alternative est un petit LLM réel dans un namespace dédié, après vérification de capacité et accord sur le nouveau workload. Conserver le Llama GPU et le simulateur existants.

Secours : répéter uniquement les mécanismes de gouvernance sur maas-demo/demo-llm, en le présentant comme simulateur. Cela ne satisfait pas l'inférence réelle.

## Gouvernance dédiée, une fois le modèle choisi

- Namespace : models-as-a-service.
- Policy : sopra-demo-access ; groupe sopra-demo-users.
- Subscription : sopra-demo-standard ; même groupe et même MaaSModelRef.
- Quota de départ proposé : 256 tokens/1m, à ajuster après mesure d'un prompt et d'une réponse courte. Succès et 429 non encore garantis.
- Priorité proposée : 5, distincte de 1 et 10. Le groupe isolé évite le chevauchement ; sélectionner explicitement cet abonnement lors de la création de la clé.
- Clé créée par le véritable utilisateur, avec expiration courte et périmètre limité.

Créer les deux ressources séparément dans Settings → MaaS governance. L'option de création automatique d'une policy correspondante ne synchronise pas les modifications ultérieures. [Documentation produit MaaS 3.5](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index).

Le parcours déclaratif réutilisera les noms créés dans l'UI pour éviter les doublons. Le server-side dry-run interviendra après finalisation du modèle. Ne pas modifier les ressources Kuadrant gérées.

## Observabilité

Aucune installation nécessaire pour commencer : les compteurs par modèle et abonnement existent. Utiliser les requêtes vérifiées dans observability.md. Un dashboard de démonstration séparé pourra éviter le filtre user absent ; il ne fournira pas pour autant la consommation individuelle. Le suivi par logs nécessiterait une étude des composants supplémentaires.

## Informations nécessaires pour poursuivre

1. Accès à deux sessions de dashboard, dont un compte utilisateur distinct sans abonnement. Ne pas placer de mots de passe dans le dépôt.
2. Choix du raccordement du Llama existant via ExternalModel, ou d'un nouveau petit LLMInferenceService natif.
3. Pour les cases 04541689 et 04541847 : symptômes, versions et éventuels Jira communicables. Le contenu privé des cases n'est pas accessible dans cet audit.
