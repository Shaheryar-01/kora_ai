import smtplib
import random
import string
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Optional, Dict
import os
from dotenv import load_dotenv

from constants import EmailConfig

load_dotenv()

logger = logging.getLogger(__name__)

# DEBUG: Check if env vars are loaded
logger.info(f"DEBUG: SMTP_USERNAME = {os.getenv('SMTP_USERNAME')}")
logger.info(f"DEBUG: SMTP_PASSWORD = {'***' if os.getenv('SMTP_PASSWORD') else 'None'}")


logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):

        # TEMP: Hardcode for testing
        self.smtp_host = "smtp.gmail.com"
        self.smtp_port = 587
        self.smtp_username = "shaheryar9823@gmail.com"
        self.smtp_password = "rbdoiuarzjyyfygk"
        self.from_email = "shaheryar9823@gmail.com"
        
        # Store OTPs in memory
        self.email_otps: Dict[str, Dict] = {}


        # Load SMTP credentials from environment
        self.smtp_host = os.getenv("SMTP_HOST", EmailConfig.SMTP_HOST)
        self.smtp_port = int(os.getenv("SMTP_PORT", EmailConfig.SMTP_PORT))
        self.smtp_username = os.getenv("SMTP_USERNAME", EmailConfig.SMTP_USERNAME)
        self.smtp_password = os.getenv("SMTP_PASSWORD", EmailConfig.SMTP_PASSWORD)
        self.from_email = os.getenv("FROM_EMAIL", EmailConfig.FROM_EMAIL)
        
        # Store OTPs in memory (in production, use Redis or database)
        self.email_otps: Dict[str, Dict] = {}
    
    def is_email_whitelisted(self, email: str) -> bool:
        """Check if email is in whitelist."""
        email_lower = email.lower().strip()
        return email_lower in [e.lower() for e in EmailConfig.WHITELIST]
    
    def generate_otp(self) -> str:
        """Generate a random OTP."""
        return ''.join(random.choices(string.digits, k=EmailConfig.OTP_LENGTH))
    
    def send_otp_email(self, email: str) -> bool:
        """Generate and send OTP to email."""
        try:
            # Check if email is whitelisted
            if not self.is_email_whitelisted(email):
                logger.warning(f"Email not in whitelist: {email}")
                return False
            
            # Generate OTP
            otp = self.generate_otp()
            
            # Store OTP with expiry time
            self.email_otps[email.lower()] = {
                "otp": otp,
                "expiry": datetime.now() + timedelta(minutes=EmailConfig.OTP_EXPIRY_MINUTES),
                "attempts": 0
            }
            
            # Send email
            success = self._send_email(
                to_email=email,
                subject="Your Banking AI OTP Code",
                body=self._create_otp_email_body(otp)
            )
            
            if success:
                logger.info(f"OTP sent successfully to {email}")
                # For development/demo, also log the OTP
                logger.info(f"🔐 DEV MODE - OTP for {email}: {otp}")
                return True
            else:
                logger.error(f"Failed to send OTP to {email}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending OTP: {e}")
            return False
    
    def verify_otp(self, email: str, otp: str) -> bool:
        """Verify OTP for email."""
        try:
            email_lower = email.lower()
            
            # Check if OTP exists for this email
            if email_lower not in self.email_otps:
                logger.warning(f"No OTP found for email: {email}")
                return False
            
            stored_data = self.email_otps[email_lower]
            
            # Check if OTP has expired
            if datetime.now() > stored_data["expiry"]:
                logger.warning(f"OTP expired for email: {email}")
                del self.email_otps[email_lower]
                return False
            
            # Check attempt limit
            if stored_data["attempts"] >= 3:
                logger.warning(f"Too many OTP attempts for email: {email}")
                del self.email_otps[email_lower]
                return False
            
            # Verify OTP
            if stored_data["otp"] == otp.strip():
                logger.info(f"OTP verified successfully for {email}")
                del self.email_otps[email_lower]
                return True
            else:
                stored_data["attempts"] += 1
                logger.warning(f"Invalid OTP for email: {email} (attempt {stored_data['attempts']})")
                return False
                
        except Exception as e:
            logger.error(f"Error verifying OTP: {e}")
            return False
    
    def _send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Send email using SMTP."""
        try:
            # Create message
            message = MIMEMultipart()
            message["From"] = self.from_email or self.smtp_username
            message["To"] = to_email
            message["Subject"] = subject
            
            # Add body
            message.attach(MIMEText(body, "html"))
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
            
            logger.info(f"✅ Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"SMTP error: {e}")
            return False
        
    
    def _create_otp_email_body(self, otp: str) -> str:
        """Create HTML email body for OTP."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #2563eb; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                .content {{ background-color: #f9fafb; padding: 30px; border-radius: 0 0 5px 5px; }}
                .otp-box {{ background-color: white; padding: 20px; text-align: center; margin: 20px 0; border-radius: 5px; border: 2px solid #2563eb; }}
                .otp-code {{ font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #2563eb; }}
                .footer {{ text-align: center; margin-top: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🏦 Banking AI Assistant</h1>
                </div>
                <div class="content">
                    <h2>Your One-Time Password</h2>
                    <p>Hello!</p>
                    <p>You have requested access to the Banking AI Assistant. Please use the following OTP to complete your verification:</p>
                    
                    <div class="otp-box">
                        <div class="otp-code">{otp}</div>
                    </div>
                    
                    <p><strong>This code will expire in {EmailConfig.OTP_EXPIRY_MINUTES} minutes.</strong></p>
                    <p>If you didn't request this code, please ignore this email.</p>
                    
                    <div class="footer">
                        <p>This is an automated message. Please do not reply to this email.</p>
                        <p>© 2025 Banking AI Assistant. All rights reserved.</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
    
    def cleanup_expired_otps(self):
        """Remove expired OTPs from memory."""
        current_time = datetime.now()
        expired_emails = [
            email for email, data in self.email_otps.items()
            if current_time > data["expiry"]
        ]
        for email in expired_emails:
            del self.email_otps[email]
        
        if expired_emails:
            logger.info(f"Cleaned up {len(expired_emails)} expired OTPs")

# Global instance
email_service = EmailService()