# DataTrack AI Service

AI-powered document processing service for Kochi Metro Rail Limited (KMRL). This service provides intelligent document analysis capabilities including OCR, classification, entity extraction, priority scoring, summarization, and semantic search.

Built for **Smart India Hackathon 2025** (Problem Statement SIH25080).

## 🎯 Overview

The AI Service is a FastAPI-based microservice that processes documents through an intelligent pipeline:

```
Document → OCR → Classification → Entity Extraction → Priority Scoring → Summarization → Indexing
```

### Key Capabilities

- **OCR Processing**: Extract text from PDFs and images (English & Malayalam support)
- **Document Classification**: Categorize documents into KMRL-specific categories
- **Entity Extraction**: Extract persons, organizations, dates, amounts, and more
- **Priority Scoring**: Calculate urgency scores (1-10) with routing recommendations
- **Summarization**: Generate executive summaries with key points and action items
- **Semantic Search**: Find similar documents using vector embeddings

## 🛠️ Tech Stack

| Component    | Technology                              |
| ------------ | --------------------------------------- |
| Framework    | FastAPI 0.109.0                         |
| AI Model     | Google Gemini 2.0 Flash                 |
| OCR          | Google Cloud Vision API + Gemini Vision |
| Embeddings   | Gemini text-embedding-004               |
| Vector Store | Pinecone                                |

| Runtime      | Python 3.11+                            |

## 📋 Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- **Required**: Google Gemini API key ([Get one here](https://aistudio.google.com/app/apikey))
- **Optional**: Google Cloud Vision credentials (for enhanced OCR)
- **Optional**: Pinecone API key (for semantic search)

## 🚀 Installation

### 1. Clone the Repository

```bash
cd DataTrack-KMRL-SIH2025/backend
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install PDF Processing Dependencies (Optional but Recommended)

For better PDF processing:

```bash
pip install PyMuPDF  # Recommended
# OR
pip install pdf2image  # Requires Poppler installation
```

### 5. Configure Environment Variables

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```dotenv
# Required
GEMINI_API_KEY=your_gemini_api_key_here

# Optional - Enhanced OCR
GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json
VISION_API_ENABLED=true

# Optional - Semantic Search
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=datatrack-documents

# Optional - Caching
CACHE_ENABLED=true
```

## ▶️ Running the Service

### Development Mode (with auto-reload)

```bash
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001
```

### Production Mode

```bash
python -m uvicorn src.main:app --host 0.0.0.0 --port 8001 --workers 4
```

### Using Docker

```bash
docker build -t datatrack-ai-service .
docker run -p 8001:8001 --env-file .env datatrack-ai-service
```

## 📡 API Endpoints Overview

Once running, the service provides these endpoints:

| Endpoint               | Method | Description                       |
| ---------------------- | ------ | --------------------------------- |
| `/health`              | GET    | Health check                      |
| `/api/process`      | POST   | Full document processing pipeline |
| `/api/ocr`          | POST   | OCR text extraction               |
| `/api/classify`     | POST   | Document classification           |
| `/api/extract`      | POST   | Entity extraction                 |
| `/api/priority`     | POST   | Priority scoring                  |
| `/api/summarize`    | POST   | Document summarization            |
| `/api/embed`        | POST   | Generate embeddings               |
| `/api/search`       | POST   | Semantic search                   |
| `/api/index`        | POST   | Index document to vector store    |
| `/api/similar/{id}` | GET    | Find similar documents            |
| `/api/similarity`   | POST   | Compute text similarity           |
| `/metrics`             | GET    | Service metrics                   |

### Interactive API Documentation

- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## 🔧 Quick Start Examples

### Health Check

```bash
curl http://localhost:8001/health
```

### Process a PDF Document

```bash
# Using the test script
cd test
python test-full-process.py "path/to/document.pdf"
```

### Classify Text

```bash
curl -X POST http://localhost:8001/api/classify \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Safety inspection report for Aluva metro station...",
    "include_reasoning": true
  }'
```

### Generate Embeddings

```bash
curl -X POST http://localhost:8001/api/embed \
  -H "Content-Type: application/json" \
  -d '{
    "texts": ["Metro rail maintenance schedule for December 2025"],
    "model": "text-embedding-004",
    "task_type": "retrieval_document"
  }'
```

### Semantic Search

```bash
curl -X POST http://localhost:8001/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "safety inspection report",
    "top_k": 5
  }'
```

## 🚀 Quick Start

### 1. Start Backend Services

```bash
# Start AI backend
cd backend
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001

# Start Node.js server
cd server
npm run dev
```

### 2. Start Frontend

```bash
cd client
npm run dev
```

## 🗂️ Project Structure

```
DataTrack-KMRL-SIH2025/
├── client/                    # Next.js frontend
├── server/                    # Node.js API server
├── backend/                   # 🔄 Python AI services (renamed from ai-service)
├── shared/                    # Shared types & utilities
├── docs/                      # Documentation
└── deployment/                # Docker & deployment configs
```

## 📂 Main Directories

### `/backend` - AI/ML Services (Python FastAPI)

```
backend/                          # 🔄 Renamed from ai-service
├── .env.example
├── Dockerfile
├── README.md
├── requirements.txt
├── src/
│   ├── main.py                   # FastAPI application
│   ├── config/
│   │   ├── settings.py
│   │   └── prompts.py
│   ├── models/
│   │   ├── gemini_client.py
│   │   ├── vision_ocr.py
│   │   └── embeddings.py
│   ├── services/
│   │   ├── classifier.py
│   │   ├── extractor.py
│   │   ├── scorer.py
│   │   └── summarizer.py
│   └── utils/
└── docs/
```

## 📚 Documentation

- [API Documentation](docs/API.md) - Detailed endpoint documentation
- [Architecture](docs/ARCHITECTURE.md) - System architecture and data flow
- [Configuration](docs/CONFIGURATION.md) - Environment variables guide
- [Testing](docs/TESTING.md) - How to run tests

## 🏷️ KMRL Document Categories

The service classifies documents into these KMRL-specific categories:

| Category    | Description                                   |
| ----------- | --------------------------------------------- |
| ENGINEERING | Technical documents, drawings, specifications |
| MAINTENANCE | Maintenance schedules, repair logs            |
| SAFETY      | Safety reports, incident reports, compliance  |
| FINANCIAL   | Invoices, budgets, financial statements       |
| REGULATORY  | Government correspondence, permits, licenses  |
| HR          | Employee documents, policies, training        |
| LEGAL       | Contracts, agreements, legal correspondence   |
| OPERATIONAL | Operations manuals, procedures, daily reports |

## 🌐 Language Support

- **English**: Full support
- **Malayalam (മലയാളം)**: OCR and classification support

## ⚡ Performance

- Average processing time: ~3-5 seconds per document
- Supports concurrent requests (up to 10 by default)
- Built-in rate limiting for API quotas
- In-memory caching for repeated queries

## 🔒 Security Notes

- Store API keys in environment variables, never commit `.env`
- Use HTTPS in production
- Configure CORS appropriately for your deployment

## 🐛 Troubleshooting

### "GEMINI_API_KEY is not configured"

Ensure your `.env` file exists and contains a valid API key:

```bash
GEMINI_API_KEY=your_key_here
```

### OCR returns empty text

1. Ensure the document is readable (not corrupted)
2. Try enabling Google Cloud Vision for better results
3. Check if PyMuPDF is installed: `pip install PyMuPDF`

### Pinecone connection failed

1. Verify your Pinecone API key
2. Ensure the index exists and matches `PINECONE_INDEX_NAME`
3. Check region settings

## 📝 License

This project is part of Smart India Hackathon 2025 submission.

## 👥 Team DataTrack

Built with ❤️ for Team DataTrack (Kochi Metro Rail Limited)
