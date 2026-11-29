"""XML import tests."""
from conftest import upload

TICKET = (
    "<ticket><customer_id>C1</customer_id><customer_email>a@b.com</customer_email>"
    "<customer_name>Ann</customer_name><subject>Hi</subject>"
    "<description>Long enough description</description>"
    "<tags><tag>vip</tag><tag> </tag></tags>"
    "<metadata><source>email</source><device_type>tablet</device_type></metadata></ticket>"
)


def test_imports_sample_xml_30_tickets(client):
    body = upload(client, "sample_tickets.xml").json()
    assert (body["format"], body["total"], body["successful"]) == ("xml", 30, 30)


def test_nested_tags_and_metadata_parsed(client):
    tid = upload(client, "t.xml", f"<tickets>{TICKET}</tickets>".encode()).json()["created_ids"][0]
    t = client.get(f"/tickets/{tid}").json()
    assert t["tags"] == ["vip"]
    assert t["metadata"]["source"] == "email" and t["metadata"]["device_type"] == "tablet"


def test_invalid_records_reported(client):
    body = upload(client, "invalid_tickets.xml").json()
    assert body["total"] == 6 and body["successful"] == 1 and body["failed"] == 5


def test_malformed_xml_returns_400(client):
    r = upload(client, "malformed.xml")
    assert r.status_code == 400 and "Malformed XML" in r.json()["error"]


def test_wrong_root_element_returns_400(client):
    r = upload(client, "t.xml", f"<orders>{TICKET}</orders>".encode())
    assert r.status_code == 400 and "<tickets>" in r.json()["error"]


def test_entity_expansion_attack_is_rejected(client):
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE t [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>'
        "<tickets><ticket><subject>&b;</subject></ticket></tickets>"
    )
    r = upload(client, "t.xml", bomb.encode())
    assert r.status_code == 400 and "Malformed XML" in r.json()["error"]
