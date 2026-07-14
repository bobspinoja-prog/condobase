from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class Unit:
    id: int | None = None
    condominium_id: int | None = None
    condominium: str = ""
    block_letter: str = ""
    lot_number: str = ""
    street_name: str = ""
    house_number: str = ""
    resident_name: str = ""
    owner_name: str = ""
    landlord_name: str = ""
    phone: str = ""
    email: str = ""
    notes: str = ""
    status: str = "ativo"
    created_at: str = ""
    updated_at: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "condominium_id": self.condominium_id,
            "condominium": self.condominium,
            "block_letter": self.block_letter,
            "lot_number": self.lot_number,
            "street_name": self.street_name,
            "house_number": self.house_number,
            "resident_name": self.resident_name,
            "owner_name": self.owner_name,
            "landlord_name": self.landlord_name,
            "phone": self.phone,
            "email": self.email,
            "notes": self.notes,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
