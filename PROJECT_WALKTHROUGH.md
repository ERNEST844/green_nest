# Green Nest: Project Walkthrough

This guide is a study companion for understanding the running website and following its main code paths. It is also a presentation prep guide: it distinguishes implemented behavior from demo behavior and unfinished production work.

## 1. Project in one minute

Green Nest is a Django marketplace for Uganda-based plant and seed sellers. Buyers browse public listings, select a product variant, add it to a session cart, check out, choose a payment method, and track seller-updated order-item statuses. Sellers maintain a shop and listings. Platform staff verify sellers and approve products.

It is a server-rendered Django application, not a separate React frontend and REST API. Django views query models and render templates; Bootstrap and the local CSS provide the interface.

## 2. Run it locally

From the project directory in Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. The default database is SQLite. Development settings are selected by `manage.py`; they enable payment simulation when an external gateway request fails. Production settings disable simulation and require a real secret key.

Useful checks:

```powershell
python manage.py check
python manage.py test
```

`seed_data` creates or updates 30 categories and five regional delivery zones. It does not create demo users, sellers, products, care guides, or planting-calendar entries. Those must be added through the site/admin before those parts of a presentation have data.

## 3. How a request moves through the code

```mermaid
flowchart LR
    Browser --> RootURLs[green_nest/urls.py]
    RootURLs --> AppURLs[App urls.py]
    AppURLs --> View[View function]
    View --> Form[Form validation]
    View --> Model[Model and business rules]
    Model --> Database[(SQLite or PostgreSQL)]
    View --> Template[Django template]
    Template --> Browser
    Browser --> Static[CSS, JavaScript, media]
```

When tracing a feature, follow this order:

1. Find the route in the app's `urls.py`.
2. Follow it to the view in `views.py`.
3. Check form validation and model methods/querysets.
4. See which template renders the result.
5. Check tests for the expected behavior.

The global URL router is [green_nest/urls.py](green_nest/urls.py). App routes are divided among [catalog/urls.py](catalog/urls.py), [accounts/urls.py](accounts/urls.py), [sellers/urls.py](sellers/urls.py), [cart/urls.py](cart/urls.py), [orders/urls.py](orders/urls.py), [payments/urls.py](payments/urls.py), [delivery/urls.py](delivery/urls.py), [reviews/urls.py](reviews/urls.py), and [guides/urls.py](guides/urls.py).

## 4. App map

| App | Responsibility | Start reading here |
| --- | --- | --- |
| `accounts` | Custom user roles, registration, profile | [accounts/models.py](accounts/models.py), [accounts/views.py](accounts/views.py) |
| `sellers` | Shop profiles, seller dashboard, seller verification, product approvals | [sellers/models.py](sellers/models.py), [sellers/views.py](sellers/views.py) |
| `catalog` | Categories, public products, variants/prices/stock, images, filters | [catalog/models.py](catalog/models.py), [catalog/views.py](catalog/views.py), [catalog/forms.py](catalog/forms.py) |
| `cart` | Session cart and availability/quantity validation | [cart/cart.py](cart/cart.py), [cart/views.py](cart/views.py) |
| `orders` | Checkout, order records, seller fulfillment statuses | [orders/models.py](orders/models.py), [orders/views.py](orders/views.py) |
| `payments` | Payment records, MTN/Airtel gateway adapters, stock deduction on confirmation | [payments/models.py](payments/models.py), [payments/views.py](payments/views.py), [payments/services.py](payments/services.py) |
| `delivery` | Delivery zones/fees and pickup-point directory | [delivery/models.py](delivery/models.py), [delivery/views.py](delivery/views.py) |
| `reviews` | Delivered-purchase reviews and optional photo proof | [reviews/models.py](reviews/models.py), [reviews/views.py](reviews/views.py) |
| `guides` | Care guides and region/month planting calendar | [guides/models.py](guides/models.py), [guides/views.py](guides/views.py) |

The `templates/` directory contains the HTML; `static/css/main.css` and `static/js/main.js` contain local frontend assets. Uploaded images and other user media live under `media/` in development.

## 5. Core data model

```mermaid
erDiagram
    USER ||--o| SELLER_PROFILE : owns
    SELLER_PROFILE ||--o{ PRODUCT : lists
    CATEGORY ||--o{ PRODUCT : classifies
    CATEGORY ||--o{ CATEGORY : contains
    PRODUCT ||--o{ VARIANT : offers
    PRODUCT ||--o{ PRODUCT_IMAGE : displays
    USER ||--o{ ORDER : places
    DELIVERY_ZONE o|--o{ ORDER : serves
    ORDER ||--|{ ORDER_ITEM : contains
    VARIANT o|--o{ ORDER_ITEM : fulfills
    SELLER_PROFILE o|--o{ ORDER_ITEM : fulfills
    ORDER ||--o| PAYMENT_RECORD : has
    ORDER_ITEM ||--o| REVIEW : may_receive
    CATEGORY o|--o{ CARE_GUIDE : describes
    PRODUCT o|--o{ CARE_GUIDE : describes
    CATEGORY o|--o{ PLANTING_CALENDAR : recommends
```

Important concepts:

- A `Product` is the listing; each sellable size/pack/price is a `Variant`. Stock quantity is stored on the variant, not the product.
- Product images are separate `ProductImage` rows so a listing can have multiple ordered images and a primary image.
- An `Order` is the buyer's checkout; `OrderItem` stores a snapshot of product/variant name, unit price, and quantity for each seller's fulfillment.
- `PaymentRecord` is one-to-one with an order. It stores the method, amount, status, phone, and gateway reference.
- A buyer can review an order item only after delivery; the one-to-one relation prevents a second review for that same item.

## 6. Buyer journey

1. Visit `/` for featured listings and categories, or `/products/` to browse.
2. Browse a category at `/category/<slug>/`. Public products must be active and belong to a verified, non-suspended seller. Indoor/Outdoor parent pages also use the product's `use_type`.
3. Open `/products/<slug>/` to inspect photos, variant options, stock, price, seller, and product information.
4. Add a variant to `/cart/`. The cart session stores variant IDs and quantities; it reads current prices and availability from the database rather than trusting an old browser price.
5. Submit `/orders/checkout/`. Checkout re-reads and locks variants, checks that products are still purchasable and stock is sufficient, recalculates totals, then creates an order and its items.
6. Continue to `/payments/initiate/`. MTN MoMo/Airtel status is checked with the provider; confirmed payments invoke the stock service. COD reserves stock when the COD order is confirmed.
7. View the order under `/orders/history/` or `/orders/<id>/`. Sellers update item statuses; the buyer sees those updates on the order page.
8. After an item is marked delivered, its buyer may submit one review with optional photo proof.

Catalog filters currently cover category, indoor/outdoor use type, min/max variant price, seller district, bulk availability, and grafted status. There is no sunlight filter yet.

## 7. Seller and administrator journey

### Seller

1. Register at `/accounts/register/` and select the seller role.
2. Complete the shop profile at `/sellers/register/`. New seller profiles are not verified automatically.
3. After an admin verifies the shop, add products under `/my-products/add/` and manage them under `/my-products/`.
4. New listings are drafts or pending review. An admin must approve a pending listing before public buyers can see it.
5. Sellers edit variants, prices, stock, descriptions, and up to six images. Changing a price or image on an active/paused listing returns it to pending review.
6. Work incoming order items from `/orders/seller/orders/`: pending, accepted, preparing, dispatched, delivered. The server only allows forward movement and restricts each update to the item's seller.

### Administrator

- `/admin/` is Django's built-in administration site. A superuser is promoted to the platform-admin role by the custom `User.save()` behavior.
- `/sellers/admin/sellers/` is the platform workflow for verifying/revoking/suspending shops.
- `/sellers/admin/products/` is the platform workflow for approving, rejecting, and pausing products.
- Categories, guides, calendar entries, orders, payments, and other registered models can also be managed through Django admin.

## 8. Payment and stock logic

For online payments, the intended path is:

```text
Checkout creates pending Order and OrderItems
    -> PaymentRecord is created as pending
    -> MTN/Airtel request is sent
    -> status page or callback asks the provider for the real status
    -> mark_payment_success() atomically deducts stock and marks the order paid
```

`mark_payment_success()` is idempotent: a repeated confirmation does not deduct stock twice. Stock is decremented with a conditional database update so it cannot go below zero. Checkout also revalidates stock immediately before creating an order.

In development, `ALLOW_PAYMENT_SIMULATION` is enabled. A gateway request failure may be treated as a simulated success. Production settings disable this. A demo simulation is not evidence that a real mobile-money charge occurred.

COD uses a separate confirmation service to deduct/reserve stock when the COD order is placed. The `PaymentRecord` remains pending because cash has not yet been collected.

## 9. Run a supervisor demo

Prepare data first: run `python manage.py migrate`, set a unique `DEMO_PASSWORD` of at least 16 characters in the ignored `.env` file, then run `python manage.py seed_demo` (it also runs `seed_data`). That creates a demo admin, two verified sellers, twelve approved products with variants and stock, care guides, a planting calendar, pickup points, three sample orders (one delivered with reviews, one cash-on-delivery in progress, one unpaid), a bulk quote request and a support ticket. The command prints the demo logins (`demo_admin`, `greenleaf_seller`, `mukono_seeds`, `demo_buyer`, `demo_buyer2`) and the configured password. Never commit or reuse that password; share it privately. Its product photos are placeholders: replace them with real photos from the seller's *Edit product* page.

Suggested presentation sequence:

1. Show the home/catalog and explain active listings and seller verification.
2. Open one product and explain why a product has variants, prices, and stock counts.
3. Add a variant to the cart, change quantity, and proceed to checkout.
4. Explain where checkout revalidates live stock and recalculates the amount.
5. Demonstrate development payment behavior without using real money; point out that simulated payment is development-only.
6. Open the order as the seller and advance an item through fulfillment statuses.
7. Show that a delivered order item can receive a review.
8. Finish in the admin seller/product approval pages and explain the approval gate.

If no product appears publicly, check all three conditions: product status is `active`, seller is verified, and seller is not suspended. Also confirm the product is assigned to the expected category/use type.

## 10. Code tour: files to open while presenting

| Question | File(s) |
| --- | --- |
| How does the browser route to a page? | [green_nest/urls.py](green_nest/urls.py), then that app's `urls.py` |
| What makes a product public? | [catalog/models.py](catalog/models.py) (`ProductQuerySet.public`, `is_purchasable`) |
| How does category/product browsing work? | [catalog/views.py](catalog/views.py), [catalog/filters.py](catalog/filters.py) |
| How does the cart avoid stale prices? | [cart/cart.py](cart/cart.py) |
| How is checkout validated? | [orders/forms.py](orders/forms.py), [orders/views.py](orders/views.py) |
| How does inventory change? | [payments/services.py](payments/services.py) |
| Where are gateway requests made? | [payments/gateways/mtn_momo.py](payments/gateways/mtn_momo.py), [payments/gateways/airtel_money.py](payments/gateways/airtel_money.py) |
| How do sellers update orders? | [orders/views.py](orders/views.py), [templates/orders/seller_orders.html](templates/orders/seller_orders.html) |
| Where do approval rules live? | [sellers/views.py](sellers/views.py), [catalog/forms.py](catalog/forms.py) |
| How is a delivered review restricted? | [reviews/views.py](reviews/views.py), [reviews/models.py](reviews/models.py) |

## 11. Implemented, partial, and not yet implemented

Implemented in the current code:

- Buyer and seller registration/profile basics, seller verification, product approval, and seller-owned product edits.
- Product variants, multiple images, stock counts, product/category browsing, and database-backed cart prices.
- Checkout, delivery-zone fee data, order records, seller-updated fulfillment stages, and online payment status checks.
- Development payment simulation, COD stock reservation, delivered-item reviews, care-guide pages, and planting-calendar filtering.
- Persisted bulk quote requests, seller dashboard notifications, ticket resolution, review moderation, and platform operations pages.

Partial or demo-only:

- **Mobile money:** Gateway request and status-check code exists, but real operation needs provider credentials, callback configuration, and end-to-end sandbox/live verification. Do not describe dev simulation as a real payment.
- **Payment/inventory exception:** If the gateway confirms a charge after stock has been exhausted, inventory deduction fails and the buyer is told to contact support. Automatic refund/reconciliation is not implemented.
- **Cash on delivery:** Stock is reserved at order placement, but there is no workflow to record that cash was later collected. The success page shows cash-on-delivery wording for COD orders.
- **Cancellation/refunds:** A buyer can cancel an order until a seller starts working on it; stock is put back and sellers are told. If it had been paid online, the order notes show "REFUND DUE", but the refund itself is manual: there is no automatic payment refund and no admin-side cancellation.
- **Bulk quote request:** Requests are persisted, displayed in the owning seller's dashboard and quote manager, and available to administrators. Email delivery is optional and requires configured email settings.
- **Review moderation:** New reviews are pending by default and hidden from public product pages until an administrator approves them. Administrators can approve or flag reviews in `/sellers/admin/reviews/`.
- **Support/disputes:** Sellers can submit tickets and administrators can move them through open, in-progress, and resolved statuses with a resolution note. This is not a full buyer-facing dispute/refund system.
- **Seller payouts:** Seller payout phone numbers and a `SellerPayout` model exist; an actual payout/release workflow is not implemented.
- **Pickup:** Pickup points have a directory, but checkout still requires a delivery zone/address and does not attach a selected `PickupPoint` to an order.
- **Guides/calendar content:** The pages/models exist, but content must be entered; `seed_data` does not populate them. `seed_demo` adds sample guides and calendar entries, which should be reviewed for agronomic accuracy before being presented as advice.
- **Order tracking:** Statuses are visible after sellers update them, but there is no live push tracking or delivery-driver tracking integration.

These are useful future-work topics to discuss honestly with a supervisor. Keep production payment, refund, and inventory guarantees separate from the development demonstration.

## 12. Terms to know

- **Product:** The listing buyers browse.
- **Variant:** A purchasable option (for example, a packet size) with its own price and stock.
- **Pending product:** Waiting for platform approval; not visible to buyers.
- **Public/purchasable product:** Active and owned by a verified, non-suspended seller.
- **Order item:** One seller's line inside a potentially multi-seller order.
- **Payment status:** `pending`, `successful`, or `failed`.
- **Order status:** Overall order lifecycle; each order item also has its own seller fulfillment status.
- **Migration:** A versioned database-schema change, applied with `python manage.py migrate`.