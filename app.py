import os
import random
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'afilm-ultra-secret-key-2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///movies.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- ТАБЛИЦІ ЗВ'ЯЗКУ ---
# 1. Watchlist (Список "Дивитися пізніше")
watchlist = db.Table('watchlist',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id')),
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'))
)

# 2. Likes (Список лайкнутих фільмів) - НОВЕ
movie_likes = db.Table('movie_likes',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id')),
    db.Column('movie_id', db.Integer, db.ForeignKey('movie.id'))
)

# --- МОДЕЛІ ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    avatar = db.Column(db.String(500), default='https://ui-avatars.com/api/?name=User&background=E50914&color=fff')
    is_admin = db.Column(db.Boolean, default=False)
    
    # Зв'язки
    watchlist = db.relationship('Movie', secondary=watchlist, backref='fans_watchlist')
    liked_movies = db.relationship('Movie', secondary=movie_likes, backref='fans_liked')
    comments = db.relationship('Comment', backref='author', lazy=True)

class Movie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    rating = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    genre = db.Column(db.String(50))
    image = db.Column(db.String(500))
    trailer_id = db.Column(db.String(50))
    stars = db.Column(db.String(200))
    
    # Дизлайки поки залишаємо як просто число (для спрощення)
    dislikes = db.Column(db.Integer, default=0)
    
    comments = db.relationship('Comment', backref='movie', lazy=True, cascade="all, delete")
    photos = db.relationship('MoviePhoto', backref='movie', lazy=True, cascade="all, delete")

class MoviePhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_url = db.Column(db.String(500), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)

class Actor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    image = db.Column(db.String(500))
    role = db.Column(db.String(100))

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)
    user = db.relationship('User', backref='user_comments')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- ROUTES ---

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    per_page = 12
    movies_pagination = Movie.query.order_by(Movie.rating.desc()).paginate(page=page, per_page=per_page, error_out=False)
    all_movies = Movie.query.all()
    featured_movie = random.choice(all_movies) if all_movies else None
    return render_template('index.html', movies=movies_pagination, featured_movie=featured_movie)

@app.route('/movie/<int:movie_id>', methods=['GET', 'POST'])
def movie_details(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    if request.method == 'POST' and current_user.is_authenticated:
        db.session.add(Comment(text=request.form.get('comment_text'), user_id=current_user.id, movie_id=movie.id))
        db.session.commit()
        return redirect(url_for('movie_details', movie_id=movie.id))
    
    similar_movies = Movie.query.filter_by(genre=movie.genre).filter(Movie.id != movie.id).limit(6).all()
    return render_template('movie_details.html', movie=movie, similar_movies=similar_movies)

@app.route('/catalog')
def catalog():
    page = request.args.get('page', 1, type=int)
    movies = Movie.query.order_by(Movie.year.desc()).paginate(page=page, per_page=24, error_out=False)
    return render_template('index.html', movies=movies, featured_movie=None, title="Весь каталог")

@app.route('/search')
def search():
    query = request.args.get('q')
    if query:
        results = Movie.query.filter(Movie.title.ilike(f'%{query}%')).all()
        class FakePag: items=results; pages=1; has_prev=False; has_next=False; iter_pages=lambda self:[]
        return render_template('index.html', movies=FakePag(), featured_movie=None, title=f"Пошук: {query}")
    return redirect(url_for('index'))

@app.route('/genre/<string:genre_name>')
def genre(genre_name):
    page = request.args.get('page', 1, type=int)
    movies = Movie.query.filter_by(genre=genre_name).paginate(page=page, per_page=12, error_out=False)
    return render_template('index.html', movies=movies, featured_movie=None, title=f"Жанр: {genre_name}")

@app.route('/api/search')
def api_search():
    q = request.args.get('q', '')
    if len(q) < 2: return jsonify([])
    res = Movie.query.filter(Movie.title.ilike(f'%{q}%')).limit(5).all()
    return jsonify([{'id': m.id, 'title': m.title, 'image': m.image, 'year': m.year, 'rating': m.rating} for m in res])

# --- USER ACTIONS ---

# 🔥 НОВА ЛОГІКА ЛАЙКА: ЯКЩО Є - ВИДАЛЯЄМО, ЯКЩО НЕМА - ДОДАЄМО 🔥
@app.route('/like/<int:id>')
@login_required
def like_movie(id):
    movie = Movie.query.get_or_404(id)
    
    if movie in current_user.liked_movies:
        current_user.liked_movies.remove(movie) # Забрати лайк
    else:
        current_user.liked_movies.append(movie) # Поставити лайк
        # Якщо стояв дизлайк - можна було б його зняти (додаткова логіка)
        
    db.session.commit()
    return redirect(url_for('movie_details', movie_id=id))

@app.route('/dislike/<int:id>')
@login_required
def dislike_movie(id):
    m = Movie.query.get(id)
    m.dislikes += 1
    db.session.commit()
    return redirect(url_for('movie_details', movie_id=id))

@app.route('/watchlist/<int:id>')
@login_required
def toggle_watchlist(id):
    m = Movie.query.get(id)
    if m in current_user.watchlist: current_user.watchlist.remove(m)
    else: current_user.watchlist.append(m)
    db.session.commit()
    return redirect(request.referrer)

@app.route('/rate/<int:id>', methods=['POST'])
@login_required
def rate_movie(id):
    m = Movie.query.get(id)
    try:
        user_rating = float(request.form.get('rating'))
        m.rating = round((m.rating * 10 + user_rating) / 11, 1)
        db.session.commit()
    except: pass
    return redirect(url_for('movie_details', movie_id=id))

# AUTH & PROFILE
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        if request.form.get('avatar_url'): current_user.avatar = request.form.get('avatar_url')
        if request.form.get('password'): current_user.password = generate_password_hash(request.form.get('password'), method='pbkdf2:sha256')
        db.session.commit()
        return redirect(url_for('profile'))
    return render_template('profile.html', user=current_user)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        hashed = generate_password_hash(request.form['password'], method='pbkdf2:sha256')
        avatar = f"https://ui-avatars.com/api/?name={request.form['username']}&background=E50914&color=fff"
        try:
            db.session.add(User(username=request.form['username'], password=hashed, avatar=avatar))
            db.session.commit()
            return redirect(url_for('login'))
        except: return "User exists"
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('index'))

# ADM
@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method=='POST':
        image = request.form.get('image_url')
        if not image.startswith("http"): # Простий проксі для доданих вручну
             image = f"https://images.weserv.nl/?url=image.tmdb.org/t/p/original{image}&w=600&output=webp"
             
        m = Movie(
            title=request.form['title'], year=request.form['year'], rating=float(request.form['rating']),
            description=request.form['description'], genre=request.form['genre'], image=image,
            trailer_id=request.form['trailer_id'], stars=request.form['stars']
        )
        db.session.add(m)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('add.html')

if __name__ == "__main__":
    with app.app_context(): db.create_all()
    app.run(debug=True)