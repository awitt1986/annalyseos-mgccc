"""Smart Router: picks a module from the user's message.

Skills from IST 2563 Module 13 (text classification): TF-IDF features + logistic regression,
measured with cross-validation.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

ROUTER_EXAMPLES = [
    # Continuum
    ("I missed two weeks of class and I'm behind", "Continuum"),
    ("I was in the hospital and fell behind on assignments", "Continuum"),
    ("help me make a catch up plan for overdue work", "Continuum"),
    ("I have five late assignments where do I start", "Continuum"),
    ("I feel overwhelmed with everything that's past due", "Continuum"),
    ("how do I get back on track this semester", "Continuum"),
    ("I got behind because of work and family", "Continuum"),
    ("which overdue assignment should I do first", "Continuum"),
    ("I'm behind in every class after being sick", "Continuum"),
    ("can you help me prioritize my missing work", "Continuum"),
    ("I came back after time off and don't know where I left off", "Continuum"),
    ("make me a schedule to catch up before finals", "Continuum"),
    # Waypoint
    ("what classes should I take next semester", "Waypoint"),
    ("how does this degree lead to a cybersecurity job", "Waypoint"),
    ("which certifications should I get with my degree", "Waypoint"),
    ("can I transfer to a university after my associate degree", "Waypoint"),
    ("what career can I get with data and AI skills", "Waypoint"),
    ("what skills does the machine learning course teach", "Waypoint"),
    ("what job can I get with SQL and SAS", "Waypoint"),
    ("how do my courses connect to cloud careers", "Waypoint"),
    ("what should I study to work in cybersecurity", "Waypoint"),
    ("is an associate degree enough for a data job", "Waypoint"),
    ("what is the path from community college to a bachelor's degree", "Waypoint"),
    ("which program courses build AI skills", "Waypoint"),
    # Keystone
    ("what projects has Annalyse built", "Keystone"),
    ("tell me about her portfolio", "Keystone"),
    ("what certifications does she have", "Keystone"),
    ("describe her machine learning experience", "Keystone"),
    ("what did she build in the MAIN labs", "Keystone"),
    ("show me her resume highlights", "Keystone"),
    ("what has she built with LangChain", "Keystone"),
    ("what tools and languages does Annalyse know", "Keystone"),
    ("list her credentials and badges", "Keystone"),
    ("what is AnnalyseOS and who built it", "Keystone"),
    ("tell me about her cybersecurity projects", "Keystone"),
    ("what coursework has she completed", "Keystone"),
    # Relay
    ("write an email to my instructor", "Relay"),
    ("turn these notes into a message for my professor", "Relay"),
    ("draft a status update for my supervisor", "Relay"),
    ("help me ask for an extension politely", "Relay"),
    ("write a thank you note to my advisor", "Relay"),
    ("summarize what I finished in an email", "Relay"),
    ("email my teacher about a late lab", "Relay"),
    ("rewrite this message so it sounds professional", "Relay"),
    ("help me reply to my instructor's email", "Relay"),
    ("write a message asking my professor to reopen a quiz", "Relay"),
    ("draft an email to my advisor about registration", "Relay"),
    ("make my notes into a clear update for my boss", "Relay"),
    # ThreadLine
    ("debate me on this topic", "ThreadLine"),
    ("prove me wrong", "ThreadLine"),
    ("argue the other side", "ThreadLine"),
    ("I think AI should be allowed on homework, disagree with me", "ThreadLine"),
    ("challenge my opinion", "ThreadLine"),
    ("give me counterarguments to my position", "ThreadLine"),
    ("convince me I'm wrong", "ThreadLine"),
    ("take the opposing view on online classes", "ThreadLine"),
    ("I believe remote work is better, argue against it", "ThreadLine"),
    ("play devil's advocate", "ThreadLine"),
    ("disagree with me and make strong arguments", "ThreadLine"),
    ("let's have a debate about social media", "ThreadLine"),
]

LOW_CONFIDENCE = 0.30   # below this, fall back to Continuum (the safest general module)


def _pipeline():
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                         LogisticRegression(max_iter=1000, C=5))


def train_router(examples=ROUTER_EXAMPLES):
    texts, labels = zip(*examples)
    return _pipeline().fit(texts, labels)


def cross_validate(examples=ROUTER_EXAMPLES, folds=5) -> float:
    texts, labels = zip(*examples)
    return float(cross_val_score(_pipeline(), texts, labels, cv=folds).mean())


def route(router, message: str):
    """Return (module, confidence). Low-confidence messages fall back to Continuum."""
    probs = router.predict_proba([message])[0]
    best = int(probs.argmax())
    module, conf = str(router.classes_[best]), float(probs[best])
    if conf < LOW_CONFIDENCE:
        return "Continuum", conf
    return module, conf
