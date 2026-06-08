from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from .models import SignupModel, LoginModel
from utils import hash_password, verify_password
from .db_models import User, Referrals
import re
from fastapi import HTTPException
from typing import Optional
from config import settings

email_pattern = re.compile(r"\w+@\w+\.([a-z]){3}")
phone_number_pattern = re.compile(r"0(\d+){10}")


class UserService:
    async def signup(
        self, user_info: SignupModel, referrer: Optional[str], session: AsyncSession
    ):
        user_data = user_info.model_dump()
        user_cred = {
            "email": user_data["email"],
            "phone_number": user_data["phone_number"],
            "username": user_data["username"],
        }

        if not bool(phone_number_pattern.match(str(user_cred["phone_number"]))):
            print(f"Invalid phone number {user_cred['phone_number']}")
            raise HTTPException(status_code=403, detail="incorrect phone_number")
        for k, v in user_cred.items():
            statement = select(User).where(getattr(User, k) == v)
            result = await session.execute(statement)
            user = result.scalars().first()
            if user is not None:
                raise HTTPException(
                    status_code=403, detail=f"User with {k} already exists"
                )

        # user = await self.get_user_by_email(email=useremail, session=session)
        # if user is not None:
        #     raise HTTPException(
        #         status_code=403, detail="User already exists try loggin in"
        #     )

        password = user_data["password"]
        user_data["phone_number"] = user_data["phone_number"].replace("0", "+234", 1)
        new_user = User(**user_data)
        new_user.password_hash = hash_password(password)
        new_user.referrer = referrer if referrer is not None else None
        new_user.referral_link = (
            f"{settings.DOMAIN_NAME}/auth/v1/register?ref={new_user.username}"
        )
        session.add(new_user)
        await session.commit()
        return new_user

    async def login(self, login_info: LoginModel, session: AsyncSession):
        login_data = login_info.model_dump()
        cred = login_data["credential"]
        password = login_data["password"]
        if bool(email_pattern.match(cred)):
            user = await self.get_user_by_email(email=cred, session=session)
        elif bool(phone_number_pattern.match(cred)):
            user = await self.get_user_by_phone(phone_number=cred, session=session)
        else:
            user = await self.get_user_by_username(username=cred, session=session)
        if user is None:
            raise HTTPException(status_code=404, detail="User Not Found")
        password_hash = user.password_hash
        if not verify_password(password=password, password_hash=password_hash):
            raise HTTPException(status_code=403, detail="Password incorrect")
        return user

    async def get_user_by_email(self, email: str, session: AsyncSession):
        statement = select(User).where(User.email == email)
        result = await session.execute(statement)
        user = result.scalars().first()
        return user

    async def get_user_by_username(self, username: str, session: AsyncSession):
        statement = select(User).where(User.username == username)
        result = await session.execute(statement)
        user = result.scalars().first()
        return user

    async def get_user_by_phone(self, phone_number: str, session: AsyncSession):
        statement = select(User).where(User.phone_number == phone_number)
        result = await session.execute(statement)
        user = result.scalars().first()
        return user

    async def get_all_users():
        pass

    async def add_referral(
        self, referrer_username: str, users_username: str, session: AsyncSession
    ):
        referrer = await self.get_user_by_username(
            username=referrer_username, session=session
        )
        if referrer is None:
            raise HTTPException(status_code=404, detail="Referrer does not exist")
        new_referral_data = {"referral_username": users_username}
        new_referral = Referrals(**new_referral_data)
        session.add(new_referral)
        await session.commit()

    async def get_referral_by_username(self, username: str, session: AsyncSession):
        statement = select(Referrals).where(Referrals.referral_username == username)
        result = await session.execute(statement=statement)
        referral = result.scalars().first()
        return referral

    async def get_user_referrals(self, users_username: str, session: AsyncSession):
        statement = select(Referrals).where(Referrals.referrer == users_username)
        result = await session.execute(statement=statement)
        referrals = result.scalars().all()
        return referrals

    async def get_referral_link(self, username: str, session: AsyncSession):
        statement = select(User.referral_link).where(User.username == username)
        result = await session.execute(statement)
        link = result.scalars().first()
        return link

    async def update_info(self, user: User, info: dict, session: AsyncSession):
        for k, v in info.items():
            setattr(user, k, v)
        await session.commit()
