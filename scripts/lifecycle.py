#!/usr/bin/env python3
"""Vérification, export sans Secrets et remise à zéro ciblée de l'atelier."""
import argparse
import json
import pathlib
import sys
import yaml
from cluster import Cluster, ROOT, LABEL, MANAGER


def can(c, verb, resource, group, namespace):
    sar={'apiVersion':'authorization.k8s.io/v1','kind':'SubjectAccessReview','spec':{
        'user':c.config['username'],'groups':['system:authenticated',c.config['group']],
        'resourceAttributes':{'verb':verb,'resource':resource,'group':group,'namespace':namespace}}}
    return c.oc('create','-f','-','-o','json',data=json.dumps(sar),json_output=True)['status']['allowed']


def verify(c):
    ns=c.config['model_namespace']; results={}
    for kind,name,namespace,condition in [
        ('llminferenceservice',c.config['native_name'],ns,'Ready'),
        ('externalprovider','sopra-llama-provider',ns,'Ready'),
        ('externalmodel',c.config['external_name'],ns,'Ready'),
        ('maasmodelref',c.config['native_name'],ns,'Ready'),
        ('maasmodelref',c.config['external_name'],ns,'Ready'),
        ('maasauthpolicy','sopra-demo-standard-policy','models-as-a-service','Ready'),
        ('maassubscription','sopra-demo-standard','models-as-a-service','Ready'),
        ('aitenant','models-as-a-service','ai-tenants','Ready'),
        ('gateway','maas-default-gateway','openshift-ingress','Programmed'),
        ('lokistack','usage','redhat-ods-monitoring','Ready'),
        ('dsci','default-dsci',None,'MonitoringStackAvailable')]:
        results[kind+'/'+name]=c.ready(kind,name,namespace,condition)
    baseline=json.loads((c.state/'baseline.json').read_text())['resources']
    old=baseline.get('/'.join(('inferenceservice',c.config['legacy_namespace'],c.config['legacy_name'])))
    current=c.get('inferenceservice',c.config['legacy_name'],c.config['legacy_namespace'])
    results['backend_original_spec_preservee']=bool(old and old['spec']==current['spec'])
    results['backend_original_ready']=c.ready('inferenceservice',c.config['legacy_name'],c.config['legacy_namespace'])
    results['utilisateur_sans_droit_gouvernance']=not can(c,'create','maassubscriptions','maas.opendatahub.io','models-as-a-service')
    results['utilisateur_sans_droit_modifier_modele']=not can(c,'update','llminferenceservices','serving.kserve.io',ns)
    results['utilisateur_sans_lecture_secret_provider']=not can(c,'get','secrets','',ns)
    results['lecture_catalogue_projet_consommateur']=can(c,'list','ogxservers','ogx.io',c.config['consumer_namespace'])
    print(json.dumps(results,indent=2,ensure_ascii=False))
    out=ROOT/'evidence/cluster-checks.json';out.write_text(json.dumps(results,indent=2)+'\n')
    return all(results.values())


def export(c, directory):
    directory.mkdir(parents=True,exist_ok=True)
    records=json.loads(c.journal_path.read_text())['objects']
    count=0
    for record in records.values():
        if record['kind'].lower() in ('secret','installplan'):continue
        obj=c.get(record['kind'],record['name'],record['namespace'],optional=True)
        if not obj:continue
        meta=obj['metadata']
        if meta.get('labels',{}).get(LABEL)!=MANAGER:continue
        clean={k:v for k,v in obj.items() if k not in ('metadata','status')}
        clean['metadata']={k:v for k,v in meta.items() if k in ('name','namespace','labels','annotations')}
        clean['metadata'].get('annotations',{}).pop('kubectl.kubernetes.io/last-applied-configuration',None)
        # Cluster allocations cannot be replayed on another cluster.
        if obj['kind']=='Service':
            for key in ('clusterIP','clusterIPs','ipFamilies','ipFamilyPolicy','healthCheckNodePort'):
                clean.get('spec',{}).pop(key,None)
            for port in clean['spec'].get('ports',[]):port.pop('nodePort',None)
        if obj['kind']=='PersistentVolumeClaim':clean.get('spec',{}).pop('volumeName',None)
        target=directory/f"{record['kind']}-{record['namespace'] or 'cluster'}-{record['name']}.yaml"
        target.write_text(yaml.safe_dump(clean,sort_keys=False,allow_unicode=True));count+=1
    print(f'{count} objets exportés sans Secret dans {directory}. Les scripts restent le point d’entrée portable.')


def adopt_governance(c):
    """Re-enroll the two workshop objects recreated through the dashboard after reset."""
    records=json.loads(c.journal_path.read_text())['objects']
    def normalized(value):
        if isinstance(value,dict):return {k:normalized(v) for k,v in value.items()}
        if isinstance(value,list):return sorted((normalized(v) for v in value),key=lambda v:json.dumps(v,sort_keys=True))
        return value
    checked=[]
    for filename in ('authpolicy.yaml','subscription.yaml'):
        desired=c.render(yaml.safe_load((ROOT/'manifests/03-governance'/filename).read_text()))
        kind=desired['kind'];meta=desired['metadata'];name=meta['name'];ns=meta['namespace']
        if kind=='MaaSSubscription':
            for model in desired['spec']['modelRefs']:
                model['tokenRateLimits']=[{'limit':c.config['token_limit'],'window':c.config['token_window']}]
        record=records.get('/'.join((kind,ns,name)))
        if not record or record['before'] is not None:
            raise RuntimeError('Adoption refusée : aucun historique de création par le kit pour '+name)
        current=c.get(kind,name,ns)
        if normalized(current['spec'])!=normalized(desired['spec']):
            raise RuntimeError('Adoption refusée : modèles, bénéficiaires ou limites différents du scénario pour '+name)
        owner=current['metadata'].get('labels',{}).get(LABEL)
        if owner and owner!=MANAGER:raise RuntimeError('Adoption refusée : autre propriétaire pour '+name)
        checked.append((kind,name,ns))
    # Validate both objects before changing either.
    for kind,name,ns in checked:
        c.patch(kind,name,{'metadata':{'labels':{LABEL:MANAGER,'app.kubernetes.io/part-of':'sopra-steria-maas-demo'}}},ns)
    print('Gouvernance UI conforme au scénario ; '+('propriété enregistrée.' if c.apply else 'aucune modification sans --apply.'))


def reset(c, remove_demo=False):
    records=list(json.loads(c.journal_path.read_text())['objects'].values())
    access={'MaaSSubscription','MaaSAuthPolicy'}
    demo_ns={c.config['model_namespace'],c.config['consumer_namespace']}
    order={'MaaSSubscription':0,'MaaSAuthPolicy':1,'MaaSModelRef':2,'ExternalModel':3,'ExternalProvider':4,
           'LLMInferenceService':5,'Route':6,'Deployment':7,'Service':8,'Secret':9,'RoleBinding':10,'Role':11}
    selected=[]
    for r in records:
        is_demo=(r['namespace'] in demo_ns and r['kind']!='Namespace') or (r['kind']=='Group' and r['name']==c.config['group']) or (r['namespace']=='redhat-ods-applications' and r['name'] in ('sopra-vllm-cpu','sopra-cpu-demo'))
        if r['kind'] in access or (remove_demo and is_demo):selected.append(r)
    for r in sorted(selected,key=lambda x:order.get(x['kind'],20)):
        obj=c.get(r['kind'],r['name'],r['namespace'],optional=True)
        if not obj:continue
        if r['before'] is not None or obj['metadata'].get('labels',{}).get(LABEL)!=MANAGER:
            raise RuntimeError('Suppression refusée : ressource préexistante ou sans propriété '+r['name'])
        args=['delete',r['kind'],r['name'],'--wait=true','--timeout=120s']
        if r['namespace']:args+=['-n',r['namespace']]
        print(('DELETE ' if c.apply else 'PLAN DELETE ')+r['kind']+'/'+r['name'],flush=True)
        c.oc(*args,'--dry-run=server',secret=r['kind']=='Secret')
        if c.apply:c.oc(*args,secret=r['kind']=='Secret')
    print('Plateforme, namespaces, stockage partagé, comptes SSO et backend original conservés.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['verify','export','reset-access','remove-demo','adopt-governance'])
    p.add_argument('--apply',action='store_true')
    p.add_argument('--directory',type=pathlib.Path,default=ROOT/'.rendered')
    a=p.parse_args()
    try:
        c=Cluster(a.apply)
        if a.action=='verify':sys.exit(0 if verify(c) else 1)
        elif a.action=='export':export(c,a.directory)
        elif a.action=='adopt-governance':adopt_governance(c)
        else:reset(c,a.action=='remove-demo')
    except RuntimeError as e:sys.exit('ARRÊT : '+str(e))
