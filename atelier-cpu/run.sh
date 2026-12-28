#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  install|deploy|verify|plan) ;;
  *) echo "Usage : bash run.sh plan | install | deploy | verify"; exit 2 ;;
esac
for tool in git python3 oc; do command -v "$tool" >/dev/null || { echo "$tool manquant"; exit 1; };done
python3 -c 'import yaml' || { echo "Installer PyYAML (requirements.txt)"; exit 1; }
if [[ ! -d .guide/.git ]];then
  git clone https://github.com/rh-aiservices-bu/rhoai-maas-guide.git .guide
  if [[ -n "${GUIDE_REV:-}" ]];then git -C .guide checkout --detach "$GUIDE_REV";fi
fi
if [[ "$1" == plan ]];then exec python3 demo.py plan;fi
server=$(oc whoami --show-server)
echo "Compte $(oc whoami) • API $server • version amont $(git -C .guide rev-parse HEAD)"
if [[ "$1" != verify ]];then
  echo "Sandbox dédiée uniquement. install modifie les opérateurs et le réseau du cluster."
  echo "deploy et install créent les groupes, droits locaux, modèles et règles MaaS."
  read -r -p "Recopier l’URL API cible pour continuer : " answer
  [[ "$answer" == "$server" ]] || exit 1
fi
exec python3 demo.py "$@" --server "$server"
