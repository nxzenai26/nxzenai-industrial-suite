import csv
import io

from shared.csv_security import neutralize_csv_row, neutralize_spreadsheet_formula


def test_formula_prefixes_and_bypasses_are_neutralized():
    dangerous = ['=1+1', '+2', '-3', '@SUM(A1:A2)', '  =cmd', '\t+cmd', '\r\n-cmd', '\ufeff@cmd', '\x00=cmd']
    for value in dangerous:
        assert neutralize_spreadsheet_formula(value) == "'" + value


def test_numeric_values_and_normal_text_are_preserved_in_csv():
    values = [12, 3.5, 0, 'ordinary', "'already safe"]
    assert neutralize_csv_row(values) == values
    output = io.StringIO()
    csv.writer(output).writerow(neutralize_csv_row(['\t=cmd', 42]))
    parsed = next(csv.reader(io.StringIO(output.getvalue())))
    assert parsed == ["'\t=cmd", '42']
