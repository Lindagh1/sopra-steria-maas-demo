# Observabilité — où cliquer, quoi lire et quoi dire

Cette fiche ne nécessite **aucun terminal**. Garder la fenêtre privée du data scientist et la fenêtre normale de l'admin distinctes. La présentation montre les écrans et les résultats de la répétition ; elle n'envoie pas de nouvelle requête d'inférence.

**Sandbox active, 8 décembre :** les appels réels de `sopra-demo-user` totalisent **870 tokens, 11 requêtes et 2 refus par quota** dans Loki. Voir [le rapport sandbox182](deploiement-sandbox182.md). Ces chiffres ont été contrôlés par API ; le rendu du dashboard n'a pas été revérifié visuellement sur cette sandbox. Les captures ci-dessous restent celles des répétitions de sandbox203.

**Pour avoir des chiffres récents :** l'équipe de préparation doit effectuer de vrais appels avant la séance. Suivre [la préparation des compteurs](#9-préparer-des-chiffres-récents-avant-la-séance). Une fenêtre « Last 6 hours » ne conserve pas les appels des répétitions précédentes.

## 1. Le data scientist voit sa propre consommation

**Compte : sopra-demo-user. Console : OpenShift AI.**

**Où cliquer**

1. Vérifier `sopra-demo-user` dans le menu en haut à droite.
2. Dans le menu de gauche, **Observe & monitor → Dashboard**.
3. Cliquer l'onglet **Usage (logs)**.
4. En haut, ouvrir **Time period** et choisir **Last 6 hours** si les appels à montrer ont été effectués dans les six dernières heures. Cliquer **Refresh**.
5. Commencer avec **Subscription = All** et **Model = All**, pour éviter un filtre trop étroit.
6. Laisser **View by = By model**. Ouvrir ensuite Subscription pour sélectionner **sopra-demo-standard**, ou Model pour isoler un modèle, si ces valeurs sont présentes dans la période.

**Quoi montrer et comment l'expliquer**

- **Total tokens** : la consommation en tokens pendant la période affichée. Dire : « Les tokens sont l'unité de texte traitée par le modèle ; ce compteur n'est pas un prix. »
- **Total requests** : le nombre de requêtes observées. Dire : « Une clé créée dans l'interface n'est pas une requête d'inférence. »
- **Total rate limited** : les requêtes qui ont rencontré la limite. Dire : « Ce compteur montre les refus liés au quota. »
- **Success rate** : la part de requêtes réussies. Dire : « Les erreurs et les refus de la répétition peuvent réduire ce pourcentage. »
- Plus bas, **Token consumption** : faire défiler pour montrer l'évolution sur la période, si des données sont disponibles.

**Résultat de la répétition :** 367 tokens, 11 requêtes, 1 limitation et 72,7 % de succès dans cette capture.

![Vue du consommateur](screenshots/08-consommation-utilisateur.jpg)

**Phrase complète à dire :** « Je suis connecté comme consommateur. Cette vue me permet de suivre mon usage sur la période choisie et de voir si j'ai rencontré une limite. Je ne consulte pas l'activité de toute l'organisation. »

## 2. Retrouver la limite autorisée

**Même compte, même console.**

1. **Gen AI studio → API keys**.
2. Ouvrir l'onglet **Subscriptions**.
3. Ouvrir **sopra-demo-standard**.
4. Montrer les modèles et **256 tokens / 1 minute** pour chacun.

**Dire :** « Voici la règle de mon abonnement. La consommation historique et la limite sont deux informations différentes. L'interface testée ne fournit pas ici un solde garanti de tokens restants dans la minute courante. »

Ne pas calculer « 256 moins le total de la journée » : ces nombres portent sur des périodes différentes.

## 3. L'admin voit l'ensemble des utilisateurs

**Compte : admin. Console : OpenShift AI, fenêtre normale.**

1. Vérifier l'identité admin en haut à droite.
2. **Observe & monitor → Dashboard**.
3. Ouvrir **All usage (logs)**.
4. Choisir la période appropriée et cliquer **Refresh**.
5. Montrer **User**, **Subscription**, **Model** et **View by**.
6. Dans **User**, sélectionner **sopra-demo-user** si la liste le propose pour cette période. Revenir à **All** pour retrouver le total global.
7. Montrer également **Active users**, présent sur cette vue admin.

**Dire :** « L'admin peut analyser l'activité globale et filtrer un utilisateur ou un abonnement. Il utilise All usage (logs). L'onglet Usage (logs), même visible dans sa session, reste la vue personnelle de l'admin. »

**Résultat enregistré plus tard dans la répétition :** 413 tokens, 13 requêtes, 1 limitation, 1 utilisateur actif. Ce n'est pas un instantané simultané à la capture du consommateur.

![Vue globale admin](screenshots/15-consommation-admin.jpg)

L'onglet **Usage** sans « logs » existe aussi pour les métriques. Les preuves présentées ici proviennent de **Usage (logs)** et **All usage (logs)**. Ne pas changer d'onglet sans annoncer ce changement de source.

## 4. Montrer le 429 sans lancer de commande

Ouvrir la [fiche des preuves](preuves-a-montrer.md#3-la-limite-a-bloqué-puis-laissé-repasser), puis son lien vers le JSON du test. Dans la page, rechercher `429` et montrer le dernier `200`.

**Dire :** « Cette séquence a été obtenue pendant la répétition : des appels réussissent, le budget de tokens est atteint, un appel reçoit 429, puis une nouvelle fenêtre permet de répondre à nouveau. Je montre ici la preuve enregistrée. »

La limite testée est de **256 tokens par minute**. Un dépassement peut précéder le rejet de la requête suivante ; ce n'est pas une garantie de plafond de facturation au token près. Aucun en-tête Retry-After ou RateLimit-* n'a été reçu pendant ce test.

## 5. Montrer la règle appliquée dans OpenShift

**Compte : admin. Console : OpenShift.** Utiliser [la fiche de navigation YAML](ressources-console-openshift.md) pour les liens directs.

1. **Home → Search** ; projet **sopra-maas-models**.
2. Sélectionner le type **TokenRateLimitPolicy**.
3. Cliquer **maas-trlp-sopra-qwen-05b → YAML**.
4. Montrer `spec.targetRef`, puis `status.conditions` : **Accepted = True** et **Enforced = True** lors de la vérification.
5. Revenir à Search, choisir **kuadrant-system**, type **Limitador**, objet **limitador → YAML**. Montrer **Ready = True**.

**Dire :** « La configuration d'abonnement est traduite en une règle Kuadrant. Limitador assure les compteurs qui permettent l'application des limites. Pour changer la limite, nous modifions l'abonnement source ; nous n'éditons pas manuellement la règle générée. »

## 6. Montrer où les journaux d'usage sont collectés

**Toujours admin dans OpenShift.**

1. **Home → Search**, projet **models-as-a-service**, type **MaasTenantConfig**, objet **default-tenant → YAML**.
2. Montrer `spec.telemetry.enabled` et `spec.telemetry.metrics.captureUser`.
3. Revenir à Search, projet **redhat-ods-monitoring**, type **LokiStack**, objet **usage → YAML**. Lire les conditions, notamment Ready et les éventuels avertissements.
4. Ouvrir **Workloads → Pods**, projet **redhat-ods-monitoring**.
5. Filtrer la liste par **usage-logs-collector**. Choisir un pod **Running**, puis l'onglet **Logs**. Si un choix de conteneur apparaît, choisir celui du collecteur.
6. Montrer les lignes d'état de collecte/export disponibles. Le nom complet du pod change avec les redémarrages : utiliser le préfixe de recherche plutôt qu'un ancien suffixe.

**Dire :** « Les événements d'usage sont collectés puis stockés dans Loki. Les logs du collecteur aident à diagnostiquer la collecte. Pour voir les tokens et leur attribution à un utilisateur, je reviens au dashboard d'usage. »

Ne pas présenter les logs d'un pod comme la liste exhaustive des consommations et ne pas ouvrir de Secret. Le kit désactive les logs de requêtes du nouveau runtime ; les compteurs d'usage MaaS restent disponibles.

## 7. Si l'écran affiche zéro ou “No data”

1. **Lire le compte en haut à droite.** L'admin dans sa vue personnelle peut avoir zéro, même si le data scientist a consommé.
2. **Lire l'onglet.** Choisir Usage (logs) pour le consommateur, All usage (logs) pour l'ensemble des utilisateurs.
3. **Remettre les filtres sur All**, puis élargir la période et cliquer Refresh.
4. **Vérifier la date et le cluster des preuves.** Sur sandbox182, les appels du **8 décembre** datent d'environ **10:37–10:41 à Paris**. Les captures de sandbox203 proviennent du **2 décembre, 10:22–10:24 à Paris**, et du **30 novembre, 15:18–15:47 à Paris**. Last 6 hours ne les couvre plus lors d'une séance ultérieure ; les données d'une sandbox ne sont pas transférées dans une autre.
5. Le menu de période propose **Custom Time Range** si l'on veut rechercher cette plage. Une plage correcte ne restaure pas des données déjà sorties de la rétention.
6. **Rappeler le choix de cette séance :** aucune nouvelle requête n'est envoyée. Créer ou révoquer une clé ne fait pas augmenter les tokens.
7. Si les données ne sont plus conservées, afficher la capture et le JSON datés. Les présenter comme preuves historiques, pas comme compteurs en direct.

**Phrase de secours :** « Il n'y a pas d'appel dans la période affichée, ou les données ne sont plus conservées. Nous avons la capture de la répétition et son résultat d'API. Un compteur vide ne suffit pas à conclure que le modèle ou la limite ne fonctionne pas. »

## 8. Le témoin sans droits MaaS

Après les étapes du data scientist, suivre [la procédure de changement de compte](connexion-et-acces.md#4-passer-au-compte-témoin-sans-accès). Avec **sopra-no-access**, ouvrir **Observe & monitor → Dashboard → Usage (logs)**.

**Dire :** « Ce témoin n'a pas consommé de modèle. Il ne voit pas la consommation du data scientist dans sa vue personnelle. Cela vérifie le filtrage entre utilisateurs de ce tenant, pas l'isolation réseau de deux tenants indépendants. »

![Vue du témoin pendant la répétition](screenshots/13-consommation-temoin.jpg)

Les options produit sont décrites dans le [guide officiel MaaS — observabilité](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service). Les valeurs et captures de cette fiche sont celles de notre laboratoire ; elles ne constituent pas une validation de haute disponibilité ou de conservation comptable.

## 9. Préparer des chiffres récents avant la séance

**Résultat du 2 décembre 2026, 10:22–10:24 à Paris :** 12 requêtes, dont 10 réussies et 2 refusées par quota ; **1 030 tokens** dans les réponses et le détail par modèle (**500 Qwen, 530 Llama**). La tuile arrondit à **1K** et indique **83,3 %** de succès. Le retour à 200 après la nouvelle fenêtre a été vérifié. [Requêtes enregistrées](results/observability-20261202.json).

![Compteurs utilisateur du 2 décembre](screenshots/17-consommation-utilisateur-20261202.png)

![Courbe réelle de Qwen et Llama](screenshots/18-courbe-tokens-20261202.png)

La vue admin **All usage (logs)** a également été vérifiée : **1K**, **12**, **2**, **83,3 %**, **1 utilisateur actif**. Les deux vues attribuent cette série à `sopra-demo-user`.

![Compteurs globaux administrateur du 2 décembre](screenshots/19-consommation-admin-20261202.png)

**Équipe de préparation, avant le partage d'écran.** Cette étape produit de la consommation réelle. Elle n'est pas nécessaire si une répétition récente fournit déjà les chiffres à montrer.

1. Se connecter comme **sopra-demo-user**. Vérifier son abonnement et utiliser une clé encore valide. Si la clé de répétition a expiré, en créer une avec le même abonnement et une courte expiration, puis la conserver dans un fichier privé hors Git.
2. Depuis le poste de préparation, suivre [la préparation mémorisée par séance](installation-technique.md#préparer-les-compteurs-une-fois-par-séance) : `prepare_usage.py --session <nom-de-séance> --key-file <fichier-privé> --apply`. Ce script utilise l'URL MaaS et la configuration du cluster pour appeler les **deux modèles**. Un accès direct au pod ne démontre pas la comptabilisation MaaS.
3. Vérifier le résultat : le script borne les appels, attend la fenêtre suivante après le premier 429 de chaque modèle et confirme la reprise. Une séance terminée ne renvoie aucun appel si l'on relance avec le même nom et le même état local. Une interruption bloque le renvoi automatique. Pour une nouvelle préparation voulue, choisir un nouveau nom. Ne pas modifier le quota pour remplir artificiellement un compteur. Les commandes individuelles `client.py` restent disponibles pour le diagnostic ; elles n'ont pas cette mémoire de séance.
4. Dans la session du consommateur : **Observe & monitor → Dashboard → Usage (logs)**. Choisir **Last 30 minutes** pour voir la courbe récente, ou **Last 6 hours** pour la séance. Garder les filtres sur **All**, puis **Refresh**. La collecte peut arriver après la réponse d'inférence.
5. Dans la session admin : ouvrir **All usage (logs)**, avec la même période et les mêmes modèles. **Usage (logs)** dans cette session reste la consommation propre de l'admin et peut légitimement rester à zéro.
6. Vérifier les chiffres dans les deux vues, conserver une preuve datée et cesser les appels. Si une clé a été créée uniquement pour cette préparation, la révoquer après les tests ou la laisser expirer selon la procédure retenue. La révocation n'efface pas la consommation déjà enregistrée.

Un résultat 429 volontaire réduit le taux de succès : c'est attendu pour cette séquence. Les métriques ne restent pas visibles indéfiniment dans une fenêtre glissante ; avant une nouvelle séance, choisir une période contenant les appels ou préparer une nouvelle série. Aucun trafic permanent n'est installé par le kit.
