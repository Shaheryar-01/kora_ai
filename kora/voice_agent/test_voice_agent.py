"""
Test Script for ElevenLabs Voice Agent
Tests all major conversation flows
"""

import asyncio
import httpx
import json
from typing import Dict, Any

BASE_URL = "http://localhost:8082"
TEST_CONVERSATION_ID = "test-conv-123"
TEST_EMAIL = "shaheryar9823@gmail.com"


async def send_webhook_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Send a webhook event to the voice agent"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/elevenlabs-webhook",
            json=event
        )
        return response.json()


async def test_conversation_start():
    """Test conversation initialization"""
    print("\n=== Test 1: Conversation Start ===")
    
    event = {
        "type": "conversation_initiation_metadata",
        "conversation_initiation_metadata_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "agent_id": "test-agent"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "email" in expected_text.lower(), "Should ask for email"
    print("✓ Conversation start test passed")


async def test_email_verification():
    """Test email input"""
    print("\n=== Test 2: Email Verification ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": TEST_EMAIL
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "sent" in expected_text.lower() or "code" in expected_text.lower(), "Should confirm OTP sent"
    print("✓ Email verification test passed")


async def test_invalid_otp():
    """Test invalid OTP"""
    print("\n=== Test 3: Invalid OTP ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "999999"  # Wrong OTP
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "wrong" in expected_text.lower() or "invalid" in expected_text.lower(), "Should reject invalid OTP"
    print("✓ Invalid OTP test passed")


async def test_valid_otp():
    """Test valid OTP (you'll need to get actual OTP from email)"""
    print("\n=== Test 4: Valid OTP ===")
    print("⚠️  Please check your email and enter the OTP:")
    otp = input("OTP: ").strip()
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": otp
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "account" in expected_text.lower(), "Should show accounts after verification"
    print("✓ Valid OTP test passed")


async def test_account_selection():
    """Test account selection"""
    print("\n=== Test 5: Account Selection ===")
    
    # Test different selection methods
    test_cases = [
        "first",
        "USD",
        "1234"  # last 4 digits
    ]
    
    for selection in test_cases:
        print(f"\nTrying selection: '{selection}'")
        event = {
            "type": "user_transcript",
            "user_transcript_event": {
                "conversation_id": TEST_CONVERSATION_ID,
                "user_transcript": selection
            }
        }
        
        response = await send_webhook_event(event)
        print(f"Response: {json.dumps(response, indent=2)}")


async def test_balance_inquiry():
    """Test balance inquiry"""
    print("\n=== Test 6: Balance Inquiry ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "What's my balance?"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "balance" in expected_text.lower() or "$" in expected_text or "rupee" in expected_text.lower()
    print("✓ Balance inquiry test passed")


async def test_transaction_history():
    """Test transaction history"""
    print("\n=== Test 7: Transaction History ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "Show me my last 5 transactions"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "transaction" in expected_text.lower()
    print("✓ Transaction history test passed")


async def test_transfer_initiation():
    """Test transfer initiation"""
    print("\n=== Test 8: Transfer Initiation ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "Transfer 100 rupees to Ali"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "otp" in expected_text.lower() or "code" in expected_text.lower()
    print("✓ Transfer initiation test passed")


async def test_transfer_otp():
    """Test transfer OTP"""
    print("\n=== Test 9: Transfer OTP ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "12345"  # Any 1-5 digit code
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "confirm" in expected_text.lower()
    print("✓ Transfer OTP test passed")


async def test_transfer_confirmation():
    """Test transfer confirmation"""
    print("\n=== Test 10: Transfer Confirmation ===")
    
    # Test "yes" confirmation
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "yes"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    assert "complete" in expected_text.lower() or "sent" in expected_text.lower()
    print("✓ Transfer confirmation test passed")


async def test_exit():
    """Test session exit"""
    print("\n=== Test 11: Session Exit ===")
    
    event = {
        "type": "user_transcript",
        "user_transcript_event": {
            "conversation_id": TEST_CONVERSATION_ID,
            "user_transcript": "exit"
        }
    }
    
    response = await send_webhook_event(event)
    print(f"Response: {json.dumps(response, indent=2)}")
    
    expected_text = response.get("agent_response", {}).get("text", "")
    should_end = response.get("agent_response", {}).get("end_conversation", False)
    
    assert "thank" in expected_text.lower() or "goodbye" in expected_text.lower()
    assert should_end, "Should end conversation"
    print("✓ Session exit test passed")


async def test_health_check():
    """Test health endpoint"""
    print("\n=== Test 12: Health Check ===")
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        data = response.json()
        
    print(f"Health: {json.dumps(data, indent=2)}")
    assert data["status"] == "healthy", "Should be healthy"
    print("✓ Health check test passed")


async def run_all_tests():
    """Run all tests in sequence"""
    print("=" * 60)
    print("ELEVENLABS VOICE AGENT TEST SUITE")
    print("=" * 60)
    
    try:
        # Basic tests
        await test_health_check()
        await test_conversation_start()
        
        # Authentication flow
        await test_email_verification()
        print("\n⚠️  OTP has been sent to your email. Check your inbox!")
        await asyncio.sleep(2)
        
        await test_invalid_otp()
        await test_valid_otp()
        
        # Account selection
        await test_account_selection()
        
        # Banking operations
        await test_balance_inquiry()
        await test_transaction_history()
        
        # Transfer flow (optional - uncomment to test)
        # print("\n⚠️  WARNING: Next tests will create actual transfers!")
        # confirm = input("Proceed with transfer tests? (yes/no): ")
        # if confirm.lower() == "yes":
        #     await test_transfer_initiation()
        #     await test_transfer_otp()
        #     await test_transfer_confirmation()
        
        # Session management
        await test_exit()
        
        print("\n" + "=" * 60)
        print("ALL TESTS COMPLETED SUCCESSFULLY! ✓")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


async def interactive_test():
    """Interactive testing mode"""
    print("\n" + "=" * 60)
    print("INTERACTIVE TEST MODE")
    print("=" * 60)
    print("\nCommands:")
    print("  - Type a message to send to the agent")
    print("  - Type 'quit' to exit")
    print("  - Type 'reset' to start a new conversation")
    print()
    
    conversation_id = TEST_CONVERSATION_ID
    
    # Initialize conversation
    event = {
        "type": "conversation_initiation_metadata",
        "conversation_initiation_metadata_event": {
            "conversation_id": conversation_id,
            "agent_id": "test-agent"
        }
    }
    response = await send_webhook_event(event)
    print(f"Agent: {response.get('agent_response', {}).get('text', '')}\n")
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() == 'quit':
            break
        
        if user_input.lower() == 'reset':
            conversation_id = f"test-conv-{asyncio.get_event_loop().time()}"
            event = {
                "type": "conversation_initiation_metadata",
                "conversation_initiation_metadata_event": {
                    "conversation_id": conversation_id,
                    "agent_id": "test-agent"
                }
            }
            response = await send_webhook_event(event)
            print(f"Agent: {response.get('agent_response', {}).get('text', '')}\n")
            continue
        
        if not user_input:
            continue
        
        event = {
            "type": "user_transcript",
            "user_transcript_event": {
                "conversation_id": conversation_id,
                "user_transcript": user_input
            }
        }
        
        response = await send_webhook_event(event)
        agent_text = response.get('agent_response', {}).get('text', 'No response')
        print(f"Agent: {agent_text}\n")
        
        if response.get('agent_response', {}).get('end_conversation'):
            print("Conversation ended by agent.\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        asyncio.run(interactive_test())
    else:
        asyncio.run(run_all_tests())
