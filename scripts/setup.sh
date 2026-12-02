#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -eq 0 ]]; then
  cat <<'PLAN'
Plan d'installation (aucune modification du cluster) :
  1. operators  : RHCL, COO, OpenTelemetry, Loki — versions épinglées, plans manuels
  2. platform   : gateway MaaS, PostgreSQL, activation ciblée du composant
  3. monitoring : métriques et attribution utilisateur
  4. native     : projets, groupe, droits de lecture et vrai modèle CPU
  5. external   : façade HTTPS authentifiée du backend existant et publication
  6. usage      : stockage de démonstration, Loki et logs d'usage
  7. governance : policy et abonnement des deux modèles
Utiliser --check pour contrôler les prérequis, --apply pour contrôler puis installer.
Les comptes SSO et les appels d'inférence restent des étapes séparées.
Sur une plateforme MaaS existante, lire README.md et ne lancer que les phases utiles.
PLAN
  exit 0
fi
[[ $# -eq 1 && ( $1 == --apply || $1 == --check ) ]] || { echo 'Usage: scripts/setup.sh [--check|--apply]' >&2; exit 2; }
: "${KUBECONFIG:?Définir un kubeconfig dédié}"
: "${EXPECTED_SERVER:?Définir le serveur attendu}"
python3 scripts/preflight.py
[[ $1 == --check ]] && exit 0
for phase in operators platform monitoring native external usage governance; do
  python3 scripts/demo.py "$phase" --apply
done
python3 scripts/lifecycle.py verify
