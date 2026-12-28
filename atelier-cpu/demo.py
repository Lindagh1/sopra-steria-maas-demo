#!/usr/bin/env python3
"""Atelier MaaS 3.5. Le mode plan n'écrit rien sur le cluster."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
NS = 'sopra-models'
Q = 'qwen3-06b-cpu'
LABEL = 'atelier.maas.example/owner'
OWNER = 'lab-cpu-v1'
GW = 'maas-default-gateway'
GNS = 'openshift-ingress'
GUIDE = 'https://github.com/rh-aiservices-bu/rhoai-maas-guide.git'
GROUPS = {'standard':'user2','premium':'user3','limite':'user4'}
PROJECTS = [('sopra-developer-standard','Sopra Developer Standard'),
            ('sopra-developer-premium','Sopra Developer Premium'),
            ('sopra-dev-limite','Developer Limité')]

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def output(*args):
    return subprocess.check_output(args, text=True).strip()

def oc(*args):
    return output('oc', *args)

def get(kind, name, ns=None):
    raw = oc('get', kind, name, *(['-n',ns] if ns else []), '-o','json','--ignore-not-found')
    return json.loads(raw) if raw else {}

def resource(obj):
    group = obj['apiVersion'].split('/')[0]
    return obj['kind'].lower()+('.'+group if '/' in obj['apiVersion'] else '')

def docs(name):
    return list(yaml.safe_load_all((ROOT/'yaml'/name).read_text()))

def native(items):
    # Ne jamais reprendre les offres génériques du guide.
    candidates = [i for i in items if i and i.get('kind')=='LLMInferenceService']
    require(len(candidates)==1,'Attendu exactement un LLMInferenceService Qwen dans le guide.')
    item = candidates[0]
    old = item['metadata']['name']
    require('qwen' in old.lower() and 'Qwen/Qwen3-0.6B' in str(item['spec']), 'Source Qwen inattendue')
    item['metadata'].update(name=Q,namespace=NS)
    item['metadata'].setdefault('labels',{})['opendatahub.io/dashboard']='true'
    item['metadata'].setdefault('annotations',{})['openshift.io/display-name']='Qwen3 0.6B CPU'
    def adapt(o):
        if isinstance(o,list):return [adapt(v) for v in o]
        if isinstance(o,dict):return {k:adapt(v) for k,v in o.items()}
        if isinstance(o,str):
            if o==old:return Q
            return o.replace('publishers/llm/models/'+old,'publishers/'+NS+'/models/'+Q)
        return o
    item['spec']=adapt(item['spec'])
    require(GW in str(item['spec']), 'Gateway différente dans le guide. Examiner le YAML.')
    return item

def manifest(api,kind,name,ns=None,**fields):
    m={'name':name}
    if ns:m['namespace']=ns
    return dict(apiVersion=api,kind=kind,metadata=m,**fields)

def plan(q):
    result=[]
    for name,title in [(NS,'Model serving')]+PROJECTS:
        obj=manifest('v1','Namespace',name)
        obj['metadata'].update(annotations={'openshift.io/display-name':title},
                               labels={'opendatahub.io/dashboard':'true','opendatahub.io/generated-namespace':'true'})
        if name==NS:obj['metadata']['labels']['maas.opendatahub.io/gateway-access']='true'
        result.append(obj)
    for (tier,user),(ns,_) in zip(GROUPS.items(),PROJECTS):
        result.append(manifest('user.openshift.io/v1','Group','sopra-'+tier,users=[user]))
        result.append(manifest('rbac.authorization.k8s.io/v1','RoleBinding','atelier-editeur',ns,
            roleRef=dict(kind='ClusterRole',name='edit',apiGroup='rbac.authorization.k8s.io'),
            subjects=[dict(kind='User',name=user,apiGroup='rbac.authorization.k8s.io')]))
    result += [q]+docs('05-natif.yaml')+docs('01-modele.yaml')+docs('04-tls.yaml')+docs('02-externe.yaml')
    for f in ['03-admin.yaml','06-qwen-admin.yaml','user2-standard.yaml','user3-premium.yaml','user4-limite.yaml']:
        result+=docs(f)
    for item in result:
        item['metadata'].setdefault('labels',{})[LABEL]=OWNER
    return result

def guard(item):
    m=item['metadata']
    current=get(resource(item),m['name'],m.get('namespace'))
    if current:
        require(current['metadata'].get('labels',{}).get(LABEL)==OWNER,
                'Collision avec un objet hors atelier : '+resource(item)+'/'+m['name'])
        if item['kind']=='Group':
            require(current.get('users')==item['users'],'Groupe modifié hors atelier, vérifier les adhésions')
    return bool(current)

def apply(item):
    exists=guard(item)
    args=['oc','apply','--server-side','--field-manager=atelier-maas'] if exists else ['oc','create','--field-manager=atelier-maas']
    for flags in [['--dry-run=server'],[]]:
        subprocess.run(args+flags+['--validate=strict','-f','-'],input=json.dumps(item),text=True,check=True)
    if item['kind'] in ('LLMInferenceService','InferenceService','MaaSModelRef','MaaSSubscription','MaaSAuthPolicy'):
        m=item['metadata']
        subprocess.run(['oc','wait',resource(item)+'/'+m['name'],'-n',m['namespace'],
                        '--for=condition=Ready','--timeout=20m'],check=True)

def notebook(host):
    require(re.fullmatch(r'[A-Za-z0-9.-]+',host) and '.' in host,'Hostname HTTPS explicite requis')
    raw=(ROOT/'client.ipynb').read_text().replace('maas.example.invalid',host)
    return json.loads(raw)

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('mode',choices=['plan','install','deploy','verify'])
    arg.add_argument('--guide',type=Path,default=ROOT/'.guide')
    arg.add_argument('--server',help='URL exacte de l’API du cluster cible')
    arg.add_argument('--capture-user',action='store_true',help='Activer les métriques nominatives, sandbox dédiée uniquement')
    a=arg.parse_args()
    guide=a.guide.resolve()
    require((guide/'scripts/setup-maas.sh').is_file(),'Guide absent. Voir README.md.')
    rev=output('git','-C',str(guide),'rev-parse','HEAD')
    print('Révision du guide',rev,flush=True)
    raw=oc('kustomize',str(guide/'manifests/05-maas-models/qwen3-06b'))
    objects=plan(native(yaml.safe_load_all(raw)))
    dest=ROOT/'generated'
    dest.mkdir(exist_ok=True)
    (dest/'plan.yaml').write_text(yaml.safe_dump_all(objects,sort_keys=False))
    (dest/'revision.txt').write_text(rev+'\n')
    print('Plan local',len(objects),'objets. Les changements du socle amont sont séparés.')
    if a.mode=='plan':return
    server=oc('whoami','--show-server')
    require(a.server==server and server.startswith('https://'),'Indiquer --server avec la cible oc exacte')
    print('Cluster',server,'identité',oc('whoami'),flush=True)
    if a.mode=='install':
        require(not output('git','-C',str(guide),'status','--porcelain'),'Guide modifié')
        require(output('git','-C',str(guide),'remote','get-url','origin').removesuffix('.git')==GUIDE[:-4],'Origine inattendue')
        subprocess.run(['bash','scripts/setup-maas.sh','--rhoai-version','3.5','--skip-models','--skip-verify','--with-observability','--to-phase','7'],cwd=guide,check=True)
    gateway=get('gateways.gateway.networking.k8s.io',GW,GNS)
    require(any(c['type']=='Programmed' and c['status']=='True' for c in gateway.get('status',{}).get('conditions',[])),'Gateway absente ou non programmée')
    listeners=[l for l in gateway['spec']['listeners'] if l['port']==443 and l['protocol']=='HTTPS']
    require(len(listeners)==1,'Vérifier le listener de la Gateway')
    l=listeners[0]
    selector=l.get('allowedRoutes',{}).get('namespaces',{})
    require(selector.get('from')=='Selector' and selector.get('selector',{}).get('matchLabels')=={'maas.opendatahub.io/gateway-access':'true'} and not selector['selector'].get('matchExpressions'),'Sélecteur de namespaces différent. Adapter les labels avant publication.')
    nb=notebook(l.get('hostname',''))
    require(get('namespace','models-as-a-service'),'Tenant par défaut manquant')
    for crd in ('llminferenceservices.serving.kserve.io','inferenceservices.serving.kserve.io','destinationrules.networking.istio.io','externalproviders.inference.opendatahub.io','externalmodels.inference.opendatahub.io','maasmodelrefs.maas.opendatahub.io','maassubscriptions.maas.opendatahub.io','maasauthpolicies.maas.opendatahub.io'):
        require(get('crd',crd),'CRD absente '+crd)
    if a.mode=='verify':
        for item in objects:
            m=item['metadata']
            obj=get(resource(item),m['name'],m.get('namespace'))
            require(obj and guard(item),'Absent '+m['name'])
            if item['kind'] in ('LLMInferenceService','InferenceService','MaaSModelRef','MaaSSubscription','MaaSAuthPolicy'):
                require(any(c['type']=='Ready' and c['status']=='True' for c in obj.get('status',{}).get('conditions',[])),m['name']+' non prêt')
    else:
        for obj in objects:guard(obj)
        for obj in objects:apply(obj)
        if a.capture_user:
            kind='maastenantconfigs.maas.opendatahub.io'
            ns='models-as-a-service'
            require(get(kind,'default-tenant',ns),'Identifier manuellement le MaasTenantConfig du tenant (voir guide).')
            patch={'spec':{'telemetry':{'enabled':True,'metrics':{'captureUser':True}}}}
            subprocess.run(['oc','patch',kind,'default-tenant','-n',ns,'--type=merge','-p',json.dumps(patch)],check=True)
    (dest/'MaaS-user2.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1))
    print('Contrôler le domaine',l['hostname'],'puis ouvrir generated/MaaS-user2.ipynb. Recette des comptes et Usage dans docs/DEMO.md.')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError,KeyError) as e:
        sys.exit('Arrêt. Vérifier la dernière étape puis relancer. '+str(e))
