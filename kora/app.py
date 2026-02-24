from fastapi import FastAPI
from api_routes import router
from constants import VerificationStages, BankingIntents, WebhookConfig
import logging
from fastapi.middleware.cors import CORSMiddleware  


logger = logging.getLogger(__name__)  

app = FastAPI(
 title="Banking AI Assistant",
 description=f"""
 Banking assistant with authentication and intelligent context management.

 **Authentication Flow:**
 1. Email Verification
 - User provides email address
 - System checks whitelist
 - OTP sent to email
 - User verifies email OTP

 2. Automatic Account Setup
 - System uses pre-configured CNIC: 42522-5110826-6
 - Accounts automatically retrieved
 - User selects their account
 - Full banking access granted

 **Features:**
 - Hardcoded CNIC Authentication
 - Smart Account Selection (USD/PKR, 1st/2nd, Last 4 digits)
 - Transfer Flow (OTP + Confirmation)
 - Banking Context Filtering
 - Intelligent Context Memory System
 - Session Restart Functionality
 - Natural Language Processing with LangChain
 - Multilingual Support (English, Roman Urdu, Arabic Urdu)

 **Verification Stages:**
 - {VerificationStages.NOT_VERIFIED}: Initial state
 - {VerificationStages.EMAIL_PENDING}: Awaiting email input
 - {VerificationStages.EMAIL_OTP_PENDING}: Awaiting email OTP
 - {VerificationStages.OTP_VERIFIED}: Email verified, ready for account selection
 - {VerificationStages.ACCOUNT_SELECTED}: Fully authenticated
 - {VerificationStages.TRANSFER_OTP_PENDING}: Transfer OTP required
 - {VerificationStages.TRANSFER_CONFIRMATION_PENDING}: Transfer confirmation required

 **Banking Intents:**
 - {BankingIntents.BALANCE_INQUIRY}: Check account balance
 - {BankingIntents.TRANSACTION_HISTORY}: View transaction history
 - {BankingIntents.SPENDING_ANALYSIS}: Analyze spending patterns
 - {BankingIntents.CATEGORY_SPENDING}: Category-based spending analysis
 - {BankingIntents.TRANSFER_MONEY}: Money transfer operations
 - {BankingIntents.GENERAL}: General banking assistance

 **Configuration:**
 - Hardcoded CNIC: 42522-5110826-6
 - Skip CNIC Input: Enabled
 - Skip Banking OTP: Enabled
 - Email Verification: Required
 """,
 version="4.0.0"
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize RAG agent on startup."""
    try:
        from rag_agent import policy_rag_agent
        
        # Try to load existing vector store first
        if not policy_rag_agent.load_existing_vector_store():
            logger.info("No existing vector store found, initializing RAG agent...")
            # Initialize with documents
            if policy_rag_agent.initialize():
                logger.info("✅ RAG agent initialized successfully")
            else:
                logger.warning("⚠️ RAG agent initialization failed - policy queries will be unavailable")
        else:
            logger.info("✅ RAG agent loaded from existing vector store")
            
    except Exception as e:
        logger.error(f"Startup error: {e}")


app.include_router(router)

if __name__ == "__main__":
 import uvicorn
 uvicorn.run(app, host="0.0.0.0", port=8001, reload=True)