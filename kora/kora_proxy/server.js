require('dotenv').config();
const express = require('express');
const axios = require('axios');
const cors = require('cors');

const app = express();

// CORS - Allow your React frontend
app.use(cors({
  origin: ['http://localhost:3000', 'https://your-vercel-app.vercel.app'],
  credentials: true
}));

app.use(express.json());

// ============================================
// ENDPOINT 1: Proxy to Python Backend
// ============================================
app.post('/api/chat', async (req, res) => {
  try {
    const { sender_id, message } = req.body;

    if (!sender_id || !message) {
      return res.status(400).json({
        success: false,
        error: 'Missing sender_id or message'
      });
    }

    // Forward to Python backend (webhook.py)
    const response = await axios.post(
      `${process.env.PYTHON_BACKEND_URL}/api/chat`,
      { sender_id, message },
      { timeout: 60000 }
    );

    res.json({
      success: true,
      reply: response.data.reply
    });

  } catch (err) {
    console.error('Chat proxy error:', err.message);
    res.status(500).json({
      success: false,
      error: 'Failed to process chat message'
    });
  }
});

// ============================================
// ENDPOINT 2: Proxy Voice Messages
// ============================================
app.post('/api/voice', async (req, res) => {
  try {
    const { audio_base64, sender_id } = req.body;

    if (!audio_base64 || !sender_id) {
      return res.status(400).json({
        success: false,
        error: 'Missing audio or sender_id'
      });
    }

    // Forward to Python backend
    const response = await axios.post(
      `${process.env.PYTHON_BACKEND_URL}/api/voice`,
      { audio_base64, sender_id },
      { timeout: 60000 }
    );

    res.json({
      success: true,
      reply: response.data.reply,
      transcription: response.data.transcription
    });

  } catch (err) {
    console.error('Voice proxy error:', err.message);
    res.status(500).json({
      success: false,
      error: 'Failed to process voice message'
    });
  }
});

// ============================================
// ENDPOINT 3: Direct OpenAI Call (Optional)
// If you want to call OpenAI from frontend through proxy
// ============================================
app.post('/api/openai', async (req, res) => {
  try {
    const { messages, model = 'gpt-4o', temperature = 0.1 } = req.body;

    if (!messages || !Array.isArray(messages)) {
      return res.status(400).json({
        success: false,
        error: 'Invalid messages format'
      });
    }

    // Call OpenAI with hidden API key
    const response = await axios.post(
      'https://api.openai.com/v1/chat/completions',
      {
        model,
        messages,
        temperature
      },
      {
        headers: {
          'Authorization': `Bearer ${process.env.OPENAI_API_KEY}`,
          'Content-Type': 'application/json'
        },
        timeout: 60000
      }
    );

    res.json({
      success: true,
      data: response.data
    });

  } catch (err) {
    console.error('OpenAI proxy error:', err.message);
    res.status(500).json({
      success: false,
      error: 'Failed to call OpenAI'
    });
  }
});

// ============================================
// ENDPOINT 4: ElevenLabs TTS (Optional)
// ============================================
app.post('/api/elevenlabs/tts', async (req, res) => {
  try {
    const { text, voice_id = 'default' } = req.body;

    if (!text) {
      return res.status(400).json({
        success: false,
        error: 'Missing text'
      });
    }

    // Call ElevenLabs with hidden API key
    const response = await axios.post(
      `https://api.elevenlabs.io/v1/text-to-speech/${voice_id}`,
      { text },
      {
        headers: {
          'xi-api-key': process.env.ELEVENLABS_API_KEY,
          'Content-Type': 'application/json'
        },
        responseType: 'arraybuffer',
        timeout: 30000
      }
    );

    res.set('Content-Type', 'audio/mpeg');
    res.send(response.data);

  } catch (err) {
    console.error('ElevenLabs proxy error:', err.message);
    res.status(500).json({
      success: false,
      error: 'Failed to generate speech'
    });
  }
});

// ============================================
// ENDPOINT 5: Health Check
// ============================================
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'KORA Banking AI Proxy',
    endpoints: {
      chat: '/api/chat',
      voice: '/api/voice',
      openai: '/api/openai',
      elevenlabs_tts: '/api/elevenlabs/tts'
    },
    timestamp: new Date().toISOString()
  });
});

// ============================================
// Start Server
// ============================================
const PORT = process.env.PORT || 4000;

app.listen(PORT, () => {
  console.log(`✅ KORA Proxy Server running on port ${PORT}`);
  console.log(`🔗 Backend URL: ${process.env.PYTHON_BACKEND_URL}`);
  console.log(`🔐 API keys loaded: ${process.env.OPENAI_API_KEY ? '✓' : '✗'}`);
});