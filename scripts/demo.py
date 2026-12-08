#!/usr/bin/env python3
"""Workshop setup. Defaults to plan; --apply executes the selected phase."""
import argparse
import base64
import json
import hashlib
import secrets
import sys
from string import Template

import yaml
from cluster import Cluster, ROOT
from operator_config import subscription


def operators(c):
    c.snapshot()
    subscriptions=[]
    for p in sorted((ROOT/'manifests/00-platform/operators').glob('*subscription.yaml')):
        obj=subscription(c,p); package=obj['spec']['name']; channel=obj['spec']['channel']
        candidates=c.oc('get','packagemanifest','-n','openshift-marketplace','--field-selector','metadata.name='+package,'-o','json',json_output=True)['items']
        catalogs=[x for x in candidates if x['status'].get('catalogSource')==obj['spec']['source'] and x['status'].get('catalogSourceNamespace')==obj['spec']['sourceNamespace']]
        if len(catalogs)!=1:
            raise RuntimeError(f'Catalogue ambigu ou absent : {package}/{obj["spec"]["source"]}')
        catalog=catalogs[0]
        channels={x['name']:x['currentCSV'] for x in catalog['status']['channels']}
        if channel not in channels:
            raise RuntimeError(f'Canal absent : {package}/{channel}')
        existing=c.get('subscription.operators.coreos.com',obj['metadata']['name'],obj['metadata']['namespace'],optional=True)
        obj['spec'].setdefault('startingCSV', (existing or {}).get('spec',{}).get('startingCSV',channels[channel]))
        subscriptions.append(obj)
    for p in sorted((ROOT/'manifests/00-platform/operators').glob('*namespace.yaml')):
        c.file(p)
    for p in sorted((ROOT/'manifests/00-platform/operators').glob('*operatorgroup.yaml')):
        c.file(p)
    for obj in subscriptions:
        c.apply_object(obj)
    if not c.apply:return
    def installed(obj):
        name=obj['metadata']['name'];ns=obj['metadata']['namespace'];sub=c.get('subscription.operators.coreos.com',name,ns)
        status=sub.get('status',{});ip=status.get('installPlanRef',{}).get('name')
        if ip:
            plan=c.get('installplan',ip,ns)
            if not plan['spec'].get('approved',False):
                csvs=plan['spec'].get('clusterServiceVersionNames',[])
                if obj['spec']['startingCSV'] not in csvs:
                    raise RuntimeError(f'InstallPlan inattendu pour {name}: {csvs}')
                print('Installation des bundles : '+', '.join(csvs),flush=True)
                c.patch('installplan',ip,{'spec':{'approved':True}},ns)
        csv=status.get('installedCSV')
        return bool(csv and c.get('csv',csv,ns).get('status',{}).get('phase')=='Succeeded')
    for obj in subscriptions:
        c.wait(obj['metadata']['name'],lambda obj=obj:installed(obj),900)


def platform(c):
    c.snapshot()
    for name in ('kuadrant-system','sopra-maas-infra','redhat-ai-gateway-infra'):
        c.namespace(name)
    c.file('manifests/00-platform/gatewayclass.yaml')
    c.file('manifests/00-platform/gateway-options.yaml')
    domain=c.get('ingress.config.openshift.io','cluster')['spec']['domain']
    ingress=c.get('ingresscontroller','default','openshift-ingress-operator')
    cert=ingress['spec'].get('defaultCertificate',{}).get('name','router-certs-default')
    if not c.get('secret',cert,'openshift-ingress',optional=True):
        raise RuntimeError('Certificat gateway absent dans openshift-ingress.')
    template=(ROOT/'manifests/00-platform/gateway.yaml.tmpl').read_text()
    c.apply_object(yaml.safe_load(Template(template).substitute(MAAS_HOSTNAME='maas.'+domain,CERT_NAME=cert)))
    c.apply_object({'apiVersion':'route.openshift.io/v1','kind':'Route','metadata':{'name':'maas-default-gateway-https','namespace':'openshift-ingress'},'spec':{'host':'maas.'+domain,'port':{'targetPort':'https'},'tls':{'termination':'passthrough','insecureEdgeTerminationPolicy':'Redirect'},'to':{'kind':'Service','name':'maas-default-gateway-openshift-default','weight':100}}})
    c.file('manifests/00-platform/kuadrant.yaml')
    if c.apply:
        c.wait('Authorino créé',lambda:bool(c.get('authorino','authorino','kuadrant-system',optional=True)))
        c.wait('Service Authorino créé',lambda:bool(c.get('service','authorino-authorino-authorization','kuadrant-system',optional=True)))
        c.patch('service','authorino-authorino-authorization',{'metadata':{'annotations':{'service.beta.openshift.io/serving-cert-secret-name':'authorino-server-cert'}}},'kuadrant-system')
        c.patch('authorino','authorino',{'spec':{'listener':{'tls':{'enabled':True,'certSecretRef':{'name':'authorino-server-cert'}}}}},'kuadrant-system')
        c.wait('Certificat Authorino',lambda:bool(c.get('secret','authorino-server-cert','kuadrant-system',optional=True)))
    secret=c.owned_secret('postgres-creds','sopra-maas-infra')
    if not secret:
        password=secrets.token_urlsafe(32)
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'postgres-creds','namespace':'sopra-maas-infra'},'type':'Opaque','stringData':{'POSTGRES_USER':'maas','POSTGRES_PASSWORD':password,'POSTGRES_DB':'maas'}})
    else:
        password=base64.b64decode(secret['data']['POSTGRES_PASSWORD']).decode()
    if not c.owned_secret('maas-db-config','redhat-ai-gateway-infra'):
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'maas-db-config','namespace':'redhat-ai-gateway-infra'},'type':'Opaque','stringData':{'DB_CONNECTION_URL':'postgresql://maas:'+password+'@postgres.sopra-maas-infra.svc:5432/maas?sslmode=disable'}})
    for kind in ('pvc','service','deployment'):c.file('manifests/00-platform/postgres-'+kind+'.yaml')
    c.wait('PostgreSQL',lambda:c.ready('deployment','postgres','sopra-maas-infra','Available'))
    # Patch only MaaS. Do not replace the DSC or change the existing KServe runtime.
    c.patch('dsc','default-dsc',{'spec':{'components':{'aigateway':{'managementState':'Managed','modelsAsAService':{'managementState':'Managed'}}}}})
    c.wait('CRD MaaS',lambda:bool(c.get('crd','maasmodelrefs.maas.opendatahub.io',optional=True)))
    c.wait('MaaS Ready',lambda:c.ready('dsc','default-dsc',condition='ModelsAsAServiceReady'))
    c.patch('odhdashboardconfig','odh-dashboard-config',{'spec':{'dashboardConfig':{'genAiStudio':True,'modelAsService':True,'externalModels':True,'vLLMDeploymentOnMaaS':True,'observabilityDashboard':True}}},'redhat-ods-applications')


def monitoring(c):
    c.snapshot()
    c.patch('dsci','default-dsci',{'spec':{'monitoring':{'namespace':'redhat-ods-monitoring','metrics':{'replicas':1,'storage':{'size':'5Gi','retention':'7d'}}}}})
    c.wait('MonitoringStack disponible',lambda:c.ready('dsci','default-dsci',condition='MonitoringStackAvailable'))
    c.patch('maastenantconfig','default-tenant',{'spec':{'telemetry':{'enabled':True,'metrics':{'captureUser':True}}}},'models-as-a-service')


def native_runtime_config():
    # The dashboard resolves the deployment's runtime from a same-name,
    # same-namespace config, as it does for deployments created through the UI.
    obj = yaml.safe_load((ROOT/'manifests/02-model/cpu-runtime-config.yaml').read_text())
    meta = obj['metadata']
    meta['annotations']['opendatahub.io/template-name'] = meta['name']
    meta['name'] = 'sopra-qwen-05b'
    meta['namespace'] = 'sopra-maas-models'
    return obj


def native(c):
    c.snapshot()
    for path in ('manifests/01-identity/group.yaml','manifests/01-identity/consumer-project.yaml','manifests/01-identity/genai-reader.yaml','manifests/02-model/namespace.yaml','manifests/02-model/cpu-runtime-config.yaml','manifests/02-model/cpu-hardware-profile.yaml','manifests/02-model/llminferenceservice.yaml','manifests/02-model/maasmodelref.yaml'):
        if path == 'manifests/01-identity/group.yaml' and not c.config['manage_group']:
            c.get('group', c.config['group'])
            print('Groupe existant conservé : '+c.config['group'], flush=True)
            continue
        c.file(path)
        if path == 'manifests/02-model/cpu-runtime-config.yaml':
            c.apply_object(native_runtime_config())
    c.wait('Modèle natif CPU',lambda:c.ready('llminferenceservice',c.config['native_name'],c.config['model_namespace']),1200)
    # Ready also needs governance pairing, which is created in the last phase.
    c.wait('Backend MaaS natif',lambda:c.ready('maasmodelref',c.config['native_name'],c.config['model_namespace'],'RuntimeReady'))


def external(c):
    c.snapshot()
    c.file('manifests/02-model/namespace.yaml')
    ns=c.config['model_namespace']
    credential=c.owned_secret('sopra-llama-provider-key',ns)
    token=base64.b64decode(credential['data']['api-key']).decode() if credential else secrets.token_urlsafe(32)
    if not credential:
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'sopra-llama-provider-key','namespace':ns,'labels':{'inference.llm-d.ai/ipp-managed':'true'}},'stringData':{'api-key':token}})
    elif credential['metadata'].get('labels',{}).get('inference.llm-d.ai/ipp-managed')!='true':
        c.patch('Secret','sopra-llama-provider-key',{'metadata':{'labels':{'inference.llm-d.ai/ipp-managed':'true'}}},ns)
    domain=c.get('ingress.config.openshift.io','cluster')['spec']['domain']
    host='sopra-llama-backend.'+domain
    backend=c.get('service',c.config['legacy_name']+'-predictor',c.config['legacy_namespace'])
    service_port=backend['spec']['ports'][0]
    backend_port=service_port['port']
    if backend['spec'].get('clusterIP')=='None':
        backend_port=service_port.get('targetPort',backend_port)
        if not isinstance(backend_port,int):
            raise RuntimeError('Service headless avec targetPort nommé : résoudre le port du pod avant publication.')
    config={'static_resources':{'listeners':[{'name':'http','address':{'socket_address':{'address':'0.0.0.0','port_value':8080}},'filter_chains':[{'filters':[{'name':'envoy.filters.network.http_connection_manager','typed_config':{'@type':'type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager','stat_prefix':'sopra_backend','route_config':{'name':'backend','virtual_hosts':[{'name':'llama','domains':['*'],'routes':[{'match':{'path':'/healthz'},'direct_response':{'status':200}},{'match':{'prefix':'/','headers':[{'name':'authorization','string_match':{'exact':'Bearer '+token}}]},'route':{'cluster':'llama','timeout':'120s'},'request_headers_to_remove':['authorization']},{'match':{'prefix':'/'},'direct_response':{'status':401}}]}]},'http_filters':[{'name':'envoy.filters.http.router','typed_config':{'@type':'type.googleapis.com/envoy.extensions.filters.http.router.v3.Router'}}]}}]}]}],'clusters':[{'name':'llama','connect_timeout':'5s','type':'STRICT_DNS','load_assignment':{'cluster_name':'llama','endpoints':[{'lb_endpoints':[{'endpoint':{'address':{'socket_address':{'address':c.config['legacy_name']+'-predictor.'+c.config['legacy_namespace']+'.svc.cluster.local','port_value':80}}}}]}]}}]}}
    config['static_resources']['clusters'][0]['load_assignment']['endpoints'][0]['lb_endpoints'][0]['endpoint']['address']['socket_address']['port_value']=backend_port
    config_text=yaml.safe_dump(config)
    current=c.owned_secret('sopra-llama-adapter-config',ns)
    if not current or base64.b64decode(current['data']['envoy.yaml']).decode()!=config_text:
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'sopra-llama-adapter-config','namespace':ns},'stringData':{'envoy.yaml':config_text}})
    for obj in yaml.safe_load_all((ROOT/'manifests/02-external/https-adapter.yaml').read_text()):
        if obj['kind']=='Deployment':
            obj['spec']['template']['metadata'].setdefault('annotations',{})['sopra-demo/config-sha256']=hashlib.sha256(config_text.encode()).hexdigest()
        c.apply_object(obj)
    c.apply_object({'apiVersion':'route.openshift.io/v1','kind':'Route','metadata':{'name':'sopra-llama-backend','namespace':ns},'spec':{'host':host,'to':{'kind':'Service','name':'sopra-llama-adapter'},'port':{'targetPort':'http'},'tls':{'termination':'edge','insecureEdgeTerminationPolicy':'Redirect'}}})
    c.wait('Façade HTTPS authentifiée',lambda:c.ready('deployment','sopra-llama-adapter',ns,'Available'))
    provider=yaml.safe_load((ROOT/'manifests/02-external/provider.yaml').read_text());provider['spec']['endpoint']=host
    provider['metadata'].pop('annotations',None)
    c.apply_object(provider)
    for kind in ('model','maasmodelref'):c.file('manifests/02-external/'+kind+'.yaml')
    for kind,name in [('externalprovider','sopra-llama-provider'),('externalmodel',c.config['external_name']),
                      ('maasmodelref',c.config['external_name'])]:
        condition='RuntimeReady' if kind=='maasmodelref' else 'Ready'
        c.wait('Backend '+kind,lambda kind=kind,name=name,condition=condition:c.ready(kind,name,ns,condition))


def usage(c):
    ns='redhat-ods-monitoring'
    creds=c.owned_secret('sopra-maas-minio-creds',ns)
    if creds:
        password=base64.b64decode(creds['data']['MINIO_ROOT_PASSWORD']).decode()
    else:
        password=secrets.token_urlsafe(32)
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'sopra-maas-minio-creds','namespace':ns},'stringData':{'MINIO_ROOT_USER':'sopra-demo','MINIO_ROOT_PASSWORD':password}})
    if not c.owned_secret('minio-secret',ns):
        c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'minio-secret','namespace':ns},'stringData':{'access_key_id':'sopra-demo','access_key_secret':password,'bucketnames':'loki','endpoint':'http://sopra-maas-minio.'+ns+'.svc:9000','region':'us-east-1'}})
    objs=list(yaml.safe_load_all((ROOT/'manifests/04-observability/object-storage.yaml').read_text()))
    for obj in objs:
        if obj['kind']!='Job':c.apply_object(obj)
    c.wait('Stockage des logs',lambda:c.ready('deployment','sopra-maas-minio',ns,'Available'))
    for obj in objs:
        if obj['kind']=='Job':c.apply_object(obj)
    c.wait('Bucket de logs',lambda:c.ready('job','sopra-maas-create-bucket',ns,'Complete'))
    c.file('manifests/04-observability/lokistack.yaml')
    c.wait('LokiStack',lambda:c.ready('lokistack','usage',ns),900)
    c.patch('configs.maas.opendatahub.io','default',{'spec':{'usageLogging':True}})


def governance(c):
    for path in ('authpolicy.yaml','subscription.yaml'):
        obj=yaml.safe_load((ROOT/'manifests/03-governance'/path).read_text())
        if obj['kind']=='MaaSSubscription':
            for model in obj['spec']['modelRefs']:
                model['tokenRateLimits']=[{'limit':c.config['token_limit'],'window':c.config['token_window']}]
        c.apply_object(obj)
    for kind,name in [('maasauthpolicy','sopra-demo-standard-policy'),('maassubscription','sopra-demo-standard')]:
        c.wait(name,lambda kind=kind,name=name:c.ready(kind,name,'models-as-a-service'))
    for name in (c.config['native_name'],c.config['external_name']):
        c.wait('Publication MaaS '+name,lambda name=name:c.ready('maasmodelref',name,c.config['model_namespace']))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=['snapshot','operators','platform','monitoring','native','external','usage','governance'])
    p.add_argument('--apply',action='store_true',help='Appliquer la phase ; sans ce paramètre, afficher le plan.')
    a=p.parse_args();c=Cluster(a.apply)
    if a.phase=='snapshot':c.snapshot()
    else:globals()[a.phase](c)


if __name__=='__main__':
    try:main()
    except (RuntimeError,KeyError) as e:
        print('ARRÊT : '+str(e),file=sys.stderr);sys.exit(1)
