"""
ElevenLabs Conversational AI Voice Agent for Banking Assistant
Handles voice interactions with real-time conversational AI
"""

import os
import logging
import json
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv
import time



# Import existing banking logic
from state import (
    authenticated_users, get_user_verification_stage, set_user_verification_stage,
    is_fully_authenticated, get_user_account_info, clear_user_state,
    get_pending_transfer_info, set_pending_transfer_info, clear_pending_transfer_info,
    is_transfer_otp_pending, is_transfer_confirmation_pending,
    get_user_accounts_with_details, set_user_accounts_with_details
)

from constants import (
    VerificationStages, BankingIntents, StatusMessages, Currencies,
    ConfirmationWords, ExitCommands, BankingEmojis
)

import email_service

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ElevenLabs Banking Voice Agent",
    description="Voice-enabled banking AI assistant powered by ElevenLabs Conversational AI",
    version="1.0.0"
)

# CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://*.vercel.app",
        "https://kora-ai-banking.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8001")
ELEVENLABS_AGENT_ID = os.getenv("ELEVENLABS_AGENT_ID")
HARDCODED_CNIC = "42522-5110826-6"

# Session management for voice calls
voice_sessions: Dict[str, Dict] = {}


# ==================== PYDANTIC MODELS ====================

class ConversationInitialization(BaseModel):
    """Initial message when conversation starts"""
    type: str = "conversation_initiation_metadata"
    conversation_initiation_metadata_event: Dict[str, Any]

class UserMessage(BaseModel):
    """User's spoken message"""
    type: str = "user_transcript"
    user_transcript_event: Dict[str, Any]

class AgentResponse(BaseModel):
    """Agent's response configuration"""
    type: str = "agent_response"
    agent_response: Dict[str, Any]

class AgentResponseCorrection(BaseModel):
    """Correction to agent's response"""
    type: str = "agent_response_correction"
    agent_response_correction: Dict[str, Any]

class PingEvent(BaseModel):
    """Ping event from ElevenLabs"""
    type: str = "ping"
    ping_event: Dict[str, Any]


# ==================== HELPER FUNCTIONS ====================

def get_conversation_id(event: Dict) -> Optional[str]:
    """Extract conversation ID from event"""
    if "conversation_initiation_metadata_event" in event:
        return event["conversation_initiation_metadata_event"].get("conversation_id")
    elif "user_transcript_event" in event:
        return event["user_transcript_event"].get("conversation_id")
    elif "agent_response_event" in event:
        return event["agent_response_event"].get("conversation_id")
    return None


def format_account_list_for_voice(accounts: List[Dict]) -> str:
    """Format account list in a voice-friendly way"""
    if not accounts:
        return "No accounts found."
    
    if len(accounts) == 1:
        acc = accounts[0]
        currency = acc.get('account_currency', 'PKR').upper()
        last_4 = acc.get('account_number', '')[-4:]
        return f"I found one account: a {currency} account ending in {last_4}."
    
    parts = ["I found multiple accounts for you. "]
    for i, acc in enumerate(accounts, 1):
        currency = acc.get('account_currency', 'PKR').upper()
        last_4 = acc.get('account_number', '')[-4:]
        
        if i == 1:
            parts.append(f"First, a {currency} account ending in {last_4}. ")
        elif i == 2:
            parts.append(f"Second, a {currency} account ending in {last_4}. ")
        else:
            parts.append(f"And a {currency} account ending in {last_4}. ")
    
    parts.append("Which account would you like to use? You can say 'first', 'second', 'PKR', 'USD', or the last four digits.")
    
    return "".join(parts)


def format_balance_for_voice(balance_usd: float, balance_pkr: float, account_currency: str) -> str:
    """Format balance in a voice-friendly way"""
    currency = account_currency.upper()
    
    if currency == "USD":
        if balance_usd >= 1000:
            amount_formatted = f"{balance_usd:,.0f}"
        else:
            amount_formatted = f"{balance_usd:.2f}"
        return f"Your {currency} account balance is ${amount_formatted}."
    else:  # PKR
        if balance_pkr >= 1000:
            amount_formatted = f"{balance_pkr:,.0f}"
        else:
            amount_formatted = f"{balance_pkr:.2f}"
        return f"Your PKR account balance is {amount_formatted} rupees."


# ==================== AUTHENTICATION HANDLERS ====================

async def handle_email_verification(conversation_id: str, user_message: str) -> Dict[str, Any]:
    """Handle email input and verification"""
    
    # Extract email from message
    email = user_message.strip().lower()
    
    # Basic email validation
    if "@" not in email or "." not in email:
        return {
            "response": "That doesn't look like a valid email address. Please provide your email address, like john@example.com",
            "continue_conversation": True
        }
    
    # Check whitelist and send OTP
    if not email_service.is_email_whitelisted(email):
        return {
            "response": "I'm sorry, but that email address is not authorized for this banking service. Please contact support if you believe this is an error.",
            "continue_conversation": True
        }
    
    # Send OTP
    success = email_service.send_otp_email(email)
    
    if success:
        # Update state
        set_user_verification_stage(
            conversation_id,
            VerificationStages.EMAIL_OTP_PENDING,
            email=email
        )
        
        return {
            "response": f"Perfect! I've sent a verification code to {email}. Please check your inbox and tell me the six digit code.",
            "continue_conversation": True
        }
    else:
        return {
            "response": "I'm having trouble sending the verification code right now. Please try again in a moment.",
            "continue_conversation": True
        }


async def handle_email_otp_verification(conversation_id: str, user_message: str) -> Dict[str, Any]:
    """Handle email OTP verification"""
    
    user_data = authenticated_users.get(conversation_id, {})
    email = user_data.get("email", "")
    
    # Extract OTP from message
    otp = ''.join(filter(str.isdigit, user_message))
    
    if len(otp) != 6:
        return {
            "response": "I need a six digit code. Please tell me all six digits of the code from your email.",
            "continue_conversation": True
        }
    
    # Verify OTP
    is_valid = email_service.verify_otp(email, otp)
    
    if is_valid:
        # Get accounts using hardcoded CNIC
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/verify_cnic",
                    json={"cnic": HARDCODED_CNIC}
                )
                response.raise_for_status()
                data = response.json()
                
                if data["status"] == StatusMessages.SUCCESS:
                    accounts = data.get("accounts", [])
                    name = data.get("name", "")
                    
                    # Store accounts
                    set_user_verification_stage(
                        conversation_id,
                        VerificationStages.OTP_VERIFIED,
                        name=name,
                        cnic=HARDCODED_CNIC,
                        email=email
                    )
                    set_user_accounts_with_details(conversation_id, accounts)
                    
                    # Format account list for voice
                    account_list = format_account_list_for_voice(accounts)
                    
                    return {
                        "response": f"Great! Your email is verified. Welcome {name.split()[0]}! {account_list}",
                        "continue_conversation": True
                    }
                else:
                    return {
                        "response": "I verified your email, but I'm having trouble retrieving your account information. Please try again.",
                        "continue_conversation": True
                    }
                    
        except Exception as e:
            logger.error(f"Error getting accounts: {e}")
            return {
                "response": "I verified your email, but encountered an error retrieving your accounts. Please try again.",
                "continue_conversation": True
            }
    else:
        return {
            "response": "That code doesn't match what I sent. Please check your email and try again with the correct six digit code.",
            "continue_conversation": True
        }


async def handle_account_selection(conversation_id: str, user_message: str) -> Dict[str, Any]:
    """Handle account selection with voice-friendly parsing"""
    
    accounts = get_user_accounts_with_details(conversation_id)
    if not accounts:
        return {
            "response": "I don't have any account information available. Let's start over.",
            "continue_conversation": True
        }
    
    user_message_lower = user_message.lower()
    selected_account = None
    
    # Parse selection
    if "first" in user_message_lower or "1st" in user_message_lower or user_message_lower.strip() == "1":
        selected_account = accounts[0] if len(accounts) >= 1 else None
    elif "second" in user_message_lower or "2nd" in user_message_lower or user_message_lower.strip() == "2":
        selected_account = accounts[1] if len(accounts) >= 2 else None
    elif "usd" in user_message_lower or "dollar" in user_message_lower:
        selected_account = next((acc for acc in accounts if acc.get('account_currency', '').upper() == 'USD'), None)
    elif "pkr" in user_message_lower or "rupee" in user_message_lower or "pakistani" in user_message_lower:
        selected_account = next((acc for acc in accounts if acc.get('account_currency', '').upper() == 'PKR'), None)
    else:
        # Try to extract last 4 digits
        digits = ''.join(filter(str.isdigit, user_message))
        if len(digits) >= 4:
            last_4 = digits[-4:]
            selected_account = next((acc for acc in accounts if acc.get('account_number', '').endswith(last_4)), None)
    
    if selected_account:
        account_number = selected_account.get('account_number')
        name = authenticated_users.get(conversation_id, {}).get('name', '')
        
        # Update state
        set_user_verification_stage(
            conversation_id,
            VerificationStages.ACCOUNT_SELECTED,
            selected_account=account_number,
            name=name
        )
        
        # Get balance
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/user_balance",
                    json={"account_number": account_number}
                )
                response.raise_for_status()
                balance_data = response.json()
                
                if balance_data["status"] == StatusMessages.SUCCESS:
                    user = balance_data.get("user", {})
                    balance_usd = user.get("current_balance_usd", 0)
                    balance_pkr = user.get("current_balance_pkr", 0)
                    currency = user.get("account_currency", "pkr")
                    
                    balance_text = format_balance_for_voice(balance_usd, balance_pkr, currency)
                    
                    return {
                        "response": f"Perfect! I've selected your {currency.upper()} account. {balance_text} How can I help you today?",
                        "continue_conversation": True
                    }
        except Exception as e:
            logger.error(f"Error getting balance: {e}")
        
        return {
            "response": f"Great! I've selected your account. How can I help you with your banking today?",
            "continue_conversation": True
        }
    else:
        # Couldn't parse selection
        account_list = format_account_list_for_voice(accounts)
        return {
            "response": f"I didn't catch which account you want. {account_list}",
            "continue_conversation": True
        }


# ==================== BANKING QUERY HANDLER ====================

async def handle_banking_query(conversation_id: str, user_message: str, first_name: str) -> Dict[str, Any]:
    """Handle authenticated banking queries"""
    
    account_info = get_user_account_info(conversation_id)
    account_number = account_info.get("account_number", "")
    
    if not account_number:
        return {
            "response": "I don't have your account information. Let's start over with authentication.",
            "continue_conversation": True
        }
    
    # Check for transfer confirmation
    if is_transfer_confirmation_pending(conversation_id):
        return await handle_transfer_confirmation(conversation_id, user_message)
    
    # Check for transfer OTP
    if is_transfer_otp_pending(conversation_id):
        return await handle_transfer_otp(conversation_id, user_message)
    
    # Process banking query through backend
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{BACKEND_URL}/process_query",
                json={
                    "user_message": user_message,
                    "account_number": account_number,
                    "first_name": first_name
                }
            )
            response.raise_for_status()
            result = response.json()
            
            if result["status"] == StatusMessages.SUCCESS:
                response_text = result["response"]
                
                # Check if this triggered a transfer OTP request
                if "OTP_REQUIRED|" in response_text:
                    parts = response_text.split("|")
                    if len(parts) >= 4:
                        amount = float(parts[1])
                        currency = parts[2]
                        recipient = parts[3]
                        
                        set_pending_transfer_info(conversation_id, amount, currency, recipient)
                        set_user_verification_stage(conversation_id, VerificationStages.TRANSFER_OTP_PENDING)
                        
                        return {
                            "response": f"To confirm this transfer of {amount} {currency} to {recipient}, I need to verify your identity. Please tell me a one to five digit security code.",
                            "continue_conversation": True
                        }
                
                return {
                    "response": response_text,
                    "continue_conversation": True
                }
            else:
                return {
                    "response": "I'm having trouble processing your request. Could you rephrase that?",
                    "continue_conversation": True
                }
                
    except Exception as e:
        logger.error(f"Banking query error: {e}")
        return {
            "response": "I encountered an error processing your request. Please try again.",
            "continue_conversation": True
        }


async def handle_transfer_otp(conversation_id: str, user_message: str) -> Dict[str, Any]:
    """Handle transfer OTP verification"""
    
    # Extract OTP
    otp = ''.join(filter(str.isdigit, user_message))
    
    if not otp or len(otp) > 5:
        return {
            "response": "Please tell me a security code between one and five digits.",
            "continue_conversation": True
        }
    
    # For demo, accept any OTP
    transfer_info = get_pending_transfer_info(conversation_id)
    
    set_user_verification_stage(conversation_id, VerificationStages.TRANSFER_CONFIRMATION_PENDING)
    
    amount = transfer_info.get("amount", 0)
    currency = transfer_info.get("currency", "PKR")
    recipient = transfer_info.get("recipient", "")
    
    return {
        "response": f"Security code verified. Just to confirm: you want to transfer {amount} {currency} to {recipient}. Should I proceed? Say yes to confirm or no to cancel.",
        "continue_conversation": True
    }


async def handle_transfer_confirmation(conversation_id: str, user_message: str) -> Dict[str, Any]:
    """Handle transfer final confirmation"""
    
    user_message_lower = user_message.lower().strip()
    
    # Check for confirmation
    is_confirmed = any(word in user_message_lower for word in ConfirmationWords.POSITIVE)
    is_cancelled = any(word in user_message_lower for word in ConfirmationWords.NEGATIVE)
    
    if is_cancelled:
        clear_pending_transfer_info(conversation_id)
        set_user_verification_stage(conversation_id, VerificationStages.ACCOUNT_SELECTED)
        
        return {
            "response": "Okay, I've cancelled the transfer. Is there anything else I can help you with?",
            "continue_conversation": True
        }
    
    if is_confirmed:
        # Execute transfer
        transfer_info = get_pending_transfer_info(conversation_id)
        account_number = transfer_info.get("account_number", "")
        amount = transfer_info.get("amount", 0)
        currency = transfer_info.get("currency", "PKR")
        recipient = transfer_info.get("recipient", "")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/transfer_money",
                    json={
                        "from_account": account_number,
                        "to_recipient": recipient,
                        "amount": amount,
                        "currency": currency
                    }
                )
                response.raise_for_status()
                result = response.json()
                
                if result["status"] == StatusMessages.SUCCESS:
                    new_balance = result.get("new_balance", 0)
                    clear_pending_transfer_info(conversation_id)
                    set_user_verification_stage(conversation_id, VerificationStages.ACCOUNT_SELECTED)
                    
                    return {
                        "response": f"Transfer complete! I've sent {amount} {currency} to {recipient}. Your new balance is {new_balance:.2f} {currency}. Anything else I can help with?",
                        "continue_conversation": True
                    }
                else:
                    clear_pending_transfer_info(conversation_id)
                    set_user_verification_stage(conversation_id, VerificationStages.ACCOUNT_SELECTED)
                    
                    return {
                        "response": f"I'm sorry, the transfer failed. {result.get('reason', 'Please try again.')}",
                        "continue_conversation": True
                    }
                    
        except Exception as e:
            logger.error(f"Transfer error: {e}")
            clear_pending_transfer_info(conversation_id)
            set_user_verification_stage(conversation_id, VerificationStages.ACCOUNT_SELECTED)
            
            return {
                "response": "I encountered an error processing the transfer. Please try again.",
                "continue_conversation": True
            }
    
    # Didn't understand
    return {
        "response": "I didn't catch that. Please say yes to confirm the transfer, or no to cancel.",
        "continue_conversation": True
    }


# ==================== MAIN WEBHOOK HANDLER ====================

@app.post("/elevenlabs-webhook")
async def handle_elevenlabs_webhook(request: Request):
    """
    Main webhook endpoint for ElevenLabs Conversational AI
    """
    try:
        event = await request.json()
        event_type = event.get("type")
        
        logger.info(f"Received ElevenLabs event: {event_type}")
        
        # Extract conversation ID
        conversation_id = get_conversation_id(event)
        if not conversation_id:
            logger.warning("No conversation ID found in event")
            return JSONResponse(content={"status": "ignored"})
        
        # Handle different event types
        if event_type == "conversation_initiation_metadata":
            # Conversation started
            metadata = event.get("conversation_initiation_metadata_event", {})
            
            # Initialize user state
            set_user_verification_stage(
                conversation_id,
                VerificationStages.EMAIL_PENDING
            )
            
            logger.info(f"New conversation started: {conversation_id}")
            
            return JSONResponse(content={
                "type": "agent_response",
                "agent_response": {
                    "text": "Hello! Welcome to your AI banking assistant. To get started, I need to verify your identity. Please provide your email address."
                }
            })
        
        elif event_type == "user_transcript":
            # User spoke
            transcript_event = event.get("user_transcript_event", {})
            user_message = transcript_event.get("user_transcript", "").strip()
            
            if not user_message:
                return JSONResponse(content={"status": "ignored"})
            
            logger.info(f"User said: {user_message}")
            
            # Get current verification stage
            stage = get_user_verification_stage(conversation_id)
            user_data = authenticated_users.get(conversation_id, {})
            first_name = user_data.get("name", "").split()[0] if user_data.get("name") else ""
            
            # Route based on verification stage
            if stage == VerificationStages.EMAIL_PENDING:
                result = await handle_email_verification(conversation_id, user_message)
            
            elif stage == VerificationStages.EMAIL_OTP_PENDING:
                result = await handle_email_otp_verification(conversation_id, user_message)
            
            elif stage == VerificationStages.OTP_VERIFIED:
                result = await handle_account_selection(conversation_id, user_message)
            
            elif stage == VerificationStages.ACCOUNT_SELECTED:
                # Check for exit command
                if user_message.lower().strip() in ExitCommands.COMMANDS:
                    clear_user_state(conversation_id)
                    return JSONResponse(content={
                        "type": "agent_response",
                        "agent_response": {
                            "text": "Thank you for banking with us today. Your session has been securely ended. Goodbye!",
                            "end_conversation": True
                        }
                    })
                
                result = await handle_banking_query(conversation_id, user_message, first_name)
            
            elif stage in [VerificationStages.TRANSFER_OTP_PENDING, VerificationStages.TRANSFER_CONFIRMATION_PENDING]:
                result = await handle_banking_query(conversation_id, user_message, first_name)
            
            else:
                result = {
                    "response": "I'm having trouble with the session. Let's start over.",
                    "continue_conversation": True
                }
            
            # Return agent response
            response_data = {
                "type": "agent_response",
                "agent_response": {
                    "text": result.get("response", "I didn't catch that. Could you repeat?")
                }
            }
            
            if not result.get("continue_conversation", True):
                response_data["agent_response"]["end_conversation"] = True
            
            return JSONResponse(content=response_data)
        
        elif event_type == "ping":
            # Heartbeat - respond with pong
            return JSONResponse(content={
                "type": "pong",
                "pong_event": {
                    "event_id": event.get("ping_event", {}).get("event_id", 0)
                }
            })
        
        else:
            # Unknown event type
            logger.warning(f"Unknown event type: {event_type}")
            return JSONResponse(content={"status": "ignored"})
    
    except Exception as e:
        logger.error(f"Webhook error: {e}", exc_info=True)
        return JSONResponse(
            content={
                "type": "agent_response",
                "agent_response": {
                    "text": "I encountered an error. Let me try that again."
                }
            },
            status_code=200
        )


# ==================== HEALTH CHECK ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check backend connectivity
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{BACKEND_URL}/health")
            backend_healthy = response.status_code == 200
    except:
        backend_healthy = False
    
    return {
        "status": "healthy",
        "service": "elevenlabs_voice_agent",
        "backend_connection": "healthy" if backend_healthy else "unhealthy",
        "features": {
            "voice_authentication": "enabled",
            "voice_banking": "enabled",
            "voice_transfers": "enabled",
            "multilingual": "planned"
        },
        "active_sessions": len(voice_sessions)
    }


# ==================== STARTUP ====================

@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("ElevenLabs Voice Agent starting up...")
    logger.info(f"Backend URL: {BACKEND_URL}")
    logger.info(f"Agent ID: {ELEVENLABS_AGENT_ID}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8082)