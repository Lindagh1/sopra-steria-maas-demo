#!/usr/bin/env python3
"""Préparer des compteurs réels une seule fois par séance et par cluster."""
import argparse
import datetime
import fcntl
import json
import re
import sys
import time

from cluster import Cluster
from client import request


def prepare(c, session, key_file, apply=False, call=request, pause=time.sleep):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', session):
        raise RuntimeError('Nom de séance invalide : lettres, chiffres, tirets ; 64 caractères maximum.')
    if c.config['token_limit'] != 256 or c.config['token_window'] != '1m':
        raise RuntimeError('Cette préparation bornée attend le quota du kit : 256 tokens / 1m. Aucun quota modifié.')
    directory=c.state/'usage-sessions'
    directory.mkdir(exist_ok=True, mode=0o700)
    output=directory/(session+'.json')
    with (directory/(session+'.lock')).open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Cette séance est déjà en cours de préparation.')
        if output.exists():
            previous=json.loads(output.read_text())
            if previous['status']=='complete':
                print('UNCHANGED : séance déjà préparée ; aucun nouvel appel. '+str(output))
                return previous
            raise RuntimeError('Séance interrompue ou en échec ; aucun renvoi automatique. Examiner '+str(output)+
                               ' puis choisir un nouveau nom de séance si de nouveaux appels sont voulus.')
        route=c.get('route','maas-default-gateway-https','openshift-ingress')
        base_url='https://'+route['spec']['host']
        models=['publishers/'+c.config['model_namespace']+'/models/'+c.config['native_name'],c.config['external_name']]
        if not apply:
            print('PLAN : jusqu’à 9 appels par modèle, incluant la reprise après quota ; HTTPS '+base_url)
            print('Aucun appel sans --apply. Résultats privés : '+str(output))
            return None
        result={'cluster_uid':c.state.name, 'session':session, 'base_url':base_url,
                'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'status':'running', 'calls':[]}
        def save():
            temp=output.with_suffix('.tmp')
            temp.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
            temp.chmod(0o600)
            temp.replace(output)
        # Persist intent BEFORE any HTTP call: an interrupted response must not be replayed blindly.
        save()
        def send(model):
            value=call(base_url,key_file,model,48,
                       'Explain in two short sentences what an API is and give a simple example. This is a technical workshop demonstration.')
            result['calls'].append(value)
            save()
            print(model+': HTTP '+str(value['http_status']), flush=True)
            return value['http_status']
        try:
            for model in models:
                successful=False
                limited=False
                for _ in range(8):
                    status=send(model)
                    if status==200:
                        successful=True
                    elif status==429:
                        limited=True
                        break
                    else:
                        raise RuntimeError('Inférence refusée ou indisponible : HTTP '+str(status))
                if not limited:
                    raise RuntimeError('Pas de 429 dans la série bornée ; vérifier l’abonnement et la limite.')
                print('Attente de la prochaine fenêtre de quota (65 secondes).', flush=True)
                pause(65)
                if send(model)!=200 or not successful:
                    raise RuntimeError('Séquence 200 → 429 → 200 non obtenue ; conserver les résultats pour diagnostic.')
            calls=result['calls']
            result['summary']={'requests':len(calls),
                               'successful_requests':sum(x['http_status']==200 for x in calls),
                               'rate_limited_requests':sum(x['http_status']==429 for x in calls),
                               'response_total_tokens':sum(x['response'].get('usage',{}).get('total_tokens',0)
                                                           for x in calls if x['http_status']==200 and isinstance(x['response'],dict))}
            result['status']='complete'
            result['finished_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
            save()
        except BaseException:
            result['status']='interrupted'
            save()
            raise
        print(json.dumps(result['summary'], ensure_ascii=False))
        print('Actualiser Usage (logs) comme consommateur, All usage (logs) comme admin ; Last 6 hours, filtres All.')
        return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--session', required=True, help='Identifiant stable de cette répétition, par exemple atelier-20261202')
    p.add_argument('--key-file', required=True, help='Clé MaaS du consommateur dans un fichier privé 0600')
    p.add_argument('--apply', action='store_true')
    args=p.parse_args()
    try:
        prepare(Cluster(False), args.session, args.key_file, args.apply)
    except (RuntimeError, ValueError, OSError) as e:
        sys.exit('ARRÊT : '+str(e))
