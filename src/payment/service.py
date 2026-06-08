from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
import hashlib, hmac, json
from config import settings
from typing import Dict
from auth.service import UserService
from scheduler import scheduler
from auth.db_models import User
from pprint import pprint
from fastapi.responses import RedirectResponse

PAYSTACK_KEY = settings.PAYSTACK_SECRET_KEY
user_service = UserService()


async def update_current_balance(current_user: User, session: AsyncSession):
    daily_earnings = current_user.daily_earnings
    current_user.current_balance += daily_earnings
    await session.commit()
    await session.refresh(current_user)


class PaymentService:
    async def verify_signature(self, signature: str | None, body: bytes) -> bool:
        if signature is None or PAYSTACK_KEY is None:
            return False
        new_signature_hash = hmac.new(
            PAYSTACK_KEY.encode(), body, hashlib.sha512
        ).hexdigest()
        return hmac.compare_digest(new_signature_hash, signature)

    async def verify_payment(self, body: bytes, session: AsyncSession):
        payload: Dict = json.loads(body)
        pprint(payload)
        metadata = payload["data"]["metadata"]
        pprint(f"Metadata: {metadata}")
        event = payload.get("event")
        if event == "charge.success":
            print("Payment successful, processing...")
            if metadata is not None:
                print("Meta is not none")
                referrer_username, username, amount = (
                    metadata["referrer"],
                    metadata["username"],
                    int(metadata["amount_paid"]),
                )
                print(
                    f"Referrer: {referrer_username}, Username: {username}, Amount: {amount}"
                )
                current_user = await user_service.get_user_by_username(
                    username=username, session=session
                )
                pprint(f"Current User: {current_user}")
                if current_user is None:
                    raise HTTPException(status_code=404, detail="User Not Found")
                # if not referrer_username.startswith("http") or referrer_username != "":
                #     referrer = await user_service.get_user_by_username(
                #         username=referrer_username, session=session
                #     )
                #     if referrer is None:
                #         raise HTTPException(
                #             status_code=403, detail="Refferer does not exist"
                #         )
                #     referrer.current_balance += 2250  # Pay the referrer
                #     print(f"Referrer {referrer_username} credited with $22.50")
                #     referral = await user_service.get_referral_by_username(
                #         username=username, session=session
                #     )
                #     referral.is_paid = True  # Update the referral table so you can get all the referred users that heve paid

                current_user.current_balance = (
                    current_user.current_balance + int(amount)
                    if current_user.current_balance is not None
                    else int(amount)
                )
                updated_info = {
                    "is_paid": True,
                    "plan_paid_for": f"${amount//1700} plan",
                    "daily_earnings": amount // 2,
                }
                await user_service.update_info(
                    user=current_user, info=updated_info, session=session
                )
                print(f"User {username} credited with ${amount}")
                scheduler.add_job(
                    func=update_current_balance,
                    trigger="interval",
                    id=f"user_{current_user.user_id}",
                    hours=24,
                    replace_existing=True,
                    args=[current_user, session],
                )
                return RedirectResponse(url="http://127.0.0.1:5500/dashboard.html")
            else:
                raise HTTPException(status_code=403, detail="Metadata is required")
