from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.requests import Request
from dependencies.authentication import AccessTokenBearer
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from config import settings
from db_config import get_session
from .service import PaymentService

router = APIRouter()
service = PaymentService()


@router.post("/Deposit")
async def make_deposit(amount: int, token_data: dict = Depends(AccessTokenBearer())):
    if amount < (1700 * 5):
        raise HTTPException(
            status_code=403, detail="Deposited Amount should be up to $5"
        )
    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-type": "application/json",
    }
    data = {
        "email": settings.MAIL_USERNAME,
        "amount": amount * 100,
        "metadata": {
            "referrer": token_data["user"]["referrer"],
            "username": token_data["user"]["username"],
            "amount_paid": amount,
        },
    }
    async with httpx.AsyncClient(verify=False) as client:
        response = await client.post(
            "https://api.paystack.co/transaction/initialize",
            headers=headers,
            json=data,
            timeout=100,
        )
        result = response.json()
        if not result["status"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail=result["message"]
            )
        paystack_link = result["data"]["authorization_url"]
        return {"payment_link": paystack_link}


@router.post("/paystack/webhook")
async def verify_payment(
    request: Request,
    x_paystack_signature: str = Header(None),
    session: AsyncSession = Depends(get_session),
):
    body = await request.body()
    verified = await service.verify_signature(signature=x_paystack_signature, body=body)
    if not verified:
        raise HTTPException(status_code=403, detail="Payment Verification Failed")
    status = await service.verify_payment(body=body, session=session)
    return status
