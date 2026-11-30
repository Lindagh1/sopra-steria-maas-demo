#!/usr/bin/env python3
"""Appels OpenAI avec curl. Aucun compte administrateur ni oc nécessaire."""
import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import tempfile
import time
import urllib.parse


def request(base_url, key_file, model=None, max_tokens=32, prompt='Say hello in one short sentence.'):
    url=urllib.parse.urlsplit(base_url)
    if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('Utiliser une URL HTTPS sans identifiants ni paramètres.')
    key_path=pathlib.Path(key_file)
    if key_path.stat().st_mode & 0o077:
        raise ValueError('Le fichier clé doit être privé : chmod 600 <fichier>.')
    key=key_path.read_text().strip()
    if not re.fullmatch(r'[A-Za-z0-9_~.\-]+',key):
        raise ValueError('Format de clé invalide.')
    with tempfile.TemporaryDirectory(prefix='maas-client-') as directory:
        body=pathlib.Path(directory)/'body';headers=pathlib.Path(directory)/'headers'
        args=['curl','--silent','--show-error','--connect-timeout','15','--max-time','120',
              '--config','-','--output',str(body),'--dump-header',str(headers),'--write-out','%{http_code}',
              base_url.rstrip('/')+('/v1/chat/completions' if model else '/v1/models')]
        config='header = "Authorization: Bearer '+key+'"\n'
        if model:
            payload=pathlib.Path(directory)/'request.json'
            payload.write_text(json.dumps({'model':model,'messages':[{'role':'user','content':prompt}],
                                           'max_tokens':max_tokens,'temperature':0,'stream':False}))
            args+=['--header','Content-Type: application/json','--data-binary','@'+str(payload)]
        result=subprocess.run(args,input=config,text=True,capture_output=True)
        if result.returncode:raise RuntimeError('curl : '+result.stderr.replace(key,'[REDACTED]'))
        raw=body.read_text().replace(key,'[REDACTED]')
        try:response=json.loads(raw)
        except json.JSONDecodeError:response=raw[:2000]
        visible_headers={}
        for line in headers.read_text().splitlines():
            if ':' in line:
                name,value=line.split(':',1)
                if name.lower().startswith(('ratelimit','x-ratelimit','retry-after')):visible_headers[name]=value.strip()
        return {'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'http_status':int(result.stdout),
                'model':model,'headers':visible_headers,'response':response}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['models','chat','rate-limit'])
    parser.add_argument('--base-url',required=True)
    parser.add_argument('--key-file',required=True)
    parser.add_argument('--model')
    parser.add_argument('--max-tokens',type=int,default=32)
    parser.add_argument('--prompt',default='Say hello in one short sentence.')
    parser.add_argument('--output',type=pathlib.Path)
    args=parser.parse_args()
    if args.action!='models' and not args.model:parser.error('--model requis')
    if not 1<=args.max_tokens<=256:parser.error('--max-tokens doit être compris entre 1 et 256')
    results=[]
    def call():
        value=request(args.base_url,args.key_file,args.model if args.action!='models' else None,args.max_tokens,args.prompt)
        results.append(value);print(json.dumps(value,ensure_ascii=False),flush=True)
        return value['http_status']
    status=call()
    success=status==200
    if args.action=='rate-limit':
        for _ in range(19):
            if status!=200:break
            status=call()
        limited=status==429
        if limited:
            print('HTTP 429 observé ; attente de 65 secondes, puis un nouvel appel.',flush=True)
            time.sleep(65);status=call()
        success=success and limited and status==200
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    raise SystemExit(0 if success else 1)


if __name__=='__main__':main()
