"""Dependency-free CSV structure and key validation."""
import argparse
import csv
import json
import sys
from pathlib import Path

__version__ = '1.0.0'


def check_csv(path, required=(), key=(), delimiter=',', max_examples=20):
    """Return a bounded, value-free report. Row numbers are logical CSV records."""
    counts = {}
    examples = []
    rows = 0
    seen = set()
    header = []

    def issue(code, row, columns=()):
        counts[code] = counts.get(code, 0) + 1
        if len(examples) < max_examples:
            examples.append({'code': code, 'row': row, 'columns': list(columns)})

    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        try:
            header = next(reader, [])
            if not header:
                issue('missing_header', 1)
            else:
                if any(not name.strip() for name in header):
                    issue('blank_header', 1)
                if len(set(header)) != len(header):
                    issue('duplicate_header', 1)
                missing = list(dict.fromkeys(name for name in (*required, *key) if name not in header))
                if missing:
                    issue('missing_columns', 1, missing)
                valid_header = not any(code in counts for code in ('blank_header', 'duplicate_header', 'missing_columns'))
                positions = {name: i for i, name in enumerate(header)}
                for row in reader:
                    rows += 1
                    number = rows + 1
                    if len(row) != len(header):
                        issue('wrong_width', number)
                        continue
                    if not valid_header:
                        continue
                    blank = [name for name in dict.fromkeys((*required, *key)) if not row[positions[name]].strip()]
                    if blank:
                        issue('blank_required_value', number, blank)
                    if key and not any(name in blank for name in key):
                        value = tuple(row[positions[name]] for name in key)
                        if value in seen:
                            issue('duplicate_key', number, key)
                        seen.add(value)
        except csv.Error:
            issue('malformed_csv', rows + 2 if header else 1)
        except UnicodeError:
            issue('invalid_utf8', None)
    return {'ok': not counts, 'rows': rows, 'columns': header, 'issue_counts': counts, 'examples': examples}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--required', action='append', default=[], metavar='COLUMN', help='Required nonblank column; repeat as needed.')
    parser.add_argument('--key', action='append', default=[], metavar='COLUMN', help='Unique nonblank key column; repeat for a composite key.')
    parser.add_argument('--delimiter', default=',', help='Single-character field delimiter.')
    parser.add_argument('--max-examples', type=int, default=20)
    parser.add_argument('--version', action='version', version=__version__)
    args = parser.parse_args(argv)
    if len(args.delimiter) != 1 or args.delimiter in '\r\n\x00"':
        parser.error('delimiter must be one character other than quote, newline, or NUL')
    if args.max_examples < 0:
        parser.error('--max-examples must be nonnegative')
    try:
        report = check_csv(args.file, args.required, args.key, args.delimiter, args.max_examples)
    except OSError as exc:
        print(f'Cannot read input ({type(exc).__name__}).', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
