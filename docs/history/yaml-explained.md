> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Lire les ressources réellement installées

Les extraits ci-dessous sont des explications de l'état audité, pas des manifests à appliquer. Les CRDs ont été consultées par `oc explain` et `oc get crd`.

## Déployer, publier, autoriser et attribuer un quota

Le workload héberge le runtime et les poids. MaaSModelRef publie une référence à un backend pris en charge. MaaSAuthPolicy autorise des sujets. MaaSSubscription attribue des limites aux modèles pour ses propriétaires. Ces quatre opérations sont distinctes.

Ici le simulateur est un LLMInferenceService ; le véritable Llama est un InferenceService Standard. Un simple changement de kind dans un YAML ne convertit pas l'un en l'autre.

```yaml
# Extrait du MaaSModelRef existant maas-demo/demo-llm
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSModelRef
spec:
  modelRef:
    kind: LLMInferenceService
    name: demo-llm
```

`modelRef.kind` est limité par enum à LLMInferenceService ou ExternalModel. `endpointOverride` existe, mais ne permet pas de contourner cette enum ni de transformer un backend non pris en charge en LLMInferenceService. `tenantRef` est facultatif. L'alias résolu de la simulation est `publishers/maas-demo/models/facebook/opt-125m`.

```yaml
# Extrait de demo-access
spec:
  modelRefs:
    - name: demo-llm
      namespace: maas-demo
  subjects:
    groups:
      - name: demo-team
    users: []
```

Les groupes sont des objets portant un nom ; `subjects.users`, lorsqu'il est renseigné, est une liste de chaînes selon le schéma. Ne pas copier aveuglément la structure des groupes vers les utilisateurs.

```yaml
# Extrait de demo-low-quota
spec:
  modelRefs:
    - name: demo-llm
      namespace: maas-demo
      tokenRateLimits:
        - limit: 50
          window: 1m
  owner:
    groups:
      - name: demo-team
    users: []
  priority: 1
```

Le quota appartient à chaque modelRef de la subscription. Le propriétaire se trouve dans `owner`, et non dans `subjects`. Une autre subscription existante, demo-quota, configure 2000 tokens/1m et priorité 10.

## Réconciliation réellement observée

`maas-gateway-auth` cible la Gateway commune et porte le label managed-by=maas-controller. `maas-trlp-demo-llm` cible la HTTPRoute, contient les limites 50/1m et 2000/1m, et compte par abonnement sélectionné et identité. Les prédicats excluent les chemins se terminant par /v1/models. La route est le propriétaire Kubernetes de cette TokenRateLimitPolicy.

Il ne faut donc pas attendre automatiquement une AuthPolicy distincte portant le nom de chaque MaaSAuthPolicy. Vérifier l'état effectivement réconcilié et ne pas modifier manuellement les objets gérés.

```bash
oc explain maasmodelref.spec --recursive
oc explain maasauthpolicy.spec --recursive
oc explain maassubscription.spec --recursive
oc get maasmodelref demo-llm -n maas-demo -o yaml
oc get maasauthpolicy demo-access -n models-as-a-service -o yaml
oc get maassubscription demo-low-quota -n models-as-a-service -o yaml
oc get authpolicy maas-gateway-auth -n openshift-ingress -o yaml
oc get tokenratelimitpolicy maas-trlp-demo-llm -n maas-demo -o yaml
```

Les futurs manifests réapplicables seront nettoyés de status, UID, resourceVersion, timestamps et managedFields. Les preuves d'audit conservent les conditions nécessaires à la validation et ne sont pas des templates.
