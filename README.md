# CSV Contract Check

A small, dependency-free Python command-line utility for checking CSV files before importing them into a data pipeline, spreadsheet or research experiment. It catches structural errors and repeated record keys without modifying the input.

## Quick start

Requires Python 3.10 or later. Download or clone the repository, then run from its root:

```sh
python csvcheck.py examples/valid.csv --required close --key symbol --key date
python csvcheck.py examples/invalid.csv --required close --key symbol --key date
```

On Windows, use `py -3` in place of `python` if needed. No packages or API keys are required.

## Checks

- Missing, blank or duplicate headers
- Missing required columns and blank required values
- Rows with too few or too many fields
- Duplicate single-column or composite record keys
- CSV parser errors and invalid UTF-8

The JSON output contains a pass/fail flag, record count, column names, counts of each issue type, and a bounded list of example record numbers. The input is opened read-only. Cell values are not included in the report, though column names are. Quoted and multiline fields, UTF-8 BOMs and custom delimiters are supported.

```sh
python csvcheck.py data.csv --required email --key id --max-examples 5
python csvcheck.py data.csv --delimiter ';'
```

Exit codes: `0` for a passing check; `1` for validation issues; `2` for an unreadable file or invalid CLI arguments. `--help` lists the options. Required and key column names are exact and case-sensitive; key comparisons use original strings. Record numbering starts with the header at 1 and counts logical CSV records rather than physical text lines.

## Limitations

This tool checks structure and declared key/required-column constraints, not numeric types, dates, business rules, or all possible dialect-specific malformed CSV. Header-only files are valid. The parser stops at unrecoverable encoding/CSV errors; reported counts then cover only processed records. Keys are stored in memory, so very large key sets require sufficient RAM. JSON reports may contain sensitive column names; review before sharing. This is an initial release, not a claim of production adoption or comprehensive data validation.

## Development

```sh
python -m unittest discover -s tests -v
```

The included CI workflow runs tests on Windows and Linux with Python 3.10 and 3.13 when published to GitHub. Contributions are welcome; please include a small synthetic reproduction and a regression test. Never attach private datasets.

Licensed under MIT. Initial implementation prepared with AI assistance; maintainers are responsible for reviewing changes and validating releases.
