# TRUTHLENS AI
## MASTER PROJECT SPECIFICATION — SPEC.md

**Project Name:** TruthLens AI  
**Version:** 2.0  
**Project Type:** AI-Powered Fact-Verification and Deepfake Audit Platform  
**Development Methodology:** Spec-Driven Development  
**Document Type:** Single Source of Truth (SSOT)  
**Frontend:** HTML5, CSS3, Vanilla JavaScript  
**Backend:** Python + Flask  
**Database:** MongoDB  
**AI Provider:** Google Gemini API  
**Architecture:** Client-Server REST API Architecture  

---

# 1. PROJECT OVERVIEW

## 1.1 Introduction

TruthLens AI is an AI-powered fact-verification and digital media authenticity auditing platform designed to identify misinformation, manipulated media, deepfakes, and potentially AI-generated content.

With the rapid growth of social media, online news platforms, and AI-generated content, distinguishing genuine information from misleading information has become increasingly difficult.

TruthLens AI addresses this problem by providing a centralized platform where users can submit claims, text, URLs, images, videos, and audio recordings for investigation.

The system uses Google Gemini AI, trusted information sources, specialized media-forensics models, and digital analysis techniques to investigate submitted content.

The application generates a comprehensive audit report containing:

- Fact-verification results.
- Supporting and contradicting evidence.
- Reliable source references.
- Image authenticity analysis.
- Video manipulation indicators.
- Audio authenticity analysis.
- AI-generated media detection indicators.
- Source credibility information.
- Potential misinformation origin and spread information.
- Confidence and uncertainty indicators.

The platform must provide transparent, evidence-based results instead of blindly trusting AI-generated conclusions.

## 1.2 Core Concept

USER SUBMISSION
       |
       v
CONTENT EXTRACTION
       |
       v
AI CLAIM ANALYSIS
       |
       v
TRUSTED SOURCE VERIFICATION
       |
       v
MEDIA AUTHENTICITY ANALYSIS
       |
       v
EVIDENCE COMPARISON
       |
       v
FINAL AUDIT REPORT

Example:

A user submits:

"Scientists have discovered that drinking a particular beverage completely cures diabetes."

TruthLens AI will:

1. Extract the main factual claim.
2. Identify important keywords.
3. Search trusted medical and scientific sources.
4. Retrieve supporting and contradicting information.
5. Compare the claim against available evidence.
6. Generate a verification result.
7. Provide source references.
8. Explain the conclusion and limitations.

The application must never claim that a statement is false or true without sufficient supporting evidence.

---

# 2. PROJECT OBJECTIVES

1. Build an AI-powered fact-verification platform.
2. Identify potentially misleading online information.
3. Detect indicators of manipulated images.
4. Analyze videos for potential deepfake indicators.
5. Analyze audio for potential synthetic speech indicators.
6. Compare online claims with trusted information sources.
7. Identify the earliest available source of information where possible.
8. Generate transparent audit reports.
9. Provide evidence and citations.
10. Help users make informed decisions about online information.

---

# 3. TARGET AUDIENCE

- Students.
- Researchers.
- Journalists.
- Media professionals.
- Social media users.
- Digital investigators.
- Fact-checking organizations.
- General internet users.

---

# 4. TECHNOLOGY STACK

## 4.1 Frontend

| Technology | Purpose |
|---|---|
| HTML5 | Page structure |
| CSS3 | Styling and responsive layouts |
| Vanilla JavaScript | Frontend functionality |
| Fetch API | Backend communication |
| Chart.js | Dashboard visualizations |

No React, Angular, Vue, Next.js, or frontend frameworks.

## 4.2 Backend

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| Flask-CORS | Cross-origin configuration when required |
| Flask-JWT-Extended | Authentication |
| PyMongo | MongoDB connection |
| Werkzeug | Secure file handling |
| Python-dotenv | Environment variables |

## 4.3 AI and Processing

| Technology | Purpose |
|---|---|
| Google Gemini API | Claim extraction and evidence reasoning |
| OpenCV | Image and video processing |
| Pillow | Image processing |
| FFmpeg | Video/audio extraction |
| Speech recognition library | Audio transcription |
| Specialized detection models | Deepfake and AI-media detection |
| Search API | Trusted source retrieval |

## 4.4 Database and Storage

- MongoDB for application data.
- PyMongo for database operations.
- Local private storage for initial development.
- Cloud object storage for production media files.

## 4.5 Deployment

- Frontend: Flask-served HTML/CSS/JS initially, or static hosting.
- Backend: Render or equivalent Python hosting.
- Database: MongoDB Atlas.
- Media storage: Cloudinary or S3-compatible storage.

---

# 5. CORE FUNCTIONAL REQUIREMENTS

## 5.1 User Authentication

Users should be able to:

- Register.
- Log in.
- Log out.
- Access their dashboard.
- View previous audits.
- Delete their own audits.
- Download reports.

Requirements:

- Password hashing.
- JWT-based authentication.
- Protected APIs.
- Input validation.
- Secure session handling.
- User ownership verification.

## 5.2 Content Submission

Users must be able to submit five types of content.

### A. Text

- News claims.
- Social media posts.
- Viral messages.
- Articles.
- Individual statements.

### B. URLs

- News websites.
- Blogs.
- Public articles.
- Online information sources.

### C. Images

Supported formats:

- JPG.
- JPEG.
- PNG.
- WEBP.

### D. Videos

Supported initial format:

- MP4.

Additional formats can be added later.

### E. Audio

Supported initial formats:

- MP3.
- WAV.

Additional formats can be added later.

The system must validate file extensions, actual file content, file sizes, and upload permissions.

---

# 6. FACT-VERIFICATION ENGINE

## 6.1 Main Functionality

The fact-verification engine is the primary component of TruthLens AI.

It must:

1. Extract factual claims.
2. Identify entities, dates, locations, and keywords.
3. Generate relevant search queries.
4. Retrieve information from trusted sources.
5. Compare evidence with submitted claims.
6. Identify contradictions.
7. Identify supporting information.
8. Generate an explainable verdict.
9. Display citations and source links.

## 6.2 Verdict Categories

- VERIFIED: Strong evidence supports the claim.
- MOSTLY TRUE: The main claim is supported with minor inaccuracies.
- PARTIALLY TRUE: Some parts are supported and others are not.
- MISLEADING: The claim is distorted or missing important context.
- FALSE: Reliable evidence directly contradicts the claim.
- UNVERIFIED: Available evidence is insufficient.
- OUTDATED: The information was previously accurate but is no longer current.
- NOT CHECKABLE: The claim cannot reasonably be verified.

The application must not force a verdict when evidence is insufficient.

## 6.3 Evidence Requirements

Each evidence item should include:

- Source name.
- Source URL.
- Publication date, if available.
- Retrieval date.
- Relevant excerpt.
- Supporting or contradicting classification.
- Relevance explanation.

Prioritize primary sources, official institutions, academic research, recognized fact-checkers, and credible reporting.

---

# 7. DEEPFAKE AND MEDIA AUDIT ENGINE

## 7.1 Image Analysis

The system must examine:

- Visual inconsistencies.
- Lighting and shadows.
- Unusual facial details.
- Image artifacts.
- Metadata.
- AI-generation detector outputs.
- Content provenance information.

Possible results:

- No strong manipulation indicators detected.
- Potentially AI-generated.
- Potentially manipulated.
- Inconclusive.
- Not analyzed.

A detector's score must never be treated as definitive proof.

## 7.2 Video Analysis

Video workflow:

1. Upload video.
2. Validate video.
3. Extract selected frames using FFmpeg.
4. Analyze frames using OpenCV and detection models.
5. Extract audio.
6. Analyze audio separately.
7. Compare audio and visual timing.
8. Generate a combined report.

Display suspicious timestamps where available.

Example:

00:04 - Possible facial inconsistency.

00:12 - Unusual mouth movement.

00:19 - Potential audio-video mismatch.

## 7.3 Audio Analysis

The audio engine must:

- Validate uploaded audio.
- Extract speech transcription where possible.
- Identify possible synthetic speech indicators.
- Analyze audio artifacts.
- Check available metadata.
- Extract factual claims from the transcription.
- Send extracted claims to the fact-verification engine when requested.

The system must distinguish factual correctness from audio authenticity.

A true statement can be spoken using manipulated audio, and a false statement can be spoken using genuine audio.

## 7.4 Detection Provider Architecture

Create separate Python services:

- image_detection_service.py
- video_detection_service.py
- audio_detection_service.py
- provenance_service.py

Each service must return a standardized result.

If a real detection model is not configured, display "Not analyzed".

Never generate fake detection results using Gemini.

---

# 8. SOURCE AND MISINFORMATION TRACKING

The application should investigate:

- Earliest identified source.
- Related publications.
- Similar claims.
- Publication dates.
- Repeated information across websites.
- Source relationships.

Use a timeline to visualize the available information.

Important rules:

- Earliest identified source does not necessarily mean original source.
- Do not invent publication dates.
- Do not claim access to private messages.
- Do not claim complete social media tracking.
- Show only traceable source relationships.

---

# 9. APPLICATION PAGES

## 9.1 Landing Page

Sections:

1. Navigation bar.
2. Hero section.
3. Introduction.
4. How it works.
5. Core features.
6. Supported content formats.
7. Example audit report.
8. Trust and transparency section.
9. Call-to-action.
10. Footer.

Hero heading:

"Don't Just Believe It. Verify It."

Subheading:

"Analyze claims, inspect digital media, detect potential manipulation, and discover the evidence behind what you see online."

Primary CTA: Verify Content.

Secondary CTA: Explore Features.

## 9.2 Login Page

- Email.
- Password.
- Login button.
- Registration link.
- Validation messages.

## 9.3 Registration Page

- Full name.
- Email.
- Password.
- Confirm password.
- Register button.

## 9.4 Dashboard

Display:

- Welcome message.
- Total audits.
- Completed audits.
- Pending audits.
- Recent verification results.
- Content type breakdown.
- Recent audit history.
- New Verification button.

## 9.5 New Verification Page

Provide five submission options:

1. Text.
2. URL.
3. Image.
4. Video.
5. Audio.

Features:

- File upload.
- Drag and drop.
- Input validation.
- File-size information.
- Upload progress.
- Submit button.

## 9.6 Analysis Page

Display real processing stages:

1. Extracting content.
2. Identifying claims.
3. Searching trusted sources.
4. Analyzing media.
5. Comparing evidence.
6. Preparing report.

Progress must reflect actual backend status.

## 9.7 Audit Report Page

Display:

### A. Verification Summary

- Submitted claim.
- Verdict.
- Confidence indicator, when supported.
- Analysis date.

### B. Claim Breakdown

- Extracted claims.
- Individual verdicts.
- Explanation.

### C. Evidence

- Supporting information.
- Contradicting information.
- Contextual evidence.

### D. Source References

- Source names.
- Links.
- Dates.
- Relevant excerpts.

### E. Media Authenticity

- Media type.
- Detection result.
- Model information.
- Suspicious regions or timestamps.
- Provenance information.

### F. Source Timeline

- Earliest identified source.
- Related publications.
- Observed publication timeline.

### G. Final Conclusion

- What is known.
- What is uncertain.
- What additional verification is needed.

Provide PDF export.

## 9.8 Audit History

Features:

- Search.
- Filter by content type.
- Filter by verdict.
- Sort by date.
- View report.
- Delete audit.

---

# 10. UI/UX DESIGN SYSTEM

## 10.1 Design Direction

Create a premium cybersecurity and digital-forensics dashboard.

Design characteristics:

- Modern.
- Professional.
- Minimal.
- Data-focused.
- Trustworthy.
- Responsive.

## 10.2 Color Palette

| Element | Color |
|---|---|
| Main Background | #0B1020 |
| Secondary Background | #111827 |
| Card Background | #1F2937 |
| Primary Accent | #38BDF8 |
| Secondary Accent | #8B5CF6 |
| Success | #22C55E |
| Warning | #F59E0B |
| Danger | #EF4444 |
| Main Text | #F9FAFB |
| Secondary Text | #9CA3AF |

## 10.3 Design Requirements

- Responsive layouts.
- Consistent spacing.
- Professional typography.
- Accessible color contrast.
- Interactive evidence cards.
- Readable charts.
- Clear loading states.
- Meaningful error states.
- Mobile-friendly reports.

Use HTML, CSS, and vanilla JavaScript only.

---

# 11. AI INTEGRATION

## 11.1 Gemini Responsibilities

Gemini should handle:

- Claim extraction.
- Entity identification.
- Search query generation.
- Evidence summarization.
- Claim-to-evidence comparison.
- Report generation.

Gemini must not be treated as the source of truth.

Factual verdicts must be based on retrieved evidence.

## 11.2 API Configuration

Use environment variables.

GEMINI_API_KEY=your_api_key

Never place API credentials inside JavaScript files or HTML.

## 11.3 Fact-Verification Workflow

User Input
    |
    v
Flask API
    |
    v
Claim Extraction
    |
    v
Search API
    |
    v
Trusted Evidence Retrieval
    |
    v
Gemini Evidence Comparison
    |
    v
Citation Validation
    |
    v
Final Report

## 11.4 AI Response Format

Require structured JSON.

Example:

{
  "claim": "Example factual statement",
  "verdict": "UNVERIFIED",
  "explanation": "Available evidence is insufficient.",
  "evidence": [],
  "confidence": null,
  "limitations": [
    "Insufficient independent sources"
  ]
}

This is an illustrative structure.

Validate all AI-generated responses before storing them.

Do not fabricate confidence scores.

---

# 12. BACKEND ARCHITECTURE

Use Flask with a modular application structure.

Responsibilities:

- Authentication.
- API routing.
- File uploads.
- AI integration.
- Fact verification.
- Media processing.
- Database communication.
- Report generation.
- Security validation.

Use Flask Blueprints to separate application modules.

Use background jobs for time-consuming video and audio processing.

---

# 13. DATABASE DESIGN

Use MongoDB with PyMongo.

## 13.1 Users Collection

Fields:

- _id
- name
- email
- password_hash
- created_at
- updated_at

## 13.2 Audits Collection

Fields:

- _id
- user_id
- title
- input_type
- original_text
- original_url
- uploaded_media
- status
- extracted_claims
- source_evidence
- fact_verification
- media_analysis
- provenance
- source_timeline
- final_report
- created_at
- updated_at
- completed_at

## 13.3 MediaAnalysis Collection

Fields:

- _id
- audit_id
- media_type
- storage_path
- detection_provider
- detection_model
- classification
- confidence
- indicators
- limitations
- analyzed_at

## 13.4 AuditHistory Collection

Fields:

- _id
- user_id
- audit_id
- action
- timestamp

Use MongoDB indexes for user IDs, audit IDs, email, and timestamps.

Store large files outside MongoDB.

---

# 14. BACKEND API DESIGN

Base URL:

/api

## Authentication

POST /api/auth/register

POST /api/auth/login

GET /api/auth/me

POST /api/auth/logout

## Audits

POST /api/audits

GET /api/audits

GET /api/audits/<audit_id>

DELETE /api/audits/<audit_id>

## Verification

POST /api/audits/<audit_id>/verify

POST /api/audits/<audit_id>/analyze-media

GET /api/audits/<audit_id>/status

GET /api/audits/<audit_id>/report

GET /api/audits/<audit_id>/report/pdf

## Sources

GET /api/audits/<audit_id>/sources

GET /api/audits/<audit_id>/timeline

Every protected endpoint must validate the JWT and confirm audit ownership.

Use background job processing for long-running tasks.

---

# 15. PROJECT FOLDER STRUCTURE

TRUTHLENS-AI/

    frontend/
        index.html
        login.html
        register.html
        dashboard.html
        upload.html
        analysis.html
        report.html
        history.html

        css/
            style.css
            dashboard.css
            upload.css
            report.css

        js/
            main.js
            auth.js
            dashboard.js
            upload.js
            analysis.js
            report.js
            history.js

        assets/

    backend/
        app.py
        config.py
        requirements.txt
        .env.example

        routes/
            auth_routes.py
            audit_routes.py
            verification_routes.py
            media_routes.py

        models/
            user_model.py
            audit_model.py

        services/
            gemini_service.py
            fact_checker.py
            source_search.py
            image_detection_service.py
            video_detection_service.py
            audio_detection_service.py
            provenance_service.py
            report_generator.py

        utils/
            file_validator.py
            security.py
            helpers.py

        uploads/
            .gitkeep

    SPEC.md
    README.md
    .gitignore

Do not commit .env files or private uploaded media.

---

# 16. SECURITY REQUIREMENTS

- Hash passwords.
- Protect API endpoints.
- Validate uploaded files.
- Restrict file sizes.
- Store API keys securely.
- Prevent unauthorized media access.
- Use secure cookies or appropriately protected JWT storage.
- Apply rate limiting.
- Validate submitted URLs against SSRF attacks.
- Block private-network destinations.
- Sanitize extracted webpage content.
- Protect against prompt injection.
- Never execute uploaded files.
- Use appropriate CORS configuration.
- Provide account data deletion.
- Use private media storage.
- Apply appropriate upload retention policies.

---

# 17. DEVELOPMENT PHASES

## Phase 1: Project Setup

- Create project directories.
- Initialize Flask.
- Configure MongoDB.
- Create HTML pages.
- Configure CSS.
- Connect JavaScript with Flask APIs.
- Build landing page.

## Phase 2: Authentication

- Registration.
- Login.
- Password hashing.
- JWT.
- Protected endpoints.

## Phase 3: Fact Verification

- Text submission.
- Gemini integration.
- Claim extraction.
- Search API integration.
- Evidence retrieval.
- Verdict generation.

## Phase 4: URL Verification

- URL submission.
- Secure webpage extraction.
- Claim extraction.
- Source verification.
- Report generation.

## Phase 5: Image Analysis

- Image upload.
- Metadata extraction.
- Detector integration.
- Image analysis report.

## Phase 6: Video and Audio Analysis

- FFmpeg integration.
- Video frame extraction.
- Audio extraction.
- Specialized detection integration.
- Timestamp-based findings.

## Phase 7: Reports and Dashboard

- Audit history.
- Filters.
- PDF reports.
- Charts.
- Statistics.

## Phase 8: Testing and Deployment

- API testing.
- Authentication testing.
- Database testing.
- File validation testing.
- AI integration testing.
- Security testing.
- Deployment.

---

# 18. MVP SCOPE

## Must Have

1. User authentication.
2. Text claim verification.
3. URL verification.
4. Gemini integration.
5. Trusted-source retrieval.
6. Evidence citations.
7. Explainable verdicts.
8. Audit reports.
9. Audit history.
10. Responsive dashboard.

## Should Have

1. Image upload.
2. Image authenticity analysis.
3. Provenance checking.
4. PDF reports.
5. Source timeline.

## Future Enhancements

1. Video deepfake detection.
2. Audio deepfake detection.
3. Real-time browser extension.
4. Social media monitoring.
5. Misinformation spread visualization.
6. Multilingual fact verification.
7. Live content auditing.
8. Collaborative investigations.

---

# 19. TESTING REQUIREMENTS

Test:

1. Registration and login.
2. Authentication security.
3. Text claim extraction.
4. URL extraction.
5. Source retrieval.
6. Citation validation.
7. Evidence comparison.
8. Insufficient evidence handling.
9. Image upload.
10. Image detection integration.
11. Video processing.
12. Audio processing.
13. Report generation.
14. PDF export.
15. Audit ownership.
16. Unauthorized file access.
17. API failures.
18. Mobile responsiveness.

Do not claim model accuracy without evaluating the actual model against appropriate test data.

---

# 20. CODEX DEVELOPMENT RULES

Codex must treat SPEC.md as the authoritative Single Source of Truth.

Mandatory rules:

1. Use HTML, CSS, and vanilla JavaScript for the frontend.
2. Use Python and Flask for the backend.
3. Use MongoDB with PyMongo.
4. Use Gemini through backend services.
5. Do not introduce React, Node.js, or Express.
6. Maintain separate frontend and backend responsibilities.
7. Use REST APIs and JSON.
8. Create modular Python services.
9. Use real integrations instead of fake results.
10. Never expose API keys.
11. Validate all uploaded files.
12. Protect user data.
13. Implement loading and error states.
14. Use real detection models where available.
15. Clearly identify unavailable detection services.
16. Keep factual evidence separate from AI-generated explanations.
17. Never invent sources, citations, or confidence scores.
18. Document architectural decisions.
19. Test every development phase.
20. Update README.md whenever setup or configuration changes.

## Development Workflow

1. Read SPEC.md completely.
2. Analyze the requirements.
3. Propose the architecture.
4. Identify external API requirements.
5. Create the project structure.
6. Implement Phase 1.
7. Test Phase 1.
8. Continue through subsequent phases.
9. Document progress.
10. Fix errors before proceeding.

Do not implement the entire application in one attempt.

If a required external API or detection model is unavailable, create a modular integration interface and clearly document the missing dependency.

---

# 21. FINAL PRODUCT DEFINITION

TruthLens AI is an AI-powered fact-verification and digital media authenticity auditing platform.

Users can submit online claims, articles, URLs, images, videos, and audio recordings.

The application investigates the submitted content through AI reasoning, trusted-source verification, and specialized media-forensics models.

It produces transparent audit reports explaining:

- What evidence was found.
- Whether the claim is supported or contradicted.
- Which sources support the conclusion.
- Whether media manipulation indicators were detected.
- What remains uncertain.
- What additional verification is required.

## THREE CORE PILLARS

**1. FACT VERIFICATION**

Verify claims using reliable sources and evidence-based reasoning.

**2. MEDIA AUTHENTICITY**

Analyze images, videos, and audio using specialized detection models.

**3. TRANSPARENCY AND TRACEABILITY**

Show evidence, references, uncertainty, and the earliest identified sources.

## FINAL GOAL

Build a fully functional, secure, scalable, and visually premium TruthLens AI platform using HTML, CSS, Vanilla JavaScript, Python Flask, MongoDB, Google Gemini, trusted search sources, and specialized media-forensics models.

The application must prioritize transparency, explainability, and evidence-based results over unsupported AI conclusions.

---

**END OF SPECIFICATION**

Project: TruthLens AI  
Document: SPEC.md  
Version: 2.0  
Status: Updated Development Specification  
Authority: Single Source of Truth for Codex