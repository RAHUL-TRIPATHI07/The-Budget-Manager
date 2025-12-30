from flask import Flask, render_template, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash


import requests
import json
from datetime import datetime

from dotenv import load_dotenv
import os
load_dotenv()   # loads .env into environment

FINVU_BASE = os.getenv("AGG_BASE_URL")               # base URL
FINVU_API_LOGIN_ID = os.getenv("AGG_API_LOGIN_ID")
FINVU_TRANSACTION_KEY = os.getenv("AGG_TRANSACTION_KEY")
FINVU_KEY = os.getenv("AGG_KEY")



from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# Sandbox credentials
FINVU_BASE_URL = "https://sandbox.finvu.in"
API_LOGIN_ID = "bizdev05"
TRANSACTION_KEY = "4kJd237rZu59qAZd"
KEY = "Simon"
REDIRECT_URI = "http://127.0.0.1:5000"  # Your redirect URL

@app.route('/callback')
def callback():
    # Get the code from query params
    code = request.args.get('code')
    if not code:
        return "Error: No code received from Finvu", 400

    # Exchange code for access token
    token_url = f"{FINVU_BASE_URL}/fip-api/oauth/token"
    payload = {
        "apiLogin": API_LOGIN_ID,
        "transactionKey": TRANSACTION_KEY,
        "key": KEY,
        "grantType": "authorization_code",
        "code": code,
        "redirectUri": REDIRECT_URI
    }

    try:
        response = requests.post(token_url, json=payload)
        response.raise_for_status()
        data = response.json()
        access_token = data.get("accessToken")
        refresh_token = data.get("refreshToken")
        return jsonify({
            "message": "Access token received successfully",
            "access_token": access_token,
            "refresh_token": refresh_token
        })
    except requests.exceptions.RequestException as e:
        return f"Error fetching access token: {e}", 500

if __name__ == "__main__":
    app.run(debug=True)

# Flask setup
app = Flask(__name__)
app.secret_key = "your_secret_key"   # required for sessions

# Database setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///budget.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ----------------------
# Database Models
# ----------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    provider_txn_id = db.Column(db.String(256), unique=True, nullable=True)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    note = db.Column(db.String(200))
    date = db.Column(db.DateTime, default=db.func.current_timestamp())

# ----------------------
# Routes
# ----------------------

@app.route('/')
def home():
    return render_template("home.html")   # make sure you have home.html in templates


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # check if user already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "User already exists! Try another username."

        # hash password before saving
        hashed_password = generate_password_hash(password)

        # create new user
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        # log in user automatically
        session['user_id'] = new_user.id

        # redirect to dashboard
        return redirect(url_for('dashboard'))
    return render_template("signup.html")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        else:
            return "Invalid Credentials!"
    return render_template("login.html")


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # fetch user details
    user = User.query.get(session['user_id'])
    return render_template("dashboard.html", user=user)


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))


@app.route('/add_transaction', methods=['GET', 'POST'])
def add_transaction():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        amount = float(request.form['amount'])
        category = request.form['category']
        note = request.form['note']

        new_txn = Transaction(
            user_id=session['user_id'],
            amount=amount,
            category=category,
            note=note
        )
        db.session.add(new_txn)
        db.session.commit()

        return redirect(url_for('transactions'))

    return render_template("add_transaction.html")


@app.route('/transactions')
def transactions():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    txns = Transaction.query.filter_by(user_id=session['user_id']).all()
    return render_template("transaction.html", txns=txns)



@app.route('/edit_transaction/<int:txn_id>', methods=['GET', 'POST'])
def edit_transaction(txn_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    txn = Transaction.query.get_or_404(txn_id)

    if txn.user_id != session['user_id']:
        return "Unauthorized!", 403

    if request.method == 'POST':
        txn.amount = float(request.form['amount'])
        txn.category = request.form['category']
        txn.note = request.form['note']
        db.session.commit()
        return redirect(url_for('transactions'))

    return render_template("edit_transaction.html", txn=txn)


@app.route('/delete_transaction/<int:txn_id>', methods=['GET', 'POST'])
def delete_transaction(txn_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    txn = Transaction.query.get_or_404(txn_id)

    if txn.user_id != session['user_id']:
        return "Unauthorized!", 403

    if request.method == 'POST':
        db.session.delete(txn)
        db.session.commit()
        return redirect(url_for('transactions'))

    return render_template("delete_transaction.html", txn=txn)

 
@app.route('/connect_bank', methods=['GET', 'POST'])
def connect_bank():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        # which AA handle (sandbox) to request consent for
        aa_handle = request.form.get('aa_handle') or "customer1@finvu"

        # Build the consent request payload (example fields; adapt per Finvu docs)
        payload = {
            "customer": {
                "id": aa_handle
            },
            "fiTypes": ["BANK"],   # FI type(s) you want (bank accounts)
            "consent": {
                "purpose": {
                    "code": "ACCT_HIST",
                    "refUri": "https://example.com/purpose"
                },
                "frequency": {"value": 1, "unit": "month"},
                "dateRange": {"from": "2023-01-01", "to": "2023-12-31"}
            }
        }

        headers = {
    "Content-Type": "application/json",
    # common options — provider docs will say which header is required.
    "client_api_key": FINVU_API_LOGIN_ID,
    "transaction_key": FINVU_TRANSACTION_KEY,
    "x-api-key": FINVU_KEY,
    # if the provider expects Authorization: Bearer <token> you would use:
    # "Authorization": f"Bearer {FINVU_SOMETHING}"
}


        # Call Finvu (AA) consent API (sandbox). Endpoint path may differ; check docs.
        resp = requests.post(FINVU_BASE + "/consent", headers=headers, json=payload)
        
        data = resp.json()
       # Example: store consent_id to poll later / show to user
        consent_id = data.get("consentId") or data.get("id")
        # save mapping in DB for this user
        session['finvu_consent_id'] = consent_id

        return f"Consent requested. consent_id={consent_id}. Now approve it in Finvu sandbox UI (if required)."

    # simple form to start sandbox consent
    return render_template("connect_bank.html")



@app.route('/fetch_bank_data')
def fetch_bank_data():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    consent_id = session.get('finvu_consent_id')
    if not consent_id:
        return "No consent requested yet. Start at /connect_bank."

    headers = {
        "Content-Type": "application/json",
        "client_api_key":  FINVU_API_LOGIN_ID,
    }

    # Step 1: request data (FI/request)
    payload = {
        "consentId": consent_id,
        "dataRequest": {
            "fiTypes": ["BANK"],
            "dataRange": {"from": "2023-01-01", "to": "2023-12-31"}
        }
    }
    resp = requests.post(FINVU_BASE + "/fi/request", headers=headers, json=payload)
    req_data = resp.json()
    request_id = req_data.get("sessionId") or req_data.get("requestId")

    # Optionally poll / listen for Data Ready. For simplicity, we call a data fetch endpoint immediately
    # Step 2: fetch data (AA provides an endpoint to get data for requestId)
    resp2 = requests.get(FINVU_BASE + f"/fi/data/{request_id}", headers=headers)
    if resp2.status_code != 200:
        return f"Data not ready yet. status={resp2.status_code}, body={resp2.text}"

    data = resp2.json()
    # 'data' should contain financial records including transaction list(s)
    # Now parse transactions and insert to DB

    inserted = 0
    for fi_account in data.get("accounts", []):   # your sandbox schema may differ
        for txn in fi_account.get("transactions", []):
            # Map sandbox fields to your model fields
            amount = float(txn.get("amount", 0))
            category = txn.get("category") or txn.get("merchant") or "Unknown"
            note = txn.get("description") or txn.get("narration") or ""
            date_str = txn.get("date") or txn.get("txnDate")  # format example: "2023-09-01"

            # parse date safely
            try:
                date_obj = datetime.fromisoformat(date_str)
            except Exception:
                date_obj = datetime.utcnow()

            # avoid duplicates: check if similar txn exists
            exists = Transaction.query.filter_by(user_id=session['user_id'], amount=amount, category=category, note=note).first()
            if not exists:
                new_txn = Transaction(user_id=session['user_id'], amount=amount, category=category, note=note, date=date_obj)
                db.session.add(new_txn)
                inserted += 1

    db.session.commit()
    return f"Fetched data and inserted {inserted} transactions into DB."



class BankConsent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    consent_id = db.Column(db.String(256), nullable=False)
    access_token = db.Column(db.String(512), nullable=True)  # if provider returns
    created_at = db.Column(db.DateTime, server_default=db.func.now())



# ----------------------
# Run App
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # ensures tables are created
    app.run(debug=True , use_reloader=False)
 