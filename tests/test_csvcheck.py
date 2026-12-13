import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from csvcheck import check_csv, main


class CSVCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'input.csv'

    def report(self, data, **kwargs):
        self.path.write_bytes(data.encode('utf-8') if isinstance(data, str) else data)
        return check_csv(self.path, **kwargs)

    def test_valid(self):
        report = self.report('id,name\n1,A\n2,B\n', required=['name'], key=['id'])
        self.assertTrue(report['ok'])
        self.assertEqual(report['rows'], 2)

    def test_quoted_multiline(self):
        self.assertTrue(self.report('id,note\n1,"hello,\nworld"\n')['ok'])

    def test_bom(self):
        self.assertTrue(self.report('\ufeffid\r\n1\r\n', required=['id'])['ok'])

    def test_empty(self):
        self.assertEqual(self.report('')['issue_counts'], {'missing_header': 1})

    def test_duplicate_header(self):
        self.assertIn('duplicate_header', self.report('id,id\n1,2\n')['issue_counts'])

    def test_blank_header(self):
        self.assertIn('blank_header', self.report('id, \n1,2\n')['issue_counts'])

    def test_missing_column(self):
        self.assertIn('missing_columns', self.report('id\n1\n', required=['name'])['issue_counts'])

    def test_wrong_width(self):
        self.assertEqual(self.report('id,name\n1\n2,B,C\n')['issue_counts'], {'wrong_width': 2})

    def test_blank_key_and_required(self):
        report = self.report('id,name\n ,A\n1,\n', required=['name'], key=['id'])
        self.assertEqual(report['issue_counts'], {'blank_required_value': 2})

    def test_duplicate_composite(self):
        report = self.report('id,date\n1,A\n1,B\n1,A\n', key=['id','date'])
        self.assertEqual(report['issue_counts'], {'duplicate_key': 1})
        self.assertEqual(report['examples'][0]['row'], 4)

    def test_malformed_quote(self):
        self.assertIn('malformed_csv', self.report('id,name\n1,"unfinished\n')['issue_counts'])

    def test_invalid_utf8(self):
        self.assertIn('invalid_utf8', self.report(b'id\n\xff\n')['issue_counts'])

    def test_example_limit(self):
        report = self.report('id,x\n1\n2\n3\n', max_examples=1)
        self.assertEqual(report['issue_counts']['wrong_width'], 3)
        self.assertEqual(len(report['examples']), 1)

    def test_no_cell_values_in_report(self):
        report = self.report('id\nSECRET\nSECRET\n', key=['id'])
        self.assertNotIn('SECRET', json.dumps(report))

    def test_delimiter(self):
        self.assertTrue(self.report('id;name\n1;A\n', delimiter=';', required=['name'])['ok'])

    def test_header_only(self):
        self.assertTrue(self.report('id\n', key=['id'])['ok'])

    def test_cli_exit_codes(self):
        self.path.write_text('id\n1\n1\n', encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([str(self.path), '--key', 'id']), 1)
            self.assertFalse(json.loads(out.getvalue())['ok'])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.path)]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.path.parent / 'missing.csv')]), 2)


if __name__ == '__main__':
    unittest.main()
