import csv
import io


def parse_csv(content: bytes) -> tuple[list, list, str]:
    text = content.decode("utf-8-sig")
    sample = text[:8192]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = ","

    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    fieldnames = list(reader.fieldnames or [])
    rows = list(reader)
    return rows, fieldnames, delimiter
