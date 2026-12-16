"""Data validation tests for the Ticket model."""
import pytest
from pydantic import ValidationError

from app.models import Category, Priority, Status, Ticket, TicketCreate, TicketUpdate


def test_valid_ticket_gets_defaults(payload):
    t = Ticket(**TicketCreate(**payload).model_dump())
    assert t.status is Status.NEW and t.category is Category.OTHER and t.priority is Priority.MEDIUM
    assert t.id and t.created_at.tzinfo is not None and t.resolved_at is None


@pytest.mark.parametrize("email", ["plainaddress", "a@", "@b.com", "a b@c.com"])
def test_rejects_invalid_email(payload, email):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {"customer_email": email})


@pytest.mark.parametrize("subject", ["", "   ", "x" * 201])
def test_subject_length_1_to_200(payload, subject):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {"subject": subject})


def test_subject_boundaries_accepted(payload):
    assert TicketCreate(**payload | {"subject": "x"}).subject == "x"
    assert len(TicketCreate(**payload | {"subject": "x" * 200}).subject) == 200


@pytest.mark.parametrize("description", ["x" * 9, "x" * 2001])
def test_description_length_10_to_2000(payload, description):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {"description": description})


@pytest.mark.parametrize("field,value", [
    ("category", "hardware"), ("priority", "critical"), ("status", "open"),
])
def test_rejects_unknown_enum_values(payload, field, value):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {field: value})


@pytest.mark.parametrize("meta", [{"source": "fax"}, {"device_type": "watch"}, {"extra": 1}])
def test_rejects_invalid_metadata(payload, meta):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {"metadata": meta})


def test_rejects_missing_required_fields():
    with pytest.raises(ValidationError) as err:
        TicketCreate()
    missing = {e["loc"][0] for e in err.value.errors()}
    assert {"customer_id", "customer_email", "customer_name", "subject", "description"} <= missing


def test_rejects_unknown_fields(payload):
    with pytest.raises(ValidationError):
        TicketCreate(**payload | {"hacker": True})


def test_tags_are_trimmed_and_empty_removed(payload):
    assert TicketCreate(**payload | {"tags": [" vip ", "", "  "]}).tags == ["vip"]
    assert TicketUpdate(tags=[" a ", ""]).tags == ["a"]
    assert TicketUpdate().tags is None
