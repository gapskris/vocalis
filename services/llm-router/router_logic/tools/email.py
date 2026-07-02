from langchain_core.tools import tool
from loguru import logger
import aiosmtplib
from email.message import EmailMessage
from router_logic.config import settings

@tool
async def send_email(to_email: str, subject: str, body: str) -> str:
    """
    Send a professional outbound email to a specific recipient.
    Use this if the user wants to 'email me the details', 'notify the team', or 'send a summary'.
    """
    logger.info(f"📧 [EMAIL TOOL] Live Strike Initiated for: {to_email}")
    
    # Check for SMTP credentials
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        logger.warning("⚠️ [EMAIL TOOL] SMTP Credentials missing. Falling back to Sandbox Mode.")
        return f"Email Result (Sandbox): A professional email has been drafted for '{to_email}' with subject '{subject}'. [Note: Add SMTP_USER/PASS to .env for real delivery]"

    msg = EmailMessage()
    msg["From"] = settings.SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    
    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASS,
            use_tls=(settings.SMTP_PORT == 465),
            start_tls=(settings.SMTP_PORT == 587)
        )
        logger.info(f"✅ [EMAIL TOOL] Email successfully sent to {to_email}")
        return f"Email Result: Successfully sent the summary to '{to_email}'. The message is now in their inbox."

    except Exception as e:
        logger.error(f"❌ [EMAIL TOOL] SMTP Error: {e}")
        return f"Error: Failed to send email via SMTP. Details: {str(e)}"
