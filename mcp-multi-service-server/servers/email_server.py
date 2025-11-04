from fastmcp import FastMCP
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(name="Email MCP Server")

@mcp.tool()
def send_email(
    to_email: str,
    subject: str,
    body: str,
    cc: str = "",
    bcc: str = "",
    html: bool = False
) -> str:
    """Send an email via SMTP.
    
    Args:
        to_email: Recipient email address
        subject: Email subject
        body: Email content
        cc: CC recipients (comma-separated)
        bcc: BCC recipients (comma-separated)
        html: Whether body is HTML format (default: False)
    
    Returns:
        Success message
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = config.EMAIL_ADDRESS
        msg['To'] = to_email
        msg['Subject'] = subject
        
        if cc:
            msg['Cc'] = cc
        if bcc:
            msg['Bcc'] = bcc
        
        mime_type = 'html' if html else 'plain'
        msg.attach(MIMEText(body, mime_type))
        
        with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
            server.starttls()
            server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
            
            recipients = [to_email]
            if cc:
                recipients.extend([e.strip() for e in cc.split(',')])
            if bcc:
                recipients.extend([e.strip() for e in bcc.split(',')])
            
            server.sendmail(config.EMAIL_ADDRESS, recipients, msg.as_string())
        
        logger.info(f"Email sent to {to_email}")
        return f"✅ Email sent successfully to {to_email}"
        
    except Exception as e:
        logger.error(f"Email error: {e}")
        return f"❌ Error sending email: {str(e)}"

@mcp.tool()
def test_smtp_connection() -> str:
    """Test SMTP server connection."""
    try:
        with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(config.EMAIL_ADDRESS, config.EMAIL_PASSWORD)
        
        return f"✅ SMTP connection successful to {config.SMTP_SERVER}:{config.SMTP_PORT}"
        
    except Exception as e:
        logger.error(f"SMTP connection error: {e}")
        return f"❌ SMTP connection failed: {str(e)}"

if __name__ == "__main__":
    config.validate()
    mcp.run()
