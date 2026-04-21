"""
SkillBridge AI v4 – Intelligent Career Guidance System
Backend: FastAPI + pdfplumber
New in v4:
  - Confidence labels
  - "Why this role fits you" reasoning
  - ATS score (out of 10) + improvement tips
  - Before/After resume bullet examples
  - Role difficulty & first-step metadata
  - Project recommendation system (role + skill-gap based)
  - Project-based roadmap with resume bullet generator
"""

from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import pdfplumber, io, re

app = FastAPI(title="SkillBridge AI v4")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ══════════════════════════════════════════════════════════════════════════════
# 1. ROLE DATABASE
# ══════════════════════════════════════════════════════════════════════════════
ROLES = {
    "Data Analyst": {
        "icon": "📊",
        "description": "Transforms raw data into actionable business insights.",
        "core":      ["python", "sql", "data analysis", "statistics"],
        "secondary": ["excel", "tableau", "data visualization", "pandas"],
        "soft":      ["communication", "problem solving", "teamwork"],
        "difficulty": "Easy",
        "first_step": "Learn SQL and build a sales dashboard project",
        "market_fact": "Most Data Analysts list SQL as their #1 skill on LinkedIn.",
    },
    "Software Developer": {
        "icon": "💻",
        "description": "Designs and builds robust software applications end-to-end.",
        "core":      ["python", "java", "data structures", "algorithms"],
        "secondary": ["git", "javascript", "apis", "testing"],
        "soft":      ["problem solving", "teamwork", "communication"],
        "difficulty": "Medium",
        "first_step": "Build a CRUD app with Python and publish it on GitHub",
        "market_fact": "Over 70% of Software Developer job posts require strong DSA knowledge.",
    },
    "ML Engineer": {
        "icon": "🤖",
        "description": "Builds intelligent ML models and scalable AI pipelines.",
        "core":      ["python", "machine learning", "deep learning", "statistics"],
        "secondary": ["numpy", "pandas", "sql", "nlp"],
        "soft":      ["research", "problem solving", "communication"],
        "difficulty": "Hard",
        "first_step": "Complete the ML Specialization on Coursera and train a simple classifier",
        "market_fact": "Python appears in 95%+ of ML Engineer job descriptions.",
    },
    "Web Developer": {
        "icon": "🌐",
        "description": "Creates responsive, interactive web applications and UIs.",
        "core":      ["html", "css", "javascript", "react"],
        "secondary": ["git", "nodejs", "apis", "typescript"],
        "soft":      ["creativity", "communication", "teamwork"],
        "difficulty": "Easy",
        "first_step": "Build a personal portfolio site with HTML, CSS & JavaScript",
        "market_fact": "React is required in over 60% of frontend job listings.",
    },
    "Backend Developer": {
        "icon": "⚙️",
        "description": "Engineers server-side logic, APIs, and database architecture.",
        "core":      ["python", "java", "apis", "databases"],
        "secondary": ["sql", "docker", "git", "nodejs"],
        "soft":      ["problem solving", "teamwork", "communication"],
        "difficulty": "Medium",
        "first_step": "Build a REST API with FastAPI or Express and deploy it locally",
        "market_fact": "API design and database knowledge are the top two Backend Dev requirements.",
    },
    "Data Scientist": {
        "icon": "🔬",
        "description": "Applies statistics and ML to solve complex business problems.",
        "core":      ["python", "statistics", "machine learning", "data analysis"],
        "secondary": ["sql", "pandas", "numpy", "visualization"],
        "soft":      ["research", "communication", "problem solving"],
        "difficulty": "Hard",
        "first_step": "Compete in a beginner Kaggle challenge to practice end-to-end DS workflow",
        "market_fact": "Data Scientists with strong statistics backgrounds earn 18% more on average.",
    },
    "DevOps Engineer": {
        "icon": "🚀",
        "description": "Automates CI/CD pipelines and manages cloud infrastructure.",
        "core":      ["docker", "linux", "ci/cd", "kubernetes"],
        "secondary": ["python", "git", "aws", "monitoring"],
        "soft":      ["teamwork", "problem solving", "communication"],
        "difficulty": "Hard",
        "first_step": "Dockerize a simple Python app and set up a GitHub Actions pipeline",
        "market_fact": "Docker and Linux are listed together in 80% of DevOps job posts.",
    },
}


# ══════════════════════════════════════════════════════════════════════════════
# 2. SYNONYMS
# ══════════════════════════════════════════════════════════════════════════════
SYNONYMS = {
    "python programming":        "python",
    "python3":                   "python",
    "core java":                 "java",
    "java programming":          "java",
    "structured query language": "sql",
    "mysql":                     "sql",
    "postgresql":                "sql",
    "sqlite":                    "sql",
    "ms excel":                  "excel",
    "microsoft excel":           "excel",
    "communication skills":      "communication",
    "verbal communication":      "communication",
    "written communication":     "communication",
    "problem-solving":           "problem solving",
    "problem solving skills":    "problem solving",
    "analytical skills":         "problem solving",
    "team player":               "teamwork",
    "team work":                 "teamwork",
    "collaborated":              "teamwork",
    "machine learning algorithms":"machine learning",
    "ml":                        "machine learning",
    "deep neural networks":      "deep learning",
    "neural networks":           "deep learning",
    "dl":                        "deep learning",
    "natural language processing":"nlp",
    "data visualisation":        "data visualization",
    "data viz":                  "data visualization",
    "rest api":                  "apis",
    "restful api":               "apis",
    "rest apis":                 "apis",
    "database":                  "databases",
    "dbms":                      "databases",
    "continuous integration":    "ci/cd",
    "continuous deployment":     "ci/cd",
    "jenkins":                   "ci/cd",
    "github actions":            "ci/cd",
    "amazon web services":       "aws",
    "cloud":                     "aws",
    "version control":           "git",
    "github":                    "git",
    "gitlab":                    "git",
    "node.js":                   "nodejs",
    "node js":                   "nodejs",
    "typescript":                "typescript",
    "ts":                        "typescript",
    "reactjs":                   "react",
    "react.js":                  "react",
    "kubernetes":                "kubernetes",
    "k8s":                       "kubernetes",
    "docker container":          "docker",
    "containerization":          "docker",
    "linux":                     "linux",
    "unix":                      "linux",
    "bash":                      "linux",
    "shell scripting":           "linux",
    "data analysis":             "data analysis",
    "data analytics":            "data analysis",
    "statistical analysis":      "statistics",
    "statistical modeling":      "statistics",
    "dsa":                       "data structures",
    "data structure":            "data structures",
    "algorithm":                 "algorithms",
    "competitive programming":   "algorithms",
    "numpy":                     "numpy",
    "pandas":                    "pandas",
    "matplotlib":                "visualization",
    "seaborn":                   "visualization",
    "tableau":                   "tableau",
    "power bi":                  "tableau",
    "testing":                   "testing",
    "unit testing":              "testing",
    "pytest":                    "testing",
    "research":                  "research",
    "creativity":                "creativity",
    "monitoring":                "monitoring",
}


# ══════════════════════════════════════════════════════════════════════════════
# 3. COURSE DATABASE
# ══════════════════════════════════════════════════════════════════════════════
COURSES = {
    "python":            {"title": "Python for Everybody",              "link": "https://www.coursera.org/learn/python"},
    "sql":               {"title": "SQL for Data Science",              "link": "https://www.coursera.org/learn/sql-for-data-science"},
    "data analysis":     {"title": "Data Analysis with Python – IBM",   "link": "https://www.coursera.org/learn/data-analysis-with-python"},
    "statistics":        {"title": "Statistics with Python",            "link": "https://www.coursera.org/specializations/statistics-with-python"},
    "excel":             {"title": "Excel Skills for Business",         "link": "https://www.coursera.org/specializations/excel"},
    "tableau":           {"title": "Tableau for Beginners",             "link": "https://www.tableau.com/learn/training"},
    "machine learning":  {"title": "Machine Learning Specialisation",   "link": "https://www.coursera.org/specializations/machine-learning-introduction"},
    "deep learning":     {"title": "Deep Learning Specialisation",      "link": "https://www.coursera.org/specializations/deep-learning"},
    "nlp":               {"title": "NLP with Hugging Face (free)",      "link": "https://huggingface.co/learn/nlp-course"},
    "java":              {"title": "Java Programming – MOOC.fi (free)", "link": "https://java-programming.mooc.fi/"},
    "data structures":   {"title": "DSA – NeetCode.io (free)",          "link": "https://neetcode.io/"},
    "algorithms":        {"title": "Algorithms – NeetCode.io (free)",   "link": "https://neetcode.io/"},
    "git":               {"title": "GitHub Skills (free)",              "link": "https://skills.github.com/"},
    "html":              {"title": "HTML & CSS – freeCodeCamp",         "link": "https://www.freecodecamp.org/learn/2022/responsive-web-design/"},
    "css":               {"title": "CSS – Kevin Powell (YouTube)",       "link": "https://www.youtube.com/@KevinPowell"},
    "javascript":        {"title": "JavaScript – javascript.info",      "link": "https://javascript.info/"},
    "react":             {"title": "React – Official Docs",             "link": "https://react.dev/learn"},
    "nodejs":            {"title": "Node.js – The Odin Project",        "link": "https://www.theodinproject.com/paths/full-stack-javascript"},
    "apis":              {"title": "REST APIs – Postman Learning",      "link": "https://learning.postman.com/"},
    "databases":         {"title": "Databases – CS50 SQL",              "link": "https://cs50.harvard.edu/sql/"},
    "docker":            {"title": "Docker for Beginners",              "link": "https://docker-curriculum.com/"},
    "kubernetes":        {"title": "Kubernetes Basics",                 "link": "https://kubernetes.io/docs/tutorials/kubernetes-basics/"},
    "aws":               {"title": "AWS Cloud Practitioner (free)",     "link": "https://aws.amazon.com/training/digital/aws-cloud-practitioner-essentials/"},
    "linux":             {"title": "Linux Command Line Basics",         "link": "https://ubuntu.com/tutorials/command-line-for-beginners"},
    "ci/cd":             {"title": "CI/CD with GitHub Actions",         "link": "https://docs.github.com/en/actions/learn-github-actions"},
    "numpy":             {"title": "NumPy – Kaggle Learn (free)",       "link": "https://www.kaggle.com/learn/numpy"},
    "pandas":            {"title": "Pandas – Kaggle Learn (free)",      "link": "https://www.kaggle.com/learn/pandas"},
    "communication":     {"title": "Business Communication – Coursera", "link": "https://www.coursera.org/learn/wharton-communication-skills"},
    "teamwork":          {"title": "Teamwork Skills – Coursera",        "link": "https://www.coursera.org/learn/teamwork-skills-effective-communication"},
    "problem solving":   {"title": "Critical Thinking – Coursera",      "link": "https://www.coursera.org/learn/problem-solving"},
    "data visualization":{"title": "Data Visualization – Kaggle",      "link": "https://www.kaggle.com/learn/data-visualization"},
    "typescript":        {"title": "TypeScript Handbook (free)",        "link": "https://www.typescriptlang.org/docs/handbook/"},
    "testing":           {"title": "Software Testing – Udemy",          "link": "https://www.udemy.com/course/software-testing-masterclass/"},
    "research":          {"title": "Research Methods – Coursera",       "link": "https://www.coursera.org/learn/research-methods"},
    "visualization":     {"title": "Data Viz – Kaggle Learn (free)",    "link": "https://www.kaggle.com/learn/data-visualization"},
}


# ══════════════════════════════════════════════════════════════════════════════
# 4. PROJECT DATABASE  (NEW in v4)
# ══════════════════════════════════════════════════════════════════════════════
PROJECTS = {
    "Data Analyst": [
        {
            "name": "Sales Performance Dashboard",
            "skills": ["sql", "data visualization", "excel"],
            "difficulty": "Easy",
            "time": "1–2 weeks",
            "description": "Build an interactive sales dashboard using SQL queries and Excel/Tableau.",
            "resume_bullet": "Developed a sales performance dashboard using SQL and Tableau, surfacing insights that reduced reporting time by 40%.",
        },
        {
            "name": "COVID-19 Data Analysis",
            "skills": ["python", "pandas", "data visualization"],
            "difficulty": "Medium",
            "time": "1–2 weeks",
            "description": "Analyse public COVID-19 datasets and visualise trends with matplotlib/seaborn.",
            "resume_bullet": "Analysed 1M+ row COVID-19 dataset with Python and pandas, producing visualisations adopted by a 50-person study group.",
        },
        {
            "name": "Customer Churn Prediction",
            "skills": ["python", "statistics", "data analysis"],
            "difficulty": "Hard",
            "time": "2–3 weeks",
            "description": "Use statistics and Python to identify factors driving customer churn.",
            "resume_bullet": "Built a customer churn analysis model in Python, identifying 3 key retention levers that informed a product roadmap decision.",
        },
    ],
    "Software Developer": [
        {
            "name": "Task Manager App with Auth",
            "skills": ["python", "apis", "databases"],
            "difficulty": "Easy",
            "time": "1–2 weeks",
            "description": "Full-stack to-do app with user login, built with Flask/FastAPI + SQLite.",
            "resume_bullet": "Built a full-stack task management app with JWT authentication using Python and FastAPI, deployed on Render.",
        },
        {
            "name": "Blog Platform",
            "skills": ["python", "apis", "databases"],
            "difficulty": "Medium",
            "time": "2–3 weeks",
            "description": "A multi-user blog system with CRUD posts, comments, and search.",
            "resume_bullet": "Engineered a multi-user blog platform with REST API, supporting 500+ concurrent users in load testing.",
        },
        {
            "name": "DSA Visualiser",
            "skills": ["data structures", "algorithms", "javascript"],
            "difficulty": "Hard",
            "time": "2–3 weeks",
            "description": "Web app that visually animates sorting algorithms and data structures.",
            "resume_bullet": "Created an interactive DSA visualiser in JavaScript, used by 200+ students to learn sorting algorithms.",
        },
    ],
    "ML Engineer": [
        {
            "name": "Sentiment Analysis App",
            "skills": ["python", "nlp", "machine learning"],
            "difficulty": "Easy",
            "time": "1–2 weeks",
            "description": "Train a text classifier to detect positive/negative sentiment in product reviews.",
            "resume_bullet": "Developed a sentiment analysis classifier achieving 88% accuracy on 50k Amazon review dataset using scikit-learn.",
        },
        {
            "name": "House Price Predictor",
            "skills": ["python", "machine learning", "statistics", "pandas"],
            "difficulty": "Medium",
            "time": "2 weeks",
            "description": "Regression model to predict house prices from structured features.",
            "resume_bullet": "Built a house price prediction model (R²=0.91) using gradient boosting, deployed as a Flask API.",
        },
        {
            "name": "Image Classification with CNN",
            "skills": ["python", "deep learning", "numpy"],
            "difficulty": "Hard",
            "time": "3–4 weeks",
            "description": "Train a convolutional neural network on CIFAR-10 or a custom image dataset.",
            "resume_bullet": "Trained a CNN achieving 93% accuracy on a 10-class image dataset using TensorFlow and data augmentation.",
        },
    ],
    "Web Developer": [
        {
            "name": "Personal Portfolio Site",
            "skills": ["html", "css", "javascript"],
            "difficulty": "Easy",
            "time": "1 week",
            "description": "Responsive portfolio showcasing projects, skills, and contact form.",
            "resume_bullet": "Designed and deployed a responsive personal portfolio with CSS animations, achieving a 98 Lighthouse performance score.",
        },
        {
            "name": "E-Commerce UI",
            "skills": ["react", "javascript", "css"],
            "difficulty": "Medium",
            "time": "2–3 weeks",
            "description": "React-based storefront with product listing, cart, and checkout flow.",
            "resume_bullet": "Built a React e-commerce UI with cart and checkout, reducing page load time by 35% through code splitting.",
        },
        {
            "name": "Real-Time Chat App",
            "skills": ["javascript", "nodejs", "apis"],
            "difficulty": "Hard",
            "time": "3 weeks",
            "description": "WebSocket-based chat application with rooms and live messaging.",
            "resume_bullet": "Developed a real-time chat application using Node.js and Socket.IO, supporting 100+ concurrent users in testing.",
        },
    ],
    "Backend Developer": [
        {
            "name": "REST API with Auth",
            "skills": ["python", "apis", "databases"],
            "difficulty": "Easy",
            "time": "1–2 weeks",
            "description": "Build a secure REST API with JWT authentication using FastAPI or Express.",
            "resume_bullet": "Engineered a RESTful API with JWT auth using FastAPI, handling 1,000 req/s in benchmark testing.",
        },
        {
            "name": "URL Shortener Service",
            "skills": ["python", "databases", "sql"],
            "difficulty": "Medium",
            "time": "1–2 weeks",
            "description": "Backend service to shorten URLs with click analytics and expiry.",
            "resume_bullet": "Built a URL shortener microservice with Redis caching, reducing average response time by 60%.",
        },
        {
            "name": "Dockerised Microservices App",
            "skills": ["docker", "apis", "databases", "python"],
            "difficulty": "Hard",
            "time": "3–4 weeks",
            "description": "Split a monolith into 3 microservices, containerised with Docker Compose.",
            "resume_bullet": "Decomposed a monolithic app into 3 Dockerised microservices, improving deployment frequency from monthly to weekly.",
        },
    ],
    "Data Scientist": [
        {
            "name": "Kaggle Beginner Competition",
            "skills": ["python", "pandas", "machine learning"],
            "difficulty": "Easy",
            "time": "1–2 weeks",
            "description": "Enter the Titanic or House Prices Kaggle competition end-to-end.",
            "resume_bullet": "Competed in Kaggle Titanic challenge, achieving top-20% ranking using feature engineering and ensemble models.",
        },
        {
            "name": "A/B Test Analysis",
            "skills": ["statistics", "python", "data analysis"],
            "difficulty": "Medium",
            "time": "2 weeks",
            "description": "Simulate and analyse an A/B test for a product feature using statistics.",
            "resume_bullet": "Designed and analysed an A/B test using Python, identifying a UI change that improved conversion rate by 12%.",
        },
        {
            "name": "End-to-End ML Pipeline",
            "skills": ["python", "machine learning", "sql", "numpy"],
            "difficulty": "Hard",
            "time": "4 weeks",
            "description": "Build a full pipeline: data ingestion → feature engineering → model → API.",
            "resume_bullet": "Built an end-to-end ML pipeline from raw SQL data to deployed prediction API, serving 500+ daily requests.",
        },
    ],
    "DevOps Engineer": [
        {
            "name": "Dockerise a Python App",
            "skills": ["docker", "python", "linux"],
            "difficulty": "Easy",
            "time": "1 week",
            "description": "Take an existing Python app and containerise it with Docker + Docker Compose.",
            "resume_bullet": "Containerised a Python web application using Docker, reducing environment setup time from 2 hours to 5 minutes.",
        },
        {
            "name": "CI/CD Pipeline with GitHub Actions",
            "skills": ["ci/cd", "git", "linux"],
            "difficulty": "Medium",
            "time": "1–2 weeks",
            "description": "Set up automated testing and deployment pipeline using GitHub Actions.",
            "resume_bullet": "Implemented CI/CD pipeline with GitHub Actions, automating tests and deployments across 3 environments.",
        },
        {
            "name": "Kubernetes Cluster Deployment",
            "skills": ["kubernetes", "docker", "aws", "monitoring"],
            "difficulty": "Hard",
            "time": "3–4 weeks",
            "description": "Deploy a multi-service app on a local Kubernetes cluster with monitoring.",
            "resume_bullet": "Deployed a 5-service application on Kubernetes with Prometheus monitoring, achieving 99.9% uptime over 30 days.",
        },
    ],
}

# Skill → project suggestion for skill-gap section
SKILL_PROJECTS = {
    "sql":               {"name": "Sales Dashboard with SQL",        "bullet": "Built a multi-table sales dashboard using SQL joins and aggregations, reducing report generation time by 50%."},
    "python":            {"name": "Python Automation Script",        "bullet": "Developed a Python script that automated weekly data reporting, saving 3 hours of manual work per week."},
    "machine learning":  {"name": "ML Model on Kaggle Dataset",      "bullet": "Trained a classification model on a public dataset, achieving 85%+ accuracy with scikit-learn."},
    "docker":            {"name": "Dockerised Web App",              "bullet": "Containerised a Flask application with Docker, enabling one-command deployment across environments."},
    "react":             {"name": "React Portfolio Site",            "bullet": "Built a responsive React portfolio with hooks and dynamic routing, deployed on Vercel."},
    "data structures":   {"name": "DSA Practice on LeetCode",        "bullet": "Solved 50+ LeetCode problems covering arrays, trees, and graphs, improving algorithm efficiency."},
    "statistics":        {"name": "Statistical Analysis Report",     "bullet": "Conducted hypothesis testing on survey data in Python, identifying 2 statistically significant trends."},
    "apis":              {"name": "REST API with FastAPI",           "bullet": "Designed and built a 10-endpoint REST API with input validation and error handling using FastAPI."},
    "linux":             {"name": "Linux Server Setup",              "bullet": "Configured a Linux VPS with Nginx, SSL, and automated backups for a personal project."},
    "ci/cd":             {"name": "GitHub Actions Pipeline",         "bullet": "Set up a CI/CD pipeline with automated unit tests and staging deployment using GitHub Actions."},
    "kubernetes":        {"name": "K8s Local Cluster",               "bullet": "Deployed a 3-service app on a local Minikube cluster with health checks and rolling updates."},
    "deep learning":     {"name": "CNN Image Classifier",            "bullet": "Built and trained a CNN in TensorFlow achieving 90%+ accuracy on a 5-class image dataset."},
    "data analysis":     {"name": "Exploratory Data Analysis",       "bullet": "Performed EDA on a 100k-row dataset in pandas, uncovering 4 actionable business insights."},
    "javascript":        {"name": "Interactive Web App",             "bullet": "Built an interactive browser app in vanilla JavaScript with real-time DOM updates and local storage."},
    "html":              {"name": "Responsive Landing Page",         "bullet": "Designed a mobile-first landing page in HTML/CSS with a 98 Google Lighthouse accessibility score."},
    "css":               {"name": "CSS Animation Showcase",          "bullet": "Created a CSS animation showcase demonstrating keyframes, transitions, and responsive grid layouts."},
    "aws":               {"name": "AWS S3 + Lambda Project",         "bullet": "Built a serverless image upload pipeline using AWS S3 and Lambda, processing 1,000+ files daily."},
    "numpy":             {"name": "Numerical Analysis Notebook",     "bullet": "Implemented matrix operations and numerical methods in NumPy, optimising runtime by 10x vs pure Python."},
    "pandas":            {"name": "Data Cleaning Pipeline",          "bullet": "Built a pandas data cleaning pipeline for messy CSV data, reducing preprocessing time by 70%."},
    "nlp":               {"name": "Text Classification App",         "bullet": "Trained an NLP text classifier using TF-IDF and logistic regression, achieving 87% accuracy."},
    "databases":         {"name": "Database Schema Design",          "bullet": "Designed a normalised relational database schema for a 5-entity e-commerce system using PostgreSQL."},
    "testing":           {"name": "Unit Test Suite",                 "bullet": "Wrote a 50-test unit test suite with pytest achieving 95% code coverage for a Python API."},
    "algorithms":        {"name": "Algorithm Implementations",       "bullet": "Implemented and benchmarked 10 classic algorithms in Python, documenting time/space complexity for each."},
    "git":               {"name": "Open Source Contribution",        "bullet": "Contributed 3 bug fixes to an open-source Python library via GitHub pull requests."},
    "typescript":        {"name": "TypeScript React App",            "bullet": "Refactored a JavaScript React app to TypeScript, eliminating 15 runtime type errors."},
    "nodejs":            {"name": "Node.js REST Service",            "bullet": "Built a Node.js REST service with Express handling 500 req/s in load testing."},
    "excel":             {"name": "Excel Reporting Dashboard",       "bullet": "Created an automated Excel dashboard with pivot tables and charts, used by a 20-person sales team."},
    "tableau":           {"name": "Interactive Tableau Dashboard",   "bullet": "Published an interactive Tableau dashboard visualising regional sales trends, viewed 500+ times."},
    "data visualization":{"name": "Interactive Data Visualisation",  "bullet": "Built interactive data visualisations with Plotly showing correlation patterns across 10 variables."},
    "monitoring":        {"name": "Prometheus + Grafana Setup",      "bullet": "Configured Prometheus and Grafana monitoring for a 3-service app, enabling real-time alerting."},
    "java":              {"name": "Java CLI Application",            "bullet": "Built a Java command-line tool for file processing, reducing manual data entry time by 60%."},
}


# ══════════════════════════════════════════════════════════════════════════════
# 5. ATS KEYWORDS
# ══════════════════════════════════════════════════════════════════════════════
ACTION_VERBS = [
    "built", "developed", "created", "designed", "implemented", "engineered",
    "deployed", "optimised", "optimized", "automated", "analysed", "analyzed",
    "architected", "led", "managed", "delivered", "improved", "reduced",
    "increased", "launched", "migrated", "integrated", "collaborated",
    "mentored", "refactored", "established", "maintained", "monitored",
]

SECTION_KEYWORDS = {
    "experience":  ["experience", "work experience", "employment", "professional experience"],
    "projects":    ["projects", "personal projects", "academic projects", "portfolio"],
    "education":   ["education", "academic background", "qualifications", "degree"],
    "skills":      ["skills", "technical skills", "core competencies", "technologies"],
    "summary":     ["summary", "objective", "profile", "about me", "professional summary"],
}

MEASURABLE_WORDS = [
    "%", "percent", "users", "clients", "$", "revenue", "reduced", "increased",
    "improved", "saved", "hours", "days", "team", "deployed", "million",
]

BULLET_EXAMPLES = [
    {
        "before": "Worked on a machine learning project",
        "after":  "Built a sentiment analysis model in Python achieving 88% accuracy on 50k reviews, deployed as a REST API.",
    },
    {
        "before": "Did data analysis tasks",
        "after":  "Analysed 1M+ row dataset using pandas and SQL, delivering weekly insights that reduced churn by 15%.",
    },
    {
        "before": "Helped with website development",
        "after":  "Developed 5 responsive React components adopted across the product, reducing UI build time by 30%.",
    },
    {
        "before": "Worked on backend systems",
        "after":  "Engineered a FastAPI microservice handling 2,000 req/s, integrated with PostgreSQL and Redis caching.",
    },
    {
        "before": "Used Docker for deployment",
        "after":  "Containerised 3 services with Docker Compose, cutting environment setup from 2 hours to under 5 minutes.",
    },
]


# ══════════════════════════════════════════════════════════════════════════════
# 6. SCORING WEIGHTS
# ══════════════════════════════════════════════════════════════════════════════
WEIGHT_CORE      = 20
WEIGHT_SECONDARY = 10
WEIGHT_SOFT      = 5


# ══════════════════════════════════════════════════════════════════════════════
# 7. HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())

def apply_synonyms(text: str) -> str:
    for phrase, canonical in SYNONYMS.items():
        text = text.replace(phrase, canonical)
    return text

def extract_text(pdf_bytes: bytes) -> str:
    raw = ""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                raw += t + " "
    return apply_synonyms(normalize(raw))

def skill_present(skill: str, resume: str) -> bool:
    skill = normalize(skill)
    if skill in resume:
        return True
    words = skill.split()
    return all(w in resume for w in words) if len(words) > 1 else False

def calc_weighted_score(resume: str, role_key: str) -> dict:
    role      = ROLES[role_key]
    max_score = (
        len(role["core"])      * WEIGHT_CORE +
        len(role["secondary"]) * WEIGHT_SECONDARY +
        len(role["soft"])      * WEIGHT_SOFT
    )
    found_core      = [s for s in role["core"]      if skill_present(s, resume)]
    found_secondary = [s for s in role["secondary"] if skill_present(s, resume)]
    found_soft      = [s for s in role["soft"]      if skill_present(s, resume)]
    missing_core    = [s for s in role["core"]      if not skill_present(s, resume)]
    missing_secondary = [s for s in role["secondary"] if not skill_present(s, resume)]
    missing_soft    = [s for s in role["soft"]      if not skill_present(s, resume)]
    earned = (
        len(found_core) * WEIGHT_CORE +
        len(found_secondary) * WEIGHT_SECONDARY +
        len(found_soft) * WEIGHT_SOFT
    )
    pct = min(round(earned / max_score * 100) if max_score else 0, 100)
    return {
        "pct": pct,
        "found_core": found_core, "found_secondary": found_secondary, "found_soft": found_soft,
        "missing_core": missing_core, "missing_secondary": missing_secondary, "missing_soft": missing_soft,
        "all_found":   found_core + found_secondary + found_soft,
        "all_missing": missing_core + missing_secondary + missing_soft,
    }

def fit_label(pct: int) -> str:
    if pct >= 70: return "Good Fit"
    if pct >= 40: return "Moderate Fit"
    return "Low Fit"

def confidence_label(pct: int) -> str:
    if pct >= 70: return "High-Confidence Fit"
    if pct >= 50: return "Emerging Fit"
    return "Low-Confidence — Proceed with Caution"

def confidence_class(pct: int) -> str:
    if pct >= 70: return "high"
    if pct >= 50: return "emerging"
    return "low"


# ── ATS Score ────────────────────────────────────────────────────────────────
def calc_ats_score(resume_text: str, role_key: str, found_core: list) -> dict:
    role  = ROLES[role_key]
    score = 0

    # 3 pts: core skills
    core_ratio = len(found_core) / len(role["core"]) if role["core"] else 0
    core_pts   = round(core_ratio * 3)
    score += core_pts

    # 3 pts: sections
    sections_found = [s for s, kws in SECTION_KEYWORDS.items() if any(kw in resume_text for kw in kws)]
    section_pts    = min(len(sections_found), 3)
    score += section_pts

    # 2 pts: action verbs
    verbs_found = [v for v in ACTION_VERBS if v in resume_text]
    verb_pts    = 2 if len(verbs_found) >= 4 else (1 if verbs_found else 0)
    score += verb_pts

    # 2 pts: readability
    word_count      = len(resume_text.split())
    has_metrics     = any(m in resume_text for m in MEASURABLE_WORDS)
    readability_pts = (1 if 200 <= word_count <= 1200 else 0) + (1 if has_metrics else 0)
    score += readability_pts

    # Tips
    tips = []
    if core_pts < 3:
        missing = [s for s in role["core"] if s not in found_core]
        tips.append(f"Add missing core skills to your Skills section: <b>{', '.join(missing[:3])}</b>.")
    if "projects" not in sections_found:
        tips.append("Add a <b>Projects</b> section — highly scanned by ATS and recruiters.")
    if verb_pts < 2:
        tips.append("Start bullet points with strong action verbs like <b>Built, Developed, Engineered</b>.")
    if not has_metrics:
        tips.append("Add measurable achievements — numbers, percentages, or user counts make bullets 40% more impactful.")
    if word_count < 200:
        tips.append("Your resume seems very short. Expand with project details and responsibilities.")
    if word_count > 1200:
        tips.append("Resume may be too long for ATS. Aim for 300–600 words for early-career roles.")
    if "summary" not in sections_found:
        tips.append("Add a 2–3 line <b>Professional Summary</b> at the top tailored to your target role.")

    tips = (tips or ["Great structure! Focus on quantifying achievements for maximum ATS impact."])[:3]

    return {
        "score": score,
        "max":   10,
        "breakdown": {
            "core_skills":  {"pts": core_pts,       "max": 3, "note": f"{len(found_core)}/{len(role['core'])} core skills found"},
            "sections":     {"pts": section_pts,    "max": 3, "note": f"Sections detected: {', '.join(sections_found) if sections_found else 'none'}"},
            "action_verbs": {"pts": verb_pts,        "max": 2, "note": f"{len(verbs_found)} action verbs found (e.g. {', '.join(verbs_found[:3]) if verbs_found else 'none'})"},
            "readability":  {"pts": readability_pts, "max": 2, "note": f"Word count: {word_count}. Metrics: {'found ✓' if has_metrics else 'not detected'}"},
        },
        "tips": tips,
    }


# ── Why This Role Fits You ───────────────────────────────────────────────────
def generate_reasoning(role: str, pct: int, found_core: list, missing_core: list,
                        found_secondary: list, missing_secondary: list) -> str:
    role_data   = ROLES[role]
    market_fact = role_data.get("market_fact", "")
    total_core  = len(role_data["core"])
    n_found     = len(found_core)
    n_missing   = len(missing_core)
    parts       = []

    if pct >= 70:
        parts.append(
            f"You match well for <b>{role}</b> because you have <b>{n_found} of {total_core} core skills</b> "
            f"({', '.join(found_core[:3])}{'…' if len(found_core) > 3 else ''}) and only "
            f"<b>{n_missing} core gap{'s' if n_missing != 1 else ''}</b> remaining."
        )
    elif pct >= 50:
        parts.append(
            f"You have a solid foundation for <b>{role}</b> with <b>{n_found} core skill{'s' if n_found != 1 else ''}</b> already present. "
            f"Closing the gap on <b>{', '.join(missing_core[:2]) if missing_core else 'a few skills'}</b> would make you competitive."
        )
    elif pct >= 30:
        parts.append(
            f"Your profile shows early alignment with <b>{role}</b>. "
            f"You'll need to build <b>{', '.join(missing_core[:2]) if missing_core else 'core skills'}</b> before applying confidently."
        )
    else:
        parts.append(
            f"<b>{role}</b> requires significant skills not yet demonstrated. "
            f"Consider a more accessible role while building toward this one."
        )

    if market_fact:
        parts.append(market_fact)

    if found_secondary:
        parts.append(
            f"Your secondary skills — <b>{', '.join(found_secondary[:3])}</b> — are a bonus "
            f"that many candidates at your level don't have."
        )

    first_step = role_data.get("first_step", "")
    if first_step and pct < 70:
        parts.append(f"<b>Recommended first step:</b> {first_step}.")

    return " ".join(parts)


# ── AI Insight ────────────────────────────────────────────────────────────────
def generate_insight(role: str, pct: int, found: list, missing: list, best_alt) -> str:
    parts = []
    if pct >= 70:
        parts.append(
            f"Your profile is a <b>strong match</b> for <b>{role}</b>. "
            f"The presence of {', '.join(found[:3]) if found else 'key skills'} reflects solid role readiness."
        )
    elif pct >= 40:
        parts.append(
            f"Your profile shows <b>moderate alignment</b> with <b>{role}</b>. "
            f"A good foundation exists but targeted upskilling is needed before applying confidently."
        )
    else:
        parts.append(
            f"Your profile has <b>limited overlap</b> with <b>{role}</b>. "
            f"Significant skill-building is recommended before pursuing this path."
        )

    has_code  = any(s in found for s in ["python","java","javascript","html","nodejs"])
    has_data  = any(s in found for s in ["sql","data analysis","statistics","excel","pandas"])
    has_ml    = any(s in found for s in ["machine learning","deep learning","nlp","numpy"])
    has_soft  = any(s in found for s in ["communication","teamwork","problem solving"])
    has_infra = any(s in found for s in ["docker","linux","ci/cd","kubernetes","aws"])

    if has_code:  parts.append("Programming fundamentals present — a transferable asset across tech roles.")
    if has_data and not has_ml: parts.append("Data handling skills detected — strong base for analytics positions.")
    if has_ml:    parts.append("ML and AI skills evident — significant advantage in data-science tracks.")
    if has_infra: parts.append("Infrastructure exposure adds versatility for cloud and backend environments.")
    if has_soft:  parts.append("Soft skills noted — universally valued by hiring teams.")
    if missing:   parts.append(f"Priority gaps: <b>{', '.join(missing[:3])}</b>.")
    if best_alt and best_alt["pct"] > pct:
        parts.append(
            f"<b>{best_alt['role']}</b> ({best_alt['pct']}% match) may be a more attainable near-term target."
        )
    return " ".join(parts)


# ── Project-Based Roadmap ─────────────────────────────────────────────────────
def build_project_roadmap(role: str, missing_core: list, missing_secondary: list) -> list:
    role_projects = PROJECTS.get(role, [])
    steps = []
    for level in ["Easy", "Medium", "Hard"]:
        proj = next((p for p in role_projects if p["difficulty"] == level), None)
        if proj:
            steps.append({
                "step":          len(steps) + 1,
                "type":          "project",
                "name":          proj["name"],
                "skill":         ", ".join(proj["skills"][:2]),
                "difficulty":    proj["difficulty"],
                "time":          proj["time"],
                "description":   proj["description"],
                "resume_bullet": proj["resume_bullet"],
                "link":          f"https://github.com/search?q={proj['name'].replace(' ', '+')}",
            })
    # Fill with skill-gap projects if needed
    if len(steps) < 3:
        for skill in (missing_core + missing_secondary):
            sp = SKILL_PROJECTS.get(skill)
            if sp and len(steps) < 3:
                steps.append({
                    "step":          len(steps) + 1,
                    "type":          "skill-gap",
                    "name":          sp["name"],
                    "skill":         skill,
                    "difficulty":    "Medium",
                    "time":          "1–2 weeks",
                    "description":   f"Build this to demonstrate {skill} on your resume.",
                    "resume_bullet": sp["bullet"],
                    "link":          f"https://github.com/search?q={sp['name'].replace(' ', '+')}",
                })
    return steps[:3]


# ── Simple course roadmap (used by /explore) ─────────────────────────────────
def build_roadmap(role: str, missing_core: list, missing_secondary: list) -> list:
    steps = []
    for i, skill in enumerate(( missing_core + missing_secondary)[:5], 1):
        course = COURSES.get(skill)
        steps.append({
            "step":     i,
            "skill":    skill,
            "title":    f"Learn {skill.title()}",
            "resource": course["title"] if course else f"Search '{skill}' on Coursera / YouTube",
            "link":     course["link"]  if course else f"https://www.google.com/search?q=learn+{skill.replace(' ','+')}",
        })
    if not steps:
        steps.append({"step": 1, "skill": "", "title": "Build a Portfolio Project",
                      "resource": "Apply your skills in a real project on GitHub", "link": "https://github.com/"})
    return steps


# ── Skill-gap project suggestions ────────────────────────────────────────────
def build_skill_gap_projects(missing_core: list, missing_secondary: list) -> list:
    result = []
    for skill in (missing_core + missing_secondary)[:4]:
        sp = SKILL_PROJECTS.get(skill)
        if sp:
            result.append({
                "skill":         skill,
                "project_name":  sp.get("name", f"Build a {skill} project"),
                "resume_bullet": sp["bullet"],
            })
    return result


# ══════════════════════════════════════════════════════════════════════════════
# 8. API ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/roles")
def get_roles():
    return {
        role: {
            "icon":        data["icon"],
            "description": data["description"],
            "difficulty":  data["difficulty"],
            "first_step":  data["first_step"],
        }
        for role, data in ROLES.items()
    }


@app.post("/analyze")
async def analyze(file: UploadFile = File(...), role: str = Form(...)):
    pdf_bytes   = await file.read()
    resume_text = extract_text(pdf_bytes)

    primary    = calc_weighted_score(resume_text, role)
    pct        = primary["pct"]
    all_scores = {r: calc_weighted_score(resume_text, r)["pct"] for r in ROLES}

    alternatives = sorted(
        [{
            "role":        r,
            "icon":        ROLES[r]["icon"],
            "description": ROLES[r]["description"],
            "pct":         all_scores[r],
            "fit":         fit_label(all_scores[r]),
            "difficulty":  ROLES[r]["difficulty"],
            "first_step":  ROLES[r]["first_step"],
        } for r in ROLES if r != role and all_scores[r] >= 50],
        key=lambda x: x["pct"], reverse=True,
    )
    best_alt = alternatives[0] if alternatives else None

    all_missing   = primary["missing_core"] + primary["missing_secondary"] + primary["missing_soft"]
    skill_courses = {
        s: COURSES.get(s, {"title": f"Search '{s}' on Coursera",
                            "link":  f"https://www.google.com/search?q=learn+{s}"})
        for s in all_missing
    }

    return {
        "chosen_role":      role,
        "role_icon":        ROLES[role]["icon"],
        "role_description": ROLES[role]["description"],
        "role_difficulty":  ROLES[role]["difficulty"],
        "match_percent":    pct,
        "fit_status":       fit_label(pct),
        "confidence_label": confidence_label(pct),
        "confidence_class": confidence_class(pct),
        "found_core":       primary["found_core"],
        "found_secondary":  primary["found_secondary"],
        "found_soft":       primary["found_soft"],
        "missing_core":     primary["missing_core"],
        "missing_secondary":primary["missing_secondary"],
        "missing_soft":     primary["missing_soft"],
        "skill_courses":    skill_courses,
        "insight":          generate_insight(role, pct, primary["all_found"], primary["all_missing"], best_alt),
        "reasoning":        generate_reasoning(role, pct, primary["found_core"], primary["missing_core"],
                                               primary["found_secondary"], primary["missing_secondary"]),
        "all_scores":       all_scores,
        "alternatives":     alternatives,
        "show_alternatives":len(alternatives) > 0,
        "ats":              calc_ats_score(resume_text, role, primary["found_core"]),
        "bullet_examples":  BULLET_EXAMPLES,
        "project_roadmap":  build_project_roadmap(role, primary["missing_core"], primary["missing_secondary"]),
        "gap_projects":     build_skill_gap_projects(primary["missing_core"], primary["missing_secondary"]),
        "role_projects":    PROJECTS.get(role, []),
    }


@app.post("/explore")
async def explore(file: UploadFile = File(...), role: str = Form(...)):
    pdf_bytes   = await file.read()
    resume_text = extract_text(pdf_bytes)
    result      = calc_weighted_score(resume_text, role)
    pct         = result["pct"]
    all_missing = result["missing_core"] + result["missing_secondary"] + result["missing_soft"]
    return {
        "role":             role,
        "icon":             ROLES[role]["icon"],
        "description":      ROLES[role]["description"],
        "difficulty":       ROLES[role]["difficulty"],
        "first_step":       ROLES[role]["first_step"],
        "match_percent":    pct,
        "fit_status":       fit_label(pct),
        "confidence_label": confidence_label(pct),
        "found_core":       result["found_core"],
        "found_secondary":  result["found_secondary"],
        "found_soft":       result["found_soft"],
        "missing_core":     result["missing_core"],
        "missing_secondary":result["missing_secondary"],
        "missing_soft":     result["missing_soft"],
        "skill_courses":    {s: COURSES.get(s, {"title": f"Search '{s}'", "link": "#"}) for s in all_missing},
        "roadmap":          build_roadmap(role, result["missing_core"], result["missing_secondary"]),
        "gap_projects":     build_skill_gap_projects(result["missing_core"], result["missing_secondary"]),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 9. SERVE FRONTEND
# ══════════════════════════════════════════════════════════════════════════════
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")
