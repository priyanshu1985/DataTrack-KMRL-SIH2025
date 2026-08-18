# 📄 DataTrack — Intelligent Document Automation System for KMRL (SIH2025)

# **DataTrack — Intelligent Document Automation System for KMRL (SIH2025)**

**TL;DR:** A three-tier AI automation platform that ingests multi-source documents, extracts intelligence using OCR + Gemini, routes them to the correct departments, indexes them in a bilingual knowledge base, and powers real-time dashboards.

---

## **🔎 Executive Summary**

KMRL faces severe document overload: thousands of daily files across email, WhatsApp, SharePoint, Maximo, engineering drawings, invoices, safety memos, and bilingual PDFs. DataTrack provides a unified pipeline: **Smart Ingestion → AI Engine → Knowledge Base → Real-time Analytics → PWA Dashboard.**

It solves information latency, compliance risk, departmental silos, and knowledge loss through automated classification, extraction, routing, semantic search, and real-time monitoring.

### **Key Takeaways**

1. **End-to-end automation**: ingestion → OCR → Gemini extraction → routing → indexing → notifications.
2. **Bilingual-first**: Malayalam + English OCR and semantic search.
3. **Event-driven architecture** ensures scalability and reliability.
4. **Pinecone-enabled hybrid semantic search** supports fast discovery across 1M+ documents.
5. **Next.js + FastAPI** provide a modern, responsive, PWA dashboard for real-time operations.

---

# **🏛️ High-Level System Architecture**

```
┌───────────────────────────┐
│   1. SMART INGESTION      │  Email • WhatsApp • SharePoint • Maximo • Upload
└───────────────┬───────────┘
                │  (events)
                ▼
┌───────────────────────────┐
│  2. AI PROCESSING ENGINE  │  OCR → Classification → Extraction → Routing
└───────────────┬───────────┘
                │  (enriched data + embeddings)
                ▼
┌───────────────────────────┐
│  3. UX & DELIVERY LAYER   │  Next.js PWA • Dashboard • Search • Alerts
└───────────────┬───────────┘
        ┌───────┴─────────────────────────────┐
        ▼                                     ▼
┌──────────────────┐               ┌──────────────────┐
│  DOCUMENT DB     │               │ KNOWLEDGE BASE   │
│ Postgres+S3       │               │ Pinecone + Embeds│
└──────────────────┘               └──────────────────┘
                       ▼
             ┌──────────────────┐
             │   ANALYTICS      │  SLA, trends, compliance
             └──────────────────┘

```

---

# **📦 Component Architecture (Detailed)**

Each section includes: **Purpose**, **Architecture Pattern**, **Subcomponents + code**, **Performance targets**, and **Citations**.

---

# **1. Smart Ingestion Layer**

**Pattern:** Event-driven ingestion + staging + idempotent processing.

**Sources:** Email (Graph API), WhatsApp Business API, SharePoint, Maximo, Manual/PWA Upload.

### **Purpose & Responsibilities**

- Normalize documents from all sources.
- Enforce multi-layer validation (MIME, extension, size, hash, antivirus).
- Deduplicate using SHA-256 (no repeated processing).
- Store in **S3 Staging Zone** for downstream AI processing.
- Process ingestion events with appropriate handlers.

### **Core Subcomponents**

- **Email Adapter (Graph API)**
- **WhatsApp Adapter (Webhooks)**
- **SharePoint Connector**
- **Mobile/PWA Upload Processor**
- **Validation & Virus Scanning** (hybrid ClamAV + VT)
- **Deduplication Service**

### **Code Snippet (Ingestion Event Emission)**

```python
event = {
  "source_id": f"email:{msg_id}:{attachment_id}",
  "s3_key": s3_key,
  "file_hash": sha256,
  "metadata": meta,
  "status": "received",
}


```

### **Performance Targets**

- **<2s ingestion latency (p95)** from source → S3 staging
- **>99.95% reliability** with retries + DLQ

### **References**

Ingestion architecture, S3 staging, validation layers

---

# **2. AI Processing Engine**

**Pattern:** Synchronous AI processing pipeline.

**Modules:** OCR → Language detection → Classification → Entity extraction → Summary → Embeddings → Routing.

### **Purpose & Responsibilities**

- Convert raw files into structured knowledge.
- Handle bilingual Malayalam + English OCR.
- Extract entities for finance, safety, maintenance.
- Generate summaries + action items.
- Compute routing priority and recipients.

### **Core Subcomponents**

- **OCR Engine:** Google Vision OCR (best Malayalam accuracy) ✔
- **Gemini Classifier (2.0 Flash):** document type, intent extraction.
- **Gemini Extractor:** structured JSON fields for safety, finance, engineering.
- **Summarizer:** TL;DR + Key points.
- **Priority Engine:** deadline + severity + keyword scoring.
- **Routing Engine:** department mapping + escalation.

### **Code Snippet (Processing Pipeline)**

```python
text = google_vision.extract(s3_key)
classification = gemini.classify(text)
entities = gemini.extract_entities(text, classification)
summary = gemini.summarize(text)
embedding = embedder.generate(text)

save_to_db(...)
pinecone.upsert(document_id, embedding, metadata)
route_to_departments(classification, entities)

```

### **Performance Targets**

- **<30 seconds** complete pipeline for typical PDF
- **Malayalam OCR accuracy ~90–93%** with Vision OCR
- **Classification accuracy >92%** (Gemini prompt-tuned)

### **References**

AI workflow, OCR comparision, Gemini best practices

---

# **3. Intelligent UX & Delivery Layer (Next.js PWA)**

**Pattern:** PWA with SSR + streaming + SSE.

### **Purpose & Responsibilities**

- Provide real-time UI updates during processing.
- Support uploads, previews, search, analytics, notifications.
- Deliver mobile-first experience for field teams.
- Offline support (background sync for uploads).

### **Subcomponents**

- Upload Center (drag-drop + camera)
- Document Viewer (PDF/image chunking)
- Semantic Search UI
- Department Dashboards
- Alerts Center
- Role-based rendering (admins, safety, finance)

### **Snippet: Real-Time SSE Updates**

```tsx
const eventSource = new EventSource("/api/realtime/updates");
eventSource.onmessage = (msg) => updateStatus(JSON.parse(msg.data));

```

### **Performance Targets**

- **<2s initial page load**, **<100ms UI interactions**
- Mobile-friendly capture + offline queueing

### **References**

PWA patterns, dashboard structure, SSE strategy

---

# **4. Document Database Layer (Supabase + S3)**

**Pattern:** Normalized metadata + versioning + content-addressed storage.

### **Purpose**

Store:

- Document metadata, version history
- AI outputs (classification, entities, summary)
- Processing state & audit trails

### **Schema Highlights**

- `documents(document_id, title, status, current_version_id, ...)`
- `document_versions(version_id, s3_key, sha256_hash, ...)`
- `ai_versions(ai_version_id, version_id, metadata JSONB)`

### **Snippet: Query Optimization**

```sql
CREATE INDEX idx_doc_type ON documents((metadata->>'document_type'));
CREATE INDEX idx_doc_text_search ON documents USING GIN(tsv_title);

```

### **Performance Targets**

- 1M+ documents
- <50ms indexed queries
- Deduplication with SHA-256

### **References**

Postgres schema, S3 patterns, deduplication, CQRS

---

# **5. Knowledge Base (Semantic + Hybrid Search)**

**Pattern:** Pinecone hybrid semantic + sparse search.

### **Purpose**

Provide:

- Natural language search
- Cross-lingual (Malayalam ↔ English) retrieval
- Similar document recommendations
- Entity-linked navigation

### **Pipeline**

- Embed text → Pinecone
- Metadata filters (department, date, type)
- Hybrid RRF scoring for keyword + semantic search

### **Snippet: Hybrid Search**

```python
results_dense = index.query(vector=embedding, top_k=50)
results_sparse = index.query(sparse_vector, top_k=20)
final = rrf(results_dense, results_sparse)

```

### **Performance Targets**

- **<100ms** semantic queries
- 1M+ vectors
- Metadata pre-filtering

### **References**

Semantic search architecture, multilingual search, hybrid ranking

---

# **6. Analytics Layer (Real-time + OLAP)**

**Pattern:** Stream processing + OLAP star schema.

### **Purpose**

Track:

- SLA compliance
- Volume trends
- Department load
- Error rates
- Predictive analytics (volume, backlog, risk)

### **Dimensional Model (Star Schema)**

- **fact_document_event**
- **dim_document**, **dim_workflow_state**, **dim_user**, **dim_time**

### **FastAPI Analytics API**

```python
@router.get("/analytics/kpis")
def get_kpis(period: str):
    return query_aggregate(period)

```

### **Performance Targets**

- <300ms KPI queries
- 1–3 sec for deep trend windows

### **References**

Analytics architecture, OLAP schema, KPIs

---

# **📄 OCR Comparison Table**

| Feature | Google Vision OCR | Tesseract v5 | Vertex Doc AI |
| --- | --- | --- | --- |
| Malayalam Accuracy | ⭐ Best | Medium | Good |
| Handwritten | High | Medium | High |
| Table Extraction | Basic | None | Advanced |
| Cost | Paid | Free | Paid |

(From **AI Engine Research**)

---

# **🧬 12-Step Processing Flow (Engineering Runbook)**

```
1. Upload → Next.js PWA requests presigned URL
2. User uploads to S3 directly
3. FastAPI receives "uploaded" callback → status=PROCESSING
4. Backend begins synchronous processing
5. File downloaded from S3
6. OCR via Google Vision (Malayalam + English)
7. Language detection
8. Gemini classification (Safety/Finance/HR/Engineering/Operations)
9. Gemini entity extraction (dates, amounts, severity, locations)
10. Summary generation
11. Embedding generation → Pinecone upsert
12. Supabase update + notifications + SSE to UI

```

(Flow aligns with ingestion + AI architecture)

---

# **🧰 Tech Stack Block (JSON Copy-Paste)**

```json
{
  "frontend": "Next.js 15.5 (App Router) + Tailwind + shadcn/ui + PWA",
  "backend": "FastAPI (Python 3.10+)",
  "ai": "Google Vision OCR + Gemini 2.0 Flash + Sentence Transformers",
  "vector_db": "Pinecone",
  "database": "PostgreSQL (Supabase)",
  "storage": "AWS S3 / MinIO",
  "notifications": "Resend + SSE",
  "deployment": "Vercel (UI) + Azure Containers (API)"
}

```

---

# **🎬 MVP Demo Script (5 minutes)**

### **Step 1 — Upload**

Upload a Malayalam + English mixed PDF via PWA → SSE shows “Processing.”

### **Step 2 — AI Processing**

Show: OCR text → classification (“SAFETY”) → extracted entities (date, location, severity).

### **Step 3 — Search**

Query: “last month safety incidents at Muttom” → semantic matches via Pinecone.

### **Step 4 — Routing**

Safety team receives email + in-app notification.

### **Step 5 — Dashboard**

Show compliance metrics + document volume chart.

---

# **📁 Sample Dataset Suggestions**

- Safety bulletins (English/Malayalam)
- Maintenance logs
- Finance invoices
- HR circulars
- Engineering diagrams (PDF)
- Government notifications

---

# **⚠️ Risks & Mitigations**

| Risk | Mitigation |
| --- | --- |
| OCR inconsistency | Dual-engine fallback + human-in-loop |
| LLM cost spikes | Cache summaries, batch requests, priority gating |
| Privacy concerns | S3 bucket encryption + PII masking |
| High load spikes | Request throttling + async processing |

---

# **🏆 SIH Success Criteria Checklist**

- [ ]  Full ingestion pipeline (email + upload)
- [ ]  End-to-end bilingual OCR
- [ ]  Accurate classification + extraction
- [ ]  Intelligent routing + notifications
- [ ]  Realtime dashboard (SSE)
- [ ]  Semantic search + embeddings
- [ ]  Deployed MVP (Vercel + Azure)

---

# **🔗 Links & Resources (Placeholders)**

- Architecture Diagrams
- Pitch Video
- API Docs
- Dashboard Screenshots
- Dataset Upload

---

# **➡️ Actionable Next Steps**

1. **Build ingestion connectors** (Email + WhatsApp + Upload).
2. **Implement AI pipeline** (OCR → Gemini → Embeddings).
3. **Deploy MVP** (Vercel + Azure) and record final SIH demo video.

---
