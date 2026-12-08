# Installation et maintenance — équipe plateforme

Cette annexe utilise des commandes et s’adresse à l’équipe qui prépare le cluster. Le présentateur suit [le conducteur sans terminal](conducteur-demo-sandbox182.md).

**Avant une réinstallation :** lire [Nouvelle sandbox](nouvelle-sandbox.md). Pour le cluster client, remplir [la fiche de prérequis Sopra Steria](prerequis-sopra-steria.md). Le kit suppose RHOAI, le serving et le backend externe déjà présents ; il ne les installe pas sur un cluster vierge. L'installation et la relance sur [sandbox182 ont été validées le 8 décembre](deploiement-sandbox182.md).

Kit de démonstration de 60 minutes, avec un vrai modèle natif CPU et un modèle KServe existant publié comme modèle externe. Testé le **30 novembre 2026 sur RHOAI 3.5.4 / OpenShift 4.20.46**. Les procédures couvrent les objectifs 1 et 3 : architecture et gouvernance, puis parcours complet d'un consommateur non administrateur.

**Commencer par [le conducteur pas à pas](conducteur-demo-sandbox182.md)** : qui se connecte, où cliquer, quoi saisir, quoi dire et quelle preuve montrer. Consulter aussi [les YAML expliqués](yaml-explained.md), [les résultats de répétition](validation-report.md) et [les limites constatées](known-limitations.md).

## Ce que contient le kit

- `scripts/setup.sh` : installation par phases, relançable, sans régénérer les secrets existants.
- `scripts/preflight.py` : contrôles bloquants en lecture seule, appelés par `setup.sh --check` et avant `--apply`.
- `scripts/demo.py` : une phase à la fois ; plan par défaut, mutation seulement avec `--apply`.
- `scripts/identity.py` : comptes de démonstration dans le Keycloak de cette sandbox uniquement ; facultatif pour un autre IdP.
- `scripts/client.py` : vrais appels OpenAI avec **curl**, depuis un poste utilisateur sans `oc` ni droits administrateur ; test de quota borné.
- `scripts/prepare_usage.py` : préparation bornée des compteurs, mémorisée par nom de séance et UID de cluster pour éviter un renvoi automatique.
- `scripts/lifecycle.py` : vérification, export YAML sans Secrets, remise à zéro des accès ou suppression ciblée des ressources de démonstration.
- `scripts/check_idempotence.py` : répétition des sept phases et comparaison des UID, générations, spécifications et empreintes de secrets.
- `manifests/` : objets déclaratifs ; `config/demo.yaml` : paramètres ; `config/versions-tested.json` : versions et digests observés.
- `docs/screenshots/` : preuves de navigation, sans valeurs de clés.
- `.state/` : sauvegarde initiale, journal et identifiants privés, **exclus de Git et de l'archive livrée**.

Les modèles sont Qwen2.5-0.5B-Instruct avec de vrais poids et le Llama 3.2 3B déjà présent. Aucun simulateur d'inférence n'est utilisé. Le Llama original est conservé avec sa spécification initiale.

Environnement de répétition : [dashboard RHOAI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com), [console OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com), endpoint MaaS `https://maas.apps.ocp.vlj5h.sandbox182.opentlc.com`. Le kit découvre le domaine ingress pour construire ses Routes sur le cluster cible. Les liens des consoles, les liens YAML et les accès du conducteur doivent être adaptés séparément ; ils ne sont pas réécrits automatiquement.

## Préparer l'environnement

Prérequis : Bash, Python 3.10+, `oc` compatible avec le cluster, `curl`, accès administrateur pour l'installation, registre Red Hat autorisé, accès aux poids Hugging Face, stockage dynamique. La préparation de plateforme se fait **avant** l'heure de démonstration. Prévoir le temps d'installation des opérateurs et du téléchargement des poids.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export KUBECONFIG=/chemin/prive/kubeconfig-demo
export EXPECTED_SERVER=https://api.VOTRE-CLUSTER:6443
oc login --server="$EXPECTED_SERVER"
```

Utiliser le mécanisme de connexion habituel et garder le kubeconfig hors du dépôt. Ne pas copier de token dans le README ou le terminal partagé. Le script exige que le serveur du kubeconfig corresponde exactement à `EXPECTED_SERVER`. Une configuration sans vérification TLS est refusée sauf exception explicite `ALLOW_INSECURE_SANDBOX=1` ; cette exception concerne l'API de la sandbox, les appels HTTPS des modèles continuent à vérifier leurs certificats.

Adapter `config/demo.yaml` **avant la première application**, ou utiliser une copie complète propre à la sandbox avec `export DEMO_CONFIG=/chemin/prive/sandbox-demo.yaml`. Les noms du namespace des modèles, du projet consommateur, du groupe, du consommateur, du témoin (`witness_username`), des deux modèles et du backend KServe sont configurables. `storage_class: auto` sélectionne la classe par défaut ; un nom explicite est également accepté. Ce choix configure Loki et les nouveaux PVC PostgreSQL/MinIO. Les PVC existants conservent leur classe ; le stockage de métriques demande encore une classe par défaut.

Les paramètres sont mémorisés dans `.state/<UID-cluster>/parameters.json` à la première application. Une relance conserve le stockage choisi même si la classe par défaut change. Un changement de noms, de comptes ou de stockage sur le même cluster est refusé et demande une migration explicite ; les quotas restent modifiables. Changer de kubeconfig pour un nouveau cluster crée un état distinct. Conserver `.state/` pour les relances et ne pas le recopier sous l'UID d'un autre cluster.

Le backend attendu utilise un Service `<legacy_name>-predictor`, HTTP sans authentification amont supplémentaire, `/v1/chat/completions` et un identifiant OpenAI égal à `legacy_name`. Vérifier ces points sur votre cluster.

Ce kit instancie **le tenant MaaS par défaut** : `models-as-a-service`, gateway `openshift-ingress/maas-default-gateway`. Ces trois paramètres sont contrôlés et ne sont pas des paramètres multi-tenant génériques. Un second tenant demande sa propre gateway et une adaptation explicite.

## Installer puis rejouer

Sur une installation de laboratoire correspondant aux prérequis :

```bash
./scripts/setup.sh                 # aperçu, aucune mutation du cluster
./scripts/setup.sh --check         # contrôles bloquants en lecture seule
./scripts/setup.sh --apply         # contrôles, installation et vérification
./scripts/setup.sh --apply         # relance avec les mêmes paramètres
python3 scripts/check_idempotence.py --apply  # preuve avant/après sur installation prête
```

Sur une plateforme déjà équipée, **ne pas réinstaller arbitrairement les dépendances partagées**. Vérifier la configuration de la gateway et du tenant avec l'administrateur, puis exécuter les phases `native`, `external` et `governance` utiles. Les scripts refusent d'adopter automatiquement un objet préexistant non géré par le kit. Les namespaces préexistants sont conservés.

Une phase se répète ainsi :

```bash
python scripts/demo.py native
python scripts/demo.py native --apply
python scripts/demo.py external --apply
python scripts/demo.py governance --apply
python scripts/lifecycle.py verify
```

Les mises à jour utilisent l'application côté serveur, sans forcer les conflits. Les patches DSC/DSCI/dashboard ne concernent que les champs nécessaires à MaaS et à son observabilité. Les opérateurs sont épinglés avec approbation manuelle du plan attendu. Si ces versions ont disparu du catalogue, adapter et revalider les versions au lieu d'effectuer une mise à niveau implicite.

Une configuration de cluster peut préciser `operator_csvs`, une association entre le nom de package et un CSV exact. Par exemple, la sandbox182 fournit déjà Authorino 1.4.5 : `operator_csvs: {rhcl-operator: rhcl-operator.v1.4.5}` permet d'utiliser RHCL 1.4.5, disponible dans le canal `stable-1.4`, au lieu du pin historique 1.4.4 incompatible avec ce prérequis. Le choix reste explicite et est mémorisé par cluster ; les pins des autres environnements sont conservés. Le contrôle préalable vérifie la présence du CSV dans le canal, mais la résolution complète des dépendances reste effectuée par OLM pendant l'installation.

Pour la sandbox Keycloak/rhbk :

```bash
python scripts/identity.py
python scripts/identity.py --apply
```

Les comptes `sopra-demo-user` et `sopra-no-access` reçoivent des mots de passe aléatoires stockés dans `.state/<UID-cluster>/keycloak-users.credentials.json`. Une relance les conserve. Pour Azure AD ou un autre IdP, utiliser les comptes et groupes existants ; **ne pas exécuter ce provisionnement Keycloak**. Le test Azure AD n'a pas été réalisé ici.

Avec un groupe d'entreprise existant, renseigner `group` et `manage_group: false` : `native` ne réapplique pas sa liste de membres. Le consommateur doit en être membre, le témoin doit en être exclu ; le contrôle préalable le vérifie. `username` et `witness_username` doivent correspondre aux noms vus par OpenShift. Avec `manage_group: true`, le kit gère un groupe dédié et refuse d'adopter un groupe appartenant à un autre outil. Voir [Accès et identité](prerequis-sopra-steria.md#2-accès-et-identité--responsables-iam-et-plateforme).

## Parcours utilisateur et appels réels

Se connecter avec le compte consommateur. Ouvrir **Gen AI studio → AI asset endpoints**, puis **Gen AI studio → API keys → Create API key**. Sélectionner `sopra-demo-standard`, choisir une date d'expiration et copier la clé dans un fichier privé, par exemple `$HOME/.local/share/maas-demo/user.key`, permissions `0600`. La clé n'est affichée qu'à sa création.

Le script ci-dessous transmet le secret à curl par son entrée standard : il n'apparaît ni dans les arguments du processus ni dans les résultats enregistrés.

```bash
export MAAS_URL=https://maas.apps.VOTRE-CLUSTER
export MAAS_KEY_FILE="$HOME/.local/share/maas-demo/user.key"
python scripts/client.py models --base-url "$MAAS_URL" --key-file "$MAAS_KEY_FILE"
python scripts/client.py chat --base-url "$MAAS_URL" --key-file "$MAAS_KEY_FILE" \
  --model publishers/sopra-maas-models/models/sopra-qwen-05b
python scripts/client.py chat --base-url "$MAAS_URL" --key-file "$MAAS_KEY_FILE" \
  --model sopra-llama-external
python scripts/client.py rate-limit --base-url "$MAAS_URL" --key-file "$MAAS_KEY_FILE" \
  --model publishers/sopra-maas-models/models/sopra-qwen-05b
```

Utiliser les identifiants renvoyés par `models`, particulièrement si les noms ont été personnalisés. Le test de quota envoie au maximum 20 appels, attend 65 secondes après le 429 et effectue un dernier appel. Il est calibré pour `256 tokens / 1m`, avec des réponses courtes. Commencer une nouvelle fenêtre avant la démonstration.

Pour montrer directement la commande curl et le JSON OpenAI, sans mettre la clé dans ses arguments :

```bash
set +x
MAAS_API_KEY="$(cat "$MAAS_KEY_FILE")"
printf 'header = "Authorization: Bearer %s"\n' "$MAAS_API_KEY" |
  curl --config - --silent --show-error --max-time 120 \
    --header 'Content-Type: application/json' \
    --data-binary @examples/chat-native.json \
    --write-out '\nHTTP %{http_code}\n' "$MAAS_URL/v1/chat/completions"
unset MAAS_API_KEY
```

Le fichier [chat-native.json](../examples/chat-native.json) contient `model`, `messages`, `max_tokens` et `stream`. Pour Llama, remplacer seulement `model` par l'identifiant externe du catalogue. Le script `client.py` ajoute les contrôles de permissions du fichier, la collecte des résultats et le test de quota.

Dans l'interface : **Observe & monitor → Dashboard → Usage (logs)** montre les tokens, requêtes et requêtes limitées du consommateur. Les limites configurées se trouvent dans **API keys → Subscriptions**. Un total de consommation n'est pas un solde de quota en temps réel.

Révoquer la clé de test dans son menu `⋮ → Revoke`, retaper son nom, constater le rejet de l'ancien appel, puis créer une nouvelle clé. L'installation ne crée ni ne révoque automatiquement les clés des utilisateurs.

## Préparer les compteurs une fois par séance

Depuis le poste de préparation avec `KUBECONFIG`, `EXPECTED_SERVER`, la configuration du cluster et la clé MaaS du consommateur :

```bash
python3 scripts/prepare_usage.py --session atelier-20261202 --key-file "$MAAS_KEY_FILE"
python3 scripts/prepare_usage.py --session atelier-20261202 --key-file "$MAAS_KEY_FILE" --apply
```

La première commande affiche le plan. La seconde envoie une série réelle sur les deux modèles, au maximum **9 appels par modèle**, avec une attente de 65 secondes après le quota. Elle exige le quota du kit **256 tokens / 1m** et vérifie une séquence **200 → 429 → 200** pour chacun. Commencer sans trafic concurrent, après la fin de la fenêtre de quota précédente. Les totaux dépendent des réponses réellement reçues ; le script ne garantit pas les chiffres des anciennes captures.

Les résultats sont privés dans `.state/<UID>/usage-sessions/<séance>.json`. Une relance avec le même nom retourne `UNCHANGED` sans appel HTTP si la séance est complète. Une séance interrompue ou en échec bloque le renvoi automatique, car un appel peut avoir été traité sans que sa réponse ait été enregistrée. Examiner son résultat avant de décider d'une nouvelle série. Une préparation simultanée du même nom est refusée.

Pour une **nouvelle séance voulue**, choisir un nouveau nom. La protection dépend de la conservation de ce dossier local sur le poste de préparation ; elle n'est pas un registre partagé entre plusieurs postes. Supprimer l'état annule cette mémoire. L'installation et son contrôle d'idempotence n'appellent jamais ce script.

Actualiser ensuite **Usage (logs)** comme consommateur et **All usage (logs)** comme admin, période **Last 6 hours**, filtres **All**. Révoquer dans l'UI une clé créée uniquement pour cette préparation après les vérifications.

## Remettre la démonstration à zéro

Pour rejouer l'attribution administrateur depuis l'état sans abonnement :

```bash
python scripts/lifecycle.py reset-access          # aperçu + validation serveur
python scripts/lifecycle.py reset-access --apply  # retire les 2 objets de gouvernance du kit
python scripts/demo.py governance --apply         # rétablit les accès
```

Si l'abonnement a été **recréé par le formulaire RHOAI après le reset**, lancer `python scripts/lifecycle.py adopt-governance --apply` avant la prochaine relance YAML. Cette commande accepte uniquement les deux noms déjà créés par le kit, avec exactement les modèles, bénéficiaires et limites attendus ; elle ajoute leur label de gestion sans modifier les droits. Toute différence arrête l'opération.

Révoquer les anciennes clés de répétition depuis leur propriétaire avant une nouvelle séance. Pour retirer les modèles et les droits dédiés en conservant la plateforme :

```bash
python scripts/lifecycle.py remove-demo
python scripts/lifecycle.py remove-demo --apply
```

Cette suppression vérifie le journal et le label de propriété ; elle ne supprime ni le Llama original, ni les namespaces, ni le stockage partagé, ni les comptes SSO, ni les opérateurs. **Ce n'est pas une restauration intégrale du cluster.** La sauvegarde `.state/<UID>/baseline.json` et le journal permettent de préparer une restauration de plateforme séparée, avec examen des changements intervenus depuis l'installation. Ne pas supprimer globalement un opérateur partagé pour simplement rejouer l'atelier.

```bash
python scripts/lifecycle.py export                # .rendered/, aucun Secret
python scripts/check_idempotence.py --apply       # installation déjà prête
python -m unittest discover -s tests
```

L'export est une photographie nettoyée du cluster de test ; les templates et scripts sont le point d'entrée portable. Conserver le journal privé si l'on veut bénéficier des contrôles de retour arrière. Ne pas lancer plusieurs installations simultanément sur le même cluster.

## Statut et provenance

Les templates sont **adaptés et testés sur la sandbox**, avec sources dans [THIRD_PARTY.md](../THIRD_PARTY.md). Ils ne portent aucune certification ou validation du support Red Hat. Le raccordement HTTPS du modèle externe et le runtime CPU sont des adaptations de cet atelier. Les cases 04541689 et 04541847 doivent être complétées par leurs réponses support avant d'annoncer un correctif particulier.

L'environnement client `dps-demo` est annoncé en 3.5.0 ; ce dépôt a été testé en 3.5.4. Le dossier `docs/history/` garde les audits de l'ancienne tentative sur sandbox674, restaurée : **ce dossier ne constitue pas une validation de la démonstration actuelle**.
