"""CSV import tests."""
from conftest import upload

HEADER = (
    "customer_id,customer_email,customer_name,subject,description,tags,"
    "metadata_source,metadata_browser,metadata_device_type\n"
)


def test_imports_sample_csv_50_tickets(client):
    r = upload(client, "sample_tickets.csv")
    assert r.status_code == 201
    body = r.json()
    assert (body["format"], body["total"], body["successful"], body["failed"]) == ("csv", 50, 50, 0)
    assert len(client.get("/tickets").json()) == 50


def test_invalid_rows_reported_with_row_number_and_field(client):
    body = upload(client, "invalid_tickets.csv").json()
    assert body["total"] == 6 and body["successful"] == 3 and body["failed"] == 3
    by_record = {e["record"]: {d["field"] for d in e["errors"]} for e in body["errors"]}
    assert by_record == {2: {"customer_email"}, 3: {"description"}, 4: {"subject"}}


def test_tags_and_metadata_columns_are_mapped(client):
    row = 'C1,a@b.com,Ann,Hello,"Long enough description",vip;eu,chat,Firefox,mobile\n'
    tid = upload(client, "t.csv", (HEADER + row).encode()).json()["created_ids"][0]
    t = client.get(f"/tickets/{tid}").json()
    assert t["tags"] == ["vip", "eu"]
    assert t["metadata"] == {"source": "chat", "browser": "Firefox", "device_type": "mobile"}


def test_malformed_csv_returns_400(client):
    r = upload(client, "malformed.csv")
    assert r.status_code == 400 and "Malformed CSV" in r.json()["error"]


def test_csv_without_required_header_returns_400(client):
    r = upload(client, "t.csv", b"foo,bar\n1,2\n")
    assert r.status_code == 400 and "header" in r.json()["error"]


def test_csv_row_with_too_many_columns_returns_400(client):
    r = upload(client, "t.csv", (HEADER + "a,b,c,d,e,f,g,h,i,EXTRA\n").encode())
    assert r.status_code == 400 and "too many columns" in r.json()["error"]


def test_empty_and_non_utf8_files_return_400(client):
    assert "empty" in upload(client, "t.csv", b"  \n").json()["error"]
    assert "UTF-8" in upload(client, "t.csv", "customer_email\nä".encode("utf-16")).json()["error"]


def test_header_only_csv_returns_400(client):
    r = upload(client, "t.csv", HEADER.encode())
    assert r.status_code == 400 and "no tickets" in r.json()["error"]
