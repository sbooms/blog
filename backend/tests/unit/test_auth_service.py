from app.auth.service import create_access_token, decode_access_token, hash_password, verify_password


def test_hash_and_verify_password():
    plain = "testpassword123"
    hashed = hash_password(plain)
    assert verify_password(plain, hashed)
    assert not verify_password("wrongpassword", hashed)


def test_create_and_decode_token():
    token = create_access_token(user_id=1, username="admin")
    payload = decode_access_token(token)
    assert payload["sub"] == 1
    assert payload["username"] == "admin"
    assert "exp" in payload
