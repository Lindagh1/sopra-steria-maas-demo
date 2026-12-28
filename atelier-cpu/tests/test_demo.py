import unittest, json, ast
from unittest.mock import patch
import demo
def fixture():
    return dict(apiVersion='serving.kserve.io/v1alpha2',kind='LLMInferenceService',metadata={'name':'qwen3-06b','namespace':'llm'},spec={'model':{'uri':'hf://Qwen/Qwen3-0.6B','name':'qwen3-06b'},'router':{'gateway':{'refs':[{'name':demo.GW}]}}})
class Test(unittest.TestCase):
    def setUp(self):
        self.items=demo.plan(demo.native([fixture(),{'kind':'MaaSSubscription','spec':{'owner':'system:authenticated'}}]))
    def test_scopes(self):
        raw=json.dumps(self.items)
        for word in ('system:authenticated','REPLACE_','user1','opentlc.com','sha256~'):
            self.assertNotIn(word,raw)
        self.assertEqual(len(self.items),len(set((demo.resource(o),o['metadata'].get('namespace'),o['metadata']['name']) for o in self.items)))
        self.assertEqual([o['users'] for o in self.items if o['kind']=='Group'],[['user2'],['user3'],['user4']])
        self.assertEqual({o['metadata']['name'] for o in self.items if o['kind']=='MaaSModelRef'},{demo.Q,'smollm2-external'})
    def test_offers(self):
        sub,auth=[{o['metadata']['name']:o['spec'] for o in self.items if o['kind']==kind} for kind in ['MaaSSubscription','MaaSAuthPolicy']]
        self.assertEqual(set(sub),set(auth))
        self.assertEqual(len(sub),5)
        for name,s in sub.items():
            self.assertEqual(auth[name]['subjects'],s['owner'])
            self.assertEqual(len(s['modelRefs']),2 if name=='sopra-premium' else 1)
            for m in s['modelRefs']:
                self.assertIn({'name':m['name'],'namespace':demo.NS},auth[name]['modelRefs'])
                self.assertEqual(m['tokenRateLimits'],[dict(window='1m',limit={'sopra-premium':5000,'sopra-limite':100}.get(name,1000))])
    def test_ownership(self):
        with patch.object(demo,'get',return_value={'metadata':{'labels':{}}}):
            with self.assertRaises(ValueError):demo.guard(self.items[0])
    def test_invalid_source(self):
        for v in [[],[fixture(),fixture()]]:
            with self.assertRaises(ValueError):demo.native(v)
    def test_notebook(self):
        with self.assertRaises(ValueError):demo.notebook('bad/path')
        nb=demo.notebook('maas.example.org')
        self.assertIn('https://maas.example.org/v1',json.dumps(nb))
        for c in nb['cells']:
            if c['cell_type']=='code':
                self.assertFalse(c['outputs'])
                ast.parse(''.join('    pass\n' if '%pip' in l else l for l in c['source']))
    def test_plan_replay(self):
        self.assertEqual(self.items,demo.plan(demo.native([fixture()])))
if __name__=='__main__':unittest.main()
