import os
from typing import Optional
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

TOKEN_SALT = "tutoria-auth-token-v1"
TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days


class AuthService:
    """Manages password hashing and signed bearer tokens (compatible with legacy server)."""

    def __init__(self):
        secret = os.getenv("AUTH_SECRET_KEY") or "tutoria-dev-secret-change-in-production"
        self.serializer = URLSafeTimedSerializer(secret_key=secret, salt=TOKEN_SALT)

    @staticmethod
    def hash_password(password: str) -> str:
        return generate_password_hash(password)

    @staticmethod
    def verify_password(password_hash: str, password: str) -> bool:
        return check_password_hash(password_hash, password)

    def create_token(self, user_id: str) -> str:
        return self.serializer.dumps({"uid": user_id})

    def verify_token(self, token: str) -> Optional[str]:
        if not token:
            return None
        try:
            data = self.serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
            user_id = data.get("uid") if isinstance(data, dict) else None
            return str(user_id) if user_id else None
        except (BadSignature, SignatureExpired):
            return None

    @staticmethod
    def extract_bearer_token(auth_header: Optional[str]) -> Optional[str]:
        if not auth_header:
            return None
        parts = auth_header.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
            return parts[1].strip()
        return None
