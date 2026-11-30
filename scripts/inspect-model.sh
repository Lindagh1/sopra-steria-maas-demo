#!/usr/bin/env bash
# Inspection des deux vrais modèles ; aucune inférence.
set -euo pipefail
set +x
: "${EXPECTED_SERVER:?Exporter EXPECTED_SERVER avec le serveur exact attendu.}"
oc config view --minify -o json | python3 -c '
import json, os, sys
d=json.load(sys.stdin)
clusters=d.get("clusters",[])
if len(clusters)!=1:
    sys.exit("BLOQUÉ : contexte Kubernetes absent ou ambigu.")
c=clusters[0]["cluster"]
if c.get("server", "").rstrip("/") != os.environ["EXPECTED_SERVER"].rstrip("/"):
    sys.exit("BLOQUÉ : serveur différent du serveur attendu.")
if c.get("insecure-skip-tls-verify",False) and os.environ.get("ALLOW_INSECURE_SANDBOX")!="1":
    sys.exit("BLOQUÉ : exception TLS non activée pour cet audit.")
'
MODEL_NAMESPACE=${MODEL_NAMESPACE:-my-first-model}
MODEL_NAME=${MODEL_NAME:-llama-32-3b-instruct}
oc --request-timeout=25s get inferenceservice "$MODEL_NAME" -n "$MODEL_NAMESPACE" -o 'custom-columns=NAME:.metadata.name,MODE:.status.deploymentMode,STATE:.status.modelStatus.states.activeModelState,RUNTIME:.status.servingRuntimeName,CONDITIONS:.status.conditions'
oc --request-timeout=25s get servingruntime "$MODEL_NAME" -n "$MODEL_NAMESPACE" -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[*].image,COMMAND:.spec.containers[*].command,ARGS:.spec.containers[*].args'
NATIVE_NAMESPACE=${NATIVE_NAMESPACE:-sopra-maas-models}
NATIVE_NAME=${NATIVE_NAME:-sopra-qwen-05b}
oc --request-timeout=25s get llminferenceservice "$NATIVE_NAME" -n "$NATIVE_NAMESPACE" -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.containers[*].image,COMMAND:.spec.template.containers[*].command,ARGS:.spec.template.containers[*].args'
oc --request-timeout=25s get maasmodelrefs -A
oc --request-timeout=25s explain maasmodelref.spec.modelRef.kind
printf '\nInspection terminée ; les appels de génération se font avec scripts/client.py.\n'
