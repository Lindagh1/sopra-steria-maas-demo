"""Small guarded Kubernetes client for the workshop. Credentials stay in kubeconfig."""
import copy
import fcntl
import json
import os
import pathlib
import subprocess
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANAGER = 'sopra-maas-demo'
LABEL = 'app.kubernetes.io/managed-by'


class Cluster:
    def __init__(self, apply=False):
        self.apply = apply
        if not os.environ.get('KUBECONFIG'):
            raise RuntimeError('Définir KUBECONFIG avec un fichier dédié au cluster cible.')
        config = self.oc('config', 'view', '--minify', '-o', 'json', json_output=True)
        if len(config.get('clusters', [])) != 1:
            raise RuntimeError('Sélectionner un contexte Kubernetes unique dans KUBECONFIG.')
        target = config['clusters'][0]['cluster']
        expected = os.environ.get('EXPECTED_SERVER', '').rstrip('/')
        if not expected or target['server'].rstrip('/') != expected:
            raise RuntimeError('EXPECTED_SERVER doit correspondre exactement au serveur du kubeconfig.')
        if target.get('insecure-skip-tls-verify') and os.environ.get('ALLOW_INSECURE_SANDBOX') != '1':
            raise RuntimeError('Exception TLS non autorisée : utiliser une CA ou ALLOW_INSECURE_SANDBOX=1 pour la sandbox.')
        uid = self.get('namespace', 'kube-system')['metadata']['uid']
        self.state = ROOT / '.state' / uid
        self.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.journal_path = self.state / 'journal.json'
        self.journal = json.loads(self.journal_path.read_text()) if self.journal_path.exists() else {'server': expected, 'cluster_uid': uid, 'objects': {}}
        if self.journal['server'] != expected or self.journal.get('cluster_uid') != uid:
            raise RuntimeError('Le journal appartient à un autre cluster ou serveur.')
        config_path = pathlib.Path(os.environ.get('DEMO_CONFIG', ROOT / 'config/demo.yaml')).expanduser()
        self.config = yaml.safe_load(config_path.read_text())
        if not isinstance(self.config, dict):
            raise RuntimeError('DEMO_CONFIG doit désigner un fichier YAML de paramètres.')
        self.config.setdefault('witness_username', 'sopra-no-access')
        self.config.setdefault('manage_group', True)
        for key,value in {'tenant_namespace':'models-as-a-service','gateway_name':'maas-default-gateway','gateway_namespace':'openshift-ingress'}.items():
            if self.config.get(key)!=value:
                raise RuntimeError(f'Ce kit valide le tenant par défaut uniquement : {key} doit rester {value}.')
        import re
        for key in ('model_namespace','consumer_namespace','native_name','external_name','legacy_namespace','legacy_name'):
            if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',self.config[key]):
                raise RuntimeError('Nom Kubernetes invalide : '+key)
        if type(self.config['token_limit']) is not int or self.config['token_limit']<1:
            raise RuntimeError('token_limit doit être un entier positif.')
        if not re.fullmatch(r'[1-9][0-9]*(s|m|h|d)', str(self.config['token_window'])):
            raise RuntimeError('token_window doit être une durée positive, par exemple 1m.')
        if type(self.config['manage_group']) is not bool:
            raise RuntimeError('manage_group doit être true ou false.')
        for key in ('username', 'witness_username', 'group'):
            if not isinstance(self.config[key], str) or not self.config[key].strip():
                raise RuntimeError('Identité manquante : '+key)
        if self.config['username'] == self.config['witness_username']:
            raise RuntimeError('Le consommateur et le témoin doivent être deux comptes distincts.')
        pins=self.config.get('operator_csvs',{})
        packages={'rhcl-operator','loki-operator','opentelemetry-product','cluster-observability-operator'}
        if not isinstance(pins,dict) or any(k not in packages or not isinstance(v,str) or
                not re.fullmatch(r'[a-z0-9][a-z0-9.-]+',v) for k,v in pins.items()):
            raise RuntimeError('operator_csvs doit associer un opérateur du kit à un nom de CSV explicite.')
        self.resolve_parameters()

    def resolve_parameters(self):
        """Keep one deployment identity and storage choice per cluster across reruns."""
        path = self.state / 'parameters.json'
        stored = json.loads(path.read_text()) if path.exists() else {}
        if self.config.get('storage_class') == 'auto':
            selected = stored.get('storage_class')
            if not selected:
                # Upgrade of an older kit: keep the existing owned Loki's choice.
                loki = self.get('lokistack', 'usage', 'redhat-ods-monitoring', optional=True)
                if loki and loki['metadata'].get('labels', {}).get(LABEL) == MANAGER:
                    selected = loki['spec'].get('storageClassName')
            if not selected:
                classes = self.get('storageclass')['items']
                defaults = [x['metadata']['name'] for x in classes if any(
                    x['metadata'].get('annotations', {}).get(a) == 'true' for a in
                    ('storageclass.kubernetes.io/is-default-class', 'storageclass.beta.kubernetes.io/is-default-class'))]
                if len(defaults) != 1:
                    raise RuntimeError('storage_class=auto exige une seule StorageClass par défaut ; renseigner storage_class explicitement.')
                selected = defaults[0]
            self.config['storage_class'] = selected
        if not isinstance(self.config.get('storage_class'), str) or not self.config['storage_class']:
            raise RuntimeError('storage_class doit être auto ou un nom de StorageClass.')
        stable = {k:v for k,v in self.config.items() if k not in ('token_limit','token_window')}
        changed = [k for k in stable if k in stored and stored[k] != stable[k]]
        if changed:
            raise RuntimeError('Paramètres d’installation modifiés sur ce cluster : '+', '.join(changed)+
                               '. Une migration explicite est nécessaire ; aucune ressource modifiée.')
        if self.apply and stable != stored:
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json.dumps(stable, indent=2)+'\n')
            tmp.chmod(0o600)
            tmp.replace(path)

    def render(self, value):
        defaults={'sopra-maas-models':'model_namespace','sopra-maas-consumer':'consumer_namespace',
                  'sopra-demo-users':'group','sopra-demo-user':'username','sopra-qwen-05b':'native_name',
                  'sopra-llama-external':'external_name','gp3-csi':'storage_class',
                  'llama-32-3b-instruct':'legacy_name','my-first-model':'legacy_namespace',
                  'sopra-no-access':'witness_username'}
        if isinstance(value,dict):return {k:self.render(v) for k,v in value.items()}
        if isinstance(value,list):return [self.render(v) for v in value]
        if isinstance(value,str):
            # One substitution pass avoids cascading names when overrides overlap.
            import re
            return re.sub('|'.join(re.escape(x) for x in sorted(defaults,key=len,reverse=True)),
                          lambda m:str(self.config.get(defaults[m[0]],m[0])),value)
        return value

    def owned_secret(self, name, ns):
        obj=self.get('secret',name,ns,optional=True)
        if obj and obj['metadata'].get('labels',{}).get(LABEL)!=MANAGER:
            raise RuntimeError(f'Secret {ns}/{name} préexistant non géré : arrêt sans lecture ni modification de sa valeur.')
        return obj

    def oc(self, *args, data=None, json_output=False, optional=False, secret=False):
        result = subprocess.run(['oc', '--request-timeout=25s', *args], input=data, capture_output=True, text=True)
        if result.returncode:
            if optional and ('NotFound' in result.stderr or 'the server doesn\'t have a resource type' in result.stderr):
                return None
            raise RuntimeError('Opération sur un Secret refusée (détails masqués).' if secret else result.stderr.strip())
        return json.loads(result.stdout) if json_output and result.stdout.strip() else result.stdout.strip()

    def get(self, kind, name=None, ns=None, optional=False):
        args = ['get', kind]
        if name:
            args.append(name)
        if ns:
            args += ['-n', ns]
        return self.oc(*args, '-o', 'json', json_output=True, optional=optional, secret=kind.lower() == 'secret')

    def save(self):
        tmp = self.journal_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.journal, indent=2))
        tmp.chmod(0o600)
        tmp.replace(self.journal_path)

    def remember(self, kind, name, ns, before, operation):
        key = '/'.join((kind, ns or '', name))
        with (self.state/'journal.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if self.journal_path.exists():
                self.journal=json.loads(self.journal_path.read_text())
            if key not in self.journal['objects']:
                if before and before.get('kind') == 'Secret':
                    raise RuntimeError('Refus de modifier un Secret préexistant.')
                self.journal['objects'][key] = {'kind': kind, 'name': name, 'namespace': ns, 'before': before, 'operations': []}
            if not self.journal['objects'][key]['operations'] or self.journal['objects'][key]['operations'][-1]!=operation:
                self.journal['objects'][key]['operations'].append(operation)
            self.save()

    def apply_object(self, obj):
        obj = self.render(copy.deepcopy(obj))
        meta = obj['metadata']
        kind, name, ns = obj['kind'], meta['name'], meta.get('namespace')
        old = self.get(kind, name, ns, optional=True)
        if kind == 'PersistentVolumeClaim' and 'storageClassName' not in obj['spec']:
            obj['spec']['storageClassName'] = (old or {}).get('spec', {}).get('storageClassName', self.config['storage_class'])
        if old and old['metadata'].get('labels', {}).get(LABEL) != MANAGER:
            if kind == 'Namespace':
                print(f'Namespace existant conservé : {name}', flush=True)
                return
            raise RuntimeError(f'{kind}/{name} existe sans label de propriété ; aucune adoption automatique.')
        print(('APPLY' if self.apply else 'PLAN') + f' {kind} {ns or "-"}/{name}', flush=True)
        if not self.apply:
            return
        meta.setdefault('labels', {}).update({LABEL: MANAGER, 'app.kubernetes.io/part-of': 'sopra-steria-maas-demo'})
        body = json.dumps(obj)
        secret = kind == 'Secret'
        self.oc('apply', '--server-side', '--field-manager='+MANAGER, '--dry-run=server', '-f', '-', data=body, secret=secret)
        operation = {'type': 'apply', 'desired': {'apiVersion': obj['apiVersion'], 'kind': kind, 'metadata': meta} if secret else obj}
        self.remember(kind, name, ns, old, operation)
        out = self.oc('apply', '--server-side', '--field-manager='+MANAGER, '-f', '-', data=body, secret=secret)
        print(out, flush=True)

    def file(self, path):
        for obj in yaml.safe_load_all((ROOT / path).read_text()):
            if obj:
                self.apply_object(obj)

    def namespace(self, name):
        self.apply_object({'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': name}})

    def patch(self, kind, name, patch, ns=None):
        old = self.get(kind, name, ns)
        # Avoid writes/reconciliation for an already applied merge patch.
        def matches(wanted, actual):
            if isinstance(wanted, dict):
                return isinstance(actual, dict) and all((k not in actual if v is None else matches(v, actual.get(k))) for k, v in wanted.items())
            return wanted == actual
        if matches(patch, old):
            print(f'UNCHANGED {kind}/{name}', flush=True)
            return
        print(('PATCH' if self.apply else 'PLAN PATCH')+f' {kind} {ns or "-"}/{name}', flush=True)
        if not self.apply:
            return
        args = ['patch', kind, name, '--type=merge', '-p', json.dumps(patch)]
        if ns:
            args += ['-n', ns]
        self.oc(*args, '--dry-run=server')
        self.remember(kind, name, ns, old, {'type': 'merge', 'patch': patch})
        print(self.oc(*args), flush=True)

    def wait(self, description, predicate, timeout=600):
        if not self.apply:
            print('PLAN WAIT '+description, flush=True)
            return
        started = time.monotonic()
        while time.monotonic()-started < timeout:
            if predicate():
                print('READY '+description, flush=True)
                return
            print('WAIT '+description, flush=True)
            time.sleep(10)
        raise RuntimeError('Délai dépassé : '+description+'. Corriger puis relancer la même phase.')

    def ready(self, kind, name, ns=None, condition='Ready'):
        obj = self.get(kind, name, ns, optional=True)
        if not obj:return False
        status=obj.get('status',{});generation=obj['metadata'].get('generation',0)
        if kind.lower()=='deployment':
            replicas=obj['spec'].get('replicas',1)
            if status.get('observedGeneration',0)<generation or status.get('updatedReplicas',0)!=replicas or status.get('availableReplicas',0)<replicas:
                return False
        return any(c.get('type') == condition and c.get('status') == 'True' and c.get('observedGeneration',generation)>=generation for c in status.get('conditions', []))

    def snapshot(self):
        out = self.state / 'baseline.json'
        if out.exists():
            print('Sauvegarde initiale conservée : '+str(out), flush=True)
            return
        resources = {}
        for kind, name, ns in [('dsc','default-dsc',None),('dsci','default-dsci',None),('odhdashboardconfig','odh-dashboard-config','redhat-ods-applications'),('configmap','cluster-monitoring-config','openshift-monitoring'),('inferenceservice',self.config['legacy_name'],self.config['legacy_namespace'])]:
            resources['/'.join((kind,ns or '',name))] = self.get(kind,name,ns,optional=True)
        out.write_text(json.dumps({'server':self.journal['server'],'resources':resources},indent=2));out.chmod(0o600)
        print('Sauvegarde initiale créée : '+str(out), flush=True)
