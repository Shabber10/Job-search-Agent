"""Locked, verified candidate fact bank for Shabber Hussain (no hallucinations)."""

CANDIDATE_FACTS = {
    "name": "SHABBER HUSSAIN",
    "email": "shabberhussain934@gmail.com",
    "phone": "+91 7899746857",
    "location": "Hyderabad, Telangana, India",
    "relocation": "Open to relocation within India only (no passport/visa currently)",
    "github": "https://github.com/Shabber10",
    "github_short": "github.com/Shabber10",
    "linkedin": "https://www.linkedin.com/in/shabber-hussain-0895711ab/",
    "linkedin_short": "linkedin.com/in/shabber10",
    "portfolio": "https://shabber.netlify.app/",
    "credly": "https://www.credly.com/users/shabber10",
    "education": [
        {
            "institution": "Parul University - Vadodara, Gujarat",
            "degree": "Bachelor of Technology in Computer Science Engineering (CGPA: 7.26 / 10, No Backlogs)",
            "year": "2022 – 2026",
        },
        {
            "institution": "Sri Chaitanya Junior College - Kurnool, Andhra Pradesh",
            "degree": "Intermediate (MPC)",
            "year": "2020 – 2022",
        },
        {
            "institution": "Keshava Reddy Residential School - Nandyala, Andhra Pradesh",
            "degree": "Secondary School Certificate (SSC) - State Board",
            "year": "2020",
        },
    ],
    "internship": {
        "role": "AI Automation Intern",
        "company": "ROPODS (SoC Optimum Pvt. Ltd.)",
        "location": "Bengaluru",
        "duration": "Jan 2026 – Apr 2026",
        "tools": ["Python", "Pytest", "Appium", "Selenium", "Git", "GitHub", "Antigravity", "ChatGPT", "Claude"],
        "bullets": [
            "Engineered AI-assisted Python and Pytest test generation pipelines using Gemini, Claude, and Antigravity, cutting manual QA test-case, scenario, and validation dataset preparation time by ~90%.",
            "Executed automated validation scripts on Android applications using Appium, personally diagnosing script failures, inspecting device logs, debugging element locators, and verifying expected outputs across test runs.",
            "Maintained reproducible QA regression suites and structured validation runs across mobile and web builds using Git and GitHub pull requests with clean, traceable commit history.",
        ],
    },
    "skills": {
        "languages": "Python, JavaScript, TypeScript, SQL, DSA, HTML5, CSS3",
        "frontend": "React.js, Next.js, Vite, Tailwind CSS, Capacitor 8, React Native (Expo)",
        "backend": "Flask, Node.js, Express.js, FastAPI, Django, REST APIs",
        "databases": "MySQL, PostgreSQL, SQLite, SQLAlchemy, Supabase",
        "ai_automation": "Generative AI / LLMs (Gemini API, OpenAI API), Playwright, Pytest, Appium, Selenium, LangChain / RAG",
        "tools": "Git, GitHub, VS Code, Render, Netlify, Postman",
    },
    "projects": [
        {
            "id": "careerpilot",
            "name": "CareerPilot AI – Autonomous Job Search & ATS Agent",
            "date": "Dec 2026",
            "stack": "Python, FastAPI, React, Tailwind CSS, Supabase PostgreSQL, Playwright, Gemini, OpenAI, Groq",
            "url": "https://github.com/Shabber10/Job-search-Agent",
            "demo": "https://shabber-job-portal.onrender.com",
            "tags": ["python", "fastapi", "react", "fullstack", "ai", "genai", "llm", "playwright", "postgresql"],
            "bullets": [
                "Architected a multi-user job discovery and application portal scraping company boards concurrently with FastAPI, React, Tailwind CSS, and Supabase PostgreSQL authentication.",
                "Built an ATS 1-page PDF resume tailoring pipeline using Playwright Chromium, multi-provider LLM routing (Gemini, Groq, OpenAI), and strict verified-fact enforcement.",
                "Integrated an interactive AI Job Agent chat drawer, recruiter outreach workflows, interview prep generation, and JD Full-Match ATS mode deployed on Render.",
            ],
        },
        {
            "id": "resumebuilder",
            "name": "ResumeBuilder AI – Standalone ATS Resume Agent",
            "date": "Dec 2026",
            "stack": "Python, FastAPI, React, Tailwind CSS, Playwright, Supabase, GitHub API, LeetCode GraphQL",
            "url": "https://github.com/Shabber10/resume-builder-agent",
            "demo": "https://resume-builder-agent-07x8.onrender.com",
            "tags": ["python", "fastapi", "react", "fullstack", "ai", "genai", "playwright", "ats"],
            "bullets": [
                "Developed an automated resume builder extracting candidate projects and skills from GitHub, portfolio sites, and LeetCode GraphQL into categorized ATS sections.",
                "Implemented both JD-tailored keyword ranking and General (No-JD) resume modes with strict 1-page Playwright PDF rendering and mandatory education validation.",
                "Deployed the full-stack React and FastAPI application with Docker on Render and backed user sessions with Supabase PostgreSQL.",
            ],
        },
        {
            "id": "kisandirect",
            "name": "KisanDirect – Farmer-to-Consumer Marketplace",
            "date": "Nov 2026 – Dec 2026 · Hackathon Winner",
            "stack": "React 18, Vite, Tailwind CSS, Flask 3, SQLAlchemy, JWT, Capacitor 8, Razorpay, Supabase",
            "url": "https://github.com/Shabber10/Farmer-Consumer-App",
            "demo": "https://farmer-consumer-app.onrender.com",
            "tags": ["fullstack", "python", "flask", "react", "mobile", "ecommerce", "hackathon", "sql"],
            "bullets": [
                "Architected a full-stack agricultural marketplace linking farmers directly with consumers and residential communities for scheduled doorstep deliveries, community bulk produce orders, and transparent direct-to-farm pricing.",
                "Constructed role-based farmer, consumer, and admin portals with Flask 3, SQLAlchemy, JWT authentication, and responsive React 18 components styled consistently with Tailwind CSS across all web and mobile workflows.",
                "Orchestrated expanding hexagon-ring geolocation discovery, Razorpay checkout, Capacitor 8 Android packaging, and multi-language localization supporting English, Telugu, and Hindi across all regional customer portals.",
            ],
        },
        {
            "id": "stocksence",
            "name": "StockSense India – AI-Powered Stock Analytics Dashboard",
            "date": "Jul 2026",
            "stack": "Python, JavaScript, Gemini API, Market-Data APIs",
            "url": "https://github.com/Shabber10/StockSence_India",
            "demo": "https://stocksence-india.onrender.com",
            "tags": ["python", "ai", "genai", "gemini", "fullstack", "api"],
            "bullets": [
                "Streamlined real-time stock analytics across 2,360+ NSE-listed companies featuring live market quotes, financial news feeds, corporate announcement tracking, interactive price charts, and responsive watchlists for investors.",
                "Connected external market-data APIs with Google Gemini AI to generate structured BUY, SELL, and HOLD investment insights backed by resilient error handling, exponential retries, and local fallback caching mechanisms.",
                "Designed fuzzy company search, glassmorphic UI components, responsive layout views, and reliable Render cloud hosting to provide fast live market access across modern desktop and mobile web browsers seamlessly.",
            ],
        },
        {
            "id": "voiceweaver",
            "name": "VoiceWeaver v2 – Multilingual TTS & OCR Web App",
            "date": "May 2026 – Jul 2026",
            "stack": "Node.js, Express.js, JavaScript, Tesseract.js, Edge Neural TTS, SSML, Web Audio API",
            "url": "https://github.com/Shabber10/voiceweaver-v2",
            "demo": "https://voiceweaver-v2.onrender.com",
            "tags": ["node", "express", "javascript", "ai", "tts", "ocr", "fullstack"],
            "bullets": [
                "Crafted a multilingual voice-processing web application combining Microsoft Edge Neural TTS, SSML pitch control, variable speed tuning, and real-time voice speaker switching across multiple distinct regional voice accents.",
                "Paired Tesseract.js OCR with interactive zoom and pan inspection, Web Audio API filtering, and cached audio generation on a Node.js and Express backend for fast, reliable repeated multi-language speech audio playback.",
                "Published the full-stack voice and OCR application on Render with responsive playback controls, audio download options, and clean UI styling for multi-language speech synthesis across modern desktop and mobile browsers.",
            ],
        },
        {
            "id": "careweave",
            "name": "CareWeave – Full-Stack Hospital Management System",
            "date": "Apr 2026",
            "stack": "React, TypeScript, Node.js, Express.js, PostgreSQL",
            "url": "https://github.com/Shabber10/hospital-management-system",
            "demo": "",
            "tags": ["react", "typescript", "node", "express", "postgresql", "sql", "fullstack"],
            "bullets": [
                "Assembled a full-stack Hospital Management System featuring role-based dashboards, doctor scheduling, appointment queues, and patient routing powered by React, Node.js, Express.js, and relational PostgreSQL schemas.",
                "Enforced secure OTP email authentication, RESTful backend APIs, and modular TypeScript UI components to support end-to-end appointment booking, billing records, patient history, and daily clinical management workflows.",
                "Validated clinical data integrity, role-based access permissions, form input constraints, and structured API error responses across end-to-end patient registration, scheduling, and hospital clinical billing workflows daily.",
            ],
        },
        {
            "id": "consistrack",
            "name": "ConsisTrack – Productivity & Progress-Tracking Android App",
            "date": "Oct 2026 – Dec 2026",
            "stack": "React Native, Expo, TypeScript, Kotlin, SQLite",
            "url": "https://github.com/Shabber10/todo-clock-notes",
            "demo": "",
            "tags": ["mobile", "react-native", "kotlin", "typescript", "sqlite"],
            "bullets": [
                "Produced a habit and time-tracking Android application featuring interactive calendar scheduling, daily and monthly progress analytics, performance ratings, and persistent local SQLite database storage tables cleanly.",
                "Embedded native Kotlin full-screen alarms, Pomodoro focus timers, configurable app-blocking rules, and automated Excel schedule synchronization for reliable daily personal productivity tracking workflows every day.",
                "Structured offline-first state management, persistent local storage helpers, and modular TypeScript UI screens to deliver smooth daily task, schedule, and habit tracking across modern Android mobile smart devices.",
            ],
        },
        {
            "id": "livefix",
            "name": "Live Fix – Monitored Laptop Repair Platform (Private Venture)",
            "date": "2026",
            "stack": "Python Flask, SQLAlchemy, MySQL/PostgreSQL, Google Maps API, Razorpay",
            "url": "",
            "demo": "",
            "tags": ["python", "flask", "sql", "fullstack", "startup"],
            "bullets": [
                "Formulated a full-stack laptop repair platform linking customers and technicians through service booking, transparent repair quotations, live camera monitoring, diagnostic updates, and real-time service job status tracking.",
                "Established role-based customer, technician, and admin workflows with JWT authentication, RESTful APIs, multi-stage OTP verification, component serial number checks, and secure tamper-seal verification audit workflows.",
                "Coordinated Google Maps technician discovery, live repair pricing estimates, and Razorpay checkout flows to support transparent end-to-end monitored hardware and software repair fulfillment platform operations.",
            ],
        },
    ],
    "certifications": "Cisco Python Essentials 1 & 2, Infosys Database & SQL, Udemy Generative AI",
    "certifications_tagged": [
        {"name": "Cisco Python Essentials 1 & 2", "tags": ["python", "backend", "fullstack", "ai", "general"]},
        {"name": "Infosys Database & SQL", "tags": ["sql", "mysql", "postgresql", "backend", "fullstack", "analyst", "general"]},
        {"name": "Udemy Generative AI", "tags": ["ai", "genai", "llm", "rag", "fullstack", "general"]},
        {"name": "Spring JDBC (Infosys)", "tags": ["java", "spring", "jdbc"]},
        {"name": "Introduction to Cyber Security (Infosys)", "tags": ["security", "cyber", "infosec"]},
    ],
    "achievements": "Team Lead — Codegnan Hackathon Winner (KisanDirect); Hacktoberfest 2023 Open-Source Contributor (merged PRs); Google Cloud Innovator & Arcade Participant",
}

BLANK_PROFILE_TEMPLATE: dict = {
    "name": "",
    "email": "",
    "phone": "",
    "location": "",
    "relocation": "Open to relocation",
    "github": "",
    "github_short": "",
    "linkedin": "",
    "linkedin_short": "",
    "portfolio": "",
    "credly": "",
    "education": [],
    "internship": {"role": "", "company": "", "location": "", "duration": "", "tools": [], "bullets": []},
    "skills": {
        "languages": "",
        "frontend": "",
        "backend": "",
        "databases": "",
        "ai_automation": "",
        "tools": "",
    },
    "projects": [],
    "certifications": "",
    "certifications_tagged": [],
    "achievements": "",
    "preferences": {
        "min_lpa_home": 3.5,
        "min_lpa_metro": 4.0,
        "min_lpa_any": 6.0,
        "home_city": "",
        "preferred_cities": [],
        "graduation_year": "2026",
        "cgpa": "",
    },
}


def get_active_profile(db=None, user_id: int = 1) -> dict:
    """Return the active user's verified profile from DB, falling back safely."""
    import copy

    if db is not None:
        rec = db.get_profile(user_id)
        if rec and rec.get("profile"):
            merged = copy.deepcopy(BLANK_PROFILE_TEMPLATE)
            merged.update(rec["profile"])
            return merged
        if user_id != 1:
            u = db.get_user_by_id(user_id)
            blank = copy.deepcopy(BLANK_PROFILE_TEMPLATE)
            if u:
                blank["email"] = u.get("email", "")
                blank["name"] = (u.get("full_name") or "").upper()
            return blank
    return copy.deepcopy(CANDIDATE_FACTS)

