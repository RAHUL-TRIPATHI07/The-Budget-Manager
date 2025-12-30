# --- FIX FOR MATPLOTLIB ON SERVER ---
import matplotlib
matplotlib.use('Agg')
# ------------------------------------

from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
import json
import io
import base64
import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict

# --- Database Setup ---
instance_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
os.makedirs(instance_path, exist_ok=True)
db_path = os.path.join(instance_path, 'budget.db')

# Flask setup
app = Flask(__name__)
app.secret_key = "your_secret_key"
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{db_path}"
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

class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    members = db.relationship('GroupMember', backref='group', lazy=True, cascade="all, delete-orphan")
    bills = db.relationship('Bill', backref='group', lazy=True, cascade="all, delete-orphan")

class GroupMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    upi_id = db.Column(db.String(100), nullable=True)
    user = db.relationship('User', backref='group_memberships')

class Bill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    paid_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    paid_by = db.relationship('User')
    splits = db.relationship('BillSplit', backref='bill', lazy=True, cascade="all, delete-orphan")

class BillSplit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bill.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount_owed = db.Column(db.Float, nullable=False)
    user = db.relationship('User')

class GroupInvitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=False)
    invited_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    invited_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    group = db.relationship('Group')
    invited_by = db.relationship('User', foreign_keys=[invited_by_id])
    invited_user = db.relationship('User', foreign_keys=[invited_user_id])

# ----------------------
# Helper Functions
# ----------------------
def get_context():
    context = {'pending_invites_count': 0}
    if 'user_id' in session:
        count = db.session.query(GroupInvitation).filter_by(
            invited_user_id=session['user_id'], 
            status='pending'
        ).count()
        context['pending_invites_count'] = count
    return context

# ----------------------
# Standard App Routes
# ----------------------
@app.route('/')
def home():
    context = get_context()
    return render_template("home.html", **context)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        existing_user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
        if existing_user:
            return "User already exists!", 400
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        session['user_id'] = new_user.id
        return redirect(url_for('dashboard'))
    context = get_context()
    return render_template("signup.html", **context)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        else:
            return "Invalid Credentials!", 401
    context = get_context()
    return render_template("login.html", **context)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    context = get_context()
    context['user'] = db.session.get(User, session['user_id'])
    return render_template("dashboard.html", **context)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

@app.route('/add_transaction', methods=['GET', 'POST'])
def add_transaction():
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        amount = float(request.form['amount'])
        category = request.form['category']
        note = request.form['note']
        new_txn = Transaction(user_id=session['user_id'], amount=amount, category=category, note=note)
        db.session.add(new_txn)
        db.session.commit()
        return redirect(url_for('transactions'))
    context = get_context()
    return render_template("add_transaction.html", **context)

@app.route('/transactions')
def transactions():
    if 'user_id' not in session: return redirect(url_for('login'))
    context = get_context()
    txns = db.session.execute(db.select(Transaction).filter_by(user_id=session['user_id']).order_by(Transaction.date.desc())).scalars().all()
    context['txns'] = txns
    return render_template("transaction.html", **context)

@app.route('/edit_transaction/<int:txn_id>', methods=['GET', 'POST'])
def edit_transaction(txn_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    txn = db.get_or_404(Transaction, txn_id)
    if txn.user_id != session['user_id']: return "Unauthorized!", 403
    if request.method == 'POST':
        txn.amount = float(request.form['amount'])
        txn.category = request.form['category']
        txn.note = request.form['note']
        db.session.commit()
        return redirect(url_for('transactions'))
    context = get_context()
    context['txn'] = txn
    return render_template("edit_transaction.html", **context)

@app.route('/delete_transaction/<int:txn_id>', methods=['GET', 'POST'])
def delete_transaction(txn_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    txn = db.get_or_404(Transaction, txn_id)
    if txn.user_id != session['user_id']: return "Unauthorized!", 403
    if request.method == 'POST':
        db.session.delete(txn)
        db.session.commit()
        return redirect(url_for('transactions'))
    context = get_context()
    context['txn'] = txn
    return render_template("delete_transaction.html", **context)

@app.route('/connect_bank', methods=['POST'])
def connect_bank():
    if 'user_id' not in session: return redirect(url_for('login'))
    return redirect(url_for('fetch_bank_data'))

@app.route('/fetch_bank_data')
def fetch_bank_data():
    if 'user_id' not in session: return redirect(url_for('login'))
    try:
        json_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock_bank_data.json')
        with open(json_file_path, 'r') as f:
            data = json.load(f)

        for account in data.get("accounts", []):
            for txn in account.get("transactions", []):
                amount = float(txn.get("amount", 0))
                category = txn.get("category", "Uncategorized")
                note = txn.get("narration", "No description")
                date_str = txn.get("transactionTimestamp")
                if txn.get("type") == "DEBIT": amount = -abs(amount)
                else: amount = abs(amount)
                try:
                    date_obj = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    date_obj = datetime.utcnow()
                exists = db.session.execute(db.select(Transaction).filter_by(user_id=session['user_id'], amount=amount, note=note, date=date_obj)).scalar_one_or_none()
                if not exists:
                    new_txn = Transaction(user_id=session['user_id'], amount=amount, category=category, note=note, date=date_obj)
                    db.session.add(new_txn)
        db.session.commit()
        return redirect(url_for('transactions'))
    except FileNotFoundError:
        return "Error: mock_bank_data.json not found.", 500
    except Exception as e:
        return f"An error occurred while processing the data file: {e}", 500

@app.route('/reports')
def reports():
    if 'user_id' not in session: return redirect(url_for('login'))
    context = get_context()
    user_transactions = db.session.execute(db.select(Transaction).filter_by(user_id=session['user_id']).order_by(Transaction.date.asc())).scalars().all()
    if not user_transactions:
        context['has_data'] = False
        return render_template("reports.html", **context)
    df = pd.DataFrame([{'date': t.date, 'category': t.category, 'amount': t.amount} for t in user_transactions])
    df['date'] = pd.to_datetime(df['date'])
    df_expenses = df[df['amount'] < 0].copy()
    df_expenses['amount'] = df_expenses['amount'].abs()
    if df_expenses.empty:
        context['has_data'] = False
        return render_template("reports.html", **context)
    
    # Chart generation... (rest of the logic is correct)
    expense_by_category = df_expenses.groupby('category')['amount'].sum()
    plt.style.use('seaborn-v0_8-pastel')
    fig_pie, ax_pie = plt.subplots(figsize=(8, 8))
    ax_pie.pie(expense_by_category, labels=expense_by_category.index, autopct='%1.1f%%', startangle=140)
    ax_pie.set_title('Expense Distribution by Category', fontsize=16)
    ax_pie.axis('equal')
    buf_pie = io.BytesIO()
    plt.savefig(buf_pie, format='png', bbox_inches='tight')
    plt.close(fig_pie)
    context['pie_chart'] = base64.b64encode(buf_pie.getvalue()).decode('utf-8')
    twelve_months_ago = datetime.now() - timedelta(days=365)
    df_monthly_expenses = df_expenses[df_expenses['date'] >= twelve_months_ago].copy()
    df_monthly_expenses['month'] = df_monthly_expenses['date'].dt.to_period('M')
    monthly_totals = df_monthly_expenses.groupby('month')['amount'].sum().sort_index()
    monthly_totals.index = monthly_totals.index.strftime('%b %Y')
    fig_bar, ax_bar = plt.subplots(figsize=(10, 6))
    monthly_totals.plot(kind='bar', ax=ax_bar, color='skyblue')
    ax_bar.set_title('Total Expenses per Month', fontsize=16)
    ax_bar.set_ylabel('Total Amount')
    ax_bar.set_xlabel('Month')
    ax_bar.tick_params(axis='x', rotation=45)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    buf_bar = io.BytesIO()
    plt.savefig(buf_bar, format='png', bbox_inches='tight')
    plt.close(fig_bar)
    context['bar_chart'] = base64.b64encode(buf_bar.getvalue()).decode('utf-8')
    df['balance'] = df['amount'].cumsum()
    fig_line, ax_line = plt.subplots(figsize=(10, 6))
    df.plot(x='date', y='balance', ax=ax_line, legend=None, color='green')
    ax_line.set_title('Account Balance History', fontsize=16)
    ax_line.set_ylabel('Balance')
    ax_line.set_xlabel('Date')
    plt.grid(True, linestyle='--', alpha=0.6)
    buf_line = io.BytesIO()
    plt.savefig(buf_line, format='png', bbox_inches='tight')
    plt.close(fig_line)
    context['line_chart'] = base64.b64encode(buf_line.getvalue()).decode('utf-8')
    context['has_data'] = True
    
    return render_template("reports.html", **context)

# ---------------------------------
# Bill Splitting and Group Management
# ---------------------------------
@app.route('/groups')
def groups():
    if 'user_id' not in session: return redirect(url_for('login'))
    context = get_context()
    user = db.session.get(User, session['user_id'])
    context['groups'] = [membership.group for membership in user.group_memberships]
    return render_template("groups.html", **context)

@app.route('/create_group', methods=['GET', 'POST'])
def create_group():
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        group_name = request.form['group_name']
        if not group_name: return "Group name cannot be empty!", 400
        new_group = Group(name=group_name, created_by_id=session['user_id'])
        db.session.add(new_group)
        creator_as_member = GroupMember(group=new_group, user_id=session['user_id'])
        db.session.add(creator_as_member)
        db.session.commit()
        return redirect(url_for('groups'))
    context = get_context()
    return render_template("create_group.html", **context)

@app.route('/group/<int:group_id>')
def group_detail(group_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    group = db.get_or_404(Group, group_id)
    if not any(member.user_id == session['user_id'] for member in group.members):
        return "You are not a member of this group.", 403
    context = get_context()
    context['group'] = group
    return render_template("group_detail.html", **context)

@app.route('/group/<int:group_id>/add_member', methods=['POST'])
def add_member(group_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    group = db.get_or_404(Group, group_id)
    if not any(member.user_id == session['user_id'] for member in group.members):
        return "You are not authorized to add members to this group.", 403
    friend_username = request.form['username']
    friend = db.session.execute(db.select(User).filter_by(username=friend_username)).scalar_one_or_none()
    if not friend: return "User not found!", 404
    if friend.id == session['user_id']: return "You cannot invite yourself.", 400
    is_member = db.session.execute(db.select(GroupMember).filter_by(group_id=group.id, user_id=friend.id)).scalar_one_or_none()
    has_pending_invite = db.session.execute(db.select(GroupInvitation).filter_by(group_id=group.id, invited_user_id=friend.id, status='pending')).scalar_one_or_none()
    if is_member or has_pending_invite:
        return "This user is already in the group or has a pending invitation.", 400
    new_invitation = GroupInvitation(group_id=group.id, invited_by_id=session['user_id'], invited_user_id=friend.id)
    db.session.add(new_invitation)
    db.session.commit()
    return redirect(url_for('group_detail', group_id=group_id))

@app.route('/notifications')
def notifications():
    if 'user_id' not in session: return redirect(url_for('login'))
    context = get_context()
    invitations = db.session.execute(db.select(GroupInvitation).filter_by(invited_user_id=session['user_id'], status='pending')).scalars().all()
    context['invitations'] = invitations
    return render_template("notifications.html", **context)

@app.route('/invitation/<int:invitation_id>/<action>')
def handle_invitation(invitation_id, action):
    if 'user_id' not in session: return redirect(url_for('login'))
    invitation = db.get_or_404(GroupInvitation, invitation_id)
    if invitation.invited_user_id != session['user_id']: return "This is not your invitation.", 403
    if action == 'accept':
        invitation.status = 'accepted'
        new_member = GroupMember(group_id=invitation.group_id, user_id=invitation.invited_user_id)
        db.session.add(new_member)
        db.session.commit()
        group = db.session.get(Group, invitation.group_id)
        all_bills = group.bills
        new_member_count = len(group.members)
        if new_member_count > 0:
            for bill in all_bills:
                new_amount_per_person = bill.amount / new_member_count
                db.session.query(BillSplit).filter_by(bill_id=bill.id).delete()
                for member in group.members:
                    new_split = BillSplit(bill_id=bill.id, user_id=member.user_id, amount_owed=new_amount_per_person)
                    db.session.add(new_split)
    elif action == 'decline':
        invitation.status = 'declined'
    db.session.commit()
    return redirect(url_for('notifications'))

@app.route('/group/<int:group_id>/add_bill', methods=['GET', 'POST'])
def add_bill(group_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    group = db.get_or_404(Group, group_id)
    if not any(member.user_id == session['user_id'] for member in group.members): return "You are not a member of this group.", 403
    if request.method == 'POST':
        description = request.form['description']
        amount = float(request.form['amount'])
        paid_by_id = int(request.form['paid_by_id'])
        if not description or amount <= 0: return "Invalid bill details", 400
        new_bill = Bill(group_id=group.id, description=description, amount=amount, paid_by_id=paid_by_id)
        db.session.add(new_bill)
        members = group.members
        if not members: return "Cannot add a bill to a group with no members.", 400
        amount_per_person = amount / len(members)
        for member in members:
            split = BillSplit(bill=new_bill, user_id=member.user_id, amount_owed=amount_per_person)
            db.session.add(split)
        db.session.commit()
        return redirect(url_for('group_detail', group_id=group_id))
    context = get_context()
    context['group'] = group
    return render_template("add_bill.html", **context)

@app.route('/group/<int:group_id>/settlement')
def group_settlement(group_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    group = db.get_or_404(Group, group_id)
    if not any(member.user_id == session['user_id'] for member in group.members): return "You are not a member of this group.", 403
    balances = defaultdict(float)
    total_paid = defaultdict(float)
    total_owed = defaultdict(float)
    for bill in group.bills:
        total_paid[bill.paid_by_id] += bill.amount
        for split in bill.splits:
            total_owed[split.user_id] += split.amount_owed
    for member in group.members:
        user_id = member.user_id
        balances[user_id] = total_paid[user_id] - total_owed[user_id]
    explanation = [{'user': db.session.get(User, uid).username, 'paid': total_paid[uid], 'owed': total_owed[uid], 'balance': bal} for uid, bal in balances.items()]
    display_balances = {db.session.get(User, uid): bal for uid, bal in balances.items()}
    debtors = {uid: -bal for uid, bal in balances.items() if bal < 0}
    creditors = {uid: bal for uid, bal in balances.items() if bal > 0}
    settlements = []
    while debtors and creditors:
        debtor_id, debt_amount = sorted(debtors.items(), key=lambda x: x[1], reverse=True)[0]
        creditor_id, credit_amount = sorted(creditors.items(), key=lambda x: x[1], reverse=True)[0]
        transfer_amount = min(debt_amount, credit_amount)
        settlements.append({'from_user': db.session.get(User, debtor_id).username, 'to_user': db.session.get(User, creditor_id).username, 'amount': transfer_amount})
        debtors[debtor_id] -= transfer_amount
        creditors[creditor_id] -= transfer_amount
        if debtors[debtor_id] < 0.01: del debtors[debtor_id]
        if creditors[creditor_id] < 0.01: del creditors[creditor_id]
    context = get_context()
    context.update({'group': group, 'balances': display_balances, 'settlements': settlements, 'explanation': explanation})
    return render_template("group_settlement.html", **context)

# ----------------------
# Run App
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, use_reloader=False)