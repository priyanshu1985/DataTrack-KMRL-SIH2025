# 🚇 DataTrack - KMRL Document Management System

<div align="center">

**AI-Powered Document Automation for Kochi Metro Rail Limited**

[![Smart India Hackathon 2025](https://img.shields.io/badge/SIH-2025-blue)](https://sih.gov.in/)
[![Problem Statement](https://img.shields.io/badge/PS-SIH25080-green)](#)
[![Next.js](https://img.shields.io/badge/Next.js-14-black)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-blue)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](#)

[Features](#-features) • [Tech Stack](#-tech-stack) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [Team](#-team)

</div>

---

## 📖 About

DataTrack is an intelligent document management and automation system designed specifically for **Kochi Metro Rail Limited (KMRL)** to streamline document processing, classification, and routing across multiple departments. Built for Smart India Hackathon 2025.

### Problem Statement (SIH25080)

> Develop an AI-powered system to automate document ingestion, OCR processing, intelligent classification, and automated routing for metro rail operations.

### Key Challenges Solved

- ✅ Manual document processing taking hours
- ✅ Inconsistent classification across departments
- ✅ Delayed routing to relevant stakeholders
- ✅ Lack of compliance tracking
- ✅ No centralized search capability
- ✅ Bilingual document support (English + Malayalam)

---

## ✨ Features

### 🔍 Intelligent OCR & Processing

- **Google Cloud Vision API** for high-accuracy text extraction
- **Google Document AI** for structured data extraction
- **Image preprocessing** for enhanced OCR quality
- **Multilingual support** (English, Malayalam, Hindi)
- **Format support**: PDF, JPG, PNG, TIFF, DOCX, TXT

### 🎯 AI-Powered Classification

- **Gemini 2.5 Flash** for intelligent document categorization
- **8 document categories**: Engineering, Maintenance, Safety, Financial, Regulatory, HR, Legal, Operational
- **Automatic subcategory detection**
- **Confidence scoring** for accuracy tracking

### 📊 Smart Analytics Dashboard

- Real-time document processing metrics
- Department-wise analytics
- Compliance tracking dashboard
- Processing time trends
- Category distribution charts

### 🔎 Advanced Search

- Full-text search across all documents
- Semantic search powered by Gemini AI
- Filter by category, department, date range
- Search in extracted content and metadata

### 🔔 Real-time Notifications

- WebSocket-based live updates
- Priority-based notification system
- Desktop notifications (Web Notification API)
- Email alerts for high-priority documents

### 🎭 Role-Based Access Control

- **Admin**: Full system access
- **Executive**: Manage all documents
- **Manager**: Department-level access
- **Staff**: Limited document access
- **Viewer**: Read-only access

### 🌐 Bilingual Support

- English-Malayalam interface switching
- Malayalam OCR processing
- Bilingual search capabilities

---

## 🛠️ Tech Stack

### Frontend

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: Shadcn/UI
- **State Management**: Zustand
- **Data Fetching**: React Query
- **Charts**: Recharts
- **Real-time**: Socket.io Client

### Backend

- **Runtime**: Node.js 20
- **Framework**: Express.js
- **Language**: TypeScript
- **Database**: PostgreSQL (via Supabase)
- **Authentication**: JWT + Supabase Auth
- **File Storage**: AWS S3 + Supabase Storage
- **Real-time**: Socket.io

### AI/ML Services

- **OCR**: Google Cloud Vision API
- **Document AI**: Google Cloud Document AI
- **Classification**: Gemini 2.5 Flash
- **Semantic Search**: Gemini Embeddings
- **Vector DB**: Pinecone (planned)

### DevOps

- **Containerization**: Docker
- **Frontend Hosting**: Vercel
- **Backend Hosting**: Azure App Service
- **Database**: Supabase (managed PostgreSQL)
- **Storage**: AWS S3
- **CI/CD**: GitHub Actions (planned)

---

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm/yarn/bun
- Python 3.9+ (for AI backend)
- Docker & Docker Compose (recommended)

### Local Development (Docker - Recommended)

1. **Clone and Setup**

   ```bash
   git clone https://github.com/kasimlohar/DataTrack-KMRL-SIH2025.git
   cd DataTrack-KMRL-SIH2025

   # Copy template and configure
   cp .env.template .env
   # Edit .env to set your Supabase URL and other keys
   ```

2. **Start Development Stack**

   ```bash
   # Start MinIO and backend services
   docker compose -f docker-compose.dev.yml up --build

   # In another terminal, start frontend
   cd frontend && npm install && npm run dev
   ```

3. **Verify Security**

   ```bash
   # Check no service keys leaked to frontend
   python tools/check_no_service_key_in_frontend.py
   ```

4. **Access Services**
   - Frontend: `http://localhost:8080`
   - Backend API: `http://localhost:8001`
   - API Docs: `http://localhost:8001/docs`
   - MinIO Console: `http://localhost:9001` (minioadmin/minioadmin)

### Alternative: Manual Setup

#### Server Configuration

```bash
cd server
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables:

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- `JWT_SECRET`
- `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_BUCKET`
- `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_CLOUD_PROJECT_ID`
- `GEMINI_API_KEY`

See [`server/.env.example`](./server/.env.example) for full configuration.

#### Client Configuration

```bash
cd client
cp .env.example .env.local
# Edit .env.local with your configuration
```

See [`client/.env.example`](./client/.env.example) for details.

#### Google Cloud Credentials

1. Download service account JSON from GCP Console
2. Place in `server/config/google-cloud-credentials.json`
3. See [`server/config/README.md`](./server/config/README.md) for detailed instructions

### 4️⃣ Database Setup

```bash
cd server
npm run db:setup
npm run db:migrate
npm run db:seed  # Optional: Load sample data
```

### 5️⃣ Run Development Servers

**Terminal 1 - Backend:**

```bash
cd server
npm run dev
# Server runs on http://localhost:5000
```

**Terminal 2 - Frontend:**

```bash
cd client
npm run dev
# App runs on http://localhost:8080
```

### 6️⃣ Access Application

- **Frontend**: http://localhost:8080
- **Backend API**: http://localhost:5000/api
- **API Docs**: http://localhost:5000/api/docs (planned)

**Default Login:**

- Email: `admin@kmrl.gov.in`
- Password: `Admin@123`

---

## 📚 Documentation

### Getting Started

- [📘 Quick Start Guide](./docs/QUICK_START.md)
- [🏗️ Architecture Overview](./docs/ARCHITECTURE.md)
- [📊 Project Structure](./docs/PROJECT_STRUCTURE.md)
- [✅ Demo Checklist](./docs/DEMO_CHECKLIST.md)

### API & Integration

- [🔌 API Routes Documentation](./docs/api-routes.md)
- [🗄️ Database Schema](./docs/database-schema.md)
- [🔗 Frontend Integration Guide](./docs/FRONTEND_INTEGRATION_GUIDE.md)
- [⚙️ Analytics API](./docs/analytics-api.md)

### Implementation Guides

- [📄 OCR Implementation](./docs/implementation/ocr/)
- [🤖 AI Processing Pipeline](./docs/implementation/ENHANCED_OCR_IMPLEMENTATION_REPORT.md)
- [📤 Upload System](./docs/implementation/UPLOAD_SYSTEM_COMPLETE_SUMMARY.md)
- [🔧 Fixes & Improvements](./docs/implementation/FIXES.md)

### Integration

- [🔄 Frontend-Backend Integration](./docs/integration/FRONTEND_BACKEND_INTEGRATION.md)
- [📖 Integration Guide](./docs/integration/INTEGRATION_GUIDE.md)
- [📊 Integration Status](./docs/integration/INTEGRATION_STATUS.md)

### Testing

- [✅ Manual Test Checklist](./docs/testing/MANUAL_TEST_CHECKLIST.md)
- [📝 Test Results](./docs/testing/TEST_RESULTS.md)

### Audit Reports

- [🔍 Backend Audit Report](./docs/audits/BACKEND_AUDIT_REPORT.md)
- [📋 Phase 1 Audit Report](./docs/audits/PHASE1_AUDIT_REPORT.md)

### AI Coding Standards

See [`ai-rules/`](./ai-rules/) for comprehensive coding guidelines:

- General Standards | Next.js Patterns | Supabase Conventions
- API Patterns | React Components | State Management
- KMRL Domain Knowledge | Bilingual Support
- Common Pitfalls | Demo Readiness

---

## 🗂️ Project Structure

```
DataTrack-KMRL-SIH2025/
├── client/                    # Next.js frontend
│   ├── app/                   # App Router pages
│   ├── components/            # React components
│   ├── hooks/                 # Custom hooks
│   ├── services/              # API services
│   └── types/                 # TypeScript types
│
├── server/                    # Express backend
│   ├── src/
│   │   ├── controllers/       # Request handlers
│   │   ├── services/          # Business logic
│   │   ├── routes/            # API routes
│   │   ├── middleware/        # Express middleware
│   │   └── utils/             # Helper functions
│   ├── config/                # Configuration files
│   └── db/                    # Database migrations
│
├── shared/                    # Shared code (types, schemas)
│   ├── types/                 # TypeScript definitions
│   ├── schemas/               # Zod validation schemas
│   └── constants/             # Shared constants
│
├── ai-services/               # Python AI microservices (planned)
│
├── docs/                      # Documentation
│   ├── audits/
│   ├── implementation/
│   ├── integration/
│   ├── prompts/
│   └── testing/
│
├── ai-rules/                  # AI coding guidelines
├── data/                      # Sample data & seeds
├── deployment/                # Docker, K8s configs
├── scripts/                   # Utility scripts
└── lib/                       # Shared libraries
```

See [`docs/PROJECT_STRUCTURE.md`](./docs/PROJECT_STRUCTURE.md) for detailed structure.

---

## 🎯 Features Roadmap

### ✅ Completed

- [x] Document upload with drag-and-drop
- [x] OCR processing (Vision API + Document AI)
- [x] AI classification (Gemini)
- [x] Entity extraction
- [x] Advanced search (full-text + semantic)
- [x] Real-time notifications (WebSocket)
- [x] Analytics dashboard
- [x] Role-based access control
- [x] Bilingual UI (English/Malayalam)

### 🚧 In Progress

- [ ] Frontend-backend integration testing
- [ ] Demo preparation
- [ ] Performance optimization
- [ ] Mobile responsive design

### 📝 Planned

- [ ] Email notifications
- [ ] Document versioning
- [ ] Audit trail logging
- [ ] Compliance workflows
- [ ] Mobile app (React Native)
- [ ] Offline mode (PWA)
- [ ] Advanced analytics (ML insights)
- [ ] Integration with KMRL systems

---

## 🧪 Testing

### Run Tests

```bash
# Backend tests
cd server
npm run test

# Frontend tests (if configured)
cd client
npm run test
```

### Manual Testing

Follow the [Manual Test Checklist](./docs/testing/MANUAL_TEST_CHECKLIST.md) for comprehensive testing scenarios.

### Demo Scenarios

Prepare for demo using the [Demo Checklist](./docs/DEMO_CHECKLIST.md).

---

## 🚀 Deployment

### Frontend (Vercel)

```bash
cd client
vercel --prod
```

### Backend (Azure)

```bash
cd server
# Follow Azure deployment guide
az webapp up --name datatrack-api
```

### Docker (Full Stack)

```bash
docker-compose up -d
```

See [`deployment/`](./deployment/) for detailed deployment guides.

---

## 🤝 Contributing

This is a hackathon project for Smart India Hackathon 2025. For collaboration:

1. Fork the repository
2. Create feature branch: `git checkout -b feature/AmazingFeature`
3. Commit changes: `git commit -m 'Add AmazingFeature'`
4. Push to branch: `git push origin feature/AmazingFeature`
5. Open Pull Request

---

## 👥 Team

**Team Name**: DataTrack
**Institution**: [Your Institution]
**Hackathon**: Smart India Hackathon 2025
**Problem Statement**: SIH25080

### Team Members

- **[Your Name]** - Full Stack Developer
- **[Team Member 2]** - Backend Developer
- **[Team Member 3]** - Frontend Developer
- **[Team Member 4]** - AI/ML Engineer
- **[Team Member 5]** - UI/UX Designer
- **[Team Member 6]** - DevOps Engineer

### Mentors

- **[Mentor Name]** - Technical Mentor

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Kochi Metro Rail Limited (KMRL)** for the problem statement
- **Smart India Hackathon 2025** organizers
- **Google Cloud Platform** for Vision API and Document AI
- **Supabase** for backend infrastructure
- **Vercel** for frontend hosting

---

## 📞 Contact

**Project Repository**: [github.com/kasimlohar/DataTrack-KMRL-SIH2025](https://github.com/kasimlohar/DataTrack-KMRL-SIH2025)

**Email**: your.email@example.com

---

<div align="center">

**Built with ❤️ for Smart India Hackathon 2025**

[⬆ Back to Top](#-datatrack---kmrl-document-management-system)

</div>
