# Atelier MaaS sur OpenShift AI 3.5

Un développeur appelle un modèle avec une clé révocable. L’administrateur choisit les modèles, fixe les limites et vérifie les usages. L’atelier compare un LLMInferenceService natif et un InferenceService KServe déjà en ligne. Les deux tournent sur CPU.

**Première visite** • [Installation et prérequis](docs/INSTALLATION.md) · [Démonstration pas à pas](docs/DEMO.md) · [Dépannage et observabilité](docs/USAGE.md) · [Comparatif](docs/CHOIX.md)

## Démarrer dans une sandbox dédiée

Depuis ce dossier, avec un contexte oc déjà authentifié, Python 3.10+, PyYAML, Git et les outils du [guide amont](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/quick-start.html) disponibles, vérifier la cible et lancer une seule commande.

```bash
bash run.sh install
```

Recopier l’URL de l’API cible affichée pour éviter une erreur de cluster. Cette commande exécute le script amont avec des droits d’administration et installe des composants persistants. **Jamais en production.** Pour activer la collecte nominative sur un labo autorisé, utiliser `bash run.sh install --capture-user`. Le script refuse les collisions sur les ressources de l’exercice. Le socle amont a son propre cycle de vie.

| Besoin | Commande depuis ce dossier |
|---|---|
| Examiner les YAML applicatifs sans écrire sur le cluster | `bash run.sh plan` |
| Ajouter l’exercice sur un socle MaaS déjà prêt et dédié | `bash run.sh deploy` |
| Contrôler les objets et régénérer le notebook | `bash run.sh verify` |
| Tester le code sans connexion | `python3 -m unittest discover -s tests -v` |

**Ce que le script fait** • Il prépare la plateforme en mode install, reprend le seul LLMInferenceService Qwen du guide, crée quatre projets, trois groupes OpenShift et les droits edit locaux des trois développeurs dans leur projet respectif. Il configure le modèle KServe, le service TLS, les références et cinq couples autorisation/souscription. Il génère `generated/plan.yaml`, `revision.txt` et, après contrôle de la passerelle, `MaaS-user2.ipynb`.

**Ce qui reste à faire** • Fournir les comptes dans l’IdP, valider leur synchronisation, vérifier les opérateurs de télémétrie, créer le Workbench et les Playgrounds dans l’interface et effectuer les appels. Aucune clé utilisateur ni aucun mot de passe n’est généré. La présence de métriques Usage doit être confirmée par des appels. La démonstration a été jouée en 3.5.6. Ce nouvel assemblage a subi des tests hors cluster et reste à qualifier sur une sandbox vierge. Ces exemples de laboratoire ne constituent pas une certification Red Hat.

## Lire les objets

```mermaid
flowchart TD
  Q["Qwen · LLMInferenceService"] --> R["MaaSModelRef du modèle"]
  K["SmolLM2 · InferenceService"] --> S["Service HTTPS"]
  P["ExternalProvider"] --> S
  E["ExternalModel"] --> P
  E --> R
  A["MaaSAuthPolicy"] --> R
  B["MaaSSubscription"] --> R
  U["Groupe"] --> A
  U --> B
```

Chaque modèle a sa propre référence. Les deux règles ciblent la référence par son nom et son namespace. L’autorisation décide qui peut appeler. La souscription détermine les bénéficiaires, modèles et limites. Une clé se rattache à une offre. Le calcul du prix nécessite un tarif et une règle d’imputation.

| Profil | Offre | Résultat à vérifier |
|---|---|---|
| user1 | Aucune | Création de clé indisponible |
| user2 | sopra-standard | Qwen seul, 1 000 tokens/min, puis refus après révocation |
| user3 | sopra-premium | Deux modèles, 5 000 tokens/min par modèle |
| user4 | sopra-limite | Qwen, 100 tokens/min, HTTP 429 puis reprise |
| admin | Deux offres individuelles | 1 000 tokens/min sur chaque modèle |

Les quotas sont par utilisateur. Les groupes partagent un tenant. Cette démonstration ne teste pas l’étanchéité de deux tenants.
