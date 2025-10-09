# SLM Chatbot (Simplified) - Static File Knowledge Base

A lightweight, CPU-only chatbot that answers questions by referencing a single static text file as its knowledge base. Built with FastAPI and GPT4All for fast, low-resource deployment on regular EC2 instances (no GPU needed).

## 🚀 Features

- **Static Knowledge Base**: Reads from one text file you maintain externally
- **Conversation-based API**: `POST /chat` with structured conversation format
- **CPU-only SLM**: GPT4All for local, fast responses
- **Minimal Dependencies**: Easy to install and run
- **Configurable**: KB path and model via environment variables
- **Smart Conversation Flow**: Automatic conversation start, continuation, and ending detection

## 📋 Requirements

- Python 3.9 or higher (tested on 3.9)
- 4GB+ RAM (8GB recommended)
- 2GB+ free disk space for models
- No GPU required (CPU-only operation)

## 🛠️ Quick Start

### One-time Setup

```bash
# Clone or navigate to the project directory
cd slm-chatbot-project

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Create KB file (or place your company's knowledge here)
mkdir -p data/kb
echo "Company Overview\n\nAdd your content here." > data/kb/knowledge_base.txt

# Optional: configure via .env
cat > .env << 'EOF'
KB_FILE_PATH="data/kb/knowledge_base.txt"
SLM_MODEL_NAME="gpt4all-falcon-q4_0.gguf"
SLM_MODEL_PATH="models"
EOF
```

### Run the Server

```bash
# Activate virtual environment
source venv/bin/activate

# Start the application
python -m app.main
```

Docker support removed to keep things minimal. You can add it later if needed.

## 📖 API Documentation

Once the application is running, visit:
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Chat Endpoint

The `/chat` endpoint now uses a conversation-based format for structured dialogue.

#### New Conversation Start
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "",
    "conversation": []
  }'
```

**Response:**
```json
{
  "statement": "",
  "conversation": [
    {"role": "agent", "message": "Hi! How may I help you today?"}
  ]
}
```

#### Ongoing Conversation
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "I am not able to add a job.",
    "conversation": [
      {"role": "agent", "message": "Hi! How may I help you today?"}
    ]
  }'
```

**Response:**
```json
{
  "statement": "I am not able to add a job.",
  "conversation": [
    {"role": "agent", "message": "Hi! How may I help you today?"},
    {"role": "user", "message": "I am not able to add a job."},
    {"role": "agent", "message": "I understand. Could you tell me what error you'\''re seeing on the screen?"}
  ]
}
```

#### Conversation Ending
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "Thanks for the help!",
    "conversation": [
      {"role": "agent", "message": "Hi! How may I help you today?"},
      {"role": "user", "message": "I am not able to add a job."},
      {"role": "agent", "message": "I understand. Could you tell me what error you'\''re seeing on the screen?"}
    ]
  }'
```

**Response:**
```json
{
  "statement": "Thanks for the help!",
  "conversation": [
    {"role": "agent", "message": "Hi! How may I help you today?"},
    {"role": "user", "message": "I am not able to add a job."},
    {"role": "agent", "message": "I understand. Could you tell me what error you'\''re seeing on the screen?"},
    {"role": "user", "message": "Thanks for the help!"},
    {"role": "agent", "message": "I'\''m glad I could help. Have a great day!"}
  ]
}
```

KB is managed externally. Update the file on disk and the server will auto-reload when it changes.

## 🔧 Configuration

Edit the `.env` file to customize settings:

```env
# Core Settings
KB_FILE_PATH="data/kb/knowledge_base.txt"
SLM_MODEL_NAME="gpt4all-falcon-q4_0.gguf"
SLM_MODEL_PATH="models"
SLM_MAX_TOKENS=512
SLM_TEMPERATURE=0.7
```

## 📁 Project Structure

```
slm-chatbot-project/
├── app/
│   ├── main.py              # FastAPI app with single /chat endpoint
│   ├── config.py            # Settings including KB path and model
│   ├── models/
│   │   └── schemas.py       # API schemas
│   └── services/
│       ├── kb_loader.py     # Static KB loader with lightweight retrieval
│       └── slm_service.py   # GPT4All integration
├── data/
│   └── kb/
│       └── knowledge_base.txt
├── models/                  # GPT4All model files (downloaded automatically)
├── requirements.txt
└── README.md
```

## 🧪 Testing the System

### Test Chat Functionality
```bash
# Test new conversation start
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"statement": "", "conversation": []}'

# Test ongoing conversation
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "What are the key phases of the recruitment process?",
    "conversation": [
      {"role": "agent", "message": "Hi! How may I help you today?"}
    ]
  }'

# Test conversation ending
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "statement": "Thanks, that was helpful!",
    "conversation": [
      {"role": "agent", "message": "Hi! How may I help you today?"},
      {"role": "user", "message": "What are the key phases of the recruitment process?"},
      {"role": "agent", "message": "The key phases include..."}
    ]
  }'
```

You can also visit http://localhost:8000/docs for interactive API documentation.

## 🔍 Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Run on a different port:
uvicorn app.main:app --port 8001
```

### Performance Optimization

1. **For Better Speed**: Use smaller models like `gpt4all-7B-openchat-q4_0.gguf`
2. **For Better Quality**: Use larger models like `gpt4all-13B-snoozy-q4_0.gguf`
3. **Memory Optimization**: Reduce `CHUNK_SIZE` and `SLM_MAX_TOKENS`

## 🚀 Deployment

For production, run with a process manager (e.g., systemd) and reverse proxy if needed. Docker configs were removed to keep the project minimal.

## 📚 Notes on Removed Features

- Removed document upload and management endpoints
- Removed vector store, embeddings, and PDF/DOC processing
- Removed Docker files and scripts
All of these were removed to meet the simplified, static-file-backed design.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the API documentation at `/docs`
3. Check the logs for error messages
4. Open an issue on GitHub

## 🔄 Updates and Maintenance

### Regular Maintenance
- Monitor disk space for model files
- Update dependencies periodically
- Review and update knowledge base content

### Updating the System
```bash
# Pull latest changes
git pull

# Update dependencies
pip install -r requirements.txt --upgrade

# Restart the application (stop and re-run)
pkill -f "app.main" || true
python -m app.main
```

## ▶️ Test Client (Optional)

You can exercise the API with the included test client.

```bash
# In one terminal, run the server
python -m app.main

# In another terminal, run the test suite
python test_client.py

# Or run interactive chat mode
python test_client.py interactive
```

---

**Happy Chatting! 🤖✨**

This system is designed to be your intelligent HR assessment assistant. Upload your documents, ask questions, and get AI-powered insights to help with recruitment and assessment tasks.

# Searching Process (Step by Step)
Query Input: User sends {"query": "What is the website?"} to /chat
## Direct Answer Check:
First tries heuristics to extract exact facts (website/email/phone) from KB file
Uses regex patterns to find URLs, emails, phone numbers
If found, returns immediately with confidence=1.0
## If No Direct Match:
Loads KB file (data/kb/knowledge_base.txt)
Splits text into paragraphs (chunks of ~500-800 chars)
Scores each paragraph using keyword overlap with query
Ranks by score and takes top 5 matches
## Context Building:
Takes top-scoring paragraphs as "context"
Builds prompt with context + user question
SLM Generation:
Sends prompt to local GPT4All model
Model generates response based on context
Returns response + confidence score
## Model Training
No, we did NOT download and fine-tune the model.
Pre-trained Model: We use gpt4all-falcon-q4_0.gguf - a pre-trained model from GPT4All
No Fine-tuning: The model runs as-is without any training on your data
No Training Data: We don't train it; we just use it for inference
Knowledge Source: All knowledge comes from your static KB file, not from model training
The model is essentially a "general purpose" language model that we prompt with your company's specific information to generate relevant responses.

## We DID download the model, but it's automatic
First Run: When you start the server, GPT4All automatically downloads the model file (gpt4all-falcon-q4_0.gguf) to your models/ directory
Local Storage: The ~4GB model file gets stored locally on your machine
No API: After download, it runs completely offline - no internet needed, no API calls
This shows it downloaded 4.21GB (the model file) during startup.
## How it works:
Download: GPT4All library handles the download automatically
Storage: Model stored in models/gpt4all-falcon-q4_0.gguf
Inference: Runs locally on your CPU using the downloaded file
No API: Everything happens on your machine
So we're using a pre-trained, downloaded model that runs locally - not fine-tuned, but definitely downloaded and stored on your system.