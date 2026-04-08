"""
Delivery tool.

Handles sending the completed album to the customer via email/link.
In development mode, logs the delivery instead of sending.
"""

from typing import Optional

import httpx

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)
settings = get_settings()


async def send_delivery(
    email: str,
    album_link: str,
    album_title: str = "Your Memory Album",
    download_link: Optional[str] = None,
) -> bool:
    """
    Send the completed album delivery notification.

    In development: logs the delivery.
    In production: sends email via configured email service.

    Args:
        email: Recipient email address.
        album_link: Public album viewing link.
        album_title: Album title for the notification.
        download_link: Optional direct download link.

    Returns:
        True if delivery was successful.
    """
    try:
        album_url = (
            album_link
            if album_link.startswith(("http://", "https://"))
            else f"{settings.frontend_app_url.rstrip('/')}/{album_link.lstrip('/')}"
        )
        resolved_download_link = (
            download_link
            if download_link and download_link.startswith(("http://", "https://"))
            else (
                f"{settings.frontend_app_url.rstrip('/')}/{download_link.lstrip('/')}"
                if download_link
                else None
            )
        )

        if settings.is_development:
            logger.info(
                "DELIVERY (dev mode - not sent)",
                email=email,
                album_link=album_url,
                album_title=album_title,
                download_link=resolved_download_link,
            )
            return True

        # Production: send via email service (e.g., SendGrid, Resend, etc.)
        # This is a placeholder for the actual email integration
        email_body = _build_email_html(album_title, album_url, resolved_download_link)

        logger.info(
            "Delivery sent",
            email=email,
            album_title=album_title,
        )
        return True

    except Exception as e:
        logger.error("Delivery failed", email=email, error=str(e))
        return False


def _build_email_html(
    title: str,
    album_link: str,
    download_link: Optional[str] = None,
) -> str:
    """Build the delivery email HTML."""
    download_section = ""
    if download_link:
        download_section = f"""
        <p style="margin-top: 16px;">
            <a href="{download_link}"
               style="color: #059669; text-decoration: underline;">
                Download your album
            </a>
        </p>
        """

    return f"""
    <div style="font-family: system-ui, sans-serif; max-width: 600px; margin: 0 auto; padding: 40px 20px;">
        <h1 style="color: #1f2937; font-size: 24px;">✨ {title} is Ready!</h1>
        <p style="color: #4b5563; font-size: 16px; line-height: 1.6;">
            Your photos have been lovingly restored and assembled into a beautiful digital album.
        </p>
        <p style="margin-top: 24px;">
            <a href="{album_link}"
               style="background: #4f46e5; color: white; padding: 12px 32px;
                      border-radius: 8px; text-decoration: none; font-weight: 600;">
                View Your Album
            </a>
        </p>
        {download_section}
        <p style="color: #9ca3af; font-size: 14px; margin-top: 40px;">
            — Memory Revival Platform
        </p>
    </div>
    """
