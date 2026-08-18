# System Architecture ( python based)

# **DataTrack: SIH System Architecture**

### *Smart Document Automation for KMRL*

---

[smart_doc_ingestion_guide](https://www.notion.so/smart_doc_ingestion_guide-2b7a992f47b780579392f0e8e42a3c70?pvs=21)

[Research the best architecture and strategies for](https://www.notion.so/Research-the-best-architecture-and-strategies-for-2b7a992f47b7806fb969e8c27b0111cf?pvs=21)

[Research the best architecture for a secure, scala](https://www.notion.so/Research-the-best-architecture-for-a-secure-scala-2b7a992f47b780d4b124c28fea400d68?pvs=21)

## 🏗️ System Architecture

### **Three-Tier Architecture Pattern**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Smart Ingestion │────│  AI Processing  │────│ Intelligent UX  │
│     Layer        │    │    Engine       │    │   & Delivery    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
    ┌─────────┐              ┌─────────┐             ┌─────────┐
    │Document │              │Knowledge│             │Analytics│
    │Database │              │   Base  │             │Dashboard│
    └─────────┘              └─────────┘             └─────────┘

```

---

## 💻 Technology Stack

### **Frontend Layer**

- **Framework:** Next.js **15.5** (App Router) — TypeScript
- **UI Components / Styling:** shadcn/ui + Tailwind CSS 3.4
- **State Management:** React hooks + small state libs (Zustand optional)
- **PWA / Offline:** Service Worker (Workbox optional) + manifest.json
- **Real-time Updates:** **Server-Sent Events (SSE)** for server→client progress; optional Socket.io for two-way needs

**Why Next.js (App Router) for SIH:**

- Fast PWA experience and SSR/ISR when needed
- Great TypeScript DX + component model for complex UI
- Easy static asset delivery on Vercel (or self-host on Azure)
- Edge-friendly routes for low-latency presigned uploads and auth flows

---

### **Backend Layer**

- **API Server:** **FastAPI 0.115+** (Python 3.10+)
- **Database:** Supabase (Postgres) for metadata, users, audit logs
- **Storage:** AWS S3 (production) — MinIO for local dev
- **Realtime:** SSE endpoints served by FastAPI or a small socket service when needed

**Why FastAPI?**

- Excellent async support for IO-heavy flows (OCR/LLM calls)
- Python ecosystem for AI (sentence-transformers, vision adapters)
- Easy to test & Dockerize; good performance for API workloads

**Why Postgres via Supabase?**

- ACID guarantees, JSON fields for flexible metadata, and built-in auth for rapid dev

---

### **AI / ML Layer**

- **OCR:** Google Cloud Vision API (documentTextDetection) — best multi-lingual & layout handling
- **LLM:** Google **Gemini 2.0 Flash** (classification, summarization, extraction, reasoning)
- **Embeddings:** Sentence-Transformers (local CPU-friendly model e.g., `all-MiniLM-L6-v2`)
- **Vector DB:** Pinecone (semantic search + similarity)
- **AI Orchestration:** Prompt templates + retry/backoff logic in FastAPI services

**AI Pipeline (high-level):**

```
file -> preproc -> google vision OCR -> detect language -> Gemini classification/extraction/summarization
     -> embeddings (sentence-transformers) -> upsert to Pinecone -> update metadata in Supabase
     -> notifications / routing

```

---

### **Infrastructure (Demo-Ready)**

- **Containerization:** Docker + docker-compose for local stacks
- **Frontend Deploy:** Vercel (preferred) or Azure Static Web Apps
- **Backend Deploy:** Azure App Service / Azure Container Apps / AKS (container-based service)
- **CI/CD:** GitHub Actions (build → tests → push → deploy)
- **Monitoring:** Basic Prometheus metrics + Grafana or Azure Monitor / Sentry for errors
- **Security:** HTTPS, JWT via Supabase Auth or short-lived session tokens, RBAC

---

### **Final Tech Stack Summary**

```json
{
  "frontend": "Next.js 15.5 (App Router) + TypeScript + Tailwind + shadcn/ui",
  "backend": "FastAPI 0.115+ (Python 3.10+)",
  "database": "PostgreSQL (Supabase)",
  "ai": "Google Vision OCR + Google Gemini 2.0 Flash + sentence-transformers",
  "vector-db": "Pinecone",
  "storage": "AWS S3 (MinIO for local dev)",
  "notifications": "Resend (email) + SSE (realtime)",
  "deployment": "Vercel (frontend) + Azure (backend)",
  "observability": "Prometheus/Grafana or Azure Monitor + Sentry",
  "advantages": [
    "Fast AI prototyping with Python",
    "PWA-ready polished frontend",
    "Managed services reduce ops"
  ]
}

```

---

## 🔧 Core Components Deep Dive

### **1. Smart Document Ingestion**

- Multi-source intake: Email, WhatsApp Business API, SharePoint, Maximo exports, manual upload
- File validation & deduplication (hashing)
- Presigned S3 uploads for large files (fast direct uploads)
- Lightweight validation API on Next.js for immediate checks

```python
# Example: ingest flow (concept)
def ingest_document(metadata):
    presign = s3_client.generate_presigned_url(...)
    create_db_record(status="UPLOADING", metadata=metadata)
    return presign

```

---

### **2. AI-Powered Processing Engine**

- Preprocessing (deskew, denoise) → Google Vision OCR → language detection (en/ml)
- LLM classification (Gemini) to infer document type (SAFETY / FINANCE / HR / ... )
- Entity extraction (dates, amounts, locations, personnel) via Gemini prompts
- Summarization + action item extraction
- Embedding generation (sentence-transformers) and upsert to Pinecone

```python
class DocumentProcessor:
    async def process_document(self, s3_key):
        text = await google_vision_ocr(s3_key)
        lang = detect_language(text)
        classification = await gemini_classify(text)
        entities = await gemini_extract(text, classification)
        summary = await gemini_summarize(text)
        embedding = embed_text(text)
        upsert_to_pinecone(doc_id, embedding, metadata)
        save_results_to_db(...)

```

---

### **3. Intelligent Routing & Notifications**

- Priority scoring (1–10) using extracted entities + keyword rules + deadlines
- Recipient determination using role mapping + department rules
- Multi-channel alerts (email via Resend, in-app SSE, optional SMS integration)
- Escalation policies for overdue or unacknowledged items

```python
class SmartRouter:
    async def route_document(document):
        priority = compute_priority(document)
        recipients = identify_recipients(document)
        if priority >= CRITICAL:
            send_immediate_alerts(recipients)
        schedule_escalations(document, recipients)

```

---

## 📊 User Experience

### **Executive Dashboard**

- Real-time metrics: processed docs, SLA compliance, top categories
- Alert center for critical items and overdue tasks
- Trend analysis and operational KPIs

### **Document Upload Interface**

- Multi-source ingestion (drag-drop, camera, email)
- Live processing progress (SSE) + instant preview + correction UI
- Confidence scores & “send to review” for low-confidence items

### **Smart Search & Discovery**

- Semantic natural language search (Pinecone) + keyword filters
- Related documents recommendations by similarity
- Advanced filters: date, type, priority, department, confidence

### **Mobile-First Design**

- Quick-capture camera upload, QR tagging, offline queue (IndexedDB)
- Background sync when connectivity returns

---

## 🚀 Demonstration Strategy

**5-Minute Live Demo Flow**

1. Upload a mixed-language doc (image/pdf) → show live OCR + classification
2. Search: “safety incidents last month” → open example summary + show routed recipients
3. Dashboard: show compliance score + processed documents metric

**Sample Data Strategy**

- A small curated dataset: safety bulletins, invoices, maintenance reports in English + Malayalam
- 6 months of synthetic/historical records for search and analytics demo

---

## 🎯 Key Differentiators

1. **Bilingual-first** — good Malayalam support via Vision + Gemini + local tuning
2. **KMRL domain context** — transport-specific prompt templates & taxonomies
3. **Fast, sub-30s processing** for typical documents (synchronous processing model)
4. **Compliance tracking** and audit trails baked in
5. **Stakeholder routing** with escalation and auditability
6. **Mobile-ready** for field teams

---

## ⚠️ Risk Mitigation

**Technical Risks**

- API rate limits → caching, batching & fallback local models
- OCR edge cases → human-in-loop verification for critical docs
- Cost control → limit LLM calls for low-value documents; cache embeddings & summaries

**Business Risks**

- Adoption → phased rollout + training + change management
- Data privacy → encryption, RBAC, limited data residency for sensitive docs
- Integration complexity → start with 2–3 connectors (Email, SharePoint, manual upload)

---

## ✅ SIH Success Factors Met

- ✅ Clear mapping from pain → features → architecture
- ✅ Realistic hackathon MVP path (48–72 hrs)
- ✅ Scalable production roadmap (vector DB, search)
- ✅ Demo-ready UX & analytics

---

## Implementation Steps (concise)

1. **MVP scope**: Email + manual upload, OCR → summarization → semantic search → alerting to Safety/Finance.
2. **Local dev**: docker-compose (FastAPI, Postgres, MinIO).
3. **Processing**: implement document processing pipeline: download → OCR → Gemini → embedding → persist → notify.
4. **Frontend**: Next.js PWA upload + SSE status page + search UI.
5. **Integrations**: Pinecone for semantic search; Supabase for auth & Postgres; Resend for email alerts.
6. **Pilot**: deploy to Azure (backend) + Vercel (frontend). Monitor & tune.

---

## Useful file / route map (where to find things)

- `frontend/app/(dashboard)/documents/page.tsx` — upload UI
- `frontend/app/api/presign/route.ts` — presigned S3 upload route
- `backend/app/api/documents/upload` — validation
- `backend/app/ai/vision.py` — Google Vision wrapper
- `backend/app/ai/gemini.py` — Gemini wrappers and prompt templates
- `backend/app/notifications/*` — Resend + SSE helpers

---

# ✅ **Final 12-Step Document Processing Flow (Updated for New Tech Stack)**

```tsx
/**
 * STEP 1: Document Upload (Frontend - Next.js)
 * Location: app/(dashboard)/documents/page.tsx
 */
User drags file → Next.js frontend →
Request presigned URL from FastAPI →
Uploads file directly to S3 →
Sends metadata to backend (documentId, file info).

/**
 * STEP 2: Initial Validation (Backend - FastAPI)
 * Location: backend/app/api/documents/create.py
 */
- Validate file type (PDF, PNG, JPG)
- Validate file size (< 20MB)
- Create document record in Supabase (status = "UPLOADING")
- Return "documentId" + presigned S3 key

/**
 * STEP 3: Upload to S3
 * Location: lib/storage/s3-client.ts
 */
User uploads directly to S3 via presigned URL.
Next.js notifies backend:
POST /api/documents/{id}/uploaded

Backend now:
- Marks document as "PROCESSING"
- Begins synchronous processing pipeline

/**
 * STEP 4: OCR / Text Extraction (Backend - Python)
 * Location: backend/app/ai/vision.py
 */
const text = GoogleVisionOCR.extract_textFrom(s3Key)
Language detection:
lang = detect_language(text)  // "en" | "ml" | "mixed"

/**
 * STEP 5: Document Classification (Gemini Flash)
 * Location: backend/app/ai/gemini_classifier.py
 */
classification = await gemini.classify(text)
/*
{
  category: "SAFETY",
  subcategory: "INCIDENT_REPORT",
  confidence: 0.92
}
*/

/**
 * STEP 6: Entity Extraction (Gemini Flash)
 * Location: backend/app/ai/gemini_extractor.py
 */
entities = await gemini.extract_entities(text, classification.category)
/*
{
  date: "2025-01-15",
  location: "Aluva Station",
  reportedBy: "John Doe",
  severity: "HIGH",
  departments: ["SAFETY", "OPERATIONS"]
}
*/

/**
 * STEP 7: Priority Calculation (Python)
 * Location: backend/app/business/priority.py
 */
priority = compute_priority({
  category: classification.category,
  severity: entities.severity,
  keywords: extract_urgency_keywords(text),
  deadline: entities.deadline
})
// returns 1–10

/**
 * STEP 8: Intelligent Routing (Python)
 * Location: backend/app/business/router.py
 */
recipients = determine_recipients({
  category: classification.category,
  priority,
  entities
})
// ["safety@kmrl.org", "operations@kmrl.org"]

/**
 * STEP 9: Vector Embeddings + Semantic Index (Pinecone)
 * Location: backend/app/ai/pinecone_service.py
 */
embedding = sentence_transformer.embed(text)
pinecone.upsert({
  id: documentId,
  values: embedding,
  metadata: {
    category: classification.category,
    date: entities.date
  }
})

/**
 * STEP 10: Database Update (Supabase)
 * Location: backend/app/db/documents.py
 */
Supabase.documents.update({
  status: "COMPLETED",
  extracted_text: text,
  language: lang,
  category: classification.category,
  subcategory: classification.subcategory,
  priority,
  confidence: classification.confidence,
  entities,
  completed_at: now()
})

/**
 * STEP 11: Notifications (Email + SSE)
 * Location: backend/app/notifications/*
 */
Resend.sendEmail({
  to: recipients,
  subject: `[Priority ${priority}] New ${classification.category} Document`,
  body: generateEmailBody(entities)
})

// SSE live update to frontend UI:
SSE.emit(userId, {
  event: "document_processed",
  documentId,
  summary: entities.title,
  priority
})

/**
 * STEP 12: Analytics & Metrics Update
 * Location: backend/app/analytics/stats.py
 */
updateAnalytics({
  category: classification.category,
  processingTime: Date.now() - startTime,
  confidence: classification.confidence
})

```

---
