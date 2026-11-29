"""Parse CSV / JSON / XML files into raw ticket dicts. Validation happens later via TicketCreate."""
import csv
import io
import json
from typing import Any
from xml.etree.ElementTree import Element, ParseError

from defusedxml import DefusedXmlException
from defusedxml.ElementTree import fromstring

SUPPORTED_FORMATS = ("csv", "json", "xml")
METADATA_FIELDS = ("source", "browser", "device_type")


class ImportFormatError(ValueError):
    """File cannot be parsed at all (as opposed to an invalid single record)."""


def detect_format(filename: str | None, content_type: str | None) -> str:
    ext = (filename or "").rsplit(".", 1)[-1].lower() if filename and "." in filename else ""
    if ext in SUPPORTED_FORMATS:
        return ext
    ct = (content_type or "").lower()
    for fmt in SUPPORTED_FORMATS:
        if fmt in ct:
            return fmt
    raise ImportFormatError(
        f"Unsupported file type '{filename}'. Use one of: {', '.join(SUPPORTED_FORMATS)}"
    )


def _decode(content: bytes) -> str:
    if not content.strip():
        raise ImportFormatError("File is empty")
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportFormatError("File must be UTF-8 encoded") from exc


def _split_tags(value: str | None) -> list[str]:
    if not value:
        return []
    sep = ";" if ";" in value else ","
    return [t.strip() for t in value.split(sep) if t.strip()]


def _compact(record: dict[str, Any]) -> dict[str, Any]:
    """Drop empty values so model defaults apply."""
    return {k: v for k, v in record.items() if v not in (None, "")}


def parse_csv(content: bytes) -> list[dict[str, Any]]:
    text = _decode(content)
    reader = csv.DictReader(io.StringIO(text), strict=True)
    if not reader.fieldnames or "customer_email" not in reader.fieldnames:
        raise ImportFormatError("CSV must have a header row including 'customer_email'")
    records = []
    try:
        for row in reader:
            if None in row:
                raise ImportFormatError(f"CSV line {reader.line_num}: too many columns")
            row = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in row.items()}
            metadata = _compact({f: row.pop(f"metadata_{f}", None) for f in METADATA_FIELDS})
            record = _compact(row)
            record["tags"] = _split_tags(row.get("tags"))
            if metadata:
                record["metadata"] = metadata
            records.append(record)
    except csv.Error as exc:
        raise ImportFormatError(f"Malformed CSV: {exc}") from exc
    return records


def parse_json(content: bytes) -> list[dict[str, Any]]:
    try:
        data = json.loads(_decode(content))
    except json.JSONDecodeError as exc:
        raise ImportFormatError(f"Malformed JSON at line {exc.lineno}: {exc.msg}") from exc
    if isinstance(data, dict) and isinstance(data.get("tickets"), list):
        data = data["tickets"]
    if not isinstance(data, list):
        raise ImportFormatError("JSON must be an array of tickets or {\"tickets\": [...]}")
    return data


def _xml_ticket(el: Element) -> dict[str, Any]:
    record: dict[str, Any] = {}
    for child in el:
        if child.tag == "tags":
            record["tags"] = [t.text.strip() for t in child if t.text and t.text.strip()]
        elif child.tag == "metadata":
            record["metadata"] = _compact({m.tag: (m.text or "").strip() for m in child})
        else:
            record[child.tag] = (child.text or "").strip()
    return _compact(record) | ({"tags": record["tags"]} if "tags" in record else {})


def parse_xml(content: bytes) -> list[dict[str, Any]]:
    try:
        root = fromstring(_decode(content))
    except (ParseError, DefusedXmlException) as exc:
        raise ImportFormatError(f"Malformed XML: {exc}") from exc
    if root.tag != "tickets":
        raise ImportFormatError("XML root element must be <tickets>")
    return [_xml_ticket(el) for el in root if el.tag == "ticket"]


PARSERS = {"csv": parse_csv, "json": parse_json, "xml": parse_xml}


def parse(content: bytes, fmt: str) -> list[dict[str, Any]]:
    records = PARSERS[fmt](content)
    if not records:
        raise ImportFormatError("File contains no tickets")
    return records
