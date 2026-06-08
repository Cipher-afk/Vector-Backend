from passlib.context import CryptContext
import jwt
from typing import Dict
from datetime import timedelta, datetime
import uuid
from config import settings
import logging
from itsdangerous import URLSafeTimedSerializer
from mail import create_message, mail
from typing import List

context = CryptContext(["argon2"])
JWT_KEY = settings.JWT_KEY
JWT_ALGORITHM = settings.JWT_ALGORITHM


def hash_password(password: str):
    hashed_password = context.hash(password)
    return hashed_password


def verify_password(password: str, password_hash: str):
    return context.verify(password, password_hash)


def create_token(user_data: Dict, refresh: bool = False, expiry: timedelta = None):
    payload = {}
    payload["user"] = user_data
    payload["expiry"] = (
        datetime.now() + (expiry if expiry is not None else timedelta(seconds=3600))
    ).timestamp()
    payload["jti"] = str(uuid.uuid4())
    payload["refresh"] = refresh
    token = jwt.encode(
        payload=payload, key=settings.JWT_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return token


def decode_token(token: str):
    try:
        token_data = jwt.decode(token, key=JWT_KEY, algorithms=[JWT_ALGORITHM])
        return token_data
    except Exception as e:
        logging.error(e)


def create_tokens(user_data: Dict, refresh: bool = False, expiry: timedelta = None):
    access_token = create_token(user_data=user_data)
    refresh_token = create_token(user_data=user_data, refresh=refresh, expiry=expiry)
    return {"access_token": access_token, "refresh_token": refresh_token}


serializer = URLSafeTimedSerializer(settings.JWT_KEY)


def create_safe_token(user_data: dict):
    token = serializer.dumps(user_data, salt="email_verification")
    return token


def decode_safe_token(token: str):
    try:
        token_data = serializer.loads(token, max_age=1800, salt="email_verification")
        return token_data
    except Exception as e:
        logging.error(e)


async def send_email_verification_message(
    recipients: List[str], link: str, domain_name: str
):
    user = recipients[0]
    html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
        <title>Verify Your Email</title>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');
            body, table, td, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
            table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
            body {{ margin:0; padding:0; background-color:#0c0c0f; }}
            a {{ text-decoration:none; }}
        </style>
        </head>
        <body style="margin:0;padding:0;background-color:#0c0c0f;">

        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#0c0c0f">
        <tr>
            <td align="center" style="padding:40px 20px;">

            <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;">

                <!-- LOGO -->
                <tr>
                <td align="center" style="padding-bottom:32px;">
                    <span style="font-family:'DM Serif Display',Georgia,serif;font-size:24px;color:#f5f0e8;letter-spacing:-0.5px;">Vector</span>
                </td>
                </tr>

                <!-- CARD -->
                <tr>
                <td bgcolor="#16161c" style="border:1px solid #272730;border-radius:20px;">
                    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">

                    <!-- BANNER -->
                    <tr>
                        <td align="center" bgcolor="#1a1a24" style="border-bottom:1px solid #272730;padding:52px 48px 44px;border-radius:20px 20px 0 0;">
                        <!-- Icon -->
                        <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center">
                            <tr>
                            <td align="center" valign="middle" width="72" height="72"
                                style="width:72px;height:72px;border:1px solid #3a3018;border-radius:18px;background-color:#211e10;">
                                <span style="font-size:28px;line-height:72px;display:block;">✉️</span>
                            </td>
                            </tr>
                        </table>
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:11px;font-weight:600;letter-spacing:1.8px;text-transform:uppercase;color:#c9963a;margin:24px 0 14px 0;">Account Setup</p>
                        <h1 style="font-family:'DM Serif Display',Georgia,serif;font-size:32px;color:#f5f0e8;line-height:1.2;letter-spacing:-0.5px;margin:0;">Verify your<br/><em>email address</em></h1>
                        </td>
                    </tr>

                    <!-- BODY -->
                    <tr>
                        <td style="padding:44px 48px;">

                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:16px;color:#9898a8;line-height:1.7;margin:0 0 28px 0;">
                            Hey <strong style="color:#d8d8e8;font-weight:500;">{user}</strong> 👋<br/><br/>
                            Thanks for signing up. Before you can access your account, we need to confirm this email address belongs to you. Just click the button below — it takes two seconds.
                        </p>

                        <!-- CTA -->
                        <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:36px auto;">
                            <tr>
                            <td align="center" bgcolor="#c9963a" style="border-radius:50px;">
                                <a href='{link}' style="display:inline-block;font-family:'DM Sans',Arial,sans-serif;font-size:15px;font-weight:600;color:#0c0c0f;padding:16px 44px;border-radius:50px;background:linear-gradient(135deg,#e8c97e,#c9963a);">
                                Verify Email Address
                                </a>
                            </td>
                            </tr>
                        </table>

                        <!-- Divider -->
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr><td style="border-top:1px solid #272730;padding:0;font-size:0;line-height:0;height:1px;margin:36px 0;">&nbsp;</td></tr>
                        </table>
                        <div style="height:36px;"></div>

                        <!-- Fallback URL -->
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;font-weight:600;letter-spacing:1.2px;text-transform:uppercase;color:#555568;margin:0 0 10px 0;">Or paste this link in your browser</p>
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr>
                            <td bgcolor="#1e1e28" style="border:1px solid #2a2a38;border-radius:8px;padding:12px 16px;">
                                <span style="font-family:'DM Sans',Arial,sans-serif;font-size:13px;color:#c9963a;line-height:1.6;word-break:break-all;">
                                {link}
                                </span>
                            </td>
                            </tr>
                        </table>

                        <!-- Notice -->
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:24px;">
                            <tr>
                            <td bgcolor="#1e1c14" style="border:1px solid #3a3018;border-radius:12px;padding:16px 18px;">
                                <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                                <tr>
                                    <td valign="top" width="28" style="padding-right:10px;padding-top:2px;">
                                    <span style="font-size:15px;">ℹ️</span>
                                    </td>
                                    <td>
                                    <p style="font-family:'DM Sans',Arial,sans-serif;font-size:13px;color:#888898;line-height:1.6;margin:0;">
                                        This link expires in <strong style="color:#b0a882;font-weight:500;">30 minutes</strong>. If you didn't create an account, you can safely ignore this email — no action is needed.
                                    </p>
                                    </td>
                                </tr>
                                </table>
                            </td>
                            </tr>
                        </table>

                        </td>
                    </tr>

                    <!-- FOOTER -->
                    <tr>
                        <td align="center" style="border-top:1px solid #272730;padding:32px 48px;border-radius:0 0 20px 20px;">
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;color:#44445a;line-height:1.7;margin:0 0 12px 0;">
                            You're receiving this because an account was created with this email address at <strong style="color:#555568;">{domain_name}</strong>
                        </p>
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;color:#44445a;margin:0;">© 2026 Vector, Inc. · 340 Pine Street, San Francisco, CA 94104</p>
                        </td>
                    </tr>

                    </table>
                </td>
                </tr>

            </table>
            </td>
        </tr>
        </table>

        </body>
        </html>
        """
    message = await create_message(
        recipients=recipients, subject="Email Verification", body=html
    )
    await mail.send_message(message=message)
    # return {"status": "Message sent Successfully"}


async def send_password_reset_message(
    recipients: List[str], link: str, domain_name: str
):
    user = recipients[0]
    html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
        <title>Reset Your Password</title>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');
            body, table, td, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
            table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
            body {{ margin:0; padding:0; background-color:#0c0c0f; }}
            a {{ text-decoration:none; }}
        </style>
        </head>
        <body style="margin:0;padding:0;background-color:#0c0c0f;">

        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#0c0c0f">
        <tr>
            <td align="center" style="padding:40px 20px;">

            <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;">

                <!-- LOGO -->
                <tr>
                <td align="center" style="padding-bottom:32px;">
                    <span style="font-family:'DM Serif Display',Georgia,serif;font-size:24px;color:#f5f0e8;letter-spacing:-0.5px;">Vector</span>
                </td>
                </tr>

                <!-- CARD -->
                <tr>
                <td bgcolor="#16161c" style="border:1px solid #272730;border-radius:20px;">
                    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">

                    <!-- BANNER -->
                    <tr>
                        <td align="center" bgcolor="#1a1824" style="border-bottom:1px solid #272730;padding:52px 48px 44px;border-radius:20px 20px 0 0;">
                        <!-- Icon -->
                        <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center">
                            <tr>
                            <td align="center" valign="middle" width="72" height="72"
                                style="width:72px;height:72px;border:1px solid #2e1e48;border-radius:18px;background-color:#1a1228;">
                                <span style="font-size:28px;line-height:72px;display:block;">🔒</span>
                            </td>
                            </tr>
                        </table>
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:11px;font-weight:600;letter-spacing:1.8px;text-transform:uppercase;color:#a87de0;margin:24px 0 14px 0;">Security</p>
                        <h1 style="font-family:'DM Serif Display',Georgia,serif;font-size:32px;color:#f5f0e8;line-height:1.2;letter-spacing:-0.5px;margin:0;">Reset your<br/><em>password</em></h1>
                        </td>
                    </tr>

                    <!-- BODY -->
                    <tr>
                        <td style="padding:44px 48px;">

                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:16px;color:#9898a8;line-height:1.7;margin:0 0 28px 0;">
                            Hey <strong style="color:#d8d8e8;font-weight:500;">{user}</strong>,<br/><br/>
                            We received a request to reset the password for your Vector account. Click the button below to choose a new password. This link is valid for the next <strong style="color:#d8d8e8;font-weight:500;">30 minutes</strong>.
                        </p>

                        <!-- CTA -->
                        <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:36px auto;">
                            <tr>
                            <td align="center" bgcolor="#9b62e0" style="border-radius:50px;">
                                <a href='{link}' style="display:inline-block;font-family:'DM Sans',Arial,sans-serif;font-size:15px;font-weight:600;color:#ffffff;padding:16px 44px;border-radius:50px;background:linear-gradient(135deg,#c9a0f0,#9b62e0);">
                                Reset My Password
                                </a>
                            </td>
                            </tr>
                        </table>

                        <!-- Divider -->
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr><td style="border-top:1px solid #272730;font-size:0;line-height:0;height:1px;">&nbsp;</td></tr>
                        </table>
                        <div style="height:36px;"></div>

                        <!-- Fallback URL -->
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;font-weight:600;letter-spacing:1.2px;text-transform:uppercase;color:#555568;margin:0 0 10px 0;">Or paste this link in your browser</p>
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                            <tr>
                            <td bgcolor="#1e1e28" style="border:1px solid #2a2a38;border-radius:8px;padding:12px 16px;">
                                <span style="font-family:'DM Sans',Arial,sans-serif;font-size:13px;color:#a87de0;line-height:1.6;word-break:break-all;">
                                {link}
                                </span>
                            </td>
                            </tr>
                        </table>

                        <!-- Warning -->
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:24px;">
                            <tr>
                            <td bgcolor="#1e1410" style="border:1px solid #3a2018;border-radius:12px;padding:16px 18px;">
                                <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                                <tr>
                                    <td valign="top" width="28" style="padding-right:10px;padding-top:2px;">
                                    <span style="font-size:15px;">⚠️</span>
                                    </td>
                                    <td>
                                    <p style="font-family:'DM Sans',Arial,sans-serif;font-size:13px;color:#888898;line-height:1.6;margin:0;">
                                        <strong style="color:#c0887a;font-weight:500;">Didn't request this?</strong> Ignore this email — your password won't change. If you're concerned about your account's security, contact support immediately.
                                    </p>
                                    </td>
                                </tr>
                                </table>
                            </td>
                            </tr>
                        </table>

                        <!-- Info notice -->
                        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:14px;">
                            <tr>
                            <td bgcolor="#1a1228" style="border:1px solid #2e1e48;border-radius:12px;padding:16px 18px;">
                                <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                                <tr>
                                    <td valign="top" width="28" style="padding-right:10px;padding-top:2px;">
                                    <span style="font-size:15px;">ℹ️</span>
                                    </td>
                                    <td>
                                    <p style="font-family:'DM Sans',Arial,sans-serif;font-size:13px;color:#888898;line-height:1.6;margin:0;">
                                        For your security, this link can only be used <strong style="color:#a898c0;font-weight:500;">once</strong> and expires in <strong style="color:#a898c0;font-weight:500;">30 minutes</strong>. After resetting, you'll be prompted to sign in again on all devices.
                                    </p>
                                    </td>
                                </tr>
                                </table>
                            </td>
                            </tr>
                        </table>

                        </td>
                    </tr>

                    <!-- FOOTER -->
                    <tr>
                        <td align="center" style="border-top:1px solid #272730;padding:32px 48px;border-radius:0 0 20px 20px;">
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;color:#44445a;line-height:1.7;margin:0 0 12px 0;">
                            You're receiving this because a password reset was requested for your account at <strong style="color:#555568;">arcadia.app</strong>
                        </p>
                        <p style="font-family:'DM Sans',Arial,sans-serif;font-size:12px;color:#44445a;margin:0;">© 2026 Vector, Inc. · 340 Pine Street, San Francisco, CA 94104</p>
                        </td>
                    </tr>

                    </table>
                </td>
                </tr>

            </table>
            </td>
        </tr>
        </table>

        </body>
        </html>
        """
    message = await create_message(
        recipients=recipients, subject="Password Reset Messsage", body=html
    )
    await mail.send_message(message)


if __name__ == "__main__":
    token_data = decode_token(
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyIjp7ImVtYWlsIjoiYWphb2t1ZG9zMzRAZ21haWwuY29tIiwidXNlcm5hbWUiOiJjaXBoZXIiLCJwaG9uZSI6IisyMzQ3MDMwNjI1NDYzIiwicmVmZXJyZXIiOm51bGx9LCJleHBpcnkiOjE3NzY0NTY2NjYuODUwOTA0LCJqdGkiOiJhNmE3MDU0Zi1jZmY0LTQ5MjItYjZlYi04ODgyNjM4ZTYzYjAiLCJyZWZyZXNoIjpmYWxzZX0.wqb4LZerYOK0uRKJWRBgFx3raVjkFLATNhY4A_KrMaE"
    )
    print(token_data)
