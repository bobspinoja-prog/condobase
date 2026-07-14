from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ImportErrorItem(BaseModel):
    row: int
    message: str


class ImportReport(BaseModel):
    total_rows: int
    created: int
    updated: int
    skipped: int
    errors: list[ImportErrorItem]


class ImportPreviewItem(BaseModel):
    row: int
    status: str
    message: str | None = None
    data: dict


class ImportPreviewReport(BaseModel):
    total_rows: int
    valid_rows: int
    duplicate_rows: int
    error_rows: int
    rows: list[ImportPreviewItem]


class BackupResponse(BaseModel):
    filename: str
    path: str
    created_at: datetime
    size_bytes: int
    checksum_sha256: str


class BackupIntegrityResponse(BaseModel):
    filename: str
    checksum_sha256: str
    expected_checksum_sha256: str | None
    valid: bool
