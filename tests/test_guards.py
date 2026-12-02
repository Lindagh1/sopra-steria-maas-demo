import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from cluster import Cluster
from client import request
from lifecycle import adopt_governance
import yaml


class GuardTests(unittest.TestCase):
    def test_wrong_cluster_stops_before_resource_access(self):
        with patch.dict(os.environ,{'EXPECTED_SERVER':'https://expected:6443','KUBECONFIG':'/private/config'}), \
             patch.object(Cluster,'oc',return_value={'clusters':[{'cluster':{'server':'https://other:6443'}}]}), \
             patch.object(Cluster,'get') as get:
            with self.assertRaisesRegex(RuntimeError,'EXPECTED_SERVER'):Cluster(True)
            get.assert_not_called()

    def test_foreign_object_is_not_adopted(self):
        c=Cluster.__new__(Cluster);c.config={};c.apply=True
        c.get=Mock(return_value={'metadata':{'labels':{}}});c.oc=Mock()
        with self.assertRaisesRegex(RuntimeError,'aucune adoption'):
            c.apply_object({'apiVersion':'v1','kind':'Secret','metadata':{'name':'foreign','namespace':'demo'}})
        c.oc.assert_not_called()

    def test_render_does_not_cascade_overlapping_group_and_user(self):
        c=Cluster.__new__(Cluster);c.config={'group':'tenant-group','username':'tenant-user'}
        self.assertEqual(c.render(['sopra-demo-users','sopra-demo-user']),['tenant-group','tenant-user'])

    def test_curl_secret_stays_off_argv_and_is_redacted_from_response(self):
        with tempfile.TemporaryDirectory() as directory:
            key=pathlib.Path(directory)/'key';key.write_text('sk-oai-example-test');key.chmod(0o600)
            def fake_run(args,**kwargs):
                self.assertNotIn('sk-oai-example-test',' '.join(args))
                self.assertIn('sk-oai-example-test',kwargs['input'])
                pathlib.Path(args[args.index('--output')+1]).write_text('{"message":"sk-oai-example-test"}')
                pathlib.Path(args[args.index('--dump-header')+1]).write_text('HTTP/2 200\nAuthorization: hidden\nratelimit-remaining: 1\n')
                return subprocess.CompletedProcess(args,0,'200','')
            with patch('client.subprocess.run',side_effect=fake_run):
                value=request('https://model.example.com',key,'model')
            self.assertEqual(value['response']['message'],'[REDACTED]')
            self.assertEqual(value['headers'],{'ratelimit-remaining':'1'})

    def test_plain_http_rejected(self):
        with self.assertRaisesRegex(ValueError,'HTTPS'):request('http://example.com','unused')

    def test_ui_adoption_rejects_changed_beneficiaries_before_mutation(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            c=Cluster.__new__(Cluster);c.config={'token_limit':256,'token_window':'1m'};c.apply=True
            c.journal_path=pathlib.Path(directory)/'journal.json'
            records={};objects={}
            for filename in ('authpolicy.yaml','subscription.yaml'):
                obj=yaml.safe_load((root/'manifests/03-governance'/filename).read_text())
                meta=obj['metadata'];records['/'.join((obj['kind'],meta['namespace'],meta['name']))]={'before':None}
                objects[obj['kind']]=obj
            objects['MaaSSubscription']['spec']['owner']['groups']=[{'name':'another-team'}]
            c.journal_path.write_text(json.dumps({'objects':records}))
            c.get=Mock(side_effect=lambda kind,*args:objects[kind]);c.patch=Mock()
            with self.assertRaisesRegex(RuntimeError,'bénéficiaires'):
                adopt_governance(c)
            c.patch.assert_not_called()


if __name__=='__main__':unittest.main()
