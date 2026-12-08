# Résultats de répétition — 30 novembre 2026

**Rapport historique de sandbox203, complété le 2 décembre.** La nouvelle installation sur sandbox182 et sa relance ont été validées le 8 décembre : voir [le rapport actuel](deploiement-sandbox182.md).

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

## Correction d'affichage — 1 décembre 2026

Le dashboard affichait « Distributed inference with llm-d » pour le modèle CPU qui référençait directement le template global. Le kit crée désormais une `LLMInferenceServiceConfig` locale nommée `sopra-qwen-05b`, et le `LLMInferenceService` la référence dans `baseRefs`. La spécification du modèle n'a changé que sur cette référence ; le Deployment généré a conservé sa spécification, et le pod son UID et son nombre de redémarrages (zéro). Le modèle et le backend original sont restés prêts.

Le formulaire RHOAI a été ouvert et parcouru : méthode **LLM inference service**, profil **Sopra — CPU démo**, champ Accelerator configuration **Sopra — vLLM CPU**. Il a ensuite été fermé par **Cancel → Discard**, sans enregistrer. [Capture du résultat](screenshots/16-configuration-vllm-cpu.png).

La configuration locale et le modèle ont été réappliqués : **2 objets comparés, aucune différence** d'UID, génération, spécification ou annotations. Les 6 tests de garde-fous et les 16 contrôles cluster ont réussi. L'export inclut maintenant 44 objets sans Secret. Ce contrôle ciblé complète le bilan historique des 61 objets ; les sept phases n'ont pas été réappliquées pendant la présentation. Aucune nouvelle inférence n'a été effectuée pour cette correction. [Preuve du contrôle](results/cpu-config-fix.json).

## Relance et portabilité — 2 décembre 2026

Les **sept phases ont été réappliquées sur sandbox203** avec les nouveaux contrôles, puis vérifiées. À **09:53 UTC (10:53 à Paris)**, **62 objets comparés, aucune différence** d'UID, génération, contenu, labels ou annotations prises en compte. Les contenus comprennent les spécifications, données, droits et empreintes des secrets ; les valeurs des secrets ne sont pas exportées. L'annotation technique `kubectl.kubernetes.io/last-applied-configuration` est exclue. [Résultat daté](results/idempotence-20261202.json).

Les **17 contrôles cluster** ont réussi avant et après : les deux modèles et leurs publications, gouvernance, tenant, gateway, Loki, monitoring RHOAI, backend original et droits du consommateur. Le contrôle de monitoring `DSCI/MonitoringStackAvailable` complète les 16 contrôles historiques. La configuration locale du runtime ajoutée le 1 décembre explique le passage de 61 à 62 objets. [Vérifications finales](results/cluster-checks-20261202.json).

Les **24 tests locaux** ont réussi avec `python3 -m unittest discover -s tests`. Ils couvrent les garde-fous existants, la séparation des paramètres de deux clusters simulés, le refus d'un changement de noms sur le même cluster, la conservation du stockage, le groupe IAM en lecture seule, le compte témoin configurable, les collisions avant installation et les appels de préparation bornés. Les tests de séance vérifient l'absence de renvoi après succès ou interruption et le refus d'une préparation concurrente du même nom.

Le mode plan de `prepare_usage.py` a également retrouvé l'URL de cette sandbox sans envoyer d'appel HTTP. **Son mode d'envoi a été testé avec des réponses de test, pas avec une nouvelle série réelle pendant cette vérification.** Les chiffres d'observabilité présentés plus bas proviennent des appels réels effectués plus tôt le même jour. Le contrôle d'idempotence n'a pas généré de consommation.

La configuration par environnement, le stockage automatique puis mémorisé et les comptes personnalisables rendent le kit réutilisable dans le périmètre documenté. **Au 2 décembre, une installation complète suivie d'une relance sur une seconde sandbox réelle n'avait pas été exécutée.** Cette validation a depuis été [réalisée le 8 décembre](deploiement-sandbox182.md). Les prérequis RHOAI/serving/backend restent ceux de [Nouvelle sandbox](nouvelle-sandbox.md).

## Lire les preuves

**Actualisation du 2 décembre 2026 :** 12 nouveaux appels de Chat Completions ont été envoyés à travers MaaS avec `sopra-demo-user`, entre 09:22 et 09:24 UTC. Dix ont réussi et deux ont reçu 429. Les réponses et le détail du dashboard totalisent **1 030 tokens** : 500 pour Qwen, 530 pour Llama. Les appels ont de nouveau réussi après la fenêtre de quota. La vue personnelle affiche **1K**, **12**, **2**, **83,3 %**, avec une courbe pour les deux modèles. [Preuve de cette préparation](results/observability-20261202.json) et [captures/commentaire](observability.md#9-préparer-des-chiffres-récents-avant-la-séance). La clé temporaire de préparation a été révoquée ensuite ; son accès au catalogue a été refusé en HTTP 403. Les compteurs de cette série sont distincts de ceux du 30 novembre ci-dessus.

La vue admin **All usage (logs)** a confirmé les mêmes totaux de la série du 2 décembre et **1 utilisateur actif**, avec une période couvrant les appels. La vue personnelle de l'admin n'est pas la vue globale.

- [Catalogue API utilisateur](results/user-models.json), [inférence native](results/native-inference.json), [inférence externe](results/external-inference.json).
- [Séquence de limitation](results/rate-limit.json), [clé révoquée](results/revoked-key.json), [nouvelle clé](results/replacement-key.json).
- [Contrôles cluster](results/cluster-checks.json), [idempotence](results/idempotence.json), [dernier appel après épinglage](results/final-native.json).
- [Guide et captures des écrans](conducteur-demo-sandbox203.md), [observabilité](observability.md).

Les JSON ne contiennent pas les clés. Les réponses volontairement courtes n'incluent pas de données client. Les compteurs des captures ne sont pas synchronisés à la même seconde : d'autres appels ont eu lieu entre les captures.

## Vérifications locales et périmètre

Les **6 tests unitaires initiaux du 30 novembre** portaient sur les garde-fous : arrêt sur mauvais cluster, refus d'adopter des ressources étrangères, rendu des noms, protection du secret dans curl, HTTPS et contrôle strict de l'adoption des objets de gouvernance recréés par l'UI. Validation de syntaxe Python/Bash/YAML, liens documentaires locaux et archive sans credentials. La suite comprend désormais les **24 tests réussis** décrits dans la section du 2 décembre.

Le reset et la suppression ciblée ont été vérifiés en **dry-run serveur**. L'installation prête n'a pas été détruite pour tester le nettoyage. L'expiration naturelle, Azure AD, deux tenants indépendants, la haute disponibilité, un cluster sans LB externe et RHOAI 3.5.0 n'ont pas été testés. Voir [les limites](known-limitations.md).

L'idempotence prouvée dans ce rapport historique concerne la réapplication sur sandbox203, avec les mêmes paramètres. La seconde installation sur sandbox182 est documentée séparément dans [le rapport du 8 décembre](deploiement-sandbox182.md) ; les prérequis, opérateurs disponibles, certificats, stockage et backend doivent être contrôlés avant chaque nouvelle installation.
