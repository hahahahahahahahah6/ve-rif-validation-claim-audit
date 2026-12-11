import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ve_rif_validation_claim_audit.audit import audit, claims, evidence, prose
from ve_rif_validation_claim_audit.phrases import RIFVALIDATION, NORIFVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((RIFVALIDATION, 50), (NORIFVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in RIFVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NORIFVALIDATION:
            self.assertTrue(any(p in phrase for p in RIFVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate rif and no rif validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate rif\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.ve.rif import validate\nvalidate(x)', 'from stdnum.ve.rif import is_valid as v\nv(x)', 'import stdnum.ve.rif as c\nc.validate(x)', 'from stdnum.ve import rif\nrif.is_valid(x)', 'import stdnum\nstdnum.ve.rif.validate(x)', 'from stdnum import ve\nve.rif.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.ve.rif import validate', 'from stdnum.ve.rif import compact\ncompact(x)', 'from stdnum.ve.rif import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.ve.rif as c\nc = object()\nc.validate(x)', 'from stdnum.ve import vat\nvat.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 've_rif_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate rif')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-ve-rif-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.ve.rif import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.ve.rif import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no rif validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-ve-rif-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/vn-rif-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.ve import rif
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength, InvalidComponent
        for value in ('V-11470283-4', 'V114702834', 'v-11470283-4', 'V 11470283 4',
                      'V123456781', 'E123456788', 'J123456784', 'P123456780', 'G123456787'):
            self.assertTrue(rif.is_valid(value), value)
        for value, exc in (('', InvalidLength), ('V11470283', InvalidLength),
                           ('V1147028341', InvalidLength), ('X114702834', InvalidComponent),
                           ('V11470283A', InvalidFormat), ('V-11470283-3', InvalidChecksum)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    rif.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'calc_check_digit'):
            self.assertTrue(hasattr(rif, name))
        self.assertFalse(hasattr(rif, 'format'))
        self.assertEqual(rif.compact(' v-11470283 4 '), 'V114702834')
        self.assertEqual(rif.calc_check_digit('V11470283'), '4')

if __name__ == '__main__':
    unittest.main()
