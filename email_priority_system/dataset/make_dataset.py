"""Generates a reproducible DEMO dataset (dataset/emails.csv). Run: python dataset/make_dataset.py"""
import random, csv, os
random.seed(42)
D = {
"Urgent": dict(
 subj=["URGENT: {x} needs immediate action", "Action required today: {x}", "Critical: {x} - respond now", "Final notice: {x} deadline in hours", "ASAP: {x}"],
 x=["server outage", "payment failure", "account suspension", "security breach", "hall ticket issue", "project submission", "client escalation", "database crash", "fee payment", "visa document"],
 body=["Please respond immediately. This must be resolved within the next two hours.", "Failure to act today will result in serious consequences.", "This is an emergency and needs your attention right now.", "The deadline expires today, confirm at once or access will be blocked.", "Immediate action is required to avoid loss of data and service."]),
"Important": dict(
 subj=["Reminder: {x} due this week", "Please review {x}", "Meeting scheduled: {x}", "Approval needed for {x}", "Feedback requested on {x}"],
 x=["project report", "internship application", "team meeting agenda", "budget proposal", "assignment submission", "interview schedule", "course registration", "performance review", "lab record", "placement drive"],
 body=["Kindly review the attached document and reply by the end of this week.", "Your input is needed before the meeting next Monday.", "Please confirm your availability and share your feedback soon.", "This is an important update, please plan your work accordingly.", "We request your approval so that the process can move forward next week."]),
"Normal": dict(
 subj=["Newsletter: {x}", "Weekly digest: {x}", "FYI: {x}", "Thanks for joining {x}", "Update: {x}"],
 x=["campus events", "new blog posts", "product offers", "holiday greetings", "community news", "photo gallery", "reading list", "club activities", "lunch menu", "app release notes"],
 body=["Here is your weekly summary of news and updates, no action needed.", "Just sharing some information for your reference whenever you are free.", "Thank you for being part of our community, enjoy the latest stories.", "Check out the latest offers and articles at your convenience.", "Sharing a few photos and highlights from the recent event."]),
}
names = ["Anita", "Ravi", "Priya", "Kiran", "Sneha", "Arjun", "Meena", "Suresh"]
rows = set()
for label, d in D.items():
    while sum(1 for r in rows if r[3] == label) < 200:
        s = random.choice(d["subj"]).format(x=random.choice(d["x"]))
        b = random.choice(d["body"]) + " " + random.choice(d["body"])
        if random.random() < 0.08:  # label noise/overlap: borrow a sentence from another class
            b += " " + random.choice(D[random.choice([k for k in D if k != label])]["body"])
        rows.add((names[random.randrange(8)] , s, b, label))
os.makedirs(os.path.dirname(__file__) or ".", exist_ok=True)
with open(os.path.join(os.path.dirname(__file__) or ".", "emails.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["sender", "subject", "body", "priority"]); w.writerows(sorted(rows))
print("Dataset written:", len(rows), "rows")
