# Montrer la consommation et diagnostiquer une limitation

## Consommateur

**Observe & monitor → Dashboard → Usage (logs)**. Choisir une plage couvrant les appels, puis **Refresh**. Les filtres sont Subscription, Model et View by. Lire Total tokens, Total requests, Total rate limited et Success rate.

La répétition a montré **367 tokens, 11 requêtes et 1 limitation** pour `sopra-demo-user`. Le témoin `sopra-no-access` a vu zéro token et zéro requête sur la même plage. Les captures sont des instantanés : les totaux changent avec les appels suivants et la fenêtre choisie.

![Consommation personnelle](screenshots/08-consommation-utilisateur.jpg)

**Gen AI studio → API keys → Subscriptions** montre les modèles et les limites configurées. L'UI testée n'affiche pas un solde garanti de tokens restants dans la minute courante. Le total historique n'est donc pas à soustraire du quota de 256 tokens pour calculer ce solde.

## Administrateur

**Observe & monitor → Dashboard → All usage (logs)**. Choisir **Last 6 hours** pour la répétition et filtrer par **User**, **Subscription**, **Model**. La capture montre 413 tokens, 13 requêtes, 1 limitation et 1 utilisateur actif, après les tests de rotation. Les erreurs de préparation expliquent un taux de succès inférieur à 100 %.

L'onglet **Usage (logs)** reste personnel même pour un admin ; **All usage (logs)** fournit la vue globale. Un autre onglet **Usage** existe pour les métriques. Les preuves de ce kit portent sur les vues de logs et les appels réellement exécutés.

![Vue administrateur](screenshots/15-consommation-admin.jpg)

## Quota en action

Lancer le test borné du README : au maximum 20 appels, arrêt à la première réponse différente de 200, puis attente de 65 secondes après un 429 et nouvel appel. Avec `256 tokens / 1m`, nous avons obtenu cinq appels 200 supplémentaires, puis **429**, puis **200** après renouvellement de fenêtre. Un appel avait déjà consommé des tokens auparavant. Ne pas présenter le nombre de requêtes comme une limite fixe : la limite porte sur les tokens.

Le comptage peut autoriser la requête qui fait dépasser le budget avant de bloquer la suivante. Aucun en-tête `Retry-After` ou `RateLimit-*` n'a été reçu pendant ce test. La preuve conservée est [rate-limit.json](results/rate-limit.json).

## Chaîne de traitement et commandes de lecture

La gateway reçoit la requête ; Kuadrant/Authorino traite l'accès ; Limitador applique les compteurs. Les logs structurés d'usage sont collectés par OpenTelemetry, conservés dans Loki et affichés avec le filtrage de l'identité. Les logs d'usage ne sont pas les logs de démarrage du serveur vLLM.

```bash
oc get maassubscription sopra-demo-standard -n models-as-a-service -o yaml
oc get tokenratelimitpolicy -n sopra-maas-models
oc get tokenratelimitpolicy maas-trlp-sopra-qwen-05b -n sopra-maas-models -o yaml
oc get kuadrant,limitador,authorino -n kuadrant-system
oc get maastenantconfig default-tenant -n models-as-a-service -o yaml
oc get configs.maas.opendatahub.io default -o yaml
oc get opentelemetrycollector,persesdashboard,lokistack -n redhat-ods-monitoring
oc get pods -n redhat-ods-monitoring
```

Pour un diagnostic ciblé, prendre le nom exact du pod dans la dernière commande puis `oc logs -n redhat-ods-monitoring <pod-du-collecteur> --tail=80`. Ces logs montrent l'état de collecte/export, pas nécessairement chaque événement d'inférence. Pour la consommation attribuée, utiliser le dashboard Loki. Ne pas afficher un Secret ou un en-tête d'authentification pendant une projection.

Si un compteur reste vide : vérifier la plage horaire et l'identité, le succès de l'appel, les conditions Ready, l'activation de `usageLogging`, les collecteurs et le stockage Loki. Une réponse 429 est une preuve d'application de limite ; un graphe vide ne prouve pas son absence.

Les options de télémétrie et d'attribution sont documentées dans le [guide officiel, section observability](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service). Le laboratoire utilise un stockage local MinIO et une seule réplique de métriques ; il ne valide ni haute disponibilité ni conservation comptable à long terme.
