from app.core.security import create_access_token, decode_token, hash_password, verify_password


def test_hash_password_and_verify() -> None:
    hashed = hash_password("admin123")

    assert hashed != "admin123"
    assert verify_password("admin123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_create_and_decode_access_token() -> None:
    token = create_access_token("1", "admin")
    payload = decode_token(token)

    assert payload["sub"] == "1"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"

