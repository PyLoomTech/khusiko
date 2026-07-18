from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import io
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kushiko-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///petalpop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=True)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image_filename = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    stock = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(200), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False)
    customer_location = db.Column(db.Text, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='eSewa')
    status = db.Column(db.String(50), default='Pending Payment')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    product = db.relationship('Product')


class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SiteSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    brand_name = db.Column(db.String(120), default='Kushiko_')
    hero_headline = db.Column(db.String(300), default='Crochet made soft, bright, and personal')
    hero_lead = db.Column(db.String(300), default='Memories, handmade into keepsakes that last.')
    hero_image = db.Column(db.String(500), default='https://images.unsplash.com/photo-1584992236310-6edddc08acff?auto=format&fit=crop&w=1800&q=80')
    home_about_title = db.Column(db.String(200), default='A little about us')
    home_about_text = db.Column(db.Text, default='')
    home_about_image_1 = db.Column(db.String(500), default='')
    home_about_image_2 = db.Column(db.String(500), default='')
    featured_title = db.Column(db.String(200), default='Featured pieces')
    featured_lead = db.Column(db.String(300), default='A few handmade favorites from the Kushiko_ studio.')
    feedback_title = db.Column(db.String(200), default='What customers say')
    feedback_lead = db.Column(db.String(300), default='Approved notes from people who opened a Kushiko_ parcel.')
    about_page_title = db.Column(db.String(200), default='About us')
    about_page_lead = db.Column(db.String(300), default='Every stitch holds a story, and every creation keeps a memory alive.')
    about_story_title = db.Column(db.String(200), default='Our story')
    about_story_text = db.Column(db.Text, default='')
    about_story_image = db.Column(db.String(500), default='https://images.unsplash.com/photo-1584992236310-6edddc08acff?auto=format&fit=crop&w=1000&q=80')
    about_mission_title = db.Column(db.String(200), default='Our mission')
    about_mission_text = db.Column(db.Text, default='')
    about_mission_image = db.Column(db.String(500), default='https://images.unsplash.com/photo-1558618666-fcd25c85cd64?auto=format&fit=crop&w=1000&q=80')
    author_story_title = db.Column(db.String(200), default='Author story')
    author_story_name = db.Column(db.String(200), default='')
    author_story_text = db.Column(db.Text, default='')
    author_story_image = db.Column(db.String(500), default='')
    gallery_title = db.Column(db.String(200), default='Pieces from the studio')
    gallery_lead = db.Column(db.String(300), default='A look at the handmade work we create.')
    footer_text = db.Column(db.String(300), default='Handmade with love.')
    author_email = db.Column(db.String(200), default='')
    currency_symbol = db.Column(db.String(10), default='NRS ')
    esewa_id = db.Column(db.String(50), default='9848583779')
    esewa_qr_image = db.Column(db.String(500), default='')
    bank_qr_image = db.Column(db.String(500), default='')
    bank_name = db.Column(db.String(200), default='Everest Bank Ltd.')
    bank_account_name = db.Column(db.String(200), default='Pratistha Aryal')
    bank_account_number = db.Column(db.String(100), default='09600516200073')
    payment_note = db.Column(db.Text, default='Scan the QR for payment details with the exact amount, pay that amount, then confirm below.')
    smtp_host = db.Column(db.String(200), default='smtp.gmail.com')
    smtp_port = db.Column(db.Integer, default=587)
    smtp_username = db.Column(db.String(200), default='')
    smtp_password = db.Column(db.String(200), default='')
    smtp_use_tls = db.Column(db.Boolean, default=True)


DEFAULT_HOME_ABOUT = (
    "We didn’t start this business just to sell crochet—we started it to preserve memories. "
    "Every stitch we make carries love, care, and a story. Our mission is simple: "
    "to turn your memories into timeless creations, one stitch at a time."
)

DEFAULT_ABOUT_STORY = (
    "We didn’t start this business just to sell crochet—we started it to preserve memories.\n\n"
    "Every stitch we make carries love, care, and a story. We believe that the most precious "
    "things in life—flowers, beloved pets, special gifts, and meaningful moments—deserve "
    "to last forever. While time may fade them, we can turn them into handmade keepsakes "
    "that stay with you for years.\n\n"
    "Our journey began with a simple passion. We started crocheting for ourselves because "
    "it brought us joy, peace, and happiness. As each creation came to life, we realized "
    "we could do the same for others—transforming cherished memories into something they "
    "can hold forever."
)

DEFAULT_ABOUT_MISSION = (
    "That’s why we created this business. Every piece is handmade with love, patience, "
    "and attention to detail. Our mission is simple: to turn your memories into timeless "
    "creations, one stitch at a time.\n\n"
    "Because every stitch holds a story, and every creation keeps a memory alive."
)

DEFAULT_AUTHOR_STORY = (
    "Behind every stitch is a maker who believes memories deserve to last. "
    "Crochet began as a quiet personal practice—something done for joy, peace, and happiness—"
    "and grew into a way to help others hold onto the moments that matter most."
)


def ensure_site_settings_columns():
    from sqlalchemy import inspect, text
    inspector = inspect(db.engine)
    if 'site_settings' not in inspector.get_table_names():
        return
    cols = {c['name'] for c in inspector.get_columns('site_settings')}
    needed = {
        'author_story_title': "VARCHAR(200) DEFAULT 'Author story'",
        'author_story_name': "VARCHAR(200) DEFAULT ''",
        'author_story_text': "TEXT DEFAULT ''",
        'author_story_image': "VARCHAR(500) DEFAULT ''",
        'author_email': "VARCHAR(200) DEFAULT ''",
        'currency_symbol': "VARCHAR(10) DEFAULT 'NRS '",
        'esewa_id': "VARCHAR(50) DEFAULT '9848583779'",
        'esewa_qr_image': "VARCHAR(500) DEFAULT ''",
        'bank_qr_image': "VARCHAR(500) DEFAULT ''",
        'bank_name': "VARCHAR(200) DEFAULT 'Everest Bank Ltd.'",
        'bank_account_name': "VARCHAR(200) DEFAULT 'Pratistha Aryal'",
        'bank_account_number': "VARCHAR(100) DEFAULT '09600516200073'",
        'payment_note': "TEXT DEFAULT 'Scan the QR for payment details with the exact amount, pay that amount, then confirm below.'",
        'smtp_host': "VARCHAR(200) DEFAULT 'smtp.gmail.com'",
        'smtp_port': "INTEGER DEFAULT 587",
        'smtp_username': "VARCHAR(200) DEFAULT ''",
        'smtp_password': "VARCHAR(200) DEFAULT ''",
        'smtp_use_tls': "BOOLEAN DEFAULT 1",
    }
    for name, definition in needed.items():
        if name not in cols:
            db.session.execute(text(f'ALTER TABLE site_settings ADD COLUMN {name} {definition}'))
    db.session.commit()

    if 'order' in inspector.get_table_names():
        order_cols = {c['name'] for c in inspector.get_columns('order')}
        if 'payment_method' not in order_cols:
            db.session.execute(text("ALTER TABLE \"order\" ADD COLUMN payment_method VARCHAR(50) DEFAULT 'eSewa'"))
            db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def media_src(value):
    if not value:
        return ''
    if value.startswith('http'):
        return value
    return url_for('uploaded_file', filename=value)


def product_image_src(product):
    return media_src(product.image_filename)


def save_upload(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        return None
    filename = secure_filename(file_storage.filename)
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f'{timestamp}_{filename}'
    file_storage.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return filename


def send_order_email(order, settings):
    if not settings.author_email:
        return False, 'Author email is not set in admin payment settings.'
    if not settings.smtp_username or not settings.smtp_password:
        return False, 'SMTP username/password are not configured.'

    currency = settings.currency_symbol or 'NRS '
    items_html = ''.join(
        f'<li>{item.product_name} × {item.quantity} — {currency}{item.price * item.quantity:.2f}</li>'
        for item in order.items
    )
    subject = f'New paid order #{order.id} — {settings.brand_name}'
    body = f"""
    <h2>New order received</h2>
    <p><strong>Order ID:</strong> #{order.id}</p>
    <p><strong>Status:</strong> {order.status}</p>
    <p><strong>Payment method:</strong> {order.payment_method}</p>
    <p><strong>Total:</strong> {currency}{order.total_amount:.2f}</p>
    <h3>Customer</h3>
    <p>Name: {order.customer_name}<br>
    Phone: {order.customer_phone}<br>
    Address: {order.customer_location}</p>
    <h3>Items</h3>
    <ul>{items_html}</ul>
    <p>Open the admin Orders page to process this order.</p>
    """

    message = MIMEMultipart('alternative')
    message['Subject'] = subject
    message['From'] = settings.smtp_username
    message['To'] = settings.author_email
    message.attach(MIMEText(body, 'html'))

    try:
        with smtplib.SMTP(settings.smtp_host or 'smtp.gmail.com', int(settings.smtp_port or 587), timeout=20) as server:
            if settings.smtp_use_tls:
                server.starttls()
            server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_username, [settings.author_email], message.as_string())
        return True, 'Email sent'
    except Exception as exc:
        return False, str(exc)


def build_payment_qr_payload(method, amount, settings):
    currency = settings.currency_symbol or 'NRS '
    amount_text = f'{float(amount):.2f}'
    esewa_id = (settings.esewa_id or '9848583779').strip()

    if method == 'Bank':
        return (
            f'PAY EXACT AMOUNT: {currency}{amount_text}\n'
            f'Bank: {(settings.bank_name or "Everest Bank Ltd.").strip()}\n'
            f'Account Holder: {(settings.bank_account_name or "Pratistha Aryal").strip()}\n'
            f'Account Number: {(settings.bank_account_number or "09600516200073").strip()}\n'
            f'Amount to pay: {currency}{amount_text}'
        )

    return (
        f'PAY EXACT AMOUNT: {currency}{amount_text}\n'
        f'eSewa number: {esewa_id}\n'
        f'Send {currency}{amount_text} via eSewa to {esewa_id}'
    )


def generate_qr_png(payload, amount=None, currency='NRS ', subtitle=''):
    import qrcode
    from PIL import Image, ImageDraw, ImageFont

    qr = qrcode.QRCode(version=None, box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color='black', back_color='white').convert('RGB')

    amount_text = f'{currency}{float(amount):.2f}' if amount is not None else ''
    top = 70 if amount_text else 20
    bottom = 90 if subtitle else 40
    canvas = Image.new('RGB', (qr_img.width, qr_img.height + top + bottom), 'white')
    draw = ImageDraw.Draw(canvas)
    try:
        title_font = ImageFont.truetype('arial.ttf', 28)
        small_font = ImageFont.truetype('arial.ttf', 16)
    except OSError:
        title_font = ImageFont.load_default()
        small_font = title_font

    if amount_text:
        label = 'Amount to pay'
        draw.text((qr_img.width // 2, 12), label, fill='#9e3d5c', font=small_font, anchor='mt')
        draw.text((qr_img.width // 2, 40), amount_text, fill='#3a2a30', font=title_font, anchor='mt')

    canvas.paste(qr_img, (0, top))

    if subtitle:
        draw.text(
            (qr_img.width // 2, top + qr_img.height + 16),
            subtitle[:48],
            fill='#6e5560',
            font=small_font,
            anchor='mt'
        )
        draw.text(
            (qr_img.width // 2, top + qr_img.height + 40),
            'Scan to see payment details + amount',
            fill='#9e3d5c',
            font=small_font,
            anchor='mt'
        )

    buffer = io.BytesIO()
    canvas.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer


def seed_payment_defaults(settings):
    changed = False
    defaults = {
        'esewa_id': '9848583779',
        'bank_name': 'Everest Bank Ltd.',
        'bank_account_name': 'Pratistha Aryal',
        'bank_account_number': '09600516200073',
        'currency_symbol': 'NRS ',
    }
    for key, value in defaults.items():
        current = getattr(settings, key, None)
        if not current or (key == 'currency_symbol' and current.strip() in ('Rs.', 'Rs', '$')):
            setattr(settings, key, value)
            changed = True
    if changed:
        db.session.commit()


def get_site_settings():
    ensure_site_settings_columns()
    settings = SiteSettings.query.first()
    if not settings:
        settings = SiteSettings(
            home_about_text=DEFAULT_HOME_ABOUT,
            about_story_text=DEFAULT_ABOUT_STORY,
            about_mission_text=DEFAULT_ABOUT_MISSION,
            author_story_text=DEFAULT_AUTHOR_STORY,
            author_story_name='The maker behind Kushiko_',
        )
        db.session.add(settings)
        db.session.commit()
        return settings

    changed = False
    if not settings.home_about_text:
        settings.home_about_text = DEFAULT_HOME_ABOUT
        changed = True
    if not settings.about_story_text:
        settings.about_story_text = DEFAULT_ABOUT_STORY
        changed = True
    if not settings.about_mission_text:
        settings.about_mission_text = DEFAULT_ABOUT_MISSION
        changed = True
    if not getattr(settings, 'author_story_text', None):
        settings.author_story_text = DEFAULT_AUTHOR_STORY
        changed = True
    if not getattr(settings, 'author_story_title', None):
        settings.author_story_title = 'Author story'
        changed = True
    if changed:
        db.session.commit()
    seed_payment_defaults(settings)
    return settings


@app.template_filter('paragraphs')
def paragraphs_filter(text):
    if not text:
        return []
    return [p.strip() for p in text.replace('\r\n', '\n').split('\n\n') if p.strip()]


@app.context_processor
def inject_helpers():
    site = None
    try:
        site = get_site_settings()
    except Exception:
        pass
    return {
        'product_image_src': product_image_src,
        'media_src': media_src,
        'site': site,
    }


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/')
def home():
    featured_products = Product.query.order_by(Product.created_at.desc()).limit(4).all()
    settings = get_site_settings()
    collage_images = []
    if settings.home_about_image_1:
        collage_images.append(media_src(settings.home_about_image_1))
    if settings.home_about_image_2:
        collage_images.append(media_src(settings.home_about_image_2))
    if len(collage_images) < 2:
        fallback = Product.query.filter(
            Product.name.in_(['Pink Rose Bouquet', 'Crochet Teddy Bear'])
        ).all()
        for product in fallback:
            src = product_image_src(product)
            if src not in collage_images:
                collage_images.append(src)
            if len(collage_images) >= 2:
                break
    approved_feedback = Feedback.query.filter_by(approved=True).order_by(Feedback.created_at.desc()).all()
    return render_template(
        'home.html',
        featured_products=featured_products,
        collage_images=collage_images[:2],
        approved_feedback=approved_feedback,
        site=settings
    )


@app.route('/about')
def about():
    products = Product.query.order_by(Product.created_at.desc()).limit(6).all()
    return render_template('about.html', products=products, site=get_site_settings())



@app.route('/feedback', methods=['POST'])
def submit_feedback():
    name = request.form.get('name', '').strip()
    message = request.form.get('message', '').strip()
    if not name or not message:
        flash('Please share both your name and feedback.')
        return redirect(url_for('about') + '#send-feedback')
    feedback = Feedback(name=name, message=message, approved=False)
    db.session.add(feedback)
    db.session.commit()
    flash('Thanks! Your feedback was sent and will appear after admin approval.')
    return redirect(url_for('about') + '#send-feedback')


@app.route('/products')
def products():
    products = Product.query.all()
    return render_template('products.html', products=products)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product.html', product=product)


@app.route('/cart')
def cart():
    return render_template('cart.html')


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'POST':
        session['customer_name'] = request.form['name']
        session['customer_phone'] = request.form['phone']
        session['customer_location'] = request.form['location']
        try:
            amount = float(request.form.get('payment_amount') or 0)
        except ValueError:
            amount = 0
        if amount <= 0:
            flash('Cart total is missing. Please return to cart and try again.')
            return redirect(url_for('checkout'))
        session['payment_amount'] = round(amount, 2)
        return redirect(url_for('payment'))
    return render_template('checkout.html', site=get_site_settings())


@app.route('/payment')
def payment():
    if 'customer_name' not in session:
        return redirect(url_for('checkout'))
    settings = get_site_settings()
    amount = session.get('payment_amount')
    if not amount or float(amount) <= 0:
        flash('Please continue from checkout so we can generate the exact payment amount.')
        return redirect(url_for('checkout'))
    amount = round(float(amount), 2)
    return render_template(
        'payment.html',
        site=settings,
        payment_amount=amount,
        payment_amount_text=f'{amount:.2f}',
        esewa_qr_url=url_for('payment_qr', method='eSewa', amount=f'{amount:.2f}'),
        bank_qr_url=url_for('payment_qr', method='Bank', amount=f'{amount:.2f}'),
    )


@app.route('/payment-qr')
def payment_qr():
    settings = get_site_settings()
    method = request.args.get('method', 'eSewa')
    if method not in ('eSewa', 'Bank'):
        method = 'eSewa'
    try:
        amount = float(request.args.get('amount', '0') or 0)
    except ValueError:
        amount = 0
    if amount <= 0:
        return 'Invalid amount', 400
    payload = build_payment_qr_payload(method, amount, settings)
    currency = settings.currency_symbol or 'NRS '
    if method == 'Bank':
        subtitle = f'{(settings.bank_name or "Everest Bank Ltd.")} · {(settings.bank_account_number or "")}'
    else:
        subtitle = f'eSewa · {(settings.esewa_id or "9848583779")}'
    buffer = generate_qr_png(payload, amount=amount, currency=currency, subtitle=subtitle)
    return Response(buffer.getvalue(), mimetype='image/png')


@app.route('/confirm-payment/<int:order_id>')
def confirm_payment(order_id):
    order = Order.query.get_or_404(order_id)
    if order.status != 'Paid':
        order.status = 'Paid'
        db.session.commit()
    return redirect(url_for('order_success', order_id=order_id))


@app.route('/order-success/<int:order_id>')
def order_success(order_id):
    session.pop('customer_name', None)
    session.pop('customer_phone', None)
    session.pop('customer_location', None)
    session.pop('payment_amount', None)
    order = Order.query.get_or_404(order_id)
    return render_template('order_success.html', order_id=order_id, order=order)


@app.route('/place-order', methods=['POST'])
def place_order():
    if 'customer_name' not in session:
        return jsonify({'success': False, 'error': 'Customer details missing'}), 400

    data = request.get_json() or {}
    cart_items = data.get('cart') or []
    if not cart_items:
        return jsonify({'success': False, 'error': 'Cart is empty'}), 400

    payment_method = data.get('payment_method') or 'eSewa'
    if payment_method not in ('eSewa', 'Bank'):
        payment_method = 'eSewa'

    total = 0
    for item in cart_items:
        total += float(item['price']) * int(item['quantity'])

    order = Order(
        customer_name=session['customer_name'],
        customer_phone=session['customer_phone'],
        customer_location=session['customer_location'],
        total_amount=total,
        payment_method=payment_method,
        status='Paid'
    )
    db.session.add(order)
    db.session.flush()

    for item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item['id'],
            product_name=item['name'],
            price=float(item['price']),
            quantity=int(item['quantity'])
        )
        db.session.add(order_item)

    db.session.commit()

    settings = get_site_settings()
    email_ok, email_message = send_order_email(order, settings)

    return jsonify({
        'success': True,
        'order_id': order.id,
        'email_sent': email_ok,
        'email_message': email_message
    })


@app.route('/admin')
@login_required
def admin_dashboard():
    products = Product.query.all()
    orders = Order.query.order_by(Order.created_at.desc()).all()
    feedbacks = Feedback.query.order_by(Feedback.created_at.desc()).all()
    paid_statuses = {'Paid', 'Processing', 'Shipped', 'Delivered'}
    revenue = sum(o.total_amount for o in orders if o.status in paid_statuses)
    low_stock = [p for p in products if p.stock <= 5]
    pending_feedback = sum(1 for f in feedbacks if not f.approved)
    recent_orders = orders[:5]
    status_counts = {}
    for order in orders:
        status_counts[order.status] = status_counts.get(order.status, 0) + 1
    return render_template(
        'admin/dashboard.html',
        stats={
            'products': len(products),
            'orders': len(orders),
            'revenue': revenue,
            'pending_feedback': pending_feedback,
            'approved_feedback': sum(1 for f in feedbacks if f.approved),
            'low_stock': len(low_stock),
            'pending_payment': status_counts.get('Pending Payment', 0),
            'processing': status_counts.get('Processing', 0) + status_counts.get('Paid', 0),
            'shipped': status_counts.get('Shipped', 0),
            'delivered': status_counts.get('Delivered', 0),
        },
        recent_orders=recent_orders,
        low_stock_products=low_stock[:5],
        status_counts=status_counts
    )


@app.route('/admin/products')
@login_required
def admin_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products.html', products=products)


@app.route('/admin/orders')
@login_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)


@app.route('/admin/feedback')
@login_required
def admin_feedback():
    feedbacks = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template('admin/feedback.html', feedbacks=feedbacks)


@app.route('/admin/payments', methods=['GET', 'POST'])
@login_required
def admin_payments():
    settings = get_site_settings()
    if request.method == 'POST':
        settings.author_email = request.form.get('author_email', '').strip()
        settings.currency_symbol = request.form.get('currency_symbol', 'NRS ').strip() or 'NRS '
        settings.esewa_id = request.form.get('esewa_id', '').strip() or '9848583779'
        settings.bank_name = request.form.get('bank_name', '').strip()
        settings.bank_account_name = request.form.get('bank_account_name', '').strip()
        settings.bank_account_number = request.form.get('bank_account_number', '').strip()
        settings.payment_note = request.form.get('payment_note', '').strip()
        settings.smtp_host = request.form.get('smtp_host', '').strip() or 'smtp.gmail.com'
        settings.smtp_port = int(request.form.get('smtp_port') or 587)
        settings.smtp_username = request.form.get('smtp_username', '').strip()
        smtp_password = request.form.get('smtp_password', '').strip()
        if smtp_password:
            settings.smtp_password = smtp_password
        settings.smtp_use_tls = request.form.get('smtp_use_tls') == 'on'

        for form_name, attr in {
            'esewa_qr_url': 'esewa_qr_image',
            'bank_qr_url': 'bank_qr_image',
        }.items():
            url_value = request.form.get(form_name, '').strip()
            if url_value:
                setattr(settings, attr, url_value)

        for form_name, attr in {
            'esewa_qr_file': 'esewa_qr_image',
            'bank_qr_file': 'bank_qr_image',
        }.items():
            uploaded = save_upload(request.files.get(form_name))
            if uploaded:
                setattr(settings, attr, uploaded)

        db.session.commit()
        flash('Payment settings saved.')
        return redirect(url_for('admin_payments'))

    sample_amount = 100.00
    return render_template(
        'admin/payments.html',
        settings=settings,
        sample_esewa_qr=url_for('payment_qr', method='eSewa', amount=f'{sample_amount:.2f}'),
        sample_bank_qr=url_for('payment_qr', method='Bank', amount=f'{sample_amount:.2f}'),
    )


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid username or password')
    return render_template('admin/login.html')


@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('admin_login'))


@app.route('/admin/product/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        if 'image' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['image']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            filename = f"{timestamp}_{filename}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        product = Product(
            name=request.form['name'],
            description=request.form['description'],
            price=float(request.form['price']),
            image_filename=filename,
            category=request.form['category'],
            stock=int(request.form['stock'])
        )
        db.session.add(product)
        db.session.commit()
        return redirect(url_for('admin_products'))
    return render_template('admin/add_product.html')


@app.route('/admin/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form['name']
        product.description = request.form['description']
        product.price = float(request.form['price'])
        product.category = request.form['category']
        product.stock = int(request.form['stock'])
        
        if 'image' in request.files and request.files['image'].filename:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                filename = f"{timestamp}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                product.image_filename = filename
        
        db.session.commit()
        return redirect(url_for('admin_products'))
    return render_template('admin/edit_product.html', product=product)


@app.route('/admin/product/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], product.image_filename))
    except:
        pass
    db.session.delete(product)
    db.session.commit()
    return redirect(url_for('admin_products'))


@app.route('/admin/order/<int:order_id>/status', methods=['POST'])
@login_required
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = request.form['status']
    db.session.commit()
    return redirect(url_for('admin_orders'))


@app.route('/admin/feedback/<int:feedback_id>/approve', methods=['POST'])
@login_required
def approve_feedback(feedback_id):
    feedback = Feedback.query.get_or_404(feedback_id)
    feedback.approved = True
    db.session.commit()
    return redirect(url_for('admin_feedback'))


@app.route('/admin/feedback/<int:feedback_id>/unapprove', methods=['POST'])
@login_required
def unapprove_feedback(feedback_id):
    feedback = Feedback.query.get_or_404(feedback_id)
    feedback.approved = False
    db.session.commit()
    return redirect(url_for('admin_feedback'))


@app.route('/admin/feedback/<int:feedback_id>/delete', methods=['POST'])
@login_required
def delete_feedback(feedback_id):
    feedback = Feedback.query.get_or_404(feedback_id)
    db.session.delete(feedback)
    db.session.commit()
    return redirect(url_for('admin_feedback'))


@app.route('/admin/content', methods=['GET', 'POST'])
@login_required
def admin_content():
    settings = get_site_settings()
    if request.method == 'POST':
        text_fields = [
            'brand_name', 'hero_headline', 'hero_lead', 'home_about_title', 'home_about_text',
            'featured_title', 'featured_lead', 'feedback_title', 'feedback_lead',
            'about_page_title', 'about_page_lead', 'about_story_title', 'about_story_text',
            'about_mission_title', 'about_mission_text',
            'author_story_title', 'author_story_name', 'author_story_text',
            'gallery_title', 'gallery_lead', 'footer_text'
        ]
        for field in text_fields:
            setattr(settings, field, request.form.get(field, '').strip())

        url_fields = {
            'hero_image_url': 'hero_image',
            'home_about_image_1_url': 'home_about_image_1',
            'home_about_image_2_url': 'home_about_image_2',
            'about_story_image_url': 'about_story_image',
            'about_mission_image_url': 'about_mission_image',
            'author_story_image_url': 'author_story_image',
        }
        for form_name, attr in url_fields.items():
            url_value = request.form.get(form_name, '').strip()
            if url_value:
                setattr(settings, attr, url_value)

        file_fields = {
            'hero_image_file': 'hero_image',
            'home_about_image_1_file': 'home_about_image_1',
            'home_about_image_2_file': 'home_about_image_2',
            'about_story_image_file': 'about_story_image',
            'about_mission_image_file': 'about_mission_image',
            'author_story_image_file': 'author_story_image',
        }
        for form_name, attr in file_fields.items():
            uploaded = save_upload(request.files.get(form_name))
            if uploaded:
                setattr(settings, attr, uploaded)

        db.session.commit()
        flash('Site content saved.')
        return redirect(url_for('admin_content'))
    return render_template('admin/content.html', settings=settings)


def create_admin():
    with app.app_context():
        db.create_all()
        get_site_settings()
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password_hash=generate_password_hash('admin123')
            )
            db.session.add(admin)
            
            sample_products = [
                Product(
                    name='Pink Rose Bouquet',
                    description='Handmade crochet pink rose bouquet - perfect for gifts!',
                    price=45.99,
                    image_filename='https://coresg-normal.trae.ai/api/ide/v1/text_to_image?prompt=handmade%20crochet%20pink%20rose%20bouquet&image_size=square',
                    category='Flowers',
                    stock=10
                ),
                Product(
                    name='Crochet Teddy Bear',
                    description='Adorable pink crochet teddy bear, soft and cuddly!',
                    price=35.50,
                    image_filename='https://coresg-normal.trae.ai/api/ide/v1/text_to_image?prompt=cute%20pink%20crochet%20teddy%20bear&image_size=square',
                    category='Toys',
                    stock=8
                ),
                Product(
                    name='Pink Granny Square Blanket',
                    description='Cozy pink granny square blanket, handmade with love!',
                    price=89.99,
                    image_filename='https://coresg-normal.trae.ai/api/ide/v1/text_to_image?prompt=pink%20crochet%20granny%20square%20blanket&image_size=square',
                    category='Home Decor',
                    stock=5
                ),
                Product(
                    name='Crochet Flower Headband',
                    description='Beautiful pink flower headband, perfect for any occasion!',
                    price=19.99,
                    image_filename='https://coresg-normal.trae.ai/api/ide/v1/text_to_image?prompt=pink%20crochet%20flower%20headband&image_size=square',
                    category='Accessories',
                    stock=15
                )
            ]
            for product in sample_products:
                db.session.add(product)
            
            db.session.commit()


if __name__ == '__main__':
    create_admin()
    app.run(debug=True)
