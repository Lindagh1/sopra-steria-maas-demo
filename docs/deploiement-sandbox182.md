# Démo installée sur sandbox182 — 8 décembre 2026

**Installation et relance vérifiées sur cette nouvelle sandbox.** RHOAI 3.5.4 et OpenShift 4.20.46 étaient déjà présents, ainsi que le backend Llama. Le kit a ajouté MaaS, Qwen CPU, la publication externe, les comptes de démonstration et l'observabilité. Il ne s'agit pas d'une installation d'OpenShift/RHOAI sur un cluster vierge.

## Ouvrir la démonstration

- [OpenShift AI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com).
- [Console OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com).
- Endpoint MaaS : `https://maas.apps.ocp.vlj5h.sandbox182.opentlc.com`.
- [Conducteur de 60 minutes adapté à sandbox182](conducteur-demo-sandbox182.md).
- [Liens directs vers les ressources YAML](ressources-console-openshift.md).

Se connecter avec le fournisseur **rhbk / Keycloak**. **admin** prépare et présente la plateforme ; **sopra-demo-user** est le consommateur ; **sopra-no-access** est le témoin sans abonnement. Les trois mots de passe sont dans la fiche locale privée `.state/bda43ef6-c609-4a04-a81f-40811adb2919/ACCES-PRIVES.md`, hors Git. Voir [où retrouver cette fiche](connexion-et-acces.md).

La clé de démonstration **sopra-atelier-20261208** appartient au consommateur et bénéficie de `sopra-demo-standard`. Son fichier privé est dans le même dossier ; elle expire le **15 décembre 2026**, à l'heure indiquée dans la fiche. La clé de validation initiale a été révoquée.

## Ce qui a été vérifié

1. Les deux comptes de démonstration se connectent réellement via OpenShift OAuth. Le consommateur appartient à `sopra-demo-users` ; le témoin en est exclu.
2. Le catalogue API du consommateur contient **deux modèles prêts** : `publishers/sopra-maas-models/models/sopra-qwen-05b` et `sopra-llama-external`. Celui du témoin est vide. Sa demande de clé est refusée en **HTTP 400, `invalid_subscription`**. [Catalogues](results/sandbox182-catalogs-20261208.json) et [contrôles d'accès](results/sandbox182-access-and-rotation-20261208.json).
3. Les deux modèles ont répondu à de vrais appels avec la clé du consommateur. Pour chacun, la séquence **200 → 429 → 200** est obtenue avec **256 tokens / minute** et une attente après le quota. [Réponses de la préparation](results/sandbox182-usage-20261208.json).
4. La préparation produit **10 requêtes**, dont **8 succès et 2 refus par quota**, pour **824 tokens**. Loki retrouve exactement les mêmes totaux pour `sopra-demo-user`. Relancer la préparation avec le même nom de séance retourne `UNCHANGED` sans nouvel appel. [Concordance des réponses et de Loki](results/sandbox182-loki-20261208.json).
5. Après révocation, l'ancienne clé reçoit **403**. Une nouvelle clé permet une inférence Qwen en **200**, pour **46 tokens**. [Preuve de rotation](results/sandbox182-access-and-rotation-20261208.json).
6. Après cette dernière inférence, Loki totalise **870 tokens, 11 requêtes, 2 refus par quota et 1 utilisateur**. [Total final vérifié](results/sandbox182-usage-final-20261208.json).
7. Les **17 contrôles techniques** passent avant et après relance. La spécification du Llama original est conservée ; le consommateur ne peut ni modifier les modèles, ni créer les abonnements, ni lire le Secret du provider. [Contrôles cluster](results/sandbox182-cluster-checks-20261208.json).
8. Les sept phases sont réappliquées : **62 objets comparés, aucune différence** d'UID, génération, contenu, labels ou annotations prises en compte, y compris les empreintes des secrets. Contrôle terminé à **09:41 UTC / 10:41 à Paris**. [Preuve d'idempotence](results/sandbox182-idempotence-20261208.json). Les **29 tests locaux** passent également.

## Retrouver les chiffres dans les dashboards

Dans OpenShift AI : **Observe & monitor → Dashboard**, puis **Usage (logs)** comme consommateur ou **All usage (logs)** comme admin. Choisir **Last 6 hours**, filtres **All**, puis **Refresh**. Les appels du 8 décembre ont été effectués autour de **10:37–10:41 à Paris** ; les fenêtres glissantes ne les afficheront pas indéfiniment.

La présence des événements et leurs totaux ont été vérifiés via l'API Loki. Le rendu des deux dashboards n'a pas été revérifié visuellement sur cette sandbox ; les captures du conducteur sont historiques. Le refus par quota fait partie du scénario et ramène le taux de succès global des 11 appels à environ **81,8 %**.

## Adaptations nécessaires au premier déploiement

**Version RHCL :** la sandbox possède Authorino 1.4.5. RHCL 1.4.4, épinglé pour l'ancien environnement, exige Authorino 1.4.4 et ne pouvait pas être résolu par OLM. La [configuration sandbox182](../config/sandbox182.yaml) sélectionne explicitement **RHCL 1.4.5**, sans modifier les pins des autres environnements ni rétrograder Authorino. Les [versions installées](../config/versions-tested-sandbox182.json) sont enregistrées.

**Ordre des attentes :** `MaaSModelRef/Ready` attend l'association d'une policy et d'un abonnement. Les phases modèles attendent désormais `RuntimeReady`, puis la phase gouvernance attend la publication complète `Ready`. Cela supprime une attente circulaire qui ne se voyait pas lors d'une relance sur une installation déjà prête. Ces deux cas sont couverts par des tests locaux et ont été vérifiés pendant ce déploiement.

## Relancer depuis le poste de préparation

Les paramètres privés de cette installation sont dans `.state/bda43ef6-c609-4a04-a81f-40811adb2919/environment.sh`. Depuis la racine du dépôt :

```bash
source .state/bda43ef6-c609-4a04-a81f-40811adb2919/environment.sh
./scripts/setup.sh --check
./scripts/setup.sh --apply
python3 scripts/check_idempotence.py --apply
```

Pour une autre copie du dépôt, définir un kubeconfig privé pour le bon cluster, `EXPECTED_SERVER` et `DEMO_CONFIG` avec le chemin absolu de [config/sandbox182.yaml](../config/sandbox182.yaml). Conserver le dossier `.state/` de cette installation pour ses relances ; il contient aussi les marqueurs empêchant de rejouer une séance de préparation des compteurs.

La sandbox reste un laboratoire à un nœud. La seconde réplique Alertmanager reste Pending et Loki signale sa réplication unique ; les vérifications de la démo réussissent, mais cette configuration ne valide pas la haute disponibilité. Les tests Azure AD, deux tenants indépendants et RHOAI 3.5.0 restent hors de ce périmètre.
