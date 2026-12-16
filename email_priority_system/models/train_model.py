"""Train / retrain the classifier. Run from project root:  python -m models.train_model"""
import os, json, datetime, joblib, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from models.preprocessing import clean
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "..", "dataset", "emails.csv")
OUT = os.path.join(BASE, "saved_model")
LABELS = ["Urgent", "Important", "Normal"]

def train(extra_rows=None):
    """extra_rows: list of (subject, body, label) from user feedback; added to the TRAIN split only."""
    df = pd.read_csv(DATA).fillna("")
    X = (df.subject + " " + df.body).tolist(); y = df.priority.tolist()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    extra_rows = extra_rows or []
    for s, b, l in extra_rows:
        Xtr.append(f"{s} {b}"); ytr.append(l)
    # Logistic Regression: strong baseline for sparse TF-IDF text, gives calibrated probabilities (confidence)
    pipe = Pipeline([("tfidf", TfidfVectorizer(preprocessor=clean, ngram_range=(1, 2), sublinear_tf=True)),
                     ("clf", LogisticRegression(max_iter=1000))])
    pipe.fit(Xtr, ytr)
    pred = pipe.predict(Xte)
    m = {"version": "v" + datetime.datetime.now().strftime("%Y%m%d%H%M%S"),
         "trained_at": datetime.datetime.now().isoformat(timespec="seconds"),
         "algorithm": "TF-IDF + Logistic Regression", "n_train": len(Xtr), "n_test": len(Xte),
         "feedback_used": len(extra_rows), "accuracy": round(accuracy_score(yte, pred), 4),
         "report": classification_report(yte, pred, labels=LABELS, output_dict=True, zero_division=0),
         "labels": LABELS, "confusion": confusion_matrix(yte, pred, labels=LABELS).tolist()}
    os.makedirs(OUT, exist_ok=True)
    joblib.dump(pipe, os.path.join(OUT, "model.joblib"))
    json.dump(m, open(os.path.join(OUT, "metrics.json"), "w"), indent=2)
    return m

if __name__ == "__main__":
    m = train()
    print("Accuracy on held-out test set:", m["accuracy"])
    print(json.dumps({k: {x: round(v, 3) for x, v in m["report"][k].items()} for k in LABELS}, indent=1))
