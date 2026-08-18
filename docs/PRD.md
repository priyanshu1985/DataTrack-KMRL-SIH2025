# **DataTrack PRD - KMRL Document Automation System**
## *Product Requirements Document for SIH 2025*

---

## 1. Executive Summary

### Problem Statement
KMRL receives 1000+ documents daily across multiple channels (email, WhatsApp, SharePoint, Maximo) in English and Malayalam. This causes information latency, siloed awareness, compliance risks, knowledge loss, and duplicated effort.

### Solution Overview
DataTrack is an AI-powered intelligent document processing system that automatically ingests, processes, classifies, extracts insights, routes to stakeholders, and maintains searchable institutional knowledge.

### Success Metrics
- **Demo Impact**: 5-minute end-to-end workflow demonstration
- **Feature Completeness**: 8+ core features working
- **Technical Depth**: AI-powered processing with 90%+ accuracy
- **UI Polish**: Professional, mobile-responsive interface
- **Judge Criteria**: Innovation, feasibility, scalability, presentation

---

## 2. User Personas

### Primary Users

**1. Executive Director**
- **Needs**: High-level overview, compliance status, critical alerts
- **Pain Points**: Information overload, missing deadlines
- **Key Features**: Executive dashboard, compliance tracker, priority alerts

**2. Engineering Manager**
- **Needs**: Technical drawings, maintenance schedules, vendor docs
- **Pain Points**: Finding relevant drawings, tracking revisions
- **Key Features**: Smart search, document relationships, version control

**3. Safety Officer**
- **Needs**: Incident reports, safety bulletins, regulatory updates
- **Pain Points**: Missing critical safety updates, compliance tracking
- **Key Features**: Real-time alerts, compliance deadlines, incident tracking

**4. Finance Officer**
- **Needs**: Invoices, purchase orders, budget documents
- **Pain Points**: Manual data entry, payment tracking
- **Key Features**: Automated extraction, payment reminders, audit trails

**5. Operations Staff**
- **Needs**: Shift schedules, service alerts, maintenance notifications
- **Pain Points**: Accessing info on-the-go, language barriers
- **Key Features**: Mobile app, bilingual support, quick summaries

**6. HR Personnel**
- **Needs**: Policies, announcements, personnel documents
- **Pain Points**: Finding latest policy versions, tracking compliance
- **Key Features**: Policy versioning, search, notification system

---

## 3. Core Features (Prioritized)

### **P0: Must Have (48 hours)**

#### 3.1 User Authentication & Authorization
- **Description**: Secure login with role-based access control
- **Tech**: Supabase Auth + JWT tokens
- **Roles**: Admin, Executive, Manager, Staff, Viewer
- **UI**: Login page, registration, password reset
- **Time**: 3 hours

#### 3.2 Document Upload System
- **Description**: Multi-channel document ingestion
- **Channels**:
  - Drag-and-drop upload (priority)
  - Email connector (demo with mock data)
  - WhatsApp integration (API simulation)
- **Formats**: PDF, DOC, DOCX, JPG, PNG
- **Validation**: File size (max 10MB), type checking, duplicate detection
- **UI**: Upload modal with progress bar, preview, batch upload
- **Time**: 4 hours

#### 3.3 OCR & Text Extraction
- **Description**: Extract text from documents (English + Malayalam)
- **Tech**: Google Cloud Vision API
- **Features**:
  - Multi-language OCR
  - Table extraction
  - Layout preservation
  - Confidence scoring
- **Processing**: Async with progress updates
- **Time**: 4 hours

#### 3.4 AI-Powered Classification
- **Description**: Automatically categorize documents
- **Categories**:
  1. Engineering (drawings, specifications)
  2. Maintenance (job cards, schedules)
  3. Safety (incident reports, bulletins)
  4. Financial (invoices, POs)
  5. Regulatory (compliance, directives)
  6. HR (policies, announcements)
  7. Legal (contracts, opinions)
  8. Operational (schedules, reports)
- **Tech**: Google cloud natural language api / Gemini 2.5 Flash
- **Accuracy Target**: 90%+
- **Output**: Category, subcategory, confidence score, reasoning
- **Time**: 5 hours

#### 3.5 Smart Entity Extraction
- **Description**: Extract key information from documents
- **Entities by Category**:
  - **Engineering**: Drawing numbers, revision dates, contractors
  - **Financial**: Invoice numbers, amounts, vendors, due dates
  - **Safety**: Incident types, locations, personnel, severity
  - **Maintenance**: Asset IDs, work order numbers, schedules
  - **Regulatory**: Regulation numbers, deadlines, responsible parties
- **Tech**: Gemini 2.5 Flash with structured output
- **Time**: 4 hours

#### 3.6 Priority Scoring & Routing
- **Description**: Calculate urgency and route to stakeholders
- **Scoring Factors**:
  - Urgency keywords (critical, urgent, immediate)
  - Deadlines (< 7 days = high priority)
  - Document type (safety = high priority)
  - Stakeholder importance
- **Score**: 1-10 scale
- **Routing**: Auto-assign to relevant departments/roles
- **Notifications**: Email + in-app alerts
- **Time**: 4 hours

#### 3.7 Dashboard (Role-Based Views)
- **Executive Dashboard**:
  - Total documents processed
  - Compliance score
  - Critical alerts (count)
  - Department breakdown (chart)
  - Recent activity feed
- **Department Dashboard**:
  - My documents (filtered by role)
  - Pending actions
  - Search interface
  - Recent uploads
- **UI**: Cards, charts (recharts), tables
- **Time**: 6 hours

#### 3.8 Document Search
- **Description**: Fast, semantic search across all documents
- **Features**:
  - Full-text search
  - Filters (date, category, department, priority)
  - Semantic similarity (vector search)
  - Bilingual search
- **Tech**: PostgreSQL full-text + Pinecone vector DB
- **UI**: Search bar with autocomplete, filters panel, results grid
- **Time**: 5 hours

---

### **P1: Should Have (next 24 hours)**

#### 3.9 Automated Summarization
- **Description**: Generate role-specific summaries
- **Types**:
  - Executive summary (50 words)
  - Technical summary (150 words)
  - Action items list
  - Key insights
- **Tech**: Gemini 2.5 Flash
- **UI**: Summary cards on document detail page
- **Time**: 3 hours

#### 3.10 Real-Time Notifications
- **Description**: Multi-channel alerts for critical events
- **Channels**: In-app, email, SMS (optional)
- **Triggers**:
  - New high-priority document
  - Approaching deadline
  - Compliance alert
  - Document assigned to user
- **Tech**: Socket.io + email service
- **UI**: Notification bell icon, toast messages
- **Time**: 4 hours

#### 3.11 Compliance Tracking
- **Description**: Monitor regulatory deadlines and compliance status
- **Features**:
  - Deadline calendar view
  - Overdue alerts
  - Compliance score calculation
  - Audit trail
- **UI**: Calendar widget, compliance dashboard
- **Time**: 4 hours

#### 3.12 Mobile Responsive Design
- **Description**: Optimize for mobile/tablet access
- **Features**:
  - Responsive layouts
  - Touch-friendly interactions
  - Mobile document capture (camera upload)
- **Tech**: Tailwind responsive classes
- **Time**: 3 hours

#### 3.13 Bilingual Support (UI)
- **Description**: English + Malayalam interface
- **Implementation**: i18n structure (even if not fully translated)
- **Priority Elements**: Navigation, buttons, key labels
- **Time**: 2 hours

---

### **P2: Nice to Have (if time permits)**

#### 3.14 Advanced Analytics Dashboard
- Processing metrics
- Document volume trends
- Department performance
- Cost savings estimates
- Predictive insights

#### 3.15 Knowledge Graph
- Document relationships
- Semantic connections
- Expert identification
- Knowledge transfer planning

#### 3.16 WhatsApp/Email Integration (Live)
- Real WhatsApp Business API
- Live email IMAP connection
- Automatic document extraction

#### 3.17 Offline PWA Support
- Service workers
- Offline document viewing
- Background sync

---


## 5. UI/UX Guidelines

### 5.1 Design Principles
- **Clean & Professional**: Suitable for government organization
- **Data-Dense**: Show maximum relevant information
- **Fast & Responsive**: Loading states, optimistic updates
- **Mobile-First**: Touch-friendly, readable on small screens
- **Accessible**: WCAG AA compliance, keyboard navigation

### 5.2 Color Scheme
```typescript
// Tailwind config (KMRL brand colors)
colors: {
  primary: {
    50: '#eff6ff',
    500: '#3b82f6', // KMRL Blue
    600: '#2563eb',
    700: '#1d4ed8',
  },
  secondary: {
    500: '#f59e0b', // Accent Orange
  },
  success: '#10b981',
  warning: '#f59e0b',
  error: '#ef4444',
  gray: { /* standard tailwind grays */ }
}
```

### 5.3 Key Components
- **Navigation**: Sidebar (desktop), bottom nav (mobile)
- **Dashboard Cards**: Stats with icons, click to drill down
- **Document Cards**: Thumbnail, title, metadata, actions
- **Upload Modal**: Drag-drop zone, file list, progress bars
- **Search Interface**: Prominent search bar, filter chips, results grid
- **Notification Toast**: Top-right, auto-dismiss, action buttons

### 5.4 Responsive Breakpoints
- **Mobile**: < 768px (single column, stacked cards)
- **Tablet**: 768px - 1024px (2-column grid)
- **Desktop**: > 1024px (sidebar + main content)

---

## 6. Demo Strategy

### 6.1 5-Minute Demo Flow

**Minute 1: Problem Introduction (30 sec)**
- Show KMRL logo, metro images
- State problem: "1000+ documents daily, 8 departments, 2 languages"
- Pain points: information latency, compliance risks

**Minute 2: Document Upload & Processing (1 min)**
- Drag-drop mixed documents (English + Malayalam PDF)
- Show real-time OCR progress
- Display classification results with confidence scores
- Highlight extracted entities

**Minute 3: Intelligent Routing & Notifications (1 min)**
- Show priority calculation (urgency score 8/10)
- Demonstrate auto-routing to Engineering department
- Real-time notification appears for assigned user
- Mobile view shows alert

**Minute 4: Search & Insights (1 min)**
- Natural language search: "safety incidents last month"
- Show semantic search results
- Display AI-generated summary
- Click through to compliance dashboard

**Minute 5: Dashboard & Impact (30 sec + Q&A prep)**
- Executive dashboard with key metrics
- Compliance score: 94%
- Cost savings estimate
- Processing time comparison (manual vs automated)
- End with: "Questions?"

### 6.2 Backup Demos
- Pre-recorded video of full workflow
- Static screenshots if live demo fails
- Sample document corpus ready to re-upload
- Multiple user accounts logged in on different devices

### 6.3 Demo Data Requirements
- 20+ sample documents (10 English, 10 Malayalam)
- 5+ user accounts (different roles)
- 3+ departments with documents
- Realistic metadata (dates, amounts, names)
- Mix of priority levels

---

## 7. Success Criteria (Judging)

### Innovation (25%)
- ✅ Bilingual AI-powered processing (English + Malayalam)
- ✅ Intelligent priority scoring algorithm
- ✅ Real-time semantic search with vector embeddings
- ✅ Automated stakeholder routing
- ✅ Role-specific AI summaries

### Technical Feasibility (25%)
- ✅ Working prototype with 8+ features
- ✅ Clean, scalable architecture
- ✅ Production-ready tech stack (Next.js, PostgreSQL, Gemini)
- ✅ API documentation and database schema
- ✅ Error handling and validation

### Impact & Scalability (25%)
- ✅ Solves real KMRL problem (proven with uploaded docs)
- ✅ Quantified benefits (time savings, compliance improvement)
- ✅ Horizontal scaling strategy (documented)
- ✅ Multi-tenant ready (department isolation)
- ✅ Extensible architecture (plugin support)

### Presentation (25%)
- ✅ Professional, polished UI
- ✅ Smooth 5-minute live demo
- ✅ Clear problem-solution-impact narrative
- ✅ Team coordination and confidence
- ✅ Handling Q&A effectively

---

## 8. Implementation Constraints

### Timeline: 48-72 Hours
- **Day 1 (24h)**: P0 features + basic UI
- **Day 2 (24h)**: P1 features + polish + testing
- **Day 3 (24h)**: Demo prep, documentation, presentation

### Team Size: 6 Members
- 2 Frontend (Next.js + UI)
- 2 Backend (APIs + DB)
- 1 AI/ML (Gemini integration, OCR)
- 1 DevOps/Full-stack (deployment, integration)

### Resource Limitations
- API rate limits (Gemini, Google Vision)
- No proprietary KMRL data (use realistic mock data)
- Local development, cloud deployment
- Budget-conscious (free tier services)

---

## 9. Risk Mitigation

### Technical Risks
| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| OCR accuracy low for Malayalam | Medium | High | Use Google Vision (best-in-class), fallback to manual review flag |
| Gemini API rate limits hit | High | Medium | Implement caching, queue system, show cached demo results |
| Real-time features fail during demo | Low | High | Pre-load notifications, have backup static demo |
| Database performance issues | Low | Medium | Index key columns, limit demo data size |
| Deployment issues | Medium | High | Deploy 24h before finals, have local fallback |

### Non-Technical Risks
| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Team member unavailable | Medium | Medium | Cross-train, document key components |
| Scope creep (too many features) | High | High | Strict P0/P1/P2 prioritization, cut P2 if needed |
| Demo hardware failure | Low | Critical | 2 backup laptops, mobile device, video recording |
| Poor internet at venue | Medium | High | Offline PWA mode, pre-cache API responses |

---

## 10. Post-Hackathon Roadmap

### Phase 1: MVP Hardening (1 month)
- Comprehensive testing (unit, integration, E2E)
- Performance optimization
- Security audit
- Bug fixes from user feedback

### Phase 2: Production Deployment (2 months)
- KMRL pilot with 2 departments
- Real WhatsApp/Email integration
- SSO integration (KMRL Active Directory)
- Compliance with government IT standards

### Phase 3: Scale & Enhance (3-6 months)
- Multi-tenant SaaS version
- Advanced analytics (predictive insights)
- Knowledge graph with recommendations
- Mobile app (React Native)
- Offline-first PWA

### Phase 4: Expansion (6-12 months)
- Integration with KMRL Maximo, SAP
- Custom AI models trained on KMRL data
- API marketplace for third-party integrations
- White-label solution for other metro systems

---

## 11. Appendices

### A. Glossary
- **OCR**: Optical Character Recognition
- **NLP**: Natural Language Processing
- **RBAC**: Role-Based Access Control
- **PWA**: Progressive Web App
- **Vector DB**: Database optimized for similarity search
- **Semantic Search**: Understanding query intent, not just keywords

### B. References
- Problem Statement: SIH25080
- System Architecture: `System architecture - KMRL.pdf`
- Detailed Components: `DataTrack: Detailed Component Arch.pdf`
- Tech Stack: `Smart India Hackathon.pdf`

### C. Contact & Repository
- **GitHub**: github.com/kasimlohar/DataTrack-KMRL-SIH2025
- **Demo URL**: [Will be deployed on Vercel]
- **Presentation Deck**: [Google Slides link]
- **Team Lead**: [Contact info]

---

**Document Version**: 1.0
**Last Updated**: [Current Date]
**Status**: Ready for Implementation
**Next Step**: Review PRD → Create Implementation Plan

---

## Review Checklist

Before proceeding to implementation plan, confirm:
- [ ] All P0 features are clearly defined and achievable in 48h
- [ ] Tech stack aligns with uploaded architecture documents
- [ ] Database schema covers all core use cases
- [ ] API endpoints support all frontend features
- [ ] Demo flow is compelling and fits 5 minutes
- [ ] Success criteria map to SIH judging rubric
- [ ] Risk mitigation covers likely failure points
- [ ] Team can parallelize work effectively
