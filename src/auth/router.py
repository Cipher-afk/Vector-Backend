from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from .service import UserService
from .models import SignupModel, LoginModel
from .db_models import User
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from db_config import get_session
from dependencies.authentication import AccessTokenBearer, RefreshTokenBearer
from dependencies.redis_config import is_in_blackist, add_to_blacklist
from utils import (
    create_tokens,
    create_safe_token,
    decode_safe_token,
    send_email_verification_message,
    send_password_reset_message,
    create_token,
)
from datetime import timedelta, datetime
from fastapi.responses import JSONResponse, Response
from fastapi_mail.errors import ConnectionErrors
from config import settings
from typing import Optional


router = APIRouter()
service = UserService()


async def verification_email(user_data: dict, link, bg: BackgroundTasks):
    try:
        recipients = [user_data["email"]]
        bg.add_task(send_email_verification_message, recipients, link, "Vector.com")
        return JSONResponse(
            content={
                "Message": "Email Verification Email Sent",
                "Resolution": "Please Verify Your email to continue".title(),
            }
        )
    except Exception as e:
        return JSONResponse(
            content={
                "Message": "Failed to Send Email Verification Message",
                "Resolution": f"Resolve this {e} to resend",
            }
        )
    except ConnectionErrors as e:
        raise HTTPException(status_code=403, detail="Network error please try again")
        print(e)


@router.post("/register")
async def create_user(
    user_info: SignupModel,
    bg: BackgroundTasks,
    ref: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
):
    try:
        new_user = await service.signup(
            user_info=user_info,
            session=session,
            referrer=ref,
        )
        if ref is not None:
            await service.add_referral(
                referrer_username=ref, users_username=new_user.username, session=session
            )
        user_data = {
            "email": new_user.email,
            "username": new_user.username,
            "phone": new_user.phone_number,
            "referrer": ref,
        }
        if not new_user.is_verified:
            safe_token = create_safe_token(user_data=user_data)
            link = f"{settings.DOMAIN_NAME}/auth/v1/verify_user/{safe_token}"
            response = await verification_email(user_data=user_data, link=link, bg=bg)
            return response
        tokens = create_tokens(
            user_data=user_data, refresh=True, expiry=timedelta(days=2)
        )
        response = JSONResponse(
            content={
                "email": new_user.email,
                "username": new_user.username,
                "phone": new_user.phone_number,
                "tokens": tokens,
            }
        )
        response.set_cookie(
            key="refresh_token",
            value=tokens["refresh_token"],
            expires=datetime.now + timedelta(days=2),
        )

        return response
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/login")
async def login(
    user_info: LoginModel,
    bg: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    user = await service.login(login_info=user_info, session=session)
    user_data = {
        "email": user.email,
        "username": user.username,
        "phone": user.phone_number,
        "referrer": user.referrer if user.referrer is not None else None,
    }
    if not user.is_verified:
        safe_token = create_safe_token(user_data=user_data)
        link = f"{settings.DOMAIN_NAME}/auth/v1/verify_user/{safe_token}"
        response = await verification_email(user_data=user_data, link=link, bg=bg)
        return response
    tokens = create_tokens(user_data=user_data, refresh=True, expiry=timedelta(days=2))
    response = JSONResponse(
        content={
            "email": user.email,
            "username": user.username,
            "phone": user.phone_number,
            "tokens": tokens,
        }
    )

    response.set_cookie(
        key="access_token",
        value=tokens["access_token"],
        expires=(datetime.now() + timedelta(hours=24)).timestamp(),
        httponly=True,
    )
    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        expires=(datetime.now() + timedelta(days=2)).timestamp(),
        httponly=True,
    )

    return response


@router.get("/verify_user/{token}")
async def verify_email(token: str, session: AsyncSession = Depends(get_session)):
    token_data = decode_safe_token(token)
    if token_data is None:
        raise HTTPException(status_code=403, detail="Invalid Token")
    email = token_data["email"]
    user = await service.get_user_by_email(email=email, session=session)
    await service.update_info(user, {"is_verified": True}, session)
    return RedirectResponse(url=f"{settings.FRONTEND_DOMAIN}/login.html")


@router.get("/all_users")
async def get_all_users():
    pass


@router.get("/referral_link")
async def get_referral_link(
    token_data: dict = Depends(AccessTokenBearer()),
    session: AsyncSession = Depends(get_session),
):
    username = token_data["user"]["username"]
    print(username)
    referral_link = await service.get_referral_link(username=username, session=session)
    return JSONResponse(content={"referral_link": referral_link})


@router.get("/user")
async def get_user_by_username(
    token_data: dict = Depends(AccessTokenBearer()),
    session: AsyncSession = Depends(get_session),
):
    username = token_data["user"]["username"]
    user = await service.get_user_by_username(username=username, session=session)
    return user


@router.get("/logout")
async def logout(response: Response, token_data: dict = Depends(AccessTokenBearer())):
    jti = token_data["jti"]
    await add_to_blacklist(jti=jti)
    response.delete_cookie("refresh_token")
    return JSONResponse(content={"Logged_Out": "Successfully"})


@router.get("/refresh")
async def get_access_token(token_data: dict = Depends(RefreshTokenBearer())):
    user_data = token_data["user"]
    expiry = token_data["expiry"]
    now = datetime.now().timestamp()
    if expiry < now:
        new_access_token = create_token(user_data=user_data)
        return JSONResponse(content={"access_token": new_access_token})
    raise HTTPException(status_code=403, detail="Refresh token expired")
