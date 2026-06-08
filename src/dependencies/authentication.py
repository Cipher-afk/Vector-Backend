from fastapi.security import HTTPBearer
from utils import decode_token
from fastapi import HTTPException
from fastapi.requests import Request
from .redis_config import is_in_blackist


class TokenBearer(HTTPBearer):
    def __init__(
        self, *, bearerFormat=None, scheme_name=None, description=None, auto_error=True
    ):
        super().__init__(
            bearerFormat=bearerFormat,
            scheme_name=scheme_name,
            description=description,
            auto_error=auto_error,
        )

    async def __call__(self, request: Request):
        cred = await super().__call__(request)
        token = cred.credentials
        token_data = decode_token(token)
        if token_data is None:
            raise HTTPException(status_code=403, detail="Invalid Token")
        if await is_in_blackist(token_data["jti"]):
            return HTTPException(status_code=403, detail="User is logged out")
        self.verify_token(token_data)
        return token_data

    async def verify_token(self, token_data):
        raise NotImplementedError("Use only with child classes")


class AccessTokenBearer(TokenBearer):
    async def verify_token(self, token_data):
        if token_data["expiry"]:
            raise HTTPException(status_code=403, detail="Access Token Required")


class RefreshTokenBearer(TokenBearer):
    async def verify_token(self, token_data):
        if not token_data["expiry"]:
            raise HTTPException(status_code=403, detail="Refresh Token Required")
