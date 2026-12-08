# Atelier MaaS RHOAI — Sopra Steria

**Présenter en une heure, depuis OpenShift AI et OpenShift, sans terminal.** Le conducteur explique à chaque étape **où cliquer, quoi montrer et quoi dire**. Les modèles et les ressources sont déjà créés dans l'environnement de répétition.

**Environnement actif : sandbox182, installé et validé le 8 décembre 2026.** Deux modèles fonctionnels, quotas et révocation testés, **870 tokens / 11 requêtes** confirmés dans Loki. La relance complète conserve **62 objets sans différence** ; **17 contrôles cluster** et **29 tests locaux** réussissent. [Accès, résultats et procédure de relance](docs/deploiement-sandbox182.md).

## Commencer ici

1. [Se connecter et retrouver ses accès](docs/connexion-et-acces.md) : fiche privée de mots de passe, session admin, fenêtre data scientist et compte témoin.
2. [Suivre le conducteur de 60 minutes](docs/conducteur-demo-sandbox182.md) : les deux modèles, les YAML, les droits, les clés et l'observabilité.
3. [Retrouver chaque YAML dans OpenShift](docs/ressources-console-openshift.md) : projet, type, nom, lien direct, champs à montrer et phrase d'explication.
4. [Présenter l'observabilité](docs/observability.md) : vue personnelle, vue admin, filtres, journaux et conduite à tenir si les compteurs sont vides.
5. [Montrer les résultats déjà obtenus](docs/preuves-a-montrer.md) : inférences, 429, révocation et captures datées.

## Les deux consoles

- [OpenShift AI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com) : modèles, gouvernance, clés API et consommation.
- [Console OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com) : ressources créées, YAML, états et logs de pods.

Ces adresses correspondent à **sandbox182** et dépendent de sa durée de vie. Les captures historiques restent celles de sandbox203 ; les preuves API du 8 décembre concernent la nouvelle sandbox.

## Quel compte utiliser ?

**admin** présente la plateforme, les modèles et la gouvernance. **sopra-demo-user** joue le data scientist non administrateur. **sopra-no-access** montre le cas sans abonnement.

Les mots de passe ne sont **pas sur GitHub**. Sur le poste de préparation, une fiche locale **ACCES-PRIVES.md**, rangée sous `.state/`, est accessible dans le gestionnaire de fichiers. Le [guide de connexion](docs/connexion-et-acces.md) donne le chemin et les étapes, sans commande. Pour un autre poste, demander les accès au responsable de l'environnement par un canal privé.

Passer en data scientist consiste à **changer de compte**, pas à changer l'affichage du compte admin. Le guide utilise une fenêtre normale pour l'admin et une fenêtre privée pour le consommateur.

## Ce qui se passe en direct, et ce qui est une preuve

La séance montre en direct les écrans, les objets YAML existants, le catalogue filtré et la gestion des clés. À la demande du présentateur, elle reste dans les deux consoles : **les appels d'inférence et leurs rejets sont présentés à partir des résultats de la répétition**. Aucun terminal ni client HTTP n'est nécessaire pour suivre ce conducteur. Créer une clé ne déclenche pas de consommation de tokens.

La répétition a validé deux inférences réelles en 200, une séquence 200 → 429 → 200, le rejet d'une clé révoquée puis l'acceptation de sa remplaçante. Elle a aussi vérifié la réapplication de 61 objets sans différence et 6 tests de garde-fous. [Rapport détaillé](docs/validation-report.md).

Le 1 décembre, le kit a été corrigé pour afficher **Sopra — vLLM CPU** dans la console, grâce à une configuration locale du modèle. La correction a été vérifiée dans l'UI et réappliquée sans différence, sans redémarrage du pod. Le conducteur contient la nouvelle capture.

Le 2 décembre, une préparation avec de vrais appels a alimenté les dashboards : **1 030 tokens, 12 requêtes, 2 refus par quota**. Voir [les captures récentes et la procédure pour actualiser les compteurs avant une séance](docs/observability.md#9-préparer-des-chiffres-récents-avant-la-séance). Les fenêtres de temps glissantes ne conservent pas indéfiniment ces chiffres à l'écran.

## Pour les équipes qui veulent réinstaller ou adapter

Le présentateur n'a pas à exécuter ces opérations pendant la séance.

- **Nouvelle sandbox :** le kit suppose RHOAI/serving déjà prêts et un backend KServe existant. Il n'est pas un installateur complet sur OpenShift vierge. Lire [les conditions pour rejouer sur un autre cluster](docs/nouvelle-sandbox.md).
- **Environnement Sopra Steria :** utiliser [la fiche de prérequis et les informations à renseigner](docs/prerequis-sopra-steria.md), avant d'adapter le scénario à leur version, leur identité et leur infrastructure.
- [Installation et maintenance par l'équipe plateforme](docs/installation-technique.md) : prérequis, scripts idempotents, export et nettoyage ciblé.
- [YAML expliqués en détail](docs/yaml-explained.md) et [manifestes](manifests/README.md).
- [Paramètres génériques](config/demo.yaml), [configuration sandbox182](config/sandbox182.yaml) et [versions testées le 8 décembre](config/versions-tested-sandbox182.json).
- [Limites et points à confirmer avec le support](docs/known-limitations.md).

**Relances sur une nouvelle sandbox :** la configuration peut être fournie par `DEMO_CONFIG`, avec un journal distinct par UID de cluster. Le stockage est découvert puis conservé, le compte témoin est configurable et un groupe IAM existant peut être référencé sans modifier ses membres. `setup.sh --check` contrôle les prérequis ; `setup.sh --apply` contrôle puis installe, et peut être relancé avec les mêmes paramètres. La préparation des compteurs est séparée et mémorisée par nom de séance. [Commandes et conditions de conservation de l'état](docs/installation-technique.md#installer-puis-rejouer).

**Historique du 2 décembre : 62 objets inchangés après réapplication des sept phases, 17 contrôles cluster réussis et 24 tests locaux réussis sur sandbox203.** La seconde installation a depuis été validée sur sandbox182, le 8 décembre, avec les adaptations décrites dans [son rapport](docs/deploiement-sandbox182.md). [Résultats historiques](docs/validation-report.md#relance-et-portabilité--2-décembre-2026).

Pour récupérer les fichiers sans Git ni terminal, utiliser le bouton vert **Code → Download ZIP** de GitHub, puis extraire l'archive. Les identifiants privés et les sauvegardes `.state/` ne font pas partie du téléchargement.

## Périmètre de validation

Testé le **30 novembre sur sandbox203, puis le 8 décembre 2026 sur sandbox182, avec RHOAI 3.5.4 / OpenShift 4.20.46**. Le client a décrit `dps-demo` en 3.5.0. La connexion testée utilise OpenShift OAuth / Keycloak ; Azure AD n'a pas été validé ici. La démo couvre un tenant et le filtrage entre utilisateurs, pas une isolation complète de deux tenants.

Les exemples sont adaptés et testés dans ce laboratoire, sans certification du support Red Hat. Les cases 04541689 et 04541847 restent à rapprocher des réponses support pour confirmer les correctifs de mémoire et de hostname. [Sources des adaptations](THIRD_PARTY.md).

Les anciens audits de sandbox674 sont conservés dans `docs/history/` pour traçabilité et ne décrivent pas le scénario actuel. Les secrets, kubeconfigs et identifiants restent exclus de Git et des archives.
