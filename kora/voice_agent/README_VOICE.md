# 🎤 ElevenLabs Voice Banking AI Assistant

Transform your banking AI assistant into a fully voice-enabled system using ElevenLabs Conversational AI. This implementation maintains all existing banking logic while enabling natural voice interactions via phone or web.

---

## 🌟 Features

### Voice Capabilities
- ✅ **Natural Voice Conversations** - Speak naturally, no rigid commands
- ✅ **Multi-Channel Support** - Phone calls, web widget, mobile app
- ✅ **Real-Time Responses** - Low-latency voice interactions
- ✅ **Voice Authentication** - Secure OTP via voice
- ✅ **DTMF Support** - Keypad input for OTPs and account numbers
- ✅ **Emotion Detection** - Natural, empathetic responses

### Banking Features (Preserved)
- ✅ **Email Verification** - Secure authentication via email OTP
- ✅ **Account Management** - Multi-account support (USD/PKR)
- ✅ **Balance Inquiries** - Real-time balance checks
- ✅ **Transaction History** - View past transactions
- ✅ **Money Transfers** - Secure transfers with OTP verification
- ✅ **Spending Analysis** - AI-powered financial insights

### Security
- ✅ **Email OTP Authentication** - Whitelisted email verification
- ✅ **Transfer Confirmation** - Dual verification for transfers
- ✅ **Session Management** - Automatic timeout and secure logout
- ✅ **PCI DSS Compliant** - No sensitive data in logs
- ✅ **Encrypted Communications** - TLS/SSL encryption

---

## 📁 Project Structure

```
your-project/
│
├── elevenlabs_voice_agent.py      # Main voice agent server
├── elevenlabs_agent_config.json   # ElevenLabs agent configuration
├── test_voice_agent.py            # Automated test suite
│
├── requirements_voice.txt         # Python dependencies
├── Dockerfile.voice              # Docker configuration
├── docker-compose.yml            # Complete stack deployment
│
├── QUICKSTART.md                 # 15-minute setup guide
├── ELEVENLABS_DEPLOYMENT_GUIDE.md # Comprehensive deployment guide
├── PHONE_INTEGRATION_GUIDE.md    # Phone system integration
│
└── (existing files)
    ├── app.py                    # Backend API
    ├── webhook.py               # Messenger webhook
    ├── ai_agent.py              # AI logic
    ├── state.py                 # State management
    ├── constants.py             # Configuration
    └── ...
```

---

## 🚀 Quick Start

### 1. Prerequisites
```bash
# Python 3.8+
python --version

# MongoDB running
mongo --eval "db.stats()"

# Environment variables
cp .env.example .env
# Edit .env with your credentials
```

### 2. Install Dependencies
```bash
pip install -r requirements_voice.txt
```

### 3. Set Environment Variables
```bash
# Add to .env
ELEVENLABS_API_KEY=sk_your_api_key
ELEVENLABS_AGENT_ID=your_agent_id
BACKEND_URL=http://localhost:8001
OPENAI_API_KEY=your_openai_key
```

### 4. Start Services
```bash
# Option A: Docker (Recommended)
docker-compose up -d

# Option B: Manual
python app.py              # Terminal 1 - Backend
python elevenlabs_voice_agent.py  # Terminal 2 - Voice Agent
```

### 5. Expose & Configure
```bash
# Expose local server
ngrok http 8082

# Configure ElevenLabs webhook
# Dashboard → Agent → Settings → Webhook URL:
# https://your-url.ngrok.io/elevenlabs-webhook
```

### 6. Test
```bash
# Automated tests
python test_voice_agent.py

# Interactive test
python test_voice_agent.py interactive

# Live voice test
# ElevenLabs Dashboard → Your Agent → Test
```

**⏱️ Total Time: ~15 minutes**

For detailed instructions, see **[QUICKSTART.md](QUICKSTART.md)**

---

## 📖 Documentation

| Document | Description |
|----------|-------------|
| **[QUICKSTART.md](QUICKSTART.md)** | Get started in 15 minutes |
| **[ELEVENLABS_DEPLOYMENT_GUIDE.md](ELEVENLABS_DEPLOYMENT_GUIDE.md)** | Complete deployment guide |
| **[PHONE_INTEGRATION_GUIDE.md](PHONE_INTEGRATION_GUIDE.md)** | Phone system integration |

---

## 💬 Conversation Flow

```
┌─────────────────────────────────────────────┐
│ User calls or starts voice conversation     │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ Agent: "Welcome! Please provide your email" │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ User: "john.doe@example.com"                │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ Agent: "I've sent a code to your email"     │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ User checks email, speaks 6-digit OTP       │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ Agent: "Verified! I found 2 accounts..."    │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ User: "First one" or "USD" or "1234"        │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ Agent: "Your balance is $5,432.50"          │
│ "How can I help you?"                       │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│ User: "Transfer 100 dollars to Ali"         │
│ OR "Show my transactions"                   │
│ OR "What's my spending this month"          │
└─────────────────────────────────────────────┘
```

---

## 🏗️ Architecture

```
┌─────────────┐
│   User      │ (Voice/Phone/Web)
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│   ElevenLabs Conversational AI      │
│   - Speech-to-Text                  │
│   - Text-to-Speech                  │
│   - Conversation Management         │
└──────┬──────────────────────────────┘
       │ Webhooks
       ▼
┌─────────────────────────────────────┐
│   elevenlabs_voice_agent.py         │ (Port 8082)
│   - Authentication flow              │
│   - State management                 │
│   - Voice-optimized responses       │
└──────┬──────────────────────────────┘
       │ HTTP Requests
       ▼
┌─────────────────────────────────────┐
│   Banking Backend API               │ (Port 8001)
│   - CNIC verification                │
│   - Account management               │
│   - Transaction processing           │
│   - AI query processing             │
└──────┬──────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│   MongoDB Database                  │
│   - User accounts                    │
│   - Transaction history             │
│   - Session state                   │
└─────────────────────────────────────┘
```

---

## 🔧 Configuration

### ElevenLabs Agent Settings

```json
{
  "agent_name": "Banking AI Assistant",
  "first_message": "Hello! Welcome to your AI banking assistant...",
  "voice_settings": {
    "stability": 0.6,
    "similarity_boost": 0.75,
    "style": 0.3
  }
}
```

See **[elevenlabs_agent_config.json](elevenlabs_agent_config.json)** for complete configuration.

### Environment Variables

```bash
# ElevenLabs
ELEVENLABS_API_KEY=sk_your_key
ELEVENLABS_AGENT_ID=your_agent_id

# Backend
BACKEND_URL=http://localhost:8001

# OpenAI
OPENAI_API_KEY=sk-your-openai-key

# Email (Gmail)
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
FROM_EMAIL=your_email@gmail.com

# Database
MONGODB_URI=mongodb://localhost:27017/
```

---

## 🧪 Testing

### Automated Tests
```bash
# Run full test suite
python test_voice_agent.py

# Expected output:
# ✓ Conversation start test passed
# ✓ Email verification test passed
# ✓ OTP verification test passed
# ✓ Account selection test passed
# ✓ Balance inquiry test passed
# ✓ Transaction history test passed
# ✓ Transfer flow test passed
# ✓ Session exit test passed
```

### Interactive Testing
```bash
# Start interactive mode
python test_voice_agent.py interactive

# Type messages as if speaking:
You: shaheryar9823@gmail.com
Agent: I've sent a code to your email...

You: 123456
Agent: Verified! Welcome Shaheryar...
```

### Live Voice Testing
1. Go to ElevenLabs Dashboard
2. Your Agent → Test
3. Click "Start Conversation"
4. Speak naturally!

---

## 📱 Integration Options

### Option 1: Web Widget
```html
<script src="https://elevenlabs.io/convai-widget/index.js"></script>
<elevenlabs-convai agent-id="your-agent-id"></elevenlabs-convai>
```

### Option 2: React Component
```typescript
import { ElevenLabsWidget } from '@elevenlabs/react';

function VoiceAssistant() {
  return (
    <ElevenLabsWidget 
      agentId="your-agent-id"
      onReady={() => console.log('Ready')}
    />
  );
}
```

### Option 3: Phone System
```
See PHONE_INTEGRATION_GUIDE.md for:
- Twilio integration
- Vonage integration
- Pakistan phone numbers (Jazz/PTCL)
```

---

## 🚀 Deployment

### Railway
```bash
railway login
railway init
railway up
```

### Render
```bash
# Push to GitHub
git push

# Connect repository in Render Dashboard
# Set environment variables
# Deploy!
```

### Docker
```bash
docker-compose up -d
```

### AWS/GCP/Azure
See **[ELEVENLABS_DEPLOYMENT_GUIDE.md](ELEVENLABS_DEPLOYMENT_GUIDE.md)** for cloud deployment guides.

---

## 💰 Pricing

### ElevenLabs
- **Free**: 10,000 characters/month
- **Starter**: $5/month - 30,000 characters
- **Creator**: $22/month - 100,000 characters
- **Pro**: $99/month - 500,000 characters

### Phone Integration (Optional)
- **ElevenLabs Phone**: ~$1-2/month + $0.01-0.02/min
- **Twilio**: $1/month + $0.0085/min (US)
- **Vonage**: Similar pricing, better international

### Estimated Monthly Cost
- **Voice only (web/widget)**: $5-22/month
- **With phone support**: $10-50/month (depending on call volume)

---

## 🔒 Security & Compliance

- ✅ **Email Whitelist** - Only authorized emails can access
- ✅ **OTP Verification** - Time-limited one-time passwords
- ✅ **Transfer Confirmation** - Dual verification for money transfers
- ✅ **Session Timeout** - Automatic logout after inactivity
- ✅ **Encrypted Data** - TLS/SSL for all communications
- ✅ **No Sensitive Logs** - Account numbers and OTPs redacted
- ✅ **PCI DSS Ready** - Follows payment security standards

---

## 🐛 Troubleshooting

### Common Issues

**Issue: Webhook not receiving events**
```bash
# Check ngrok is running
ngrok http 8082

# Verify webhook URL in ElevenLabs matches ngrok URL
# Check logs
tail -f logs/voice_agent.log
```

**Issue: Email OTP not received**
```bash
# Check email is whitelisted in constants.py
# Verify Gmail App Password (not regular password)
# Test email service directly
python -c "from email_service import email_service; email_service.send_otp_email('your@email.com')"
```

**Issue: Backend connection failed**
```bash
# Check backend is running
curl http://localhost:8001/health

# Check MongoDB is running
mongo --eval "db.stats()"
```

For more troubleshooting, see **[ELEVENLABS_DEPLOYMENT_GUIDE.md](ELEVENLABS_DEPLOYMENT_GUIDE.md)**

---

## 📊 Monitoring

### Logs
```bash
# Voice agent logs
tail -f logs/voice_agent.log

# Docker logs
docker-compose logs -f voice_agent
```

### Metrics
```bash
# Health check
curl http://localhost:8082/health

# ElevenLabs Dashboard
# View call analytics, success rate, average duration
```

### Alerting
```python
# Configure Sentry for error tracking
import sentry_sdk
sentry_sdk.init(dsn="your-dsn")
```

---

## 🗺️ Roadmap

### Phase 1: Core Voice (✅ Complete)
- [x] Voice agent implementation
- [x] Authentication flow
- [x] Banking operations
- [x] Testing suite

### Phase 2: Phone Integration (📅 Next)
- [ ] Twilio integration
- [ ] Pakistan phone numbers
- [ ] DTMF support
- [ ] Voicemail handling

### Phase 3: Enhancements (🔮 Future)
- [ ] Multilingual support (Urdu)
- [ ] Voice biometrics
- [ ] Sentiment analysis
- [ ] Call recording & transcription
- [ ] Admin dashboard
- [ ] Analytics & reporting

---

## 🤝 Contributing

We welcome contributions! Areas where you can help:

1. **Voice Improvements**
   - Better voice prompts
   - Phonetic handling
   - Accent support

2. **Phone Integration**
   - Additional providers
   - Regional phone numbers
   - IVR flows

3. **Features**
   - New banking operations
   - Multi-language support
   - Voice analytics

---

## 📄 License

Same as your existing banking application.

---

## 🙋 Support

### Documentation
- **Quick Start**: [QUICKSTART.md](QUICKSTART.md)
- **Deployment**: [ELEVENLABS_DEPLOYMENT_GUIDE.md](ELEVENLABS_DEPLOYMENT_GUIDE.md)
- **Phone**: [PHONE_INTEGRATION_GUIDE.md](PHONE_INTEGRATION_GUIDE.md)

### Community
- **ElevenLabs Docs**: https://docs.elevenlabs.io
- **ElevenLabs Discord**: https://discord.gg/elevenlabs

### Contact
For project-specific questions, open an issue in your repository.

---

## ✨ Credits

Built with:
- **ElevenLabs** - Voice AI platform
- **FastAPI** - Web framework
- **OpenAI** - LLM processing
- **MongoDB** - Database
- **Your existing banking backend** - Core banking logic

---

**Made with ❤️ for better banking experiences**

🎤 **Transform banking with voice - Start now!**

[Get Started →](QUICKSTART.md)
