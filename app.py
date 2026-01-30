from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'bardzo_trudny_sekretny_klucz_123'  # Wymagane do sesji
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'  # Baza danych SQLite
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    tasks = db.relationship('Task', backref='author', lazy=True)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    completed = db.Column(db.Boolean, default=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def bubble_sort_tasks(task_list):
    n = len(task_list)
    tasks = list(task_list)

    for i in range(n):
        for j in range(0, n - i - 1):
            if tasks[j].content.lower() > tasks[j + 1].content.lower():
                tasks[j], tasks[j + 1] = tasks[j + 1], tasks[j]
    return tasks

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Błędna nazwa użytkownika lub hasło.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        try:
            user_exists = User.query.filter_by(username=username).first()
            if user_exists:
                flash('Taki użytkownik już istnieje!', 'warning')
                return redirect(url_for('register'))

            hashed_password = generate_password_hash(password, method='scrypt')
            new_user = User(username=username, password=hashed_password)

            db.session.add(new_user)
            db.session.commit()

            flash('Konto utworzone! Możesz się zalogować.', 'success')
            return redirect(url_for('login'))

        except Exception as e:
            db.session.rollback()
            flash(f'Wystąpił błąd bazy danych: {str(e)}', 'danger')

    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'POST':
        task_content = request.form.get('content')
        if len(task_content) < 1:
            flash('Zadanie nie może być puste!', 'warning')
        else:
            new_task = Task(content=task_content, author=current_user)
            try:
                db.session.add(new_task)
                db.session.commit()
                return redirect(url_for('dashboard'))
            except:
                flash('Błąd podczas dodawania zadania', 'danger')

    user_tasks = Task.query.filter_by(user_id=current_user.id).all()

    sort_mode = request.args.get('sort')
    if sort_mode == '2':
        user_tasks = bubble_sort_tasks(user_tasks)

    return render_template('dashboard.html', tasks=user_tasks, user=current_user)


@app.route('/delete/<int:id>')
@login_required
def delete(id):
    task_to_delete = Task.query.get_or_404(id)

    if task_to_delete.user_id != current_user.id:
        flash('Nie masz uprawnień do usunięcia tego zadania.', 'danger')
        return redirect(url_for('dashboard'))

    try:
        db.session.delete(task_to_delete)
        db.session.commit()
        return redirect(url_for('dashboard'))
    except:
        flash('Wystąpił problem podczas usuwania zadania', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/update/<int:id>')
@login_required
def update(id):
    task = Task.query.get_or_404(id)

    if task.user_id != current_user.id:
        return redirect(url_for('dashboard'))

    try:
        task.completed = not task.completed
        db.session.commit()
        return redirect(url_for('dashboard'))
    except:
        flash('Nie udało się zaktualizować statusu', 'danger')
        return redirect(url_for('dashboard'))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)