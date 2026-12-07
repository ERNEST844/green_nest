# Green Nest: Presentation Guide

A plan for presenting the project to your lecturer: what to run first, what to show, how it maps to the scorecard, and what to say when asked about gaps.

## 1. Pre-flight checklist (do this the day before)

Run from the project folder with the virtual environment active:

```powershell
python manage.py migrate
python manage.py seed_demo
python manage.py test
python smoke_check.py
python manage.py runserver
```

- Set a unique `DEMO_PASSWORD` of at least 16 characters in `.env` before running `seed_demo`. The command requires it and prints the demo credentials after seeding; never commit the password or reuse it elsewhere.
- [ ] `migrate` finishes with no errors (it adds the new order-number column and numbers any old orders).
- [ ] `test` reports **OK** (35 tests expected) and `smoke_check.py` shows no server errors and no broken links.
- [ ] Log in as each demo user and click through once (logins are printed by `seed_demo`).
- [ ] **Replace the placeholder product photos** with real ones: run `python manage.py fetch_demo_photos` (downloads freely licensed photos and writes the credits to `media/photo_credits.txt`), look at every product, and swap any you dislike from the seller's *Edit product* page. You can also put your own photos in a folder named like `demo_photos/peace-lily-spathiphyllum.jpg` and run `python manage.py fetch_demo_photos --folder demo_photos`.
- [ ] Confirm the contact details in the footer and on `/contact/` are the real ones (phone `+256 704 511 997`, `greennest@mail.com`). If your own `.env` sets `CONTACT_EMAIL` or `CONTACT_PHONE`, those win.
- [ ] Decide how you will show payments (section 4) and rehearse that exact path.
- [ ] Optional: set `HOME_VIDEO_EMBED_URL` in `.env` to a YouTube embed link so the home page shows a video.
- [ ] Check the site on your phone (it should be responsive).
- [ ] Search the web for other businesses called "Green Nest" so you can answer a question about the name.
- [ ] Do not share your real `.env` file or API keys.

## 2. Demo accounts (created by `seed_demo`)

| Role | Username | Use it to show |
| --- | --- | --- |
| Admin | `demo_admin` | Approving sellers and products, moderating reviews, quotes, tickets, all orders |
| Seller | `greenleaf_seller` | Seller Hub, product management, the cash-on-delivery order waiting to be fulfilled |
| Seller | `mukono_seeds` | A second shop, seeds and supplies |
| Buyer | `demo_buyer` | Order history, order numbers, the delivered order with a review |
| Buyer | `demo_buyer2` | A fresh buyer: use this one for the live checkout |

All use the password configured as `DEMO_PASSWORD` and printed by the command. Use a unique value for each deployment, share it privately, and change or delete these accounts before putting the site anywhere public.

## 3. Suggested 10 to 12 minute flow

1. **Introduce (1 min).** Green Nest is a marketplace for Ugandan nurseries and growers. It has verified sellers, local payments (MTN MoMo, Airtel Money, cash on delivery), and plant-specific information.
2. **Home page and brand (1 min).** Logo, categories, featured products, "How Green Nest works". Footer: About, Contact, FAQ, share buttons.
3. **Browse and filter (1 min).** Open *Shop*, filter by category, price and district, then open a product. Point out variants, stock, plant details (age, height, grafted, germination for seeds), reviews with an average rating, and the care guide link.
4. **Buy as `demo_buyer2` (3 min).** Add a variant to the cart, change the quantity, remove one item, check out, choose the delivery zone (the fee appears), pay. Show the **order number** on the confirmation page.
5. **Fulfil as a seller (2 min).** Log in as `greenleaf_seller`. The new-order notification shows the order number. Move the item through Accepted, Preparing, Dispatched, Delivered.
6. **Review (1 min).** As the buyer, leave a review on the delivered item. It stays hidden until moderated.
7. **Admin (2 min).** As `demo_admin`: approve the review, show the seller and product approval gates, bulk quote requests, support tickets, and the all-orders page.
8. **Guides and calendar (30 sec).** Show the planting calendar filtered by region and month.
9. **Wrap up (30 sec).** What is built, what is future work (section 6).

## 4. Payments: say exactly what is real

- **Cash on delivery** works end to end: stock is reserved, sellers are notified, the order gets a number.
- **MTN MoMo and Airtel Money** have real gateway code (request payment, check status, callbacks). In development mode (`ALLOW_PAYMENT_SIMULATION=True`), if the gateway cannot be reached the site **simulates** a successful payment so the demo can continue. This is switched off in production.
- Say so plainly: "In the demo the mobile money payment is simulated; the integration is built against the MTN and Airtel sandboxes." Do not call a simulated payment a real one.
- If you have sandbox credentials, put them in `.env` (see `.env.example`), switch simulation off, and rehearse a real sandbox payment. That is a stronger demo and improves the "payment works" score.

## 5. Scorecard map (76 marks)

This is a self-assessment estimate, not a final grade. Re-check it after you have run the site.

| Rubric area | Where to show it | Estimate |
| --- | --- | --- |
| Unique and innovative idea | Plant-specific data, Ugandan delivery zones, planting calendar, bulk quotes, moderation | 4/4 |
| Design and graphics | Logo, banner, category images, product photos (replace placeholders) | 3 to 4/4 |
| Clear language | Home, About, FAQ | 3 to 4/4 |
| Colours (max five) | Dark green, green, gold, orange, off-white | 3/4 |
| Name | "Green Nest" (check it is not already in use) | 3/4 |
| Company description and contact | `/about/`, `/contact/`, footer | 4/4 |
| Cart accepts shopping, clear products, pricing | Cart, product pages, UGX prices | 12/12 |
| Links work | `smoke_check.py` found no broken internal links; footer social links now work | 4/4 |
| Product arrangement, layout, cart behaviour | Categories, filters, pagination | 11/12 |
| Payment works | See section 4 | 2 to 3/4 |
| Brand image, target clientele | Consistent identity, UGX, MoMo/Airtel, districts | 7/8 |
| Logo, company info, FAQ | Logo, About, FAQ with search | 3 to 4/4 |
| Consistent readable font | One font family (Nunito) throughout | 4/4 |
| Multimedia and interactive | Gallery, live variant prices, planting calendar, FAQ search, share buttons, map, optional video | 3/4 |

Rough total: **about 66 to 70 out of 76.**

## 6. Be ready to discuss honestly

These are not built, and it is fine to present them as future work:

- Automatic refunds, and reconciling a payment that succeeds after stock runs out.
- Recording that cash was collected on delivery.
- Seller payouts (the data model exists, but no release workflow).
- Choosing a pickup point at checkout (the directory exists).
- Live delivery tracking.
- A full buyer-facing dispute system (sellers can open tickets; admins resolve them).

## 7. Likely questions and short answers

- **How do you stop fake or low-quality sellers?** Shops must be verified by an admin, and each new or changed listing needs approval before buyers see it.
- **How do you stop overselling?** Checkout locks the variants and re-checks live stock and prices; stock is deducted exactly once when payment (or cash-on-delivery) is confirmed.
- **Can a buyer cancel?** Yes, until a seller starts on it. Stock is restored and sellers are notified. Refunds for online payments are currently handled manually.
- **Why order numbers like GN-261207-7K3QX9?** They are unique, hard to guess, avoid look-alike characters, and are used in notifications and payment prompts. Internal ids are never the only thing a customer sees.
- **How is it secured?** Django's built-in protections (CSRF, password hashing, permission checks on every order and payment page), callbacks never trusted without verifying with the gateway, and secrets kept in `.env`.
- **What would you do next?** Real payment verification in production, refunds and payouts, pickup selection at checkout, and delivery tracking.
