#!/usr/bin/env python3
"""Provision the workshop's two accounts in the sandbox Keycloak; never reset passwords."""
import argparse
import base64
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

from cluster import Cluster


def provision(c, prepare_browser=False):
    identity=c.get('oauth','cluster')['spec']['identityProviders']
    providers=[x for x in identity if x.get('name')=='rhbk' and x.get('type')=='OpenID']
    if len(providers)!=1:
        raise RuntimeError('Cette commande est réservée à la sandbox Keycloak/rhbk. Pour un autre IdP, utiliser les comptes existants.')
    issuer=providers[0]['openID']['issuer'];base,realm=issuer.rsplit('/realms/',1)
    names=[c.config['username'],c.config['witness_username']]
    if not c.apply:
        print('PLAN : créer seulement les comptes absents '+', '.join(names)+' sur '+issuer)
        return
    admin=c.get('secret','keycloak-initial-admin','keycloak')['data']
    form=urllib.parse.urlencode({'grant_type':'password','client_id':'admin-cli','username':base64.b64decode(admin['username']).decode(),'password':base64.b64decode(admin['password']).decode()}).encode()
    with urllib.request.urlopen(urllib.request.Request(base+'/realms/master/protocol/openid-connect/token',data=form),timeout=25) as r:
        token=json.load(r)['access_token']
    def request(path,method='GET',data=None):
        req=urllib.request.Request(base+'/admin/realms/'+realm+path,method=method,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},data=json.dumps(data).encode() if data is not None else None)
        with urllib.request.urlopen(req,timeout=25) as r:
            body=r.read()
            return json.loads(body) if body else None
    path=c.state/'keycloak-users.credentials.json'
    stored=json.loads(path.read_text()) if path.exists() else {'issuer':issuer,'users':{}}
    if stored['issuer']!=issuer:raise RuntimeError('Les comptes locaux appartiennent à un autre IdP.')
    for name in names:
        users=request('/users?username='+urllib.parse.quote(name)+'&exact=true')
        if users:
            if len(users)!=1 or users[0]['id']!=stored['users'].get(name,{}).get('id'):
                raise RuntimeError('Compte préexistant non géré par ce journal : '+name)
            print('UNCHANGED compte '+name)
            continue
        if name in stored['users']:
            raise RuntimeError('Compte supprimé hors du script. Examiner le journal avant de reprovisionner : '+name)
        password=secrets.token_urlsafe(24)
        request('/users','POST',{'username':name,'enabled':True,'firstName':'Sopra','lastName':'Demo','email':name+'@example.invalid','emailVerified':True,'attributes':{'sopra-maas-demo':['true']},'credentials':[{'type':'password','value':password,'temporary':False}]})
        users=request('/users?username='+urllib.parse.quote(name)+'&exact=true')
        stored['users'][name]={'id':users[0]['id'],'username':name,'password':password}
        path.write_text(json.dumps(stored,indent=2));path.chmod(0o600)
        print('CREATED compte '+name)
    if prepare_browser:
        imported=c.get('keycloakrealmimport','sso','keycloak')
        accounts=[u for u in imported['spec']['realm'].get('users',[]) if u.get('username')=='admin']
        passwords=[v['value'] for u in accounts for v in u.get('credentials',[]) if v.get('type')=='password']
        if len(passwords)!=1:raise RuntimeError('Identifiant administrateur de navigateur indisponible dans le fixture sandbox.')
        p=c.state/'admin.credentials.json';p.write_text(json.dumps({'username':'admin','password':passwords[0]}));p.chmod(0o600)
        print('Identifiant navigateur conservé hors Git, permissions 0600.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--prepare-browser',action='store_true');args=p.parse_args()
    try:provision(Cluster(args.apply),args.prepare_browser)
    except urllib.error.HTTPError as e:raise SystemExit('Erreur IdP HTTP '+str(e.code)+' ; aucune donnée sensible affichée.')
    except RuntimeError as e:raise SystemExit(str(e))
