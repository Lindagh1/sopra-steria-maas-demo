# Résultats de répétition — 30 novembre 2026

Environnement : sandbox203, RHOAI 3.5.4, OpenShift 4.20.46. Les appels utilisent une clé créée dans la console par **sopra-demo-user**, utilisateur non administrateur. Les captures et JSON sont des preuves de cette répétition, pas des sorties simulées.

**Format de présentation actuel :** le [conducteur](conducteur-demo-sandbox203.md) a été réécrit pour utiliser uniquement OpenShift AI et OpenShift, sans terminal. Il montre les ressources et la gestion des clés dans les consoles ; les appels décrits dans ce rapport restent les résultats de la répétition. Aucun nouvel appel n'est implicite lors de la lecture d'un résultat ou de la création d'une clé.

## Résultats positifs

1. Connexion réelle OpenShift OAuth/Keycloak des deux consommateurs. Le témoin possède la même visibilité du projet mais n'appartient pas au groupe MaaS.
2. Sans abonnement, création de clé bloquée avec demande de contacter un admin. Après attribution, catalogue de deux modèles Ready ; catalogue témoin vide.
3. Abonnement créé via le formulaire admin, avec création automatique de `sopra-demo-standard-policy`. Les deux ressources deviennent Ready/Active.
4. Clé `sopra-atelier-01` créée dans l'UI : subscription, deux modèles, limites et expiration visibles.
5. Inférence native : **HTTP 200**, réponse « Hello! How can I assist you today? », 36 tokens de prompt + 10 de réponse = 46, à 14:18 UTC.
6. Inférence externe Llama : **HTTP 200**, réponse « Hello. », 42 + 3 = 45 tokens, à 14:21 UTC. L'InferenceService d'origine conserve sa spécification initiale.
7. Limitation : cinq réponses 200 supplémentaires, puis **429 à 14:18:59 UTC**, puis **200 à 14:20:05 UTC** après attente. Une consommation avait déjà eu lieu dans la fenêtre.
8. Vue personnelle d'usage : **367 tokens, 11 requêtes, 1 limitation**. Témoin : zéro token et zéro requête. Vue globale admin plus tard : **413 tokens, 13 requêtes, 1 limitation, 1 utilisateur actif**.
9. Révocation via l'UI : ancienne clé **403 à 14:25:23 UTC**. Clé de remplacement `sopra-atelier-02` : **200 à 14:26:02 UTC**.
10. Seize contrôles cluster réussis : modèles, références, gouvernance, tenant, gateway, Loki, conservation du backend et absence de privilèges d'administration/lecture de Secret pour le consommateur.
11. Réapplication des sept phases : **61 objets comparés, aucune différence** d'UID, génération, spécification, données ou empreinte des Secrets. Le journal initial est conservé.

Le runtime CPU a ensuite été fixé au digest exact de l'image déjà testée : dernier appel **HTTP 200 à 14:47:17 UTC**, puis bilan d'idempotence toujours à **61 objets sans différence**. La relance du provisionnement SSO a retourné **UNCHANGED** pour les deux comptes, sans réinitialiser leurs mots de passe.

## Lire les preuves

- [Catalogue API utilisateur](results/user-models.json), [inférence native](results/native-inference.json), [inférence externe](results/external-inference.json).
- [Séquence de limitation](results/rate-limit.json), [clé révoquée](results/revoked-key.json), [nouvelle clé](results/replacement-key.json).
- [Contrôles cluster](results/cluster-checks.json), [idempotence](results/idempotence.json), [dernier appel après épinglage](results/final-native.json).
- [Guide et captures des écrans](conducteur-demo-sandbox203.md), [observabilité](observability.md).

Les JSON ne contiennent pas les clés. Les réponses volontairement courtes n'incluent pas de données client. Les compteurs des captures ne sont pas synchronisés à la même seconde : d'autres appels ont eu lieu entre les captures.

## Vérifications locales et périmètre

Les **6 tests unitaires réussis** portent sur les garde-fous : arrêt sur mauvais cluster, refus d'adopter des ressources étrangères, rendu des noms, protection du secret dans curl, HTTPS et contrôle strict de l'adoption des objets de gouvernance recréés par l'UI. Validation de syntaxe Python/Bash/YAML, liens documentaires locaux et archive sans credentials.

Le reset et la suppression ciblée ont été vérifiés en **dry-run serveur**. L'installation prête n'a pas été détruite pour tester le nettoyage. L'expiration naturelle, Azure AD, deux tenants indépendants, la haute disponibilité, un cluster sans LB externe et RHOAI 3.5.0 n'ont pas été testés. Voir [les limites](known-limitations.md).

L'idempotence prouvée concerne la réapplication sur cette installation, avec les mêmes paramètres. Un déploiement vierge sur un deuxième cluster n'a pas été exécuté ; ses prérequis, opérateurs disponibles, certificats, stockage et backend doivent être contrôlés avant utilisation.
