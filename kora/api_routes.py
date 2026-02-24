from fastapi import APIRouter, HTTPException, Request, File, UploadFile
from pydantic import BaseModel
from mongo import transactions
from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId
import json
import re
import logging


logger = logging.getLogger(__name__)  
from ai_agent import BankingAIAgent



# Import constants
from constants import (
    DatabaseFields, StatusMessages, Currencies, TransactionTypes,
    WebhookConfig, MongoConfig, Limits
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize AI agent instance
ai_agent = BankingAIAgent()

class CNICVerifyRequest(BaseModel):
    cnic: str

class AccountSelectionRequest(BaseModel):
    cnic: str
    account_number: str

class UserBalanceQuery(BaseModel):
    account_number: str

class MoneyTransferRequest(BaseModel):
    from_account: str
    to_recipient: str
    amount: float
    currency: str = Currencies.PKR  # Default to PKR since most transactions are in PKR

class PipelineQuery(BaseModel):
    account_number: str
    pipeline: List[Dict[str, Any]]

class ProcessQueryRequest(BaseModel):
    user_message: str
    account_number: str
    first_name: str

class EmailVerifyRequest(BaseModel):
    email: str

class EmailOTPVerifyRequest(BaseModel):
    email: str
    otp: str

class ProcessQueryResponse(BaseModel):
    status: str
    response: str
    error: Optional[str] = None

def convert_objectid_to_string(doc):
    """Recursively convert ObjectId to string in documents."""
    if isinstance(doc, dict):
        return {k: convert_objectid_to_string(v) for k, v in doc.items()}
    elif isinstance(doc, list):
        return [convert_objectid_to_string(item) for item in doc]
    elif isinstance(doc, ObjectId):
        return str(doc)
    else:
        return doc

def process_pipeline_dates(pipeline):
    """Process pipeline to handle date objects properly."""
    processed_pipeline = []
    for stage in pipeline:
        processed_stage = {}
        for key, value in stage.items():
            if isinstance(value, dict):
                processed_stage[key] = process_dict_dates(value)
            else:
                processed_stage[key] = value
        processed_pipeline.append(processed_stage)
    return processed_pipeline

def process_dict_dates(obj):
    """Recursively process dictionary to handle date objects."""
    if isinstance(obj, dict):
        processed = {}
        for k, v in obj.items():
            if isinstance(v, dict):
                if "$date" in v:
                    try:
                        processed[k] = datetime.fromisoformat(v["$date"].replace("Z", "+00:00"))
                    except ValueError as e:
                        logger.error({
                            "action": "process_dict_dates",
                            "error": f"Invalid date format: {v['$date']}"
                        })
                        processed[k] = v  # Keep original value to avoid breaking pipeline
                elif "$gte" in v or "$lte" in v or "$lt" in v or "$gt" in v:
                    processed[k] = {}
                    for op, date_val in v.items():
                        if isinstance(date_val, dict) and "$date" in date_val:
                            try:
                                processed[k][op] = datetime.fromisoformat(date_val["$date"].replace("Z", "+00:00"))
                            except ValueError as e:
                                logger.error({
                                    "action": "process_dict_dates",
                                    "error": f"Invalid date format: {date_val['$date']}"
                                })
                                processed[k][op] = date_val
                        else:
                            processed[k][op] = date_val
                else:
                    processed[k] = process_dict_dates(v)
            elif isinstance(v, list):
                processed[k] = [process_dict_dates(item) for item in v]
            else:
                processed[k] = v
        return processed
    else:
        return obj

@router.post("/verify_email")
def verify_email(data: EmailVerifyRequest):
    """Verify if email is in whitelist and send OTP."""
    try:
        from email_service import email_service

        email = data.email.strip().lower()
        logger.info(f"📧 Verifying email: {email}")

        # Check if email is whitelisted
        if not email_service.is_email_whitelisted(email):
            logger.warning(f"❌ Email not in whitelist: {email}")
            return {
                "status": StatusMessages.FAIL,
                "message": "Email not authorized. Please contact support."
            }

        # Send OTP to email
        success = email_service.send_otp_email(email)

        if success:
            logger.info(f"✅ OTP sent to email: {email}")
            return {
                "status": StatusMessages.SUCCESS,
                "message": "OTP sent to your email. Please check your inbox.",
                "email": email
            }
        else:
            logger.error(f"❌ Failed to send OTP to: {email}")
            return {
                "status": StatusMessages.FAIL,
                "message": "Failed to send OTP. Please try again."
            }

    except Exception as e:
        logger.error(f"Error verifying email: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/verify_email_otp")
def verify_email_otp(data: EmailOTPVerifyRequest):
    """Verify email OTP."""
    try:
        from email_service import email_service

        email = data.email.strip().lower()
        otp = data.otp.strip()

        logger.info(f"🔐 Verifying email OTP for: {email}")

        # Verify OTP
        is_valid = email_service.verify_otp(email, otp)

        if is_valid:
            logger.info(f"✅ Email OTP verified for: {email}")
            return {
                "status": StatusMessages.SUCCESS,
                "message": "Email verified successfully!",
                "email": email
            }
        else:
            logger.warning(f"❌ Invalid OTP for email: {email}")
            return {
                "status": StatusMessages.FAIL,
                "message": "Invalid or expired OTP. Please try again."
            }

    except Exception as e:
        logger.error(f"Error verifying email OTP: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/verify_cnic")
def verify_cnic(data: CNICVerifyRequest):
    """Verify user by CNIC and return available accounts."""
    try:
        # Clean and format CNIC
        cnic = data.cnic.strip()

        logger.info(f"🔍 Verifying CNIC: {cnic}")

        # Find user by CNIC in transactions collection
        user_record = transactions.find_one({DatabaseFields.CNIC: cnic})

        if user_record:
            # Get all unique accounts for this CNIC
            accounts = list(transactions.distinct(DatabaseFields.ACCOUNT_NUMBER, {DatabaseFields.CNIC: cnic}))

            logger.info(f"✅ CNIC verified. Found {len(accounts)} accounts for {user_record[DatabaseFields.NAME]}")

            return {
                "status": StatusMessages.SUCCESS,
                "user": {
                    DatabaseFields.NAME: user_record[DatabaseFields.NAME],
                    DatabaseFields.CNIC: cnic,
                    "accounts": accounts
                }
            }
        else:
            logger.warning(f"❌ CNIC not found: {cnic}")
            return {"status": StatusMessages.FAIL, "reason": "CNIC not found"}

    except Exception as e:
        logger.error(f"CNIC verification error: {e}")
        return {"status": StatusMessages.FAIL, "reason": "Verification failed"}

@router.post("/select_account")
def select_account(data: AccountSelectionRequest):
    """Confirm account selection for verified CNIC."""
    try:
        cnic = data.cnic.strip()
        account_number = data.account_number.strip()

        logger.info(f"🔍 Verifying account selection: CNIC {cnic}, Account {account_number}")

        # Verify that this account belongs to this CNIC
        account_record = transactions.find_one({
            DatabaseFields.CNIC: cnic,
            DatabaseFields.ACCOUNT_NUMBER: account_number
        })

        if account_record:
            logger.info(f"✅ Account selection verified for {account_record[DatabaseFields.NAME]}")

            return {
                "status": StatusMessages.SUCCESS,
                "user": {
                    DatabaseFields.NAME: account_record[DatabaseFields.NAME],
                    DatabaseFields.CNIC: cnic,
                    "selected_account": account_number
                }
            }
        else:
            logger.warning(f"❌ Account {account_number} not found for CNIC {cnic}")
            return {"status": StatusMessages.FAIL, "reason": "Account not found for this CNIC"}

    except Exception as e:
        logger.error(f"Account selection error: {e}")
        return {"status": StatusMessages.FAIL, "reason": "Account selection failed"}

@router.post("/user_balance")
async def get_user_balance(data: UserBalanceQuery):
    """Get user's current balance for selected account."""
    try:
        account_number = data.account_number.strip()

        # Get user info from latest transaction
        user_record = transactions.find_one({DatabaseFields.ACCOUNT_NUMBER: account_number})
        if not user_record:
            return {"status": StatusMessages.FAIL, "reason": "Account not found"}

        # Get latest transaction for most current balance
        latest_txn = transactions.find_one(
            {DatabaseFields.ACCOUNT_NUMBER: account_number},
            sort=[(DatabaseFields.DATE, -1), ("_id", -1)]
        )

        if latest_txn:
            # Extract balance from account_balance field
            current_balance = latest_txn.get(DatabaseFields.ACCOUNT_BALANCE, 0)
            account_currency = latest_txn.get(DatabaseFields.ACCOUNT_CURRENCY, Currencies.PKR_LOWER)
        else:
            current_balance = 0
            account_currency = Currencies.PKR_LOWER

        # Format balance by currency
        if account_currency.lower() == Currencies.USD_LOWER:
            balance_usd = current_balance
            balance_pkr = 0
        else:
            balance_usd = 0
            balance_pkr = current_balance

        return {
            "status": StatusMessages.SUCCESS,
            "user": {
                "first_name": user_record[DatabaseFields.NAME].split()[0],  # Get first name
                "last_name": user_record[DatabaseFields.NAME].split()[-1] if len(user_record[DatabaseFields.NAME].split()) > 1 else "",
                DatabaseFields.ACCOUNT_NUMBER: account_number,
                "current_balance_usd": balance_usd,
                "current_balance_pkr": balance_pkr,
                DatabaseFields.ACCOUNT_CURRENCY: account_currency
            }
        }
    except Exception as e:
        logger.error(f"Balance error: {e}")
        return {"status": StatusMessages.FAIL, "error": str(e)}

@router.post("/execute_pipeline")
async def execute_pipeline(data: PipelineQuery):
    """Execute a dynamic MongoDB aggregation pipeline."""
    try:
        # Validate input
        if not data.pipeline:
            return {"status": StatusMessages.FAIL, "reason": "Empty pipeline provided"}

        if not data.account_number:
            return {"status": StatusMessages.FAIL, "reason": "Account number is required"}

        # Process pipeline to handle date objects
        processed_pipeline = process_pipeline_dates(data.pipeline)

        logger.info(f"Executing pipeline for account {data.account_number}: {processed_pipeline}")

        # Execute pipeline on transactions collection
        result = list(transactions.aggregate(processed_pipeline))

        # Convert ObjectId to string for JSON serialization
        result = convert_objectid_to_string(result)

        logger.info(f"Pipeline execution successful. Returned {len(result)} documents")

        return {
            "status": StatusMessages.SUCCESS,
            "data": result,
            "count": len(result)
        }
    except Exception as e:
        logger.error(f"Pipeline execution error: {e}")
        return {"status": StatusMessages.FAIL, "error": str(e)}

@router.post("/transfer_money")
async def transfer_money(data: MoneyTransferRequest):
    """Handle money transfer with new currency structure."""
    try:
        # Validate input
        if data.amount <= 0:
            return {"status": StatusMessages.FAIL, "reason": "Transfer amount must be positive"}

        if data.currency.upper() not in Currencies.SUPPORTED:
            return {"status": StatusMessages.FAIL, "reason": f"Currency must be {' or '.join(Currencies.SUPPORTED)}"}

        # Get account info
        account_record = transactions.find_one({DatabaseFields.ACCOUNT_NUMBER: data.from_account})
        if not account_record:
            return {"status": StatusMessages.FAIL, "reason": "Sender account not found"}

        # Get current balance from latest transaction
        latest_txn = transactions.find_one(
            {DatabaseFields.ACCOUNT_NUMBER: data.from_account},
            sort=[(DatabaseFields.DATE, -1), ("_id", -1)]
        )

        if latest_txn:
            current_balance = latest_txn.get(DatabaseFields.ACCOUNT_BALANCE, 0)
            account_currency = latest_txn.get(DatabaseFields.ACCOUNT_CURRENCY, Currencies.PKR_LOWER)
        else:
            return {"status": StatusMessages.FAIL, "reason": "No transaction history found"}

        # Check if currencies match
        if data.currency.upper() != account_currency.upper():
            return {
                "status": StatusMessages.FAIL,
                "reason": f"Cannot transfer {data.currency} from {account_currency} account"
            }

        # Check sufficient balance
        if current_balance < data.amount:
            return {
                "status": StatusMessages.FAIL,
                "reason": f"Insufficient {data.currency} balance. Available: {current_balance:.2f}, Required: {data.amount:.2f}"
            }


        new_balance = current_balance - data.amount

        # Create transfer transaction
        transfer_txn = {
            DatabaseFields.NAME: account_record[DatabaseFields.NAME],
            DatabaseFields.CNIC: account_record[DatabaseFields.CNIC],
            DatabaseFields.ACCOUNT_NUMBER: data.from_account,
            DatabaseFields.DATE: datetime.now(),
            DatabaseFields.TYPE: TransactionTypes.DEBIT,
            DatabaseFields.DESCRIPTION: f"Transfer to {data.to_recipient}",
            DatabaseFields.CATEGORY: "Transfer",
            DatabaseFields.ACCOUNT_CURRENCY: account_currency.lower(),
            DatabaseFields.AMOUNT_DEDUCTED_FROM_ACCOUNT: data.amount,
            DatabaseFields.TRANSACTION_AMOUNT: data.amount,
            DatabaseFields.TRANSACTION_CURRENCY: data.currency.lower(),
            DatabaseFields.ACCOUNT_BALANCE: new_balance
        }

        # Insert transaction
        txn_result = transactions.insert_one(transfer_txn)

        logger.info(f"Transfer successful: {data.amount} {data.currency} from {data.from_account} to {data.to_recipient}")
        logger.info(f"Updated balance: {new_balance} {account_currency}")

        return {
            "status": StatusMessages.SUCCESS,
            "message": f"Successfully transferred {data.amount} {data.currency} to {data.to_recipient}",
            "transaction_id": str(txn_result.inserted_id),
            "new_balance": new_balance,
            "currency": account_currency,
            "transfer_details": {
                "amount": data.amount,
                "currency": data.currency,
                "recipient": data.to_recipient,
                "timestamp": transfer_txn[DatabaseFields.DATE].isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Transfer error: {e}")
        return {"status": StatusMessages.FAIL, "error": str(e)}

@router.post("/process_query", response_model=ProcessQueryResponse)
async def process_query(data: ProcessQueryRequest):
    """Process user banking queries using AI agent with contextual awareness."""
    try:
        logger.info({
            "action": "api_process_query_start",
            "user_message": data.user_message,
            "account_number": data.account_number,
            "first_name": data.first_name
        })

        # Use the AI agent to process the query
        response = await ai_agent.process_query(
            user_message=data.user_message,
            account_number=data.account_number,
            first_name=data.first_name
        )

        logger.info({
            "action": "api_process_query_success",
            "account_number": data.account_number,
            "response_length": len(response)
        })

        return ProcessQueryResponse(
            status=StatusMessages.SUCCESS,
            response=response
        )

    except Exception as e:
        logger.error({
            "action": "api_process_query_error",
            "error": str(e),
            "account_number": data.account_number,
            "user_message": data.user_message
        })

        return ProcessQueryResponse(
            status=StatusMessages.ERROR,
            response="Sorry, an error occurred while processing your request. Please try again.",
            error=str(e)
        )

# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": StatusMessages.HEALTHY,
        "timestamp": datetime.now().isoformat(),
        "service": "enhanced_banking_ai_backend",
        "authentication": "cnic_otp_smart_account_selection",
        "features": {
            "greeting_detection": "enabled",
            "varied_responses": "enabled",
            "context_filtering": "enabled",
            "otp_verification": "enabled",
            "smart_account_selection": "enabled",
            "transfer_confirmation": "enabled"
        }
    }


@router.post("/policy_query")
async def policy_query(request: Request):
    """Handle policy-related queries using RAG agent."""
    try:
        data = await request.json()
        user_message = data.get("user_message")
        first_name = data.get("first_name", "there")
        
        if not user_message:
            return {
                "status": "error",
                "response": "No query provided"
            }
        
        # Import here to avoid circular imports
        from rag_agent import policy_rag_agent
        
        # Check if RAG agent is initialized
        if not policy_rag_agent.initialized:
            # Try to load existing vector store first
            if not policy_rag_agent.load_existing_vector_store():
                # If no existing store, try to initialize
                if not policy_rag_agent.initialize():
                    return {
                        "status": "error",
                        "response": f"Sorry {first_name}, our policy database is currently unavailable. Please contact customer service for assistance."
                    }
        
        # Query the RAG agent
        response = policy_rag_agent.query(user_message, first_name)
        
        return {
            "status": "success",
            "response": response
        }
        
    except Exception as e:
        logger.error(f"Policy query endpoint error: {e}")
        return {
            "status": "error",
            "response": f"Sorry, I encountered an error accessing our policy documents."
        }
    




@router.post("/upload_policy_document")
async def upload_policy_document(file: UploadFile = File(...)):
    """Upload a policy document (PDF only)."""
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            return {
                "status": "error",
                "message": "Only PDF files are allowed"
            }
        
        # Validate file size (max 10MB)
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:  # 10MB
            return {
                "status": "error",
                "message": "File size must be less than 10MB"
            }
        
        # Save file to policy_documents folder
        import os
        policy_folder = "./policy_documents"
        
        # Create folder if it doesn't exist
        if not os.path.exists(policy_folder):
            os.makedirs(policy_folder)
        
        file_path = os.path.join(policy_folder, file.filename)
        
        # Check if file already exists
        if os.path.exists(file_path):
            return {
                "status": "error",
                "message": f"File '{file.filename}' already exists"
            }
        
        # Write file
        with open(file_path, "wb") as f:
            f.write(content)
        
        logger.info(f"✅ Uploaded policy document: {file.filename}")
        
        # Reinitialize RAG agent
        from rag_agent import policy_rag_agent
        reinit_success = policy_rag_agent.reinitialize()
        
        return {
            "status": "success",
            "message": f"Document '{file.filename}' uploaded successfully",
            "filename": file.filename,
            "size": len(content),
            "rag_reinitialized": reinit_success
        }
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return {
            "status": "error",
            "message": f"Upload failed: {str(e)}"
        }


@router.get("/list_policy_documents")
async def list_policy_documents():
    """Get list of all policy documents."""
    try:
        from rag_agent import policy_rag_agent
        documents = policy_rag_agent.get_documents_list()
        
        return {
            "status": "success",
            "documents": documents,
            "count": len(documents)
        }
        
    except Exception as e:
        logger.error(f"List documents error: {e}")
        return {
            "status": "error",
            "message": str(e),
            "documents": []
        }


@router.delete("/delete_policy_document/{filename}")
async def delete_policy_document(filename: str):
    """Delete a policy document."""
    try:
        import os
        
        # Validate filename (prevent directory traversal)
        if '/' in filename or '\\' in filename or '..' in filename:
            return {
                "status": "error",
                "message": "Invalid filename"
            }
        
        file_path = os.path.join("./policy_documents", filename)
        
        if not os.path.exists(file_path):
            return {
                "status": "error",
                "message": f"File '{filename}' not found"
            }
        
        # Delete file
        os.remove(file_path)
        
        logger.info(f"🗑️ Deleted policy document: {filename}")
        
        # Reinitialize RAG agent
        from rag_agent import policy_rag_agent
        reinit_success = policy_rag_agent.reinitialize()
        
        return {
            "status": "success",
            "message": f"Document '{filename}' deleted successfully",
            "rag_reinitialized": reinit_success
        }
        
    except Exception as e:
        logger.error(f"Delete error: {e}")
        return {
            "status": "error",
            "message": f"Delete failed: {str(e)}"
        }


@router.post("/reinitialize_rag")
async def reinitialize_rag():
    """Manually reinitialize RAG agent with current documents."""
    try:
        from rag_agent import policy_rag_agent
        
        success = policy_rag_agent.reinitialize()
        
        if success:
            documents = policy_rag_agent.get_documents_list()
            return {
                "status": "success",
                "message": "RAG agent reinitialized successfully",
                "documents_count": len(documents)
            }
        else:
            return {
                "status": "error",
                "message": "RAG reinitialization failed"
            }
            
    except Exception as e:
        logger.error(f"Reinitialize error: {e}")
        return {
            "status": "error",
            "message": str(e)
        }