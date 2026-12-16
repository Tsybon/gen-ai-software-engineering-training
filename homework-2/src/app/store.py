"""Thread-safe in-memory ticket repository."""
from threading import Lock
from uuid import UUID

from .models import Ticket

# shortcut: in-memory only, data lost on restart; swap for a DB if persistence is needed.


class TicketStore:
    def __init__(self) -> None:
        self._items: dict[UUID, Ticket] = {}
        self._lock = Lock()

    def save(self, ticket: Ticket) -> Ticket:
        with self._lock:
            self._items[ticket.id] = ticket
        return ticket

    def get(self, ticket_id: UUID) -> Ticket | None:
        return self._items.get(ticket_id)

    def delete(self, ticket_id: UUID) -> bool:
        with self._lock:
            return self._items.pop(ticket_id, None) is not None

    def all(self) -> list[Ticket]:
        with self._lock:
            return list(self._items.values())
