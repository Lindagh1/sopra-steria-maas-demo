# Se connecter et retrouver ses accès, sans terminal

**Ces accès ciblent sandbox182, préparée le 8 décembre 2026.** Utiliser la fiche privée de ce cluster, et non celle de sandbox203.

## Les trois choses à ne pas confondre

**Ton compte GitHub** ouvre ce dépôt et sa documentation. Il ne connecte pas au cluster.

**Le compte de la démonstration et son mot de passe** ouvrent OpenShift AI et la console OpenShift. Le fournisseur de connexion de cet environnement est **rhbk / Keycloak**, raccordé à OpenShift OAuth. Azure AD n'a pas été testé ici.

**La clé API MaaS** est créée ensuite dans OpenShift AI pour appeler un modèle. Ce n'est ni le mot de passe du compte ni un token de connexion administrateur OpenShift.

## 1. Récupérer les mots de passe avant le partage d'écran

Une fiche **ACCES-PRIVES.md** a été préparée sur le poste de l'atelier. Elle contient les trois identifiants et leurs mots de passe. Elle reste locale et n'est pas publiée sur GitHub.

Sur le poste Linux de préparation :

1. Ouvrir le gestionnaire **Fichiers**.
2. Aller dans **Documents → ChatGPT → Sopra Steria Maas → sopra-steria-maas-demo**.
3. Appuyer sur **Ctrl + H** pour afficher les dossiers cachés.
4. Ouvrir **.state**, puis **bda43ef6-c609-4a04-a81f-40811adb2919**.
5. Ouvrir **ACCES-PRIVES.md** avec l'éditeur de texte.
6. Copier le mot de passe du compte voulu. Refermer ou masquer la fiche avant de partager l'écran.

Si la fiche n'est pas disponible, les fichiers privés voisins `admin.credentials.json` et `keycloak-users.credentials.json` contiennent les champs `username` et `password`. Ils s'ouvrent également dans un éditeur ; aucune commande n'est nécessaire.

**Si tu as uniquement téléchargé le dépôt GitHub, ces fichiers sont absents : c'est normal.** Demander les accès au responsable de cet environnement par un canal privé. Le dépôt public ne permet pas de retrouver les mots de passe. Ne pas tenter de les chercher dans les Secrets du modèle : ce sont d'autres credentials.

## 2. Ouvrir la session administrateur

1. Ouvrir une **fenêtre normale** de ton navigateur.
2. Ouvrir [OpenShift AI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com).
3. Si une liste de fournisseurs est présentée, choisir **rhbk**.
4. Dans le formulaire de connexion, saisir **admin** et le mot de passe de la section **Administrateur** de la fiche privée, puis valider la connexion.
5. Vérifier le menu utilisateur **en haut à droite**. Il doit correspondre à l'administrateur.
6. Dans un deuxième onglet de cette même fenêtre, ouvrir [la console OpenShift](https://console-openshift-console.apps.ocp.vlj5h.sandbox182.opentlc.com). La session SSO peut être réutilisée ; si un formulaire revient, utiliser le même compte admin.

Dans OpenShift, utiliser la vue **Administrator** si un sélecteur de perspective est présent. Le menu **Home → Search** permet de retrouver les ressources YAML.

**Phrase à dire :** « Dans OpenShift AI, j'administre le service de modèles. Dans OpenShift, je regarde les objets techniques qui réalisent cette configuration. »

## 3. Passer en data scientist

**Il n'y a pas de bouton qui transforme l'admin en data scientist.** On se connecte avec un autre compte, moins privilégié.

1. Garder la fenêtre normale admin ouverte.
2. Ouvrir **une fenêtre de navigation privée** : dans Chrome/Edge, menu **⋮ → Nouvelle fenêtre de navigation privée / InPrivate** ; dans Firefox, menu **☰ → Nouvelle fenêtre privée**.
3. Dans cette fenêtre privée, ouvrir [OpenShift AI](https://rh-ai.apps.ocp.vlj5h.sandbox182.opentlc.com).
4. Choisir **rhbk** si demandé.
5. Saisir **sopra-demo-user** et le mot de passe de la section **Data scientist / consommateur** de la fiche privée.
6. Valider, puis vérifier **sopra-demo-user** en haut à droite. Si tu vois admin, arrêter la présentation de ce parcours et corriger la session.
7. Ouvrir **Gen AI studio → AI asset endpoints**, puis choisir le projet **Sopra — Application consommatrice** (`sopra-maas-consumer`).

Le rôle « data scientist » est ici celui d'un **consommateur non administrateur**. Il peut utiliser les modèles accordés, créer ses clés et voir sa consommation. Il ne modifie pas les serveurs de modèles ni les abonnements de l'organisation.

**Phrase à dire :** « Je change d'identité. Cette personne reçoit un accès à des modèles ; elle n'a pas besoin d'administrer leur déploiement. »

## 4. Passer au compte témoin sans accès

Les fenêtres privées d'un même navigateur peuvent partager leur session. Une deuxième fenêtre privée ne suffit donc pas à garantir une deuxième identité.

1. Finir d'abord les étapes du data scientist, notamment la gestion de sa clé.
2. Fermer **toutes** les fenêtres privées de ce navigateur. La fenêtre normale admin reste ouverte.
3. Ouvrir une nouvelle fenêtre privée et OpenShift AI.
4. Se connecter avec **sopra-no-access** et le mot de passe de la section **Témoin sans abonnement**.
5. Vérifier le nom en haut à droite et sélectionner le même projet consommateur.

Le catalogue doit être vide ; **Gen AI studio → API keys → Create API key** doit expliquer qu'aucun abonnement n'est disponible. Le témoin ne fait pas partie du groupe `sopra-demo-users`.

**Phrase à dire :** « Le projet est visible pour les deux personnes, mais les modèles MaaS sont filtrés selon leurs droits. »

## 5. Retrouver une clé API MaaS

La clé **sopra-atelier-20261208** a été créée et testée sur sandbox182 ; elle expire le **15 décembre 2026**. Son fichier privé est indiqué dans **ACCES-PRIVES.md**. La clé de validation initiale a été révoquée.

Pour une autre clé, dans la session **sopra-demo-user** : **Gen AI studio → API keys → Create API key**. Choisir un nom de séance, l'abonnement **sopra-demo-standard** et une date d'expiration adaptée. La valeur se récupère **au moment de sa création**, avec le bouton de copie. Ne pas projeter sa valeur.

Le tableau des clés permet ensuite d'en voir les métadonnées et de la révoquer. Si la valeur a été perdue, créer une nouvelle clé puis révoquer l'ancienne. Les anciennes clés de répétition expiraient le **1 décembre 2026** : ne pas les reprendre pour une séance ultérieure.

Dans notre conducteur à deux consoles, aucune clé n'est collée dans un terminal, un client HTTP ou le YAML. On montre la création et la révocation ; les résultats d'inférence proviennent de la répétition documentée.

## Si la connexion ne fonctionne pas

- **Le mauvais utilisateur apparaît :** vérifier fenêtre normale/privée ; fermer toutes les fenêtres privées avant de recommencer. Une simple déconnexion du dashboard peut laisser la session SSO active.
- **Le mot de passe est refusé :** vérifier la section de la fiche et le nom saisi ; demander au responsable IdP une réinitialisation si les accès ont changé. La console OpenShift AI n'affiche pas le mot de passe SSO existant.
- **Le compte est connecté mais ne voit pas le modèle :** ce n'est pas forcément un problème de mot de passe. Vérifier le projet sélectionné, le groupe autorisé, la policy et l'abonnement avec l'admin.
- **Le site ne répond plus :** la sandbox peut avoir expiré. Les captures du dépôt restent des preuves de la répétition, pas la garantie qu'un environnement temporaire est encore ouvert.
