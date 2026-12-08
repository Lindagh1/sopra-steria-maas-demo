"""Installation guards exercised without a real cluster or credentials."""
import copy
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
from cluster import Cluster, LABEL, MANAGER, ROOT
from demo import native, external, governance
from preflight import check
from check_idempotence import fingerprint
from operator_config import subscription


class PortabilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = pathlib.Path(self.directory.name)
        self.config_path = self.root / 'demo.yaml'
        self.config = yaml.safe_load((ROOT / 'config/demo.yaml').read_text())
        self.config_path.write_text(yaml.safe_dump(self.config))
        self.output = redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def cluster(self, uid='cluster-one', storage='storage-one', apply=True, defaults=None):
        def get(kind, name=None, ns=None, **kwargs):
            if kind == 'namespace':
                return {'metadata': {'uid': uid}}
            if kind == 'lokistack':
                return None
            if kind == 'storageclass':
                return {'items': [{'metadata': {'name': name, 'annotations': {
                    'storageclass.kubernetes.io/is-default-class': 'true'}}}
                    for name in (defaults if defaults is not None else [storage])]}
            raise AssertionError('Unexpected read: ' + kind)
        with patch.dict(os.environ, {'KUBECONFIG': '/private/config', 'EXPECTED_SERVER': 'https://test:6443',
                                     'DEMO_CONFIG': str(self.config_path)}), \
             patch('cluster.ROOT', self.root), patch.object(Cluster, 'get', side_effect=get), \
             patch.object(Cluster, 'oc', return_value={'clusters': [{'cluster': {'server': 'https://test:6443'}}]}):
            return Cluster(apply)

    def test_two_clusters_get_separate_parameters_and_stable_reruns(self):
        first = self.cluster()
        second = self.cluster(uid='cluster-two', storage='storage-two')
        repeated = self.cluster(storage='new-default')
        self.assertNotEqual(first.state, second.state)
        self.assertEqual(second.config['storage_class'], 'storage-two')
        self.assertEqual(repeated.config['storage_class'], 'storage-one')
        self.assertEqual(first.config, repeated.config)

    def test_read_only_check_does_not_pin_parameters(self):
        c = self.cluster(apply=False)
        self.assertFalse((c.state / 'parameters.json').exists())

    def test_changed_installation_names_are_rejected(self):
        self.cluster()
        self.config['model_namespace'] = 'another-project'
        self.config_path.write_text(yaml.safe_dump(self.config))
        with self.assertRaisesRegex(RuntimeError, 'model_namespace'):
            self.cluster()

    def test_quota_can_be_changed_without_changing_installation_identity(self):
        self.cluster()
        self.config['token_limit'] = 512
        self.config_path.write_text(yaml.safe_dump(self.config))
        self.assertEqual(self.cluster().config['token_limit'], 512)

    def test_missing_or_ambiguous_default_storage_stops(self):
        for defaults in ([], ['one', 'two']):
            with self.subTest(defaults=defaults), self.assertRaisesRegex(RuntimeError, 'une seule StorageClass'):
                self.cluster(defaults=defaults)

    def test_existing_owned_loki_storage_is_preserved_during_upgrade(self):
        c = Cluster.__new__(Cluster)
        c.state = self.root
        c.config = copy.deepcopy(self.config)
        c.apply = True
        c.get = Mock(return_value={'metadata': {'labels': {LABEL: MANAGER}},
                                  'spec': {'storageClassName': 'original-storage'}})
        c.resolve_parameters()
        self.assertEqual(c.config['storage_class'], 'original-storage')
        self.assertEqual(c.get.call_count, 1)

    def test_pvc_keeps_its_class_and_new_pvc_gets_selected_class(self):
        for existing in (None, 'old-storage'):
            with self.subTest(existing=existing):
                c = Cluster.__new__(Cluster)
                c.config = {'storage_class': 'new-storage'}
                c.apply = True
                c.get = Mock(return_value=None if existing is None else {
                    'metadata': {'labels': {LABEL: MANAGER}}, 'spec': {'storageClassName': existing}})
                c.oc = Mock(return_value='configured')
                c.remember = Mock()
                c.apply_object({'apiVersion': 'v1', 'kind': 'PersistentVolumeClaim',
                                'metadata': {'name': 'data'}, 'spec': {'accessModes': ['ReadWriteOnce']}})
                sent = json.loads(c.oc.call_args.kwargs['data'])
                self.assertEqual(sent['spec']['storageClassName'], existing or 'new-storage')

    def test_existing_iam_group_is_only_read(self):
        c = Mock(config={**self.config, 'manage_group': False})
        native(c)
        self.assertNotIn('manifests/01-identity/group.yaml', [x.args[0] for x in c.file.call_args_list])
        c.get.assert_called_once_with('group', self.config['group'])

    def test_witness_is_rendered_in_both_role_bindings(self):
        c = Cluster.__new__(Cluster)
        c.config = {**self.config, 'witness_username': 'other-witness'}
        for filename in ('consumer-project.yaml', 'genai-reader.yaml'):
            objects = list(yaml.safe_load_all((ROOT / 'manifests/01-identity' / filename).read_text()))
            bindings = [c.render(x) for x in objects if x['kind'] == 'RoleBinding']
            self.assertTrue(bindings)
            for binding in bindings:
                self.assertIn('other-witness', [x['name'] for x in binding['subjects']])

    def preflight_cluster(self, conflict=False, ready=True, manage_group=True):
        c = Mock(config={**self.config, 'storage_class': 'storage', 'manage_group': manage_group})
        c.ready.return_value = ready
        def oc(*args, **kwargs):
            if args[0] == 'auth':
                return 'yes'
            package = args[args.index('--field-selector') + 1].split('=', 1)[1]
            subscriptions = [yaml.safe_load(p.read_text()) for p in
                             (ROOT / 'manifests/00-platform/operators').glob('*subscription.yaml')]
            spec = next(x['spec'] for x in subscriptions if x['spec']['name'] == package)
            return {'items': [{'status': {'catalogSource': spec['source'],
                    'catalogSourceNamespace': spec['sourceNamespace'], 'channels': [{'name': spec['channel'],
                    'currentCSV': spec['startingCSV']}]}}]}
        c.oc.side_effect = oc
        def get(kind, name=None, ns=None, optional=False):
            if optional:
                if conflict and name == 'postgres-creds':
                    return {'metadata': {'labels': {}}}
                return None
            if kind == 'storageclass' and name is None:
                return {'items': [{'metadata': {'annotations': {'storageclass.kubernetes.io/is-default-class': 'true'}}}]}
            if kind == 'configmap':
                raise AssertionError('The RHOAI COO stack does not require the OpenShift UWM ConfigMap')
            if kind == 'service':
                return {'spec': {'clusterIP': '10.0.0.1', 'ports': [{'port': 80}]}}
            if kind == 'group':
                return {'users': [self.config['username']]}
            return {'metadata': {}, 'spec': {'domain': 'apps.test'}}
        c.get.side_effect = get
        c.render.side_effect = lambda value: value
        return c

    def test_preflight_succeeds_without_mutating_cluster(self):
        c = self.preflight_cluster(manage_group=False)
        self.assertTrue(check(c))
        c.apply_object.assert_not_called()
        c.patch.assert_not_called()
        self.assertTrue(all(x.args[0] in ('get', 'auth') for x in c.oc.call_args_list))

    def test_preflight_collects_conflicts_and_unready_backend(self):
        c = self.preflight_cluster(conflict=True, ready=False)
        with self.assertRaises(RuntimeError) as error:
            check(c)
        self.assertIn('backend externe Ready', str(error.exception))
        self.assertIn('postgres-creds', str(error.exception))
        c.apply_object.assert_not_called()
        c.patch.assert_not_called()

    def test_missing_tracked_object_cannot_produce_a_passing_fingerprint(self):
        c = Mock(journal_path=self.root / 'journal.json')
        c.journal_path.write_text(json.dumps({'objects': {'Role/ns/access': {
            'kind': 'Role', 'name': 'access', 'namespace': 'ns'}}}))
        c.get.return_value = None
        with self.assertRaisesRegex(RuntimeError, 'Objet journalisé absent'):
            fingerprint(c)

    def test_operator_override_is_explicit_and_does_not_change_default_manifest(self):
        path=ROOT/'manifests/00-platform/operators/rhcl-subscription.yaml'
        original=path.read_text()
        c=Mock(config={'operator_csvs':{'rhcl-operator':'rhcl-operator.v1.4.5'}})
        self.assertEqual(subscription(c,path)['spec']['startingCSV'],'rhcl-operator.v1.4.5')
        self.assertEqual(subscription(Mock(config={}),path)['spec']['startingCSV'],'rhcl-operator.v1.4.4')
        self.assertEqual(path.read_text(),original)

    def test_preflight_rejects_unavailable_operator_pin(self):
        c=self.preflight_cluster()
        c.config['operator_csvs']={'rhcl-operator':'rhcl-operator.v0.0.0'}
        with self.assertRaisesRegex(RuntimeError,'CSV épinglé absent'):
            check(c)
        c.apply_object.assert_not_called()

    def test_native_first_install_does_not_wait_for_governance(self):
        c=Mock(config=self.config)
        c.ready.side_effect=lambda kind,name,ns,condition='Ready': kind=='llminferenceservice' or condition=='RuntimeReady'
        c.wait.side_effect=lambda description,predicate,*args:self.assertTrue(predicate(),description)
        native(c)

    def test_external_first_install_does_not_wait_for_governance(self):
        c=Mock(config=self.config)
        c.owned_secret.side_effect=lambda name,ns: {'metadata':{'labels':{'inference.llm-d.ai/ipp-managed':'true'}},
                                                  'data':{'api-key':'dGVzdA=='}} if name=='sopra-llama-provider-key' else None
        c.get.side_effect=lambda kind,*args: {'spec':{'domain':'apps.test'}} if kind=='ingress.config.openshift.io' else {'spec':{'ports':[{'port':8080}]}}
        c.ready.side_effect=lambda kind,name,ns,condition='Ready': kind!='maasmodelref' or condition=='RuntimeReady'
        c.wait.side_effect=lambda description,predicate,*args:self.assertTrue(predicate(),description)
        external(c)

    def test_governance_waits_for_both_published_models(self):
        c=Mock(config=self.config)
        c.wait.side_effect=lambda description,predicate,*args:predicate()
        governance(c)
        checks=[call.args for call in c.ready.call_args_list if call.args[0]=='maasmodelref']
        self.assertEqual(checks,[('maasmodelref',self.config['native_name'],self.config['model_namespace']),
                                 ('maasmodelref',self.config['external_name'],self.config['model_namespace'])])


if __name__ == '__main__':
    unittest.main()
