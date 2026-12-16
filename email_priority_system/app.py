import functools, secrets
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_
from config import Config
from database.models import db, User, Email, Prediction, Feedback, ModelVersion
from models import predict as ml, train_model

PRIORITIES = ["Urgent", "Important", "Normal"]
SAMPLES = [
 ("boss@company.com", "URGENT: server outage needs immediate action", "Production server is down. Please respond immediately, this must be fixed within two hours."),
 ("hr@college.edu", "Final notice: fee payment deadline in hours", "Failure to act today will result in your hall ticket being blocked. Confirm at once."),
 ("prof@college.edu", "Please review project report", "Kindly review the attached document and reply by the end of this week."),
 ("team@startup.io", "Meeting scheduled: team meeting agenda", "Your input is needed before the meeting next Monday. Please confirm your availability."),
 ("news@digest.com", "Weekly digest: campus events", "Here is your weekly summary of news and updates, no action needed."),
 ("club@college.edu", "FYI: photo gallery", "Sharing a few photos and highlights from the recent event."),
]

def create_app(config=None):
    app = Flask(__name__); app.config.from_object(Config)
    if config: app.config.update(config)
    db.init_app(app)
    with app.app_context(): db.create_all()

    def login_required(f):
        @functools.wraps(f)
        def w(*a, **k):
            if not session.get("user_id"):
                flash("Please log in first.", "warning"); return redirect(url_for("login"))
            return f(*a, **k)
        return w

    @app.before_request
    def csrf_check():
        if request.method == "POST" and not app.config.get("TESTING"):
            if not request.form.get("csrf_token") or request.form.get("csrf_token") != session.get("csrf"): abort(400)

    @app.context_processor
    def inject():
        session.setdefault("csrf", secrets.token_hex(16))
        return {"csrf_token": session["csrf"], "PRIORITIES": PRIORITIES}

    def add_email(sender, subject, body, received=None):
        e = Email(user_id=session["user_id"], sender=sender, subject=subject, body=body, received_at=received or datetime.utcnow())
        db.session.add(e); db.session.flush()
        r = ml.predict(subject, body)
        db.session.add(Prediction(email_id=e.id, label=r["label"], confidence=r["confidence"], keywords=", ".join(r["keywords"]), model_version=ml.version()))
        db.session.commit(); return e

    def my_emails(): return Email.query.filter_by(user_id=session["user_id"]).order_by(Email.received_at.desc())
    def counts(emails):
        c = {p: 0 for p in PRIORITIES}
        for e in emails: c[e.priority] += 1
        return c

    @app.route("/")
    def index(): return redirect(url_for("dashboard" if session.get("user_id") else "login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            u, em, pw = request.form.get("username", "").strip(), request.form.get("email", "").strip().lower(), request.form.get("password", "")
            if len(u) < 3 or "@" not in em or len(pw) < 6: flash("Username 3+ chars, valid email, password 6+ chars required.", "danger")
            elif User.query.filter(or_(User.username == u, User.email == em)).first(): flash("Username or email already exists.", "danger")
            else:
                db.session.add(User(username=u, email=em, password_hash=generate_password_hash(pw))); db.session.commit()
                flash("Registered! Please log in.", "success"); return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            u = User.query.filter_by(username=request.form.get("username", "").strip()).first()
            if u and check_password_hash(u.password_hash, request.form.get("password", "")):
                session.clear(); session["user_id"] = u.id; session["username"] = u.username
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout(): session.clear(); return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        emails = my_emails().all()
        return render_template("dashboard.html", emails=emails[:8], c=counts(emails), total=len(emails))

    @app.route("/inbox")
    @login_required
    def inbox():
        pr, q, sort = request.args.get("priority", ""), request.args.get("q", "").strip(), request.args.get("sort", "desc")
        query = Email.query.filter_by(user_id=session["user_id"])
        if q:
            like = f"%{q}%"; query = query.filter(or_(Email.subject.ilike(like), Email.body.ilike(like), Email.sender.ilike(like)))
        query = query.order_by(Email.received_at.asc() if sort == "asc" else Email.received_at.desc())
        emails = [e for e in query.all() if pr not in PRIORITIES or e.priority == pr]
        return render_template("inbox.html", emails=emails, pr=pr, q=q, sort=sort)

    @app.route("/emails/add", methods=["GET", "POST"])
    @login_required
    def add():
        if request.method == "POST":
            s, sub, b = request.form.get("sender", "").strip(), request.form.get("subject", "").strip(), request.form.get("body", "").strip()
            if not (s and sub and b): flash("Sender, subject and body are required.", "danger")
            else:
                try: rec = datetime.fromisoformat(request.form.get("received")) if request.form.get("received") else None
                except ValueError: rec = None
                e = add_email(s, sub, b, rec); flash(f"Predicted: {e.priority} ({e.prediction.confidence}% confidence)", "success")
                return redirect(url_for("detail", eid=e.id))
        return render_template("add.html", now=datetime.now().strftime("%Y-%m-%dT%H:%M"))

    @app.route("/emails/samples", methods=["POST"])
    @login_required
    def samples():
        for s in SAMPLES: add_email(*s)
        flash("Sample emails added and classified by the model.", "success"); return redirect(url_for("inbox"))

    def get_email(eid):
        e = db.session.get(Email, eid)
        if not e or e.user_id != session["user_id"]: abort(404)
        return e

    @app.route("/emails/<int:eid>")
    @login_required
    def detail(eid): return render_template("detail.html", e=get_email(eid))

    @app.route("/emails/<int:eid>/feedback", methods=["POST"])
    @login_required
    def feedback(eid):
        e = get_email(eid); new = request.form.get("label")
        if new not in PRIORITIES: abort(400)
        if new != e.priority:
            db.session.add(Feedback(email_id=e.id, user_id=session["user_id"], original_label=e.prediction.label, corrected_label=new)); db.session.commit()
            flash(f"Correction saved: {new}. It is used when you retrain the model (Reports page).", "success")
        return redirect(url_for("detail", eid=eid))

    @app.route("/reports")
    @login_required
    def reports():
        emails = my_emails().all()
        pending = Feedback.query.filter_by(used_in_training=False).count()
        return render_template("reports.html", c=counts(emails), total=len(emails), m=ml.metrics(), pending=pending,
                               versions=ModelVersion.query.order_by(ModelVersion.id.desc()).limit(5).all())

    @app.route("/retrain", methods=["POST"])
    @login_required
    def retrain():
        fb = Feedback.query.filter_by(used_in_training=False).all()
        m = train_model.train([(f.email.subject, f.email.body, f.corrected_label) for f in fb]); ml.load(force=True)
        for f in fb: f.used_in_training = True
        db.session.add(ModelVersion(version=m["version"], accuracy=m["accuracy"], n_train=m["n_train"], feedback_used=len(fb)))
        db.session.commit(); flash(f"Model retrained with {len(fb)} corrections. New version {m['version']}.", "success")
        return redirect(url_for("reports"))
    return app

if __name__ == "__main__":
    create_app().run(debug=True)
