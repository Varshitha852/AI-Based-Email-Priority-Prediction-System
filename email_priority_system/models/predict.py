import os, json, joblib
from models import train_model
_pipe = None
MP = os.path.join(train_model.OUT, "model.joblib")
def load(force=False):
    global _pipe
    if force or _pipe is None:
        if not os.path.exists(MP):
            train_model.train()
        _pipe = joblib.load(MP)
    return _pipe
def metrics():
    p = os.path.join(train_model.OUT, "metrics.json")
    if not os.path.exists(p): train_model.train()
    return json.load(open(p))
def version(): return metrics()["version"]
def predict(subject, body):
    p = load(); text = f"{subject} {body}"
    proba = p.predict_proba([text])[0]; i = int(proba.argmax())
    tf, clf = p.named_steps["tfidf"], p.named_steps["clf"]
    contrib = tf.transform([text]).toarray()[0] * clf.coef_[i]     # which words pushed toward this class
    names = tf.get_feature_names_out()
    kws = [names[j] for j in contrib.argsort()[::-1][:5] if contrib[j] > 0]
    return {"label": str(p.classes_[i]), "confidence": round(float(proba[i]) * 100, 1), "keywords": kws}
