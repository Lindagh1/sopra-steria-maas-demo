#!/usr/bin/env python3
"""Contrôles bloquants en lecture seule avant l'installation complète du laboratoire."""
import sys
import yaml
from cluster import Cluster, ROOT, LABEL, MANAGER
from operator_config import subscription


def check(c):
    errors = []

    def run(label, action):
        try:
            if action() is False:
                raise RuntimeError('condition non satisfaite')
            print('OK '+label, flush=True)
        except (RuntimeError, KeyError, ValueError) as e:
            errors.append(label+': '+str(e))

    run('droits de préparation plateforme', lambda: c.oc('auth','can-i','*','*','--all-namespaces') == 'yes')
    for kind, name, ns in [('dsc','default-dsc',None), ('dsci','default-dsci',None),
                           ('odhdashboardconfig','odh-dashboard-config','redhat-ods-applications')]:
        run(kind+'/'+name, lambda k=kind,n=name,s=ns: bool(c.get(k,n,s)))
    for name in ('llminferenceservices.serving.kserve.io', 'llminferenceserviceconfigs.serving.kserve.io',
                 'gateways.gateway.networking.k8s.io', 'gatewayclasses.gateway.networking.k8s.io'):
        run('CRD '+name, lambda n=name: bool(c.get('crd',n)))

    run('StorageClass sélectionnée '+c.config['storage_class'], lambda: bool(c.get('storageclass',c.config['storage_class'])))
    # MonitoringStack metrics storage is still allocated by its default class.
    def default_storage():
        classes=c.get('storageclass')['items']
        return sum(any(x['metadata'].get('annotations',{}).get(k)=='true' for k in
                       ('storageclass.kubernetes.io/is-default-class','storageclass.beta.kubernetes.io/is-default-class'))
                   for x in classes) == 1
    run('une StorageClass par défaut pour le stockage de métriques', default_storage)
    run('domaine ingress', lambda: bool(c.get('ingress.config.openshift.io','cluster')['spec']['domain']))
    def certificate():
        ingress=c.get('ingresscontroller','default','openshift-ingress-operator')
        name=ingress['spec'].get('defaultCertificate',{}).get('name','router-certs-default')
        return bool(c.get('secret',name,'openshift-ingress'))
    run('certificat ingress disponible', certificate)
    # This RHOAI 3.5 kit uses COO/DSCI, not the separate OpenShift UWM stack.
    # The monitoring phase installs/configures it; readiness is checked afterwards.
    def rhoai_monitoring():
        dsci=c.get('dsci','default-dsci')
        return dsci['spec'].get('monitoring',{}).get('managementState','Managed') == 'Managed'
    run('monitoring RHOAI géré via DSCI', rhoai_monitoring)
    run('backend externe Ready', lambda: c.ready('inferenceservice',c.config['legacy_name'],c.config['legacy_namespace']))
    def backend_port():
        service=c.get('service',c.config['legacy_name']+'-predictor',c.config['legacy_namespace'])
        ports=service['spec'].get('ports',[])
        if not ports:
            return False
        return service['spec'].get('clusterIP')!='None' or isinstance(ports[0].get('targetPort',ports[0]['port']),int)
    run('Service du backend externe et port utilisable', backend_port)
    if not c.config['manage_group']:
        def iam_group():
            group=c.get('group',c.config['group'])
            users=group.get('users') or []
            if c.config['username'] not in users or c.config['witness_username'] in users:
                raise RuntimeError('le groupe doit contenir le consommateur et exclure le témoin ; corriger dans IAM')
            return True
        run('groupe IAM existant et membres du scénario', iam_group)

    for path in sorted((ROOT/'manifests/00-platform/operators').glob('*subscription.yaml')):
        sub=subscription(c,path)
        def catalog(sub=sub):
            spec=sub['spec']
            items=c.oc('get','packagemanifest','-n','openshift-marketplace','--field-selector',
                       'metadata.name='+spec['name'],'-o','json',json_output=True)['items']
            matches=[x for x in items if x['status'].get('catalogSource')==spec['source'] and
                     x['status'].get('catalogSourceNamespace')==spec['sourceNamespace']]
            if len(matches)!=1:
                return False
            channel=next((x for x in matches[0]['status']['channels'] if x['name']==spec['channel']),None)
            if channel is None:
                return False
            available={x['name'] for x in channel.get('entries',[])} | {channel.get('currentCSV')}
            if spec['startingCSV'] not in available:
                raise RuntimeError('CSV épinglé absent du canal : '+spec['startingCSV'])
            return True
        run('catalogue/canal '+sub['spec']['name'], catalog)

    # Catch known ownership collisions before creating any of the seven phases.
    objects=[]
    for path in sorted((ROOT/'manifests').rglob('*.yaml')):
        if path.name=='group.yaml' and not c.config['manage_group']:
            continue
        objects.extend(c.render(x) for x in yaml.safe_load_all(path.read_text()) if x)
    extras=[('gateway','maas-default-gateway','openshift-ingress'),
            ('route','maas-default-gateway-https','openshift-ingress'),
            ('secret','postgres-creds','sopra-maas-infra'),
            ('secret','maas-db-config','redhat-ai-gateway-infra'),
            ('secret','sopra-llama-provider-key',c.config['model_namespace']),
            ('secret','sopra-llama-adapter-config',c.config['model_namespace']),
            ('route','sopra-llama-backend',c.config['model_namespace']),
            ('llminferenceserviceconfig',c.config['native_name'],c.config['model_namespace']),
            ('secret','sopra-maas-minio-creds','redhat-ods-monitoring'),
            ('secret','minio-secret','redhat-ods-monitoring')]
    for obj in objects:
        kind=obj['kind']
        if kind=='Namespace':
            continue
        if '/' in obj['apiVersion']:
            kind+='.'+obj['apiVersion'].split('/')[0]
        extras.append((kind,obj['metadata']['name'],obj['metadata'].get('namespace')))
    for kind,name,ns in extras:
        def owned(k=kind,n=name,s=ns):
            obj=c.get(k,n,s,optional=True)
            if obj and obj['metadata'].get('labels',{}).get(LABEL)!=MANAGER:
                raise RuntimeError('objet préexistant non géré ; conserver son propriétaire et adapter les phases')
            return True
        run('disponibilité '+kind+'/'+name, owned)
    if errors:
        raise RuntimeError('Prérequis incomplets, aucune mutation du cluster :\n- '+'\n- '.join(errors))
    print('Contrôles préalables réussis. Les capacités, images, DNS/TLS externes et parcours utilisateur restent à valider en exécution.')
    return True


if __name__=='__main__':
    try:
        check(Cluster(False))
    except (RuntimeError, KeyError, ValueError, OSError, yaml.YAMLError) as e:
        sys.exit('ARRÊT : '+str(e))
