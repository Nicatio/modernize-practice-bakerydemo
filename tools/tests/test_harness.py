"""Self-tests of the traceability harness. Standard library only: python3 -m unittest discover -s tools/tests -t ."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from tools import harness

GLOSSARY = {
    'id_formats': {'feature': '^F-([A-Z]{2,8})-([0-9]{3})$',
                   'test': '^T-([A-Z]{2,8})-([0-9]{3})-([A-Z]{3,4})-([0-9]{3})$'},
    'domains': {'AAA': {}, 'BBB': {}},
    'test_types': {'FUNC': '', 'INT': ''},
    'feature_status': ['active', 'retired'],
    'test_status': ['active', 'retired'],
}
MODELS = '''
class Alpha:
    def run(self):
        return 1


class Beta:
    def run(self):
        return 2
'''
TESTFILE = '''
from django.test import TestCase
from .traceability import covers, test_id


class T(TestCase):
    @test_id("T-AAA-001-FUNC-001")
    @covers("F-AAA-001")
    def test_one(self):
        pass
'''


def registry(**over):
    reg = {
        'schema': 1,
        'features': {
            'F-AAA-001': {'name': 'Alpha', 'status': 'active', 'code': ['bakerydemo/app/models.py::Alpha']},
            'F-BBB-001': {'name': 'Beta', 'status': 'active', 'code': ['bakerydemo/app/models.py::Beta', 'bakerydemo/templates/beta.html']},
        },
        'tests': {
            'T-AAA-001-FUNC-001': {'status': 'active', 'features': ['F-AAA-001'],
                                   'locator': 'bakerydemo.tests.test_a.T.test_one'},
        },
        'rules': {'ignore': ['docs/*', '*/__init__.py'], 'global': ['bakerydemo/settings/*'], 'harness': ['tools/*']},
    }
    reg.update(over)
    return reg


class RepoCase(unittest.TestCase):
    """A throw-away repository laid out like the real one."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (harness.ROOT, harness.REGISTRY, harness.GLOSSARY, harness.CHECKLIST)
        harness.ROOT = self.tmp
        harness.REGISTRY = os.path.join(self.tmp, 'docs/traceability/registry.json')
        harness.GLOSSARY = os.path.join(self.tmp, 'docs/traceability/glossary.json')
        harness.CHECKLIST = os.path.join(self.tmp, 'docs/FEATURE_CHECKLIST.md')
        self.write('docs/traceability/glossary.json', json.dumps(GLOSSARY))
        self.write('docs/FEATURE_CHECKLIST.md', '#### F-AAA-001 Alpha\n#### F-BBB-001 Beta\n| x | T-AAA-001-FUNC-001 |\n| y | T-AAA-001-FUNC-002 |\n')
        self.write('bakerydemo/app/models.py', MODELS)
        self.write('bakerydemo/templates/beta.html', '<p>beta</p>')
        self.write('bakerydemo/tests/test_a.py', TESTFILE)
        self.write('docs/traceability/registry.json', json.dumps(registry()))
        subprocess.run(['git', 'init', '-q'], cwd=self.tmp, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A'], cwd=self.tmp, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'init'], cwd=self.tmp, check=True)

    def tearDown(self):
        harness.ROOT, harness.REGISTRY, harness.GLOSSARY, harness.CHECKLIST = self.saved
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        path = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)

    def set_registry(self, reg):
        self.write('docs/traceability/registry.json', json.dumps(reg))

    def errors(self, **kw):
        return harness.validate(quiet=True, **kw)[0]


class ValidateTests(RepoCase):
    def test_consistent_registry_passes(self):
        self.assertEqual(self.errors(), [])

    def test_bad_feature_id_format(self):
        reg = registry()
        reg['features']['F-aaa-1'] = {'name': 'x', 'status': 'active', 'code': ['bakerydemo/app/models.py']}
        self.set_registry(reg)
        self.assertTrue(any('feature id format' in e for e in self.errors()))

    def test_domain_must_be_in_glossary(self):
        reg = registry()
        reg['features']['F-ZZZ-001'] = {'name': 'x', 'status': 'active', 'code': ['bakerydemo/app/models.py']}
        self.set_registry(reg)
        self.assertTrue(any('domain not in glossary' in e for e in self.errors()))

    def test_duplicate_key_in_json(self):
        self.write('docs/traceability/registry.json', '{"features": {"F-AAA-001": {}, "F-AAA-001": {}}, "tests": {}}')
        self.assertTrue(any('duplicate key' in e for e in self.errors()))

    def test_test_pointing_to_unknown_feature(self):
        reg = registry()
        reg['tests']['T-AAA-001-FUNC-001']['features'] = ['F-AAA-001', 'F-AAA-009']
        self.set_registry(reg)
        self.assertTrue(any('unknown feature F-AAA-009' in e for e in self.errors()))

    def test_symbol_that_no_longer_exists(self):
        reg = registry()
        reg['features']['F-AAA-001']['code'] = ['bakerydemo/app/models.py::Gone']
        self.set_registry(reg)
        self.assertTrue(any('symbol not found' in e for e in self.errors()))

    def test_test_function_without_markers(self):
        self.write('bakerydemo/tests/test_a.py', TESTFILE + '\n    def test_two(self):\n        pass\n')
        errs = self.errors()
        self.assertTrue(any('no @test_id' in e for e in errs))
        self.assertTrue(any('no @covers' in e for e in errs))

    def test_decorator_and_registry_must_agree(self):
        self.write('bakerydemo/tests/test_a.py', TESTFILE.replace('@covers("F-AAA-001")', '@covers("F-BBB-001")'))
        self.assertTrue(any('differs from registry features' in e for e in self.errors()))

    def test_test_id_must_be_reserved_in_checklist(self):
        self.write('docs/FEATURE_CHECKLIST.md', '#### F-AAA-001 Alpha\n#### F-BBB-001 Beta\n')
        self.assertTrue(any('not reserved in checklist' in e for e in self.errors()))

    def test_locator_must_exist(self):
        reg = registry()
        reg['tests']['T-AAA-001-FUNC-001']['locator'] = 'bakerydemo.tests.test_a.T.test_missing'
        self.set_registry(reg)
        self.assertTrue(any('locator not found' in e for e in self.errors()))

    def test_feature_missing_from_checklist(self):
        self.write('docs/FEATURE_CHECKLIST.md', '#### F-AAA-001 Alpha\n| x | T-AAA-001-FUNC-001 |\n')
        self.assertTrue(any('in registry but not in checklist' in e for e in self.errors()))

    def test_coverage_gap_is_a_warning_and_an_error_when_strict(self):
        errs, warns = harness.validate(quiet=True)
        self.assertEqual(errs, [])
        self.assertTrue(any('without any test' in w and 'F-BBB-001' in w for w in warns))
        self.assertTrue(any('without any test' in e for e in self.errors(strict=True)))

    def test_deleting_an_id_is_an_error_but_retiring_is_not(self):
        reg = registry()
        del reg['features']['F-BBB-001']
        self.write('docs/FEATURE_CHECKLIST.md', '#### F-AAA-001 Alpha\n| x | T-AAA-001-FUNC-001 |\n')
        self.set_registry(reg)
        self.assertTrue(any('F-BBB-001 existed before and was deleted' in e for e in self.errors()))
        reg = registry()
        reg['features']['F-BBB-001']['status'] = 'retired'
        self.write('docs/FEATURE_CHECKLIST.md', '#### F-AAA-001 Alpha\n#### F-BBB-001 Beta\n| x | T-AAA-001-FUNC-001 |\n')
        self.set_registry(reg)
        self.assertEqual(self.errors(), [])

    def test_unmapped_source_file_is_reported(self):
        self.write('bakerydemo/app/extra.py', 'X = 1\n')
        _, warns = harness.validate(quiet=True)
        self.assertTrue(any('not mapped to any feature: bakerydemo/app/extra.py' in w for w in warns))


class ImpactTests(RepoCase):
    def impact(self, files=None):
        return harness.impact(files=files)

    def test_symbol_change_selects_only_that_feature(self):
        self.write('bakerydemo/app/models.py', MODELS.replace('return 1', 'return 11'))
        plan = self.impact()
        self.assertEqual(plan['features'], {'F-AAA-001'})
        self.assertEqual(plan['tests'], {'bakerydemo.tests.test_a.T.test_one'})
        self.assertFalse(plan['full'])

    def test_change_in_the_other_symbol_selects_a_feature_without_tests(self):
        self.write('bakerydemo/app/models.py', MODELS.replace('return 2', 'return 22'))
        plan = self.impact()
        self.assertEqual(plan['features'], {'F-BBB-001'})
        self.assertEqual(plan['tests'], set())
        self.assertEqual(plan['untested_features'], ['F-BBB-001'])

    def test_module_level_change_affects_every_feature_in_the_file(self):
        self.write('bakerydemo/app/models.py', 'import os\n' + MODELS)
        plan = self.impact()
        self.assertEqual(plan['features'], {'F-AAA-001', 'F-BBB-001'})

    def test_unmapped_file_means_full_regression(self):
        self.write('bakerydemo/app/extra.py', 'X = 1\n')
        plan = self.impact()
        self.assertTrue(plan['full'])

    def test_global_file_means_full_regression(self):
        self.write('bakerydemo/settings/base.py', 'X = 1\n')
        self.assertTrue(self.impact()['full'])

    def test_documentation_only_runs_nothing(self):
        self.write('docs/note.md', 'hi\n')
        plan = self.impact()
        self.assertFalse(plan['full'])
        self.assertEqual(plan['tests'], set())

    def test_changed_test_file_runs_its_own_tests(self):
        self.write('bakerydemo/tests/test_a.py', TESTFILE + '\n# touched\n')
        plan = self.impact()
        self.assertEqual(plan['tests'], {'bakerydemo.tests.test_a.T.test_one'})

    def test_template_change_selects_features_that_list_it(self):
        self.write('bakerydemo/templates/beta.html', '<p>changed</p>')
        self.assertEqual(self.impact()['features'], {'F-BBB-001'})

    def test_child_template_depends_on_its_parent(self):
        self.write('bakerydemo/templates/base.html', '<body>{% block c %}{% endblock %}</body>')
        self.write('bakerydemo/templates/beta.html', '{% extends "base.html" %}{% block c %}beta{% endblock %}')
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A'], cwd=self.tmp, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'tpl'], cwd=self.tmp, check=True)
        self.write('bakerydemo/templates/base.html', '<body class="x">{% block c %}{% endblock %}</body>')
        plan = self.impact()
        self.assertIn('F-BBB-001', plan['features'])          # reached through "extends"
        self.assertFalse(plan['full'])

    def test_dependent_module_is_reached_through_imports(self):
        self.write('bakerydemo/app/views.py', 'from bakerydemo.app.models import Alpha\n')
        reg = registry()
        reg['features']['F-BBB-001']['code'].append('bakerydemo/app/views.py')
        self.set_registry(reg)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'add', '-A'], cwd=self.tmp, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'views'], cwd=self.tmp, check=True)
        self.write('bakerydemo/app/models.py', MODELS.replace('return 1', 'return 11'))   # Alpha only
        self.assertEqual(self.impact()['features'], {'F-AAA-001', 'F-BBB-001'})   # views imports Alpha
        self.write('bakerydemo/app/models.py', MODELS.replace('return 2', 'return 22'))  # Beta only; views does not import it
        self.assertNotIn('F-AAA-001', self.impact()['features'])

    def test_harness_files_trigger_self_tests_not_django_tests(self):
        plan = self.impact(files=['tools/harness.py'])
        self.assertTrue(plan['harness'])
        self.assertFalse(plan['full'])


if __name__ == '__main__':
    unittest.main()
