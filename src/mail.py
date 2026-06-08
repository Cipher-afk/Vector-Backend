from fastapi_mail import MessageSchema, MessageType, ConnectionConfig, FastMail
from config import settings
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent

config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_SSL_TLS=True,
    MAIL_STARTTLS=False,
    MAIL_SERVER=settings.MAIL_SERVER,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=False,
    TEMPLATE_FOLDER=Path(BASE_DIR, "templates"),
)

mail = FastMail(config=config)


async def create_message(recipients: List[str], subject: str, body: str):
    message = MessageSchema(
        recipients=recipients, subject=subject, body=body, subtype=MessageType.html
    )
    return message
