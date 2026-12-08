# Limites et réponses à donner pendant l'atelier

## Version et statut des exemples

Le cluster de répétition est en **RHOAI 3.5.4 / OpenShift 4.20.46**, vérifié le 30 novembre 2026. `dps-demo` a été décrit par le client en 3.5.0. Les résultats observés ici ne constituent pas une répétition sur 3.5.0. Les versions exactes sont dans [versions-tested.json](../config/versions-tested.json).

Les manifestes ont été adaptés, validés par le serveur Kubernetes puis testés fonctionnellement dans ce laboratoire. **Ils ne sont pas certifiés ni approuvés par le support Red Hat.** Le guide compagnon utilisé comme source n'est pas une réponse aux cases du client.

## Mémoire, hostname et 3.5.1

Le guide compagnon mentionne `RHOAIENG-88898` pour la mémoire du payload-processing et `RHOAIENG-89775` pour la découverte du hostname. Il indique une cible **3.5.1 pour le problème de mémoire** ; une cible annoncée ne prouve pas une livraison. Ne pas confondre ce contexte avec `RHOAIENG-65143`, autre problème de hostname cité dans les notes de la version 3.5. Les cases **04541689** et **04541847** n'ont pas été consultées : obtenir leurs réponses pour confirmer le composant, le correctif et la version applicables au client.

La gateway de notre laboratoire déclare explicitement son hostname et est exposée par une Route HTTPS. L'ingress du cluster possède un load balancer : le cas entièrement sans LB externe n'a pas été reproduit. Le kit fixe des requests/limits de gateway et du runtime CPU ; cela ne démontre pas qu'un bug de sizing est corrigé.

**Formulation à utiliser :** « Nous vous montrons les réglages et le comportement mesuré sur 3.5.4. Pour vos deux incidents en 3.5.0, la confirmation de correction passe par les notes de version et les réponses support. » Au 30 novembre 2026, 3.5.1 n'est plus une version future ; ne pas la présenter comme une roadmap à venir.

Sources à rapprocher : [guide compagnon épinglé](https://github.com/rh-aiservices-bu/rhoai-maas-guide/tree/11f99cfb8c9fad95762e9d82d3c0bc4a1a1872ca), [notes de version officielles 3.5](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/index).

## Écarts constatés dans la répétition

- **Sans abonnement :** le formulaire de clé affiche « No subscriptions available » et demande de contacter un admin. Le catalogue vide suggère en revanche de déployer un modèle : ce message n'explique pas correctement l'absence de droits MaaS.
- **Catalogue et projet :** une permission limitée `list ogxservers.ogx.io` dans le projet consommateur a été nécessaire pour franchir le contrôle du dashboard installé. Le kit ajoute get/list/watch sur cette ressource, sans droits sur le namespace modèle. Il ne faut pas transformer ce contournement local en obligation d'installer OGX pour MaaS.
- **Natif CPU :** vraie inférence et publication fonctionnelles. Le libellé générique llm-d a été corrigé le 1 décembre 2026 : une configuration locale du même nom que le modèle permet au dashboard d'afficher **Sopra — vLLM CPU**. Le champ conserve le titre générique **Accelerator configuration**. Le formulaire ne récupère toujours pas automatiquement notre source URI ; son enregistrement complet n'a pas été testé. Montrer ses étapes puis annuler ; le YAML reste la référence pour ce runtime personnalisé.
- **Provider HTTP interne :** les annotations essayées pour changer le transport n'ont pas empêché le contrôleur de générer HTTPS/443. La façade HTTPS authentifiée est une adaptation du kit, pas la preuve que tout endpoint HTTP fonctionne directement.
- **Service KServe headless :** DNS vers les pods, port backend 8080 ; le port Service 80 ne fonctionnait pas en accès DNS direct. Le script gère ce cas numérique.
- **Secret provider :** le label `inference.llm-d.ai/ipp-managed: "true"` était nécessaire. Son absence produisait une erreur 500 de credential malgré des ressources Ready.
- **Quota :** 429 puis retour à 200 ont été observés. Aucun Retry-After ou RateLimit-* reçu ; pas de solde de tokens restants garanti dans l'UI. La comptabilisation peut dépasser légèrement la limite avant le refus suivant.
- **Révocation :** ancienne clé rejetée en HTTP 403, corps vide ; nouvelle clé acceptée en 200. Ne pas promettre un code 401 ou un message JSON plus précis.
- **Expiration :** date et scope ont été choisis et vérifiés dans l'UI sur sandbox203 ; l'expiration naturelle n'a pas été attendue. Sur sandbox182, la clé créée et testée par API le 8 décembre expire le **15 décembre 2026** ; la remplacer pour une séance après cette date.

## Gouvernance et isolation

La démo valide **un tenant**, deux modèles et deux utilisateurs dont un témoin sans droits MaaS. Elle prouve le filtrage du catalogue et de la consommation par utilisateur, ainsi que l'absence de droits administrateur du consommateur. Elle ne valide pas l'isolation réseau de deux tenants, le partage d'un modèle entre plusieurs tenants ni les performances sous charge.

Pour un exercice multi-tenant, suivre la section dédiée du [guide officiel MaaS](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service) : prévoir des objets tenant et gateways distincts, contrôler les namespaces autorisés, les bénéficiaires, les politiques réseau et des essais croisés avec deux clés. Le kit refuse une simple substitution des paramètres du tenant par défaut, qui donnerait une fausse impression d'isolation.

La connexion testée utilise OpenShift OAuth avec Keycloak/rhbk. La fédération Azure AD, la synchronisation de ses groupes et ses politiques d'expiration doivent être validées sur l'IdP du client. Aucune procédure d'Azure AD n'est annoncée comme testée.

## Ressources du laboratoire et nettoyage

**Réutilisation sur un autre cluster :** le kit n'installe pas OpenShift, RHOAI, le fournisseur d'identité ni le backend KServe externe. Une seconde installation de la démo et sa relance ont été [validées sur sandbox182 le 8 décembre](deploiement-sandbox182.md), avec un pin RHCL adapté à Authorino 1.4.5 et une correction de l'ordre des attentes. Les conditions exactes restent dans [Nouvelle sandbox](nouvelle-sandbox.md) et [Prérequis Sopra Steria](prerequis-sopra-steria.md). Le conducteur actif cible sandbox182, ses captures illustratives restent celles de sandbox203.

**État local et préparation des compteurs :** conserver `.state/<UID-cluster>/` sur le poste de préparation. Ce dossier garde le journal, le choix de stockage et les noms de séances déjà préparées. `prepare_usage.py` refuse de renvoyer automatiquement une série interrompue ; une réponse perdue ne permet pas de savoir si l'inférence a été comptabilisée. Sa protection ne couvre pas plusieurs postes qui ne partagent pas cet état, ni sa suppression. Une installation reste séquentielle : ne pas lancer deux installations concurrentes sur le même cluster.

Un seul nœud, GPU occupé par Llama ; Qwen utilise le CPU. PostgreSQL et MinIO emploient des PVC de laboratoire et ne sont pas hautement disponibles. La connexion DB interne n'utilise pas TLS. La seconde réplique Alertmanager peut rester Pending à cause de l'anti-affinité sur ce nœud unique ; cela n'a pas empêché les preuves d'usage. Les alertes de santé globales préexistantes ne sont pas résolues par cet atelier.

`reset-access` retire les deux objets de gouvernance pour rejouer la scène. `remove-demo` retire uniquement les objets dédiés et conserve plateforme, namespaces, comptes SSO et backend original. Aucune de ces commandes n'est une restauration intégrale du cluster. Les suppressions ont été validées en dry-run, sans détruire la démonstration prête.
