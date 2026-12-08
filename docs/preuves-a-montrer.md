# Résultats déjà obtenus — support à montrer sans terminal

**Pour la sandbox active :** utiliser [les résultats du 8 décembre sur sandbox182](deploiement-sandbox182.md#ce-qui-a-été-vérifié), notamment les [réponses des deux modèles et les quotas](results/sandbox182-usage-20261208.json), la [révocation et la nouvelle clé](results/sandbox182-access-and-rotation-20261208.json) et les [870 tokens confirmés dans Loki](results/sandbox182-usage-final-20261208.json). La suite de cette fiche conserve les preuves historiques de sandbox203.

**Répétition du 30 novembre 2026, sur RHOAI 3.5.4.** Les appels ci-dessous ont été exécutés avec une clé MaaS du compte non administrateur `sopra-demo-user`. Pendant la présentation à deux consoles, cette fiche montre ces résultats historiques ; elle ne déclenche aucun appel.

## 1. Le modèle natif a répondu

**Afficher :** [résultat JSON natif](results/native-inference.json). Dans le navigateur, repérer `http_status`, `response.choices[0].message.content` et `response.usage`.

- Statut : **200**.
- Texte : **Hello! How can I assist you today?**
- Consommation : **36 tokens de prompt + 10 tokens de réponse = 46 tokens**.

**Dire :** « Ce résultat prouve qu’un appel réel est passé par MaaS et a produit du texte. Le modèle est un vrai Qwen exécuté sur CPU. »

## 2. Le modèle externe a répondu

**Afficher :** [résultat JSON externe](results/external-inference.json).

- Statut : **200**.
- Texte : **Hello.**
- Consommation : **42 + 3 = 45 tokens**.

**Dire :** « Le même utilisateur accède aussi au Llama déjà présent dans le cluster, publié comme modèle externe. Nous n’avons pas eu besoin de redéployer ce backend. »

## 3. La limite a bloqué puis laissé repasser

**Afficher :** [séquence JSON du test de limite](results/rate-limit.json). Rechercher `429` dans la page, puis montrer le dernier `200`.

Cinq appels supplémentaires ont répondu en **200**, puis l’appel du **30 novembre à 14:18:59 UTC** a répondu **429 — Too Many Requests**. Après attente, celui de **14:20:05 UTC** a répondu **200**. Un appel avait déjà consommé des tokens auparavant.

**Dire :** « La limite porte sur les tokens dans une fenêtre de temps. Quand le budget est atteint, la requête suivante peut être rejetée ; une nouvelle fenêtre permet de reprendre. Le nombre de requêtes avant rejet dépend donc de leur consommation. »

La limite configurée était **256 tokens / minute** pour ce modèle. Aucun `Retry-After` ni `RateLimit-*` n’a été reçu lors de ce test. Il ne faut pas promettre ces en-têtes ni un blocage anticipé au token près.

## 4. Révoquer une clé a effectivement retiré son accès

**Afficher successivement :** [ancienne clé révoquée](results/revoked-key.json), puis [clé de remplacement](results/replacement-key.json).

Ancienne clé : **403**, à 14:25:23 UTC. Nouvelle clé : **200**, à 14:26:02 UTC. Les valeurs de clés ne figurent dans aucun de ces fichiers.

**Dire :** « La révocation ne change pas le mot de passe de connexion. Elle retire l’accès de cette clé applicative. Le test a bien rejeté l’ancienne et accepté sa remplaçante. »

![Clés active et révoquée dans OpenShift AI](screenshots/11-rotation-cles.jpg)

## 5. La consommation a été visible dans OpenShift AI

**Compte data scientist : 367 tokens, 11 requêtes, 1 limitation.**

![Vue personnelle lors de la répétition](screenshots/08-consommation-utilisateur.jpg)

**Compte témoin : zéro token, zéro requête.**

![Vue du témoin](screenshots/13-consommation-temoin.jpg)

**Admin : 413 tokens, 13 requêtes, 1 limitation, 1 utilisateur actif**, dans une capture prise plus tard.

![Vue globale administrateur](screenshots/15-consommation-admin.jpg)

Les captures ont été prises à des moments différents et après des tests différents ; leurs totaux ne doivent pas être présentés comme simultanés. Les erreurs de préparation expliquent les taux de succès inférieurs à 100 %.

**Dire :** « Ces captures conservent le résultat de la répétition. Aujourd’hui, la valeur visible en direct dépend de la période choisie, des appels effectués et de la rétention des logs. »

## Ce que cette séance ne démontre pas en direct

La création de clé, sa révocation, les modèles, les objets YAML et les écrans d’usage peuvent être montrés dans les consoles. **Créer une clé ne génère aucune inférence ni aucun token consommé.** Pour exécuter de nouvelles requêtes, il faudrait un client d’API ou un autre parcours d’inférence validé, que nous n’utilisons pas dans cette présentation.

Le rapport complet et les limites sont dans [validation-report.md](validation-report.md) et [known-limitations.md](known-limitations.md).
