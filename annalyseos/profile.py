"""Builder profile and knowledge base (professional information only).

Keystone answers from these chunks through TF-IDF retrieval (see retrieval.py),
so each chunk is a short, self-contained fact.
"""

APP_NAME = "AnnalyseOS"
TAGLINE = "Continuity for MGCCC students: pick up where you left off."
BUILDER = "Annalyse Crane"
CREDIT = "Built by Annalyse Crane with Claude (Anthropic) as AI build partner"

KNOWLEDGE_CHUNKS = [
    # Identity and goals
    "Annalyse Crane is a student at Mississippi Gulf Coast Community College (MGCCC), Harrison County Campus.",
    "Annalyse studies AI & Data Technology (AAS) with a Cybersecurity minor and expects to graduate in May 2027.",
    "Annalyse plans to transfer to Mississippi University for Women (The W) to earn a bachelor's degree.",
    "Annalyse's career goal is cloud and cybersecurity work, supported by AI and data skills.",
    # Coursework
    "IST 2563 Intro to Machine Learning: scikit-learn notebooks on classification, regression, hyperparameter search, SVMs, clustering, PCA, anomaly detection, Q-learning tic-tac-toe, neural networks, a CNN clothing classifier, NLP text classification, and a tiny language model called the Excuse Machine.",
    "IST 2563 also included AWS Academy machine learning labs and the IBM Machine Learning with Python course on Coursera.",
    "IST 1513 SQL Programming: MySQL queries on the KimTay and StayWell databases plus Oracle labs.",
    "IST 1744 SAS Programming: SAS I and SAS II.",
    "Annalyse passed the SAS 9.4 Programming Fundamentals (A00-215) certification exam in November 2026.",
    "IST 2734 Data Visualization: Tableau dashboards and SAS Visual Analytics.",
    "CSC 1123 Computer Applications: Word, Excel, Access, PowerPoint and integrated Office projects.",
    "IST 2911 Supervised Work Experience with MAIN: AI lab notebooks including a LangChain chat app with Ollama and Gradio, NeMo Guardrails, an LLM Wiki, and a vector-database retrieval-augmented generation (RAG) lab comparing five vector databases.",
    # Credentials
    "Annalyse holds Microsoft AZ-900 Azure Fundamentals and AI-900 AI Fundamentals certifications.",
    "Annalyse earned the AWS Academy Graduate Machine Learning Foundations badge.",
    "Annalyse completed the IBM course Machine Learning with Python: Build Real-World ML Models on Coursera.",
    "Annalyse completed AI Cyber Defense Ops from Just Hacking Training.",
    "Annalyse is working on the Google Cybersecurity Professional Certificate through the WiCyS cohort.",
    # Projects
    "AnnalyseOS is Annalyse's continuity and workforce-support system: it carries context across time gaps, recognizes progress instead of punishing setbacks, and surfaces hidden workload and support gaps.",
    "The LLM PowerShell triage experiment asks whether a zero-shot language model can separate malicious from benign PowerShell command lines as well as a character n-gram logistic regression baseline.",
    "The security persona toolkit is a set of reusable prompts for threat hunting, incident response and detection engineering.",
    "The CodePath WEB101 Cyber Defense Meetup website was built with HTML, CSS and JavaScript, including form validation, scroll animations and an animated modal.",
]

KNOWLEDGE = "\n".join(f"- {c}" for c in KNOWLEDGE_CHUNKS)
