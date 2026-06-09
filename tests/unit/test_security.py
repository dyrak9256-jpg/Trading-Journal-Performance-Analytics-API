# tests/unit/test_security.py
import pytest
from app.utils.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    decode_access_token
)


def test_password_hashing():
    password = "SecurePassword123"
    hashed = get_password_hash(password)
    
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_creation_and_decoding():
    payload = {"sub": "test@example.com"}
    token = create_access_token(data=payload)
    
    assert token is not None
    assert isinstance(token, str)
    
    decoded = decode_access_token(token)
    
    assert decoded is not None
    assert decoded["sub"] == "test@example.com"
    assert "exp" in decoded


def test_invalid_token_decoding():
    invalid_token = "invalid.token.here"
    decoded = decode_access_token(invalid_token)
    
    assert decoded is None