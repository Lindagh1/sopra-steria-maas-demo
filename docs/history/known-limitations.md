> Archive sandbox674 — ne décrit pas la démo actuelle. Voir [le rapport sandbox203](../validation-report.md).

# Versions, bugs et limites

Sandbox observée : RHOAI **3.5.4**, RHCL **1.4.4**, OpenShift **4.20.46**. Version client communiquée : RHOAI **3.5.0**. Aucun cluster 3.5.0 n'a été testé ici.

## Documentation produit officielle

Les release notes indiquent des mises à jour de sécurité en 3.5.1 (septembre 2026), 3.5.2 (octobre), 3.5.3 et 3.5.4 (novembre). Leur résumé ne suffit pas à attribuer un correctif MaaS précis à une version corrective. Il faut l'erratum ou le Jira associé. [Resolved issues](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/resolved-issues_relnotes).

RHOAIENG-65143, découverte d'un hostname personnalisé par le BFF MaaS, figure dans les problèmes résolus en **3.5 GA**. Ce n'est pas une preuve que le problème ClusterIP + Route sans LoadBalancer est corrigé en 3.5.4. La sandbox retourne HTTP 200 sur /maas-api/v1/tenants, avec un LB AWS et des hostnames explicites : topologie différente.

Les known issues documentent un OOM du MCP Lifecycle Operator et des problèmes de rate limiting/mémoire avec RHCL 1.4.0/1.4.1 pour les batch gateways. Ne pas généraliser ces descriptions à toute installation RHCL 1.4.4. [Known issues](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/known-issues_relnotes).

## Guide compagnon : pistes distinctes d'un correctif produit confirmé

Le guide décrit RHOAIENG-89775 pour la découverte du hostname sans LB, et RHOAIENG-88898 pour la mémoire du payload-processing. Pour ce dernier, il mentionne une cible 3.5.1 : une cible n'est pas une confirmation de livraison. Ses contournements ne sont pas appliqués ici. [Guide de troubleshooting](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/10-post-upgrade-troubleshooting.html).

Le guide propose de désactiver MCP Lifecycle Operator comme contournement d'OOM, alors que les known issues produit consultées annoncent l'absence de workaround connu. Ne pas présenter cette manipulation comme une correction produit officiellement validée.

## Constats mémoire sur la sandbox

- Gateway MaaS : limite 2Gi, zéro redémarrage observé.
- payload-processing : limite 512Mi, zéro redémarrage observé.
- payload-pre-processing : limite 256Mi, zéro redémarrage observé.
- MCP Lifecycle Operator : Removed selon l'état DSC ; ce n'est pas une reproduction de son problème mémoire.

Aucun OOM de ces pods n'a été constaté dans leur état courant. Ce résultat ne garantit ni la tenue en charge ni l'absence d'incident antérieur. L'audit n'a pas modifié leurs ressources.

## Technology Preview et parcours natif

Le support vLLM dans MaaS et les modèles externes sont présentés en Technology Preview dans la documentation 3.5. Le parcours vLLM récent utilise une configuration LLMInferenceService ; il ne rend pas automatiquement compatible le kind InferenceService existant avec MaaSModelRef. Le CRD réel, limité à LLMInferenceService et ExternalModel, prime sur toute hypothèse. [Fonctionnalités Technology Preview](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/technology-preview-features_relnotes), [guide produit MaaS](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index).

Le drapeau vLLMDeploymentOnMaaS n'est pas renseigné dans la configuration dashboard observée. Il ne sera pas activé globalement sans un besoin validé. Aucune affirmation de roadmap n'est faite ; toute promesse future nécessite une confirmation Product Management.

## Cases et critères encore ouverts

Les cases 04541689 et 04541847 sont privées. Leur contenu, leurs diagnostics et leurs correctifs ne sont pas connus. Fournir uniquement les extraits techniques communicables, les symptômes, versions et Jira associés pour établir une correspondance fiable.

Non testés : vrai login non-administrateur dans le dashboard, message exact sans subscription, création de clé, génération réelle pendant cet audit, 429 contrôlé, headers de quota, attente de reset, révocation et rotation. La simulation existante ne peut pas valider l'inférence IA. Les métriques historiques ne remplacent pas les tests du scénario.
