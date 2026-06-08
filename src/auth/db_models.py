from sqlmodel import SQLModel, Field, Column, text, Relationship
import sqlalchemy.dialects.postgresql as pg
import uuid
from datetime import datetime
from config import settings
from typing import Optional, List

DOMAIN_NAME = settings.DOMAIN_NAME


class User(SQLModel, table=True):
    __tablename__ = "user"
    user_id: uuid.UUID = Field(
        sa_column=Column(
            pg.VARCHAR,
            nullable=False,
            primary_key=True,
            default=str(uuid.uuid4()),
        )
    )
    email: str = Field(sa_column=Column(pg.VARCHAR, unique=True))
    username: str = Field(sa_column=Column(pg.VARCHAR, unique=True))
    phone_number: str = Field(sa_column=Column(pg.VARCHAR, unique=True))
    password_hash: str
    is_verified: bool = Field(
        sa_column=Column(pg.BOOLEAN, server_default=text("false"))
    )
    is_paid: bool = Field(sa_column=Column(pg.BOOLEAN, server_default=text("false")))
    plan_paid_for: str = Field(sa_column=Column(pg.VARCHAR, server_default=None))
    daily_earnings: int = Field(sa_column=Column(pg.INTEGER, default=0))
    current_balance: int = Field(sa_column=Column(pg.INTEGER, default=0))
    referrer: str = Field(sa_column=Column(pg.VARCHAR, server_default=None))
    referral_link: str = Field(sa_column=Column(pg.VARCHAR, default=None))
    date_created: datetime = Field(sa_column=Column(pg.DATE, default=datetime.now()))
    referrals: List["Referrals"] = Relationship(
        back_populates="user", sa_relationship_kwargs={"lazy": "selectin"}
    )


class Referrals(SQLModel, table=True):
    __tablename__ = "referrals"
    referral_id: uuid.UUID = Field(
        sa_column=Column(pg.UUID, primary_key=True, default=str(uuid.uuid4()))
    )
    referral_username: str  # Person you referred username
    is_paid: bool = Field(sa_column=Column(pg.BOOLEAN, default=False))
    # referral_plan: str = Field(sa_column=Column(pg.VARCHAR, default=None))
    referrer: str = Field(foreign_key="user.username", nullable=True)  # Your name
    user: Optional["User"] = Relationship(
        back_populates="referrals", sa_relationship_kwargs={"lazy": "selectin"}
    )
