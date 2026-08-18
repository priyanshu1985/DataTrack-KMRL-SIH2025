# Smart India Hackathon

Timeline: August 1, 2025 → October 1, 2025
Progress: 1
Tasks Ratio: 1/1 Tasks Done
Archive: No
Status: Completed

[Untitled](Untitled%2022ca992f47b7812d8784d9ac86407405.csv)

# 📚 SIH 2025: KMRL Document Overload (DataTrack)

[Setup Guide for Google Cloud Console](https://www.notion.so/Setup-Guide-for-Google-Cloud-Console-2b6a992f47b7801b827fcfe671073758?pvs=21)

[DataTrack – SIH 2025 Video Pitch | Solving Document Overload at Kochi Metro Rail Limited (KMRL)](https://youtu.be/mR9UsF9st2A)

---

🥲 Quick Links

[NIT Durgapur Trip Schedule & Budget](https://www.notion.so/NIT-Durgapur-Trip-Schedule-Budget-2b1a992f47b780f2b35fe8ff054ea8e4?pvs=21)

[Contacts](https://www.notion.so/Contacts-2aea992f47b780a88e74f03cc8657492?pvs=21)

[Other Materials](https://www.notion.so/Other-Materials-2b3a992f47b780a48ff0f10ef1203590?pvs=21)

[Credentials ](https://www.notion.so/Credentials-2b6a992f47b7806886f5e903d2696d00?pvs=21)

[Problem Statement (SIH25080)](https://www.notion.so/Problem-Statement-SIH25080-2b3a992f47b780cd92fdd2afe70828f7?pvs=21)

[Essential Sample Document & Template](https://www.notion.so/Essential-Sample-Document-Template-2b3a992f47b7802aaa21d828a9f94f55?pvs=21)

[System Architecture ( python based)](https://www.notion.so/System-Architecture-python-based-2b7a992f47b780e78889faa7049cacc7?pvs=21)

[**📄 DataTrack — Intelligent Document Automation System for KMRL (SIH2025)**](https://www.notion.so/DataTrack-Intelligent-Document-Automation-System-for-KMRL-SIH2025-2b7a992f47b7801bbf52f52372ff33a5?pvs=21)

---

## Project Implementation

[Supabase Migration](https://www.notion.so/Supabase-Migration-2b7a992f47b78067bb5ef4cff282b623?pvs=21)

[Data Requirements ( Testing & Seed )](https://www.notion.so/Data-Requirements-Testing-Seed-2b7a992f47b78088bb6cc34b57b75657?pvs=21)

[Wants!!](https://www.notion.so/Wants-2b7a992f47b78019abd3e524db58a764?pvs=21)

## 🎯 Problem Statement Details

- **ID:** SIH25080
- **Organization:** Kochi Metro Rail Limited (KMRL)
- **Title:** Document Overload at KMRL - An Automated Solution

---

## 🚇 About KMRL

- Started operations in **2017**
- Complex organization managing metro rail operations in Kochi
- Handles multiple departments: Engineering, Operations, HR, Finance, Safety, etc.

---

## 🔴 The Problem (In Simple Terms)

### What's happening?

KMRL receives **thousands of documents daily** from various sources:

- 📧 Emails
- 📱 WhatsApp PDFs
- ☁️ Cloud links
- 📄 Scanned papers
- 💻 SharePoint files
- 🔧 Maximo (maintenance software) exports

### Document Types Include:

- Engineering drawings
- Maintenance reports
- Safety bulletins
- Invoices & purchase orders
- HR policies
- Legal documents
- Regulatory directives

### Language Challenge:

- Documents come in **English**, **Malayalam**, or **both**
- Contains tables, photos, signatures

---

## ⚠️ Current Pain Points

### 1. **Time Waste (Information Latency)**

- Managers spend hours finding relevant information
- Delays in critical decisions about trains, payments, staffing

### 2. **Teams Don't Know What Others Know (Siloed Awareness)**

- Procurement doesn't know about Engineering updates
- HR doesn't know about new safety bulletins
- Teams work in isolation

### 3. **Missing Regulatory Updates (Compliance Risk)**

- Important government updates get buried in emails
- Risk of missing deadlines
- Audit problems

### 4. **Knowledge Lost When People Leave**

- When employees retire/transfer, their knowledge goes with them
- No system to preserve institutional knowledge

### 5. **Same Work Done Multiple Times**

- Different teams create summaries of the same documents
- Waste of time and resources

---

## 💡 What KMRL Needs (Solution Requirements)

### Core Need:

**An intelligent system that automatically:**

1. Reads all incoming documents
2. Understands what's important
3. Sends the right information to the right people
4. Keeps track of everything

### Key Features Required:

- ✅ Handle multiple languages (English + Malayalam)
- ✅ Process various document formats
- ✅ Extract important information automatically
- ✅ Send alerts to relevant teams
- ✅ Search across all documents
- ✅ Maintain document history
- ✅ Ensure compliance tracking

---

## 🏗️ Proposed Solution Flow (Simplified)

### 1. **Document Input System**

- **What it does:** Collects documents from all sources (email, WhatsApp, SharePoint, etc.)
- **How:** Using API connectors and automated collectors

### 2. **Smart Processing Engine**

- **OCR Technology:** Converts scanned documents to text
- **Language Processing:** Handles English, Malayalam, and mixed content
- **AI Extraction:** Pulls out important information (dates, amounts, names, etc.)

### 3. **Intelligent Routing**

- **What it does:** Automatically sends documents to the right department
- **Example:**
    - Safety bulletins → Station controllers
    - Invoices → Finance team
    - Maintenance reports → Engineering

### 4. **Smart Storage & Search**

- **Document Storage:** Keeps all original documents safe
- **Metadata Database:** Stores extracted information for quick search
- **Version Control:** Tracks all changes and updates

### 5. **AI Assistant Features**

- **Summarization:** Creates quick summaries of long documents
- **Translation:** Converts between English and Malayalam
- **Alerts:** Sends notifications for urgent matters
- **Compliance Tracking:** Flags regulatory deadlines

### 6. **User Interface**

- **Dashboard:** Shows important metrics and pending items
- **Search Portal:** Find any document quickly
- **Mobile App:** Access on the go

---

## 🛠️ Technical Stack (Simplified)

### **Final Tech Stack Summary**

```json
Frontend:
  - Next.js 15.5 (App Router)
  - React 18
  - Tailwind CSS 3.4
  - shadcn/ui
  - Recharts
  - TypeScript 5.3+
  - PWA support (service worker + manifest)

Backend / AI Engine:
  - FastAPI 0.115+
  - Python 3.10+
  - Google Vision API (OCR)
  - Google Translation API
  - Google Gemini 2.0 Flash
  - Sentence Transformers
  - Pinecone Vector DB
  - REST API + SSE

Storage & Database:
  - PostgreSQL (Supabase)
  - AWS S3 (Storage)
  - Supabase Auth

Notifications:
  - Resend (Email Alerts)
  - SSE (Real-time UI updates)
  - Optional WebPush

Infrastructure:
  - Docker
  - Vercel (Frontend)
  - Azure App Service / Containers (Backend)
  - AWS S3
  - Supabase
  - Pinecone
  - GitHub Actions
```

## OCR Engine Comparison Table

| **Feature** | **Google Vision OCR** | **Tesseract OCR (v5)** | **Vertex/Doc AI OCR** |
| --- | --- | --- | --- |
| **Language Support** | 100+ (strong Malayalam) | 130+ (Malayalam: medium) | 200+ (Malayalam good) |
| **Accuracy – Machine-printed** | High | Medium-High | High |
| **Accuracy – Handwritten** | High (forms mode) | Low-Medium | High |
| **Table Extraction** | Basic | None | Advanced (explicit parse) |
| **API Speed** | Fast, scales to 10,000/h+ | Medium (local/edge) | Fast, scalable |
| **Cost** | Paid (per page) | Free | Paid (Google Cloud) |
| **Fine-tuning/custom** | No | Yes (custom traineddata) | Model selection only |
| **Malayalam OCR** | Best-in-class (Cloud), strong Tesseract augment | Tesseract with custom .traineddata | Good |
| **Output structure** | Text, blocks, words, bboxes | Just text (can output hOCR) | Text, lines, tables, bboxes |
| **Security** | Cloud | On-prem capability | Cloud only |

## Gemini vs BERT vs Sentence Transformers

**2024 MTEB (Massive Multilingual Text Embedding Benchmark) Results:**

| **Model** | **Dimensions** | **Latency** | **Retrieval Score** | **Multilingual** | **Cost** | **Best For** |
| --- | --- | --- | --- | --- | --- | --- |
| **Gemini Embedding** | 768 | ~50ms | **70.8% (Malayalam)** | ✓ 250+ languages | Free | **Recommended** |
| Sentence-Transformers (e5-large) | 1024 | 80ms | 66.3% | ✓ 100+ languages | Free | Budget-conscious |
| OpenAI text-embedding-3-large | 3072 | ~200ms | 68.1% | ✓ Limited | $0.02/1M tokens | High accuracy |
| BERT-base-multilingual | 768 | 120ms | 58.2% | ✓ 104 languages | Free | Baseline |
| mBERT-large | 768 | 140ms | 59.5% | ✓ 104 languages | Free | Lightweight |

## 📚 Key Terms Explained

- **OCR (Optical Character Recognition):** Converting images/scans to text
- **NLP (Natural Language Processing):** Computer understanding human language
- **Microservices:** Small, independent services working together
- **Event-driven:** System reacts to events (like new document arrival)
- **RBAC (Role-Based Access Control):** Who can see what documents
- **API:** Way for different software to talk to each other
- **Metadata:** Information about documents (date, type, department, etc.)

---

## 📌 Remember

The goal is to make KMRL employees' lives easier by giving them the right information at the right time, automatically!

---

[NIT Durgapur Trip Schedule & Budget](https://www.notion.so/NIT-Durgapur-Trip-Schedule-Budget-2b1a992f47b780f2b35fe8ff054ea8e4?pvs=21)

[Essential Sample Document & Template](https://www.notion.so/Essential-Sample-Document-Template-2b3a992f47b7802aaa21d828a9f94f55?pvs=21)

[System architecture - KMRL   ](https://www.notion.so/System-architecture-KMRL-273a992f47b780ab8d10ce5da8417d84?pvs=21)

[DataTrack: Detailed Component Arch.](https://www.notion.so/DataTrack-Detailed-Component-Arch-273a992f47b7800b9441ce3a2cce347b?pvs=21)

[Other Materials](https://www.notion.so/Other-Materials-2b3a992f47b780a48ff0f10ef1203590?pvs=21)

[Contacts](https://www.notion.so/Contacts-2aea992f47b780a88e74f03cc8657492?pvs=21)

[Problem Statement (SIH25080)](https://www.notion.so/Problem-Statement-SIH25080-2b3a992f47b780cd92fdd2afe70828f7?pvs=21)

[System Architecture ( python based)](https://www.notion.so/System-Architecture-python-based-2b7a992f47b780e78889faa7049cacc7?pvs=21)

[**📄 DataTrack — Intelligent Document Automation System for KMRL (SIH2025)**](https://www.notion.so/DataTrack-Intelligent-Document-Automation-System-for-KMRL-SIH2025-2b7a992f47b7801bbf52f52372ff33a5?pvs=21)
