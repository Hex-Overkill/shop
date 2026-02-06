from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

db = SQLAlchemy(app)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(100), nullable=False)
    specs = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=False)
    images = db.Column(db.Text, nullable=True)  # JSON array of image filenames
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Property for templates
    @property
    def image_list(self):
        try:
            return json.loads(self.images) if self.images else []
        except Exception:
            return []

# Initialize DB and admin user
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password=generate_password_hash('31210151'), is_admin=True)
        db.session.add(admin)
        db.session.commit()

# Language dictionary
LANGUAGES = {
    'en': {
        'title': 'Baha Ahmed Used Computers',
        'landing': 'Best Used Computers in Town',
        'about': 'About Us',
        'contact': 'Contact',
        'locations': 'Locations',
        'dashboard': 'Dashboard',
        'admin': 'Admin Panel',
        'login': 'Login',
        'logout': 'Logout',
        'products': 'Our Products',
        'brand': 'Brand',
        'specs': 'Specifications',
        'price': 'Price',
        'description': 'Description',
        'add_product': 'Add Product',
        'edit': 'Edit',
        'delete': 'Delete',
        'contact_whatsapp': 'Contact via WhatsApp',
        'no_products': 'No products available',
        'welcome': 'Welcome to Baha Ahmed Used Computers',
        'our_story': 'Our Story',
        'shop_desc': 'Your trusted source for quality used computers and laptops.',
        'get_in_touch': 'Get In Touch',
        'visit_us': 'Visit Us',
        'main_branch': 'Main Branch',
        'branch2': 'Branch 2',
        'currency': 'AED',
        'login_success': 'Login successful!',
        'login_error': 'Invalid credentials!'
    },
    'ar': {
        'title': 'بهاء أحمد كمبيوترات مستعمل',
        'landing': 'أفضل كمبيوترات مستعملة في المدينة',
        'about': 'من نحن',
        'contact': 'اتصل بنا',
        'locations': 'الفروع',
        'dashboard': 'لوحة التحكم',
        'admin': 'لوحة الإدارة',
        'login': 'تسجيل الدخول',
        'logout': 'تسجيل الخروج',
        'products': 'منتجاتنا',
        'brand': 'العلامة التجارية',
        'specs': 'المواصفات',
        'price': 'السعر',
        'description': 'الوصف',
        'add_product': 'إضافة منتج',
        'edit': 'تعديل',
        'delete': 'حذف',
        'contact_whatsapp': 'تواصل عبر واتساب',
        'no_products': 'لا توجد منتجات متاحة',
        'welcome': 'مرحباً بكم في بهاء أحمد كمبيوترات مستعمل',
        'our_story': 'قصتنا',
        'shop_desc': 'مصدرك الموثوق للحصول على كمبيوترات ولاب توب مستعملة عالية الجودة.',
        'get_in_touch': 'تواصل معنا',
        'visit_us': 'زرنا',
        'main_branch': 'الفرع الرئيسي',
        'branch2': 'الفرع الثاني',
        'currency': 'جنيه',
        'login_success': 'تم تسجيل الدخول بنجاح!',
        'login_error': 'بيانات الدخول غير صحيحة!'
    }
}

# Context processor
@app.context_processor
def inject_globals():
    return dict(langs=LANGUAGES)

# Helper: get current language
def get_lang(lang=None):
    if lang and lang in LANGUAGES:
        session['lang'] = lang
    return session.get('lang', 'en')

# Routes
@app.route('/')
@app.route('/<lang>')
def landing(lang='en'):
    current_lang = get_lang(lang)
    return render_template('landing.html', lang=current_lang)

@app.route('/dashboard')
@app.route('/dashboard/<lang>')
def dashboard(lang='en'):
    current_lang = get_lang(lang)
    
    # Optional: detect if user is logged in
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    
    # Load products
    products = Product.query.filter_by(is_active=True).all()
    
    # Pass user info to template (can be None)
    return render_template('dashboard.html', lang=current_lang, products=products, user=user)


@app.route('/admin')
@app.route('/admin/<lang>')
def admin(lang='en'):
    current_lang = get_lang(lang)
    if 'user_id' not in session:
        return redirect(url_for('login', lang=current_lang))
    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash(LANGUAGES[current_lang]['login_error'], 'error')
        return redirect(url_for('login', lang=current_lang))
    products = Product.query.all()
    return render_template('admin.html', lang=current_lang, products=products)

@app.route('/login', methods=['GET', 'POST'])
@app.route('/login/<lang>', methods=['GET', 'POST'])
def login(lang='en'):
    current_lang = get_lang(lang)
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            flash(LANGUAGES[current_lang]['login_success'], 'success')
            if user.is_admin:
                return redirect(url_for('admin', lang=current_lang))
            return redirect(url_for('dashboard', lang=current_lang))
        else:
            flash(LANGUAGES[current_lang]['login_error'], 'error')
    return render_template('login.html', lang=current_lang)

@app.route('/logout')
@app.route('/logout/<lang>')
def logout(lang='en'):
    session.clear()
    return redirect(url_for('landing', lang=get_lang(lang)))

# Admin CRUD
@app.route('/admin/add', methods=['POST'])
def add_product():
    current_lang = get_lang()
    if 'user_id' not in session:
        return redirect(url_for('login', lang=current_lang))
    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        return redirect(url_for('login', lang=current_lang))
    brand = request.form['brand']
    specs = request.form['specs']
    price = float(request.form['price'])
    description = request.form['description']
    images = []
    if 'images' in request.files:
        files = request.files.getlist('images')
        for file in files:
            if file.filename:
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                images.append(filename)
    product = Product(
        brand=brand,
        specs=specs,
        price=price,
        description=description,
        images=json.dumps(images)
    )
    db.session.add(product)
    db.session.commit()
    flash('Product added successfully!', 'success')
    return redirect(url_for('admin', lang=current_lang))

@app.route('/admin/edit/<int:id>', methods=['POST'])
def edit_product(id):
    current_lang = get_lang()
    if 'user_id' not in session:
        return redirect(url_for('login', lang=current_lang))
    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        return redirect(url_for('login', lang=current_lang))
    product = Product.query.get_or_404(id)
    product.brand = request.form['brand']
    product.specs = request.form['specs']
    product.price = float(request.form['price'])
    product.description = request.form['description']
    db.session.commit()
    flash('Product updated successfully!', 'success')
    return redirect(url_for('admin', lang=current_lang))

@app.route('/admin/delete/<int:id>')
def delete_product(id):
    current_lang = get_lang()
    if 'user_id' not in session:
        return redirect(url_for('login', lang=current_lang))
    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        return redirect(url_for('login', lang=current_lang))
    product = Product.query.get_or_404(id)
    if product.images:
        for img in json.loads(product.images):
            img_path = os.path.join(app.config['UPLOAD_FOLDER'], img)
            if os.path.exists(img_path):
                os.remove(img_path)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin', lang=current_lang))

@app.route('/product/<int:id>')
@app.route('/product/<int:id>/<lang>')
def product_detail(id, lang='en'):
    current_lang = get_lang(lang)
    product = Product.query.get_or_404(id)
    return render_template('product.html', lang=current_lang, product=product)

if __name__ == '__main__':
    app.run(debug=True)
