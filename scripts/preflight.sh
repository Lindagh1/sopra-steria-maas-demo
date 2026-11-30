#!/usr/bin/env bash
# Inventaire en lecture seule ; aucune installation, aucun patch, aucune inférence.
set -euo pipefail
set +x
: "${EXPECTED_SERVER:?Exporter EXPECTED_SERVER avec l'URL exacte de l'API attendue.}"
command -v oc >/dev/null
command -v python3 >/dev/null

# La vue sans --raw masque les credentials. Seuls serveur et politique TLS sont lus.
oc config view --minify -o json | python3 -c '
import json, os, sys
d = json.load(sys.stdin)
c = d.get("clusters", [])
if len(c) != 1:
    sys.exit("BLOQUÉ : aucun contexte Kubernetes unique sélectionné.")
c = c[0]["cluster"]
if c.get("server", "").rstrip("/") != os.environ["EXPECTED_SERVER"].rstrip("/"):
    sys.exit("BLOQUÉ : le serveur du contexte diffère de EXPECTED_SERVER.")
if c.get("insecure-skip-tls-verify", False) and os.environ.get("ALLOW_INSECURE_SANDBOX") != "1":
    sys.exit("BLOQUÉ : ce contexte désactive la vérification TLS.")
if c.get("insecure-skip-tls-verify", False):
    print("WARNING : exception TLS de sandbox explicitement activée.")
else:
    print("Vérification TLS active.")
print("Contexte conforme au serveur attendu.")
'

oc --request-timeout=20s whoami >/dev/null
WARNINGS=0
run() {
    printf '\n>>> oc'
    printf ' %q' "$@"
    printf '\n'
    if ! oc --request-timeout=25s "$@"; then
        printf 'WARNING : commande non aboutie ; vérifier erreur, permission ou API absente.\n' >&2
        WARNINGS=$((WARNINGS + 1))
    fi
}

run whoami
run version -o yaml
run get clusterversions.config.openshift.io
run get clusteroperators.config.openshift.io
run get clusterserviceversions.operators.coreos.com -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,VERSION:.spec.version,PHASE:.status.phase'
run get subscriptions.operators.coreos.com -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,CHANNEL:.spec.channel,INSTALLED_CSV:.status.installedCSV'
run get namespaces
run api-resources

for resource in datascienceclusters.datasciencecluster.opendatahub.io dscinitializations.dscinitialization.opendatahub.io; do
    run get "$resource" -o 'custom-columns=NAME:.metadata.name,PHASE:.status.phase,CONDITIONS:.status.conditions'
done
run get datascienceclusters.datasciencecluster.opendatahub.io -o 'jsonpath={range .items[*]}{.metadata.name}{"\n"}{.spec.components}{"\n"}{end}'
run get dscinitializations.dscinitialization.opendatahub.io -o 'jsonpath={range .items[*]}{.metadata.name}{"\n"}{.spec.monitoring}{"\n"}{end}'
run get odhdashboardconfigs.opendatahub.io -A -o 'jsonpath={range .items[*]}{.metadata.namespace}{"/"}{.metadata.name}{"\n"}{.spec.dashboardConfig}{"\n"}{end}'

for resource in kuadrants.kuadrant.io authorinos.operator.authorino.kuadrant.io limitadors.limitador.kuadrant.io; do
    run get "$resource" -A
done
run get gatewayclasses.gateway.networking.k8s.io
run get gateways.gateway.networking.k8s.io -A -o wide
run get httproutes.gateway.networking.k8s.io -A
run get routes.route.openshift.io -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,HOST:.spec.host,SERVICE:.spec.to.name,TLS:.spec.tls.termination'

# Les vues complètes (YAML et CRDs) seront ciblées après lecture de cet inventaire.
# Ne pas exporter de Secret ni de spec complète d'ExternalProvider.
for resource in maasmodelrefs.maas.opendatahub.io maasauthpolicies.maas.opendatahub.io maassubscriptions.maas.opendatahub.io llminferenceservices.serving.kserve.io inferenceservices.serving.kserve.io externalmodels.inference.opendatahub.io externalproviders.inference.opendatahub.io; do
    run get "$resource" -A
done
run get maasmodelrefs.maas.opendatahub.io -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,MODEL_REF:.spec.modelRef,CONDITIONS:.status.conditions'
run get maasauthpolicies.maas.opendatahub.io -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,SPEC:.spec'
run get maassubscriptions.maas.opendatahub.io -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,SPEC:.spec'
for resource in authpolicies.kuadrant.io tokenratelimitpolicies.kuadrant.io ratelimitpolicies.kuadrant.io; do
    run get "$resource" -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,OWNER:.metadata.ownerReferences,TARGET:.spec.targetRef,CONDITIONS:.status.conditions'
done
run get customresourcedefinitions.apiextensions.k8s.io -o 'custom-columns=NAME:.metadata.name,VERSIONS:.spec.versions[*].name,SCOPE:.spec.scope'
for resource in maasmodelrefs.maas.opendatahub.io maasauthpolicies.maas.opendatahub.io maassubscriptions.maas.opendatahub.io; do
    run explain "$resource.spec" --recursive
done

run get oauth.config.openshift.io cluster -o 'jsonpath={range .spec.identityProviders[*]}{.name}{"\t"}{.type}{"\n"}{end}'
run get users.user.openshift.io -o 'custom-columns=NAME:.metadata.name,IDENTITIES:.identities'
run get groups.user.openshift.io -o 'custom-columns=NAME:.metadata.name,USERS:.users'
run get clusterrolebindings.rbac.authorization.k8s.io -o 'custom-columns=NAME:.metadata.name,ROLE:.roleRef.name,SUBJECTS:.subjects'
run auth can-i --list
run auth can-i '*' '*' --all-namespaces

run get configmap cluster-monitoring-config -n openshift-monitoring -o 'jsonpath={.data.config\.yaml}'
run get pods -n openshift-user-workload-monitoring
run get pods -n redhat-ods-monitoring
for resource in servicemonitors.monitoring.coreos.com podmonitors.monitoring.coreos.com prometheuses.monitoring.coreos.com perses.perses.dev persesdashboards.perses.dev opentelemetrycollectors.opentelemetry.io lokistacks.loki.grafana.com; do
    run get "$resource" -A
done
run get pods -A -o 'custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,PHASE:.status.phase,READY:.status.containerStatuses[*].ready,RESTARTS:.status.containerStatuses[*].restartCount'

printf '\nInventaire terminé avec %s commande(s) non aboutie(s).\n' "$WARNINGS"
printf 'Une API absente ou un accès refusé ne prouve pas une panne. Aucun test fonctionnel MaaS effectué.\n'
if [ "$WARNINGS" -gt 0 ]; then exit 2; fi
