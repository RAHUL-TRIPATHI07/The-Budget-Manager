from flask import Flask, render_template, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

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
    return render_template("transactions.html", txns=txns)


# ----------------------
# Run App
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # ensures tables are created
    app.run(debug=True)
 