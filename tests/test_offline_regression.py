"""Offline checks using only public fictional fixtures."""
import unittest
from demo.cases import get_cases
from demo.server import review_exercise, parse_body

class SyntheticRegression(unittest.TestCase):
    def fixture(self, case_id, finding, disposition):
        case = next(c for c in get_cases() if c['id'] == case_id)
        return dict(case_id=case_id, finding=finding,
                    sources=[s['id'] for s in case['sources'][1:]],
                    rationale='Fictional regression fixture',
                    manual_disposition=disposition, evidence_flag='NONE', elapsed_ms=0)

    def test_declared_review_dispositions(self):
        for case_id, finding, expected in [('PUB01','PASS','PASS'), ('PUB02','GAP','BLOCK'), ('PUB03','UNKNOWN','UNRESOLVED')]:
            with self.subTest(case_id=case_id):
                request = self.fixture(case_id, finding, expected)
                response = review_exercise(request)
                self.assertEqual(response['engine']['disposition'], expected)
                self.assertEqual(len(response['engine']['gate_results']), 8)
                self.assertIs(response['engine']['authorizes_action'], False)
                self.assertEqual(response, review_exercise(request))

    def test_missing_evidence_fails_closed(self):
        request = self.fixture('PUB01','PASS','PASS')
        request['sources'] = []
        self.assertEqual(review_exercise(request)['engine']['disposition'], 'UNRESOLVED')

    def test_invalid_source_rejected(self):
        request = self.fixture('PUB01','PASS','PASS')
        request['sources'] = ['unrecognized']
        with self.assertRaises(ValueError): review_exercise(request)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaises(ValueError): parse_body(b'{"case_id":"PUB01","case_id":"PUB02"}')

    def test_invalid_elapsed_time_rejected(self):
        request = self.fixture('PUB01','PASS','PASS')
        request['elapsed_ms'] = -1
        with self.assertRaises(ValueError): review_exercise(request)

if __name__ == '__main__':
    unittest.main()
