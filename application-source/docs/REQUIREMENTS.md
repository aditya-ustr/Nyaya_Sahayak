# NyayaSahayak AI — Project Requirements

> Source: "NyayaSahayak AI – Expo" presentation (UST Global, 2025), team "The Minimalist Team".
> Tagline: *Accelerating Justice through Responsible AI* / *From Delayed Justice to Timely AI-Assisted Justice*.
>
> Note: slide 6 (Architecture) is an image; its content was read visually and is captured in section 6.1.
> Slide 4 (Project Demonstration) is a title image only — the live demo itself is not documented in the deck.

---

## 1. Problem Statement

| Challenge | Description |
|---|---|
| Systemic delays & resource deficits | Millions of cases pending for years; frequent adjournments caused by missing documents or incomplete filings. |
| Overwhelming judicial workload | Judges manually review massive case records and repeat analysis for similar cases. |
| Time-intensive process for advocates | Large share of time spent on legal research and precedent discovery. |
| Navigational barriers for citizens | Complex legal procedures and requirements are hard to understand. |

**Impact:** delayed justice, increased costs, administrative burden, case backlogs, inconsistent case preparation.

## 2. Vision & Goals

An end-to-end AI ecosystem supporting **Judges, Advocates, Law Students, Citizens, and Court Administration**.

Goals:
- Improve access to justice
- Reduce hearing delays
- Improve case readiness
- Accelerate backlog reduction
- Enable AI-assisted legal decision support

## 3. User Personas

| Persona | Primary needs |
|---|---|
| Citizen | Plain-language legal guidance, filing help, understanding rights |
| Advocate | Fast research, drafting, hearing preparation, argument building |
| Judge | Case summaries, evidence mapping, timelines, decision support |
| Law Student | Research and learning (legal assistant, research engine) |
| Court Administration | Case readiness visibility, adjournment risk, backlog management |

## 4. Functional Requirements (Modules)

### FR-1 AI-Powered Legal Assistant (Citizens & Advocates)
Input: user describes a legal issue in plain language.
Capabilities:
- Case type identification
- Relevant law discovery
- Constitutional provision mapping
- Legal rights explanation
- Filing guidance
- Document requirement generation

AI used: LLMs, NLP, Legal Knowledge Graphs, RAG.

### FR-2 Case Readiness & Adjournment Prevention
Verifies submissions before hearings to catch missing documents, missing affidavits, incomplete evidence, and filing errors.
Outputs:
- **Case Readiness Score**
- **Missing Document Alerts**
- **Adjournment Risk Prediction**

AI used: OCR, Document Intelligence, Compliance Rules Engine, Predictive Analytics.

### FR-3 AI Legal Research Engine
Search across previous judgments, Constitution of India, statutes, amendments, and government legal records.
Outputs: similar cases, relevant precedents, supporting judgments, **contradicting judgments**.

AI used: Vector Database, Semantic Search, Embedding Models, RAG.

### FR-4 Advocate AI Co-Pilot
- Petition drafting
- Hearing preparation
- Evidence organization
- Legal summaries
- Argument generation
- Counter-argument suggestions

AI used: Generative AI, legal LLMs, document summarization models.

### FR-5 AI Judge Assistant (during case review)
Auto-generates: case summaries, key arguments, evidence mapping, timeline reconstruction, contradiction detection.

AI used: Legal NLP, summarization models, knowledge graphs, document intelligence.
Principle: judge retains complete authority.

### FR-6 AI Judgment Support Engine
Reviews arguments from both sides, constitutional provisions, previous judgments, similar case outcomes.
Generates: explainable recommendations, precedent references, legal reasoning paths, **confidence indicators**.

**Hard rule: AI only recommends; the final judgment always remains with the Judge.**

### FR-7 AI Courtroom Simulation (pre-hearing)
Virtual courtroom with AI agents: **Judge Agent, Advocate Agent A, Advocate Agent B**.
Evaluates: strength of arguments, evidence completeness, potential objections, legal gaps.

AI used: Multi-agent AI, reasoning models, LLMs.

### FR-8 Backlog Management (Court Administration)
Predictive analytics for backlog management (listed in the lifecycle table; no further detail in the deck — to be elaborated).

## 5. AI Across the Case Lifecycle

| Stage | AI used |
|---|---|
| Case intake | Conversational AI (LLM) + NLP |
| Document verification | OCR + Document Intelligence |
| Legal research | RAG (Vector Search + GraphRAG) |
| Advocate assistance | Generative AI + Semantic Search |
| Evidence analysis & fact check | Multi-Agent AI |
| Case summary | NLP + Summarization |
| Judgment support | Explainable AI (XAI) + Grounded LLM |
| Backlog management | Predictive Analytics |

Core AI stack: OCR, NLP, Generative AI, LLMs, RAG, Semantic Search, Knowledge Graphs, Explainable AI, Multi-Agent AI, Predictive Analytics.

## 6. Architecture Pillars

1. **Ingestion & Extraction ("Eyes and Ears")** — OCR + NLP digitize unstructured case files (FIRs, evidence) and *deterministically* extract entities (dates, IPC sections) **before** LLM exposure.
2. **Retrieval & Context ("Memory")** — Knowledge graphs, semantic search, RAG map legal relationships (e.g., overturned precedents) and retrieve factual context to ground reasoning.
3. **Orchestration & Reasoning ("Brain")** — Multi-agent AI with **isolated subagents** per task (e.g., evidence analysis vs. precedent retrieval) to avoid cross-contamination and hallucination.
4. **Trust & Strategy ("Output")** — Explainable AI guarantees every generated claim has an **auditable link to the source document**; predictive analytics / historical pattern matching for legal strategy.

### 6.1 System Architecture Diagram (Slide 6) — Five Layers

| Layer | Components |
|---|---|
| **1. Data Source Layer** | Traditional books (legal texts), public court data, uploaded case files (PDFs) |
| **2. Storage & Knowledge Layer** | Central **Knowledge Base** (graph/vector style stores) fed by all data sources |
| **3. AI Processing & Brain Layer** | **Supervisor** agent orchestrating three sub-agents: **Fact Check Agent**, **Evidence Analysis Agent**, **Precedent Retrieval Agent**; reads/queries the Knowledge Base and returns AI responses |
| **4. Backend & API Layer** | **Identity Access Management**, **routing nodes**, **API gateway** — user queries flow in, AI responses flow out |
| **5. User Interaction Layer** | **Advocate** (laptop/dashboard), **Judge** (desktop/case view), **Citizen** (mobile/chat) |

Data flow: user query → API gateway / IAM / routing → Supervisor → sub-agents ↔ Knowledge Base → AI response → back to the user's interface.
Implications: authenticated, role-aware access (Advocate / Judge / Citizen); a supervisor-worker multi-agent pattern; ingestion of uploaded PDFs into the knowledge base; separate client experiences per persona (web dashboards for advocate and judge, mobile chat for citizen).

## 7. Non-Functional & Responsible-AI Requirements

| ID | Requirement | Source |
|---|---|---|
| NFR-1 | **Human-in-the-loop:** AI recommends only; judge decides. | Slide 11, 17 |
| NFR-2 | **Explainability & auditability:** every claim links to its source document. | Slide 5 |
| NFR-3 | **Grounding / anti-hallucination:** outputs grounded via RAG; deterministic entity extraction precedes LLM use. | Slide 5, 16 |
| NFR-4 | **Agent isolation:** subagents with separate tasks, no cross-contamination. | Slide 5 |
| NFR-5 | **Confidence indicators** shown with recommendations. | Slide 11 |
| NFR-6 | Plain-language UX for non-expert citizens. | Slide 2, 7 |

| NFR-7 | **Identity & access management** gates all queries (per architecture diagram); role-based views for Advocate, Judge, Citizen. | Slide 6 |

*Inferred (not stated in deck, to be confirmed):* data privacy/security of case records, audit logging, multilingual support, handling of scanned/low-quality documents.

## 8. Expected Impact (Success Criteria)

- **Judiciary:** faster case processing, reduced backlog, reduced adjournments, consistent legal analysis.
- **Advocates:** faster research, better case preparation.
- **Citizens:** easier access to justice, better understanding of legal rights.

## 9. Open Questions

1. Concrete data sources for judgments, statutes, and government records (and licensing)?
2. LLM / embedding / vector DB / graph DB choices (deck lists categories only)?
3. Scope for hackathon/expo demo vs. full product — which modules are in the MVP?
4. Languages supported (English only vs. Indian regional languages)?
5. How is "Case Readiness Score" and "Adjournment Risk" computed — rules thresholds and training data?
6. Authentication/roles per persona and data-retention policy.
7. Demo flow (slide 4 has no content) — which scenario/persona journey is shown?
8. Diagram shows Fact Check, Evidence Analysis and Precedent Retrieval agents only; are Judge/Advocate agents for the courtroom simulation (FR-7) additional sub-agents under the Supervisor?
