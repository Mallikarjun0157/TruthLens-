 HEAD
# TruthLens AI

**AI-Powered Fact-Verification & Deepfake Audit Engine**  
*Built in accordance with Master Project Specification (SPEC.md) v2.0*

TruthLens AI is an evidence-based digital verification platform designed to audit online claims, public URLs, images, videos, and audio recordings.

---

## Architecture & Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js (Dark cybersecurity palette `#0B1020`, `#38BDF8`, `#8B5CF6`)
- **Backend:** Python + Flask, Flask-JWT-Extended, Flask-PyMongo, Flask-CORS, Werkzeug
- **Database:** MongoDB (Local or MongoDB Atlas)
- **AI Engine:** Google Gemini API
- **Forensic Pipeline:** Modular image, video (FFmpeg), audio, and C2PA Content Credentials provenance inspection

---

## Project Structure

```text
idea/
├── frontend/                   # Client pages, stylesheets, and scripts
│   ├── index.html              # Landing page (10 core sections)
│   ├── login.html              # Authentication (Sign In)
│   ├── register.html           # Authentication (Sign Up)
│   ├── dashboard.html          # Forensic investigation overview
│   ├── upload.html             # Multi-format content submission
│   ├── analysis.html           # Live verification progress monitor
│   ├── report.html             # Granular audit report with citations
│   ├── history.html            # Searchable audit archive
│   ├── css/                    # Modular stylesheets
│   └── js/                     # Vanilla JS controllers & API client
│
├── backend/                    # Flask REST API backend
│   ├── app.py                  # Application factory and route dispatcher
│   ├── config.py               # Environment configuration
│   ├── requirements.txt        # Python dependencies
│   ├── routes/                 # Blueprints (auth, audits, verify, media)
│   ├── models/                 # MongoDB data models (User, Audit)
│   ├── services/               # Gemini AI, source search, and forensics
│   ├── utils/                  # Security (SSRF protection), file validator
│   └── uploads/                # Isolated media upload storage
│
├── SPEC.md                     # Single Source of Truth specification
└── README.md
```

---

## Getting Started

### 1. Configure Environment
Check `backend/.env`:
```env
FLASK_ENV=development
SECRET_KEY=truthlens-ai-development-secret-key-32charsmin
JWT_SECRET_KEY=truthlens-ai-development-jwt-key-32charsmin
MONGODB_URI=mongodb://localhost:27017/truthlens
MONGODB_DATABASE=truthlens
GEMINI_API_KEY=your_gemini_api_key_here
SEARCH_API_KEY=your_search_api_key_here
```

### 2. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Run Development Server
```bash
python app.py
```
Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

# TruthLens-
AI-powered fact verification and deepfake detection
 6834fd01b2e50f1b2d626ab3944826208c4184c1
