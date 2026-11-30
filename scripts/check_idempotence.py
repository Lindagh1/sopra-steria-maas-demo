#!/usr/bin/env python3
"""Répète une installation déjà prête et compare UID, spec et empreintes des Secrets."""
import hashlib
import json
import subprocess
import sys
from cluster import Cluster, ROOT


def fingerprint(c):
    records=json.loads(c.journal_path.read_text())['objects'];result={}
    for key,r in records.items():
        o=c.get(r['kind'],r['name'],r['namespace'],optional=True)
        if not o:continue
        selected={k:v for k,v in o.items() if k in ('spec','data','stringData','users','roleRef','subjects','rules')}
        result[key]={'uid':o['metadata']['uid'],'generation':o['metadata'].get('generation'),
                     'content_sha256':hashlib.sha256(json.dumps(selected,sort_keys=True).encode()).hexdigest()}
    return result


if __name__=='__main__':
    if sys.argv[1:]!=['--apply']:
        print('Ce contrôle réapplique toutes les phases sur une installation déjà prête. Utiliser --apply.');sys.exit(0)
    c=Cluster(True);before=fingerprint(c)
    for phase in ['operators','platform','monitoring','native','external','usage','governance']:
        subprocess.run([sys.executable,str(ROOT/'scripts/demo.py'),phase,'--apply'],check=True)
    after=fingerprint(c)
    differences=[key for key in sorted(set(before)|set(after)) if before.get(key)!=after.get(key)]
    result={'objects_compared':len(after),'changed_objects':differences,'passed':not differences}
    (ROOT/'evidence/idempotence.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));sys.exit(0 if not differences else 1)
