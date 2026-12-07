# Green Nest 🌿

**Green Nest** is a Django-based multi-seller marketplace for plants, flowers, fruit trees, agroforestry seedlings, and seeds tailored for Uganda. It uses Python (Django 5) and Bootstrap 5.

For a guided code tour, end-to-end workflow explanations, demo checklist, and current implementation limits, see [PROJECT_WALKTHROUGH.md](PROJECT_WALKTHROUGH.md).

---

## 🌟 Key Features

- **Multi-Seller Architecture:** Nurseries and small growers get their own shop front (`/sellers/<slug>/`), seller dashboard, order fulfilment manager, and payout contact fields. Automated seller payouts are not implemented.
- **Uganda-Tailored Payments:** MTN MoMo and Airtel Money request/status-check code, plus Cash on Delivery (COD). Development can simulate a payment when a gateway request fails; this is not a live charge or escrow service.
- **Uganda Delivery Logistics:** Pre-configured regional delivery zones (Kampala, Central, Eastern, Western, Northern), a delivery-fee lookup, and a pickup-point directory. Pickup is not yet fully connected to checkout/order records.
- **Plant-Specific Data:**
  - Potted sizes and seed packet variants
  - Freshness / Perishable indicators & guaranteed shipping windows
  - Fruit tree grafting status and plant age (months) / height (cm)
  - Seed packet germination rate (%), packaging, and expiry dates
  - Bulk-order quote requests are stored and shown to the relevant seller, with optional email delivery when configured.
- **Horticultural Guides:** Care-guide pages and a region/month **Uganda Planting Calendar**. Guide/calendar entries need to be entered in the admin; the seed command does not populate them.
- **Reviews & Ratings:** Reviews are limited to delivered order items, support optional photo proof, and are hidden from buyers until approved by an administrator.
- **Support & Operations:** Sellers can submit support/dispute tickets; administrators can track and resolve tickets, moderate reviews, and manage quote request statuses.
- **Modern Django Stack:** Custom user model with roles (`buyer`, `seller`, `admin`), `django-allauth`, `django-filter`, Bootstrap 5.3 CDN, and dual PostgreSQL/SQLite compatibility.

---

## 🚀 Getting Started

### 1. Requirements
- Python 3.11+ (Python 3.13 supported)
- SQLite (default for development) or PostgreSQL 14+

### 2. Environment Setup

Create and activate a virtual environment:
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Configuration (.env)
Copy the example environment file:
```bash
copy .env.example .env
```
Key variables in `.env`:
- `SECRET_KEY`: Django secret key
- `DEBUG`: Set to `True` for development, `False` for production
- `DB_ENGINE`: Default `django.db.backends.sqlite3` (or `django.db.backends.postgresql` with DB credentials)
- `MTN_MOMO_*`: MTN Uganda developer credentials (sandbox ready by default)
- `AIRTEL_*`: Airtel Africa developer credentials

### 4. Database Setup & Seeding

Apply database migrations:
```bash
python manage.py migrate
```

Seed all 30 Uganda plant/seed categories and 5 regional delivery zones:
```bash
python manage.py seed_data
```

Create an administrator account:
```bash
python manage.py createsuperuser
```

### 5. Run Development Server
```bash
python manage.py runserver
```

Open your browser to: **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

---

## 📂 Project Architecture

```
green_nest/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── green_nest/              # Project settings & URL routing
│   ├── settings/
│   │   ├── base.py          # Dual DB, auth, payments, apps
│   │   ├── dev.py           # Local debug settings
│   │   └── prod.py          # HTTPS, security headers
│   ├── urls.py
│   └── wsgi.py
├── accounts/                # Custom User (Buyer, Seller, Admin roles)
├── sellers/                 # SellerProfile, shop fronts, verification, dashboard
├── catalog/                 # Category, Product, Variant, ProductImage, Filters
│   └── management/commands/
│       └── seed_data.py     # 30 categories & Uganda delivery zones
├── cart/                    # Session cart with multi-seller grouping
├── orders/                  # Order, OrderItem, tracking, status updates
├── payments/                # Payment records, MTN MoMo & Airtel Money gateways
├── delivery/                # Regional zones (fees & transit days), pickup points
├── reviews/                 # Buyer reviews, star ratings, photo evidence
├── guides/                  # Care guides & Uganda regional planting calendar
├── templates/               # Complete Bootstrap 5 templates
└── static/                  # Custom CSS & JavaScript helpers
```

---

## 💳 Payment Gateway Details

### MTN MoMo Uganda Collections API
- **Endpoint:** Sandbox default (`https://sandbox.momodeveloper.mtn.com`)
- **Flow:**
  1. Requests OAuth token using API user & key.
  2. Issues `POST /collection/v1_0/requesttopay` with MSISDN (`256xxxxxxxxx`).
  3. Checks transaction status with `GET /collection/v1_0/requesttopay/{ref}`.
  4. Webhook listener at `/payments/momo/callback/`.

### Airtel Money Uganda API
- **Endpoint:** `https://openapi.airtel.africa`
- **Flow:**
  1. Authenticates via client credentials OAuth2.
  2. Submits collection request `POST /merchant/v2/payments/`.
  3. Webhook listener at `/payments/airtel/callback/`.

*Note: Development settings may simulate a successful payment when a gateway request fails; this does not make a real charge. Payment simulation is disabled in production settings.*

---

## 🌿 User Roles & Workflows

1. **Buyer Flow:**
   - Browse catalog by categories (Indoor, Outdoor, Fruit Trees, Seedlings, Seeds, Extras).
  - Filter by category, price (UGX), use type, bulk availability, grafted status, and seller district.
  - Add variant items to cart -> Checkout -> Enter delivery details -> Choose MTN MoMo, Airtel, or COD -> View seller-updated order statuses.
   - Leave a review and care feedback upon delivery.

2. **Seller Flow:**
   - Register a nursery / plant shop profile.
   - List plant products with multiple photos, variant pricing, bulk discounts, and plant age/height specifications.
   - Access **Seller Hub** to accept, prepare, dispatch, and mark orders delivered.
  - Save MoMo/Airtel payout contact numbers. Automated payouts are not implemented.

3. **Admin Flow:**
   - Access Django admin at `/admin/`.
   - Verify or suspend nursery seller accounts with one click.
  - Review orders and payment records, manage categories, and approve sellers/products. A dispute-resolution workflow is not implemented.
