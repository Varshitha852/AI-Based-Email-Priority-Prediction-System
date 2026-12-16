# AI-Based Email Priority Prediction System
Student: M. Varshitha (Regd. No: 2571F00128)

## Run it (beginner steps)
1. Install Python 3.10+ from python.org (tick "Add Python to PATH" on Windows).
2. Unzip this folder. Open a terminal INSIDE it (Windows: open the folder, type `cmd` in the address bar, Enter).
3. Create a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install libraries: `pip install -r requirements.txt`
5. Create the dataset and train the model: `python dataset/make_dataset.py` then `python -m models.train_model`
6. Start the app: `python app.py`
7. Open http://127.0.0.1:5000 in your browser -> Register -> Login -> "Load 6 sample emails".
8. Stop the server with Ctrl+C. Run tests: `python -m pytest tests`

## Using MySQL (optional)
The app uses SQLite by default (no setup). To use MySQL: install MySQL, run `database/schema.sql` in MySQL Workbench,
then set the connection before step 6:
- Windows: `set DATABASE_URL=mysql+pymysql://root:YOURPASSWORD@localhost/email_priority_db`
- Mac/Linux: `export DATABASE_URL=mysql+pymysql://root:YOURPASSWORD@localhost/email_priority_db`

## Architecture
Email form -> Flask (app.py) -> preprocessing (models/preprocessing.py) -> TF-IDF + Logistic Regression (models/train_model.py, predict.py)
-> priority saved in database (database/models.py) -> dashboard/inbox -> user correction (user_feedback table) -> manual retraining (Reports page).

## Viva notes
- Why Logistic Regression: fast, works well on sparse TF-IDF text, gives probabilities (confidence) and interpretable word weights (keywords shown).
- Preprocessing: lowercase, remove URLs/punctuation/numbers, tokenize, stop-word removal, light stemming, TF-IDF (1-2 word n-grams).
- Evaluation: 80/20 stratified split, random_state=42; accuracy, precision, recall, F1, confusion matrix come from real test results (Reports page).
- HONEST LIMITATION: the dataset is synthetic (600 template-based emails), so test accuracy is very high (~100%). This does NOT predict real-world accuracy; say so in your viva. Replace dataset/emails.csv with real labelled emails and retrain to improve realism.
- Feedback: corrections are saved and only change the model when you click "Retrain" (no automatic learning).
- Gmail integration is not implemented; emails are entered via the form.
- Screenshots: capture Login, Dashboard, Inbox, Email detail, Reports pages for your report.
