import os
from functools import wraps
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from forms import RegisterForm, LoginForm
from models import db, User, Student

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != 'admin':
            flash("Admins only. You do not have permission.")
            return redirect(url_for('students'))
        return f(*args, **kwargs)
    return wrapper

@app.route('/')
def home():
    return render_template('home.html', name="Your Name", section="BSECE 1D")

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.")
            return redirect(url_for('register'))
        role = 'admin' if User.query.count() == 0 else 'viewer'
        user = User(email=form.email.data,
                    password=generate_password_hash(form.password.data), role=role)
        db.session.add(user)
        db.session.commit()
        flash(f"Registration successful! Role: {role}")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        else:
            flash("Invalid email or password.")
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))

@app.route('/students')
@login_required
def students():
    student_list = Student.query.all()
    return render_template('students.html', students=student_list)

@app.route('/add-student', methods=['POST'])
@admin_required
def add_student():
    db.session.add(Student(full_name=request.form['name'], email=request.form['email']))
    db.session.commit()
    flash("Student added.")
    return redirect(url_for('students'))

@app.route('/delete-student/<int:id>')
@admin_required
def delete_student(id):
    db.session.delete(db.get_or_404(Student, id))
    db.session.commit()
    flash("Student deleted.")
    return redirect(url_for('students'))

if __name__ == '__main__':
    app.run(debug=True)