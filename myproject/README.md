# ShopSphere – Django e-commerce project

## Run it
```bash
pip install -r requirements.txt
python manage.py migrate          # applies the new tables/columns (already applied in the bundled db.sqlite3)
python manage.py seed_products    # optional: (re)adds the 20 demo products – safe to run repeatedly
python manage.py runserver
```
Run the test-suite with `python manage.py test` (31 tests).

## What's new
**Shopping**
- Wishlist (heart on every product card, wishlist page, "save for later" from the cart)
- Product reviews & star ratings (one review per user, editable, rating breakdown)
- Sort (newest, price, top rated, name), price-range and in-stock filters, pagination – on Shop, Category and Search pages
- New *Shop* page, discounts (optional **MRP** field → "% OFF" badges and "You save"), low-stock / out-of-stock labels
- Recently viewed products, similar products, quantity picker, *Buy now*
- Search now matches name, description and category (and no longer crashes without a query)

**Cart & orders**
- Stock-aware cart (can't add/increment past stock; unavailable items block checkout)
- Cart actions are POST-only (safe), live cart & wishlist badges in the navbar
- Checkout validation (10-digit phone, 6-digit pincode), address pre-filled from your last order, race-safe stock deduction
- Order tracking timeline, **cancel order** (restores stock), **buy again**, order filters
- Phone numbers are now stored as text (keeps leading digits)

**Accounts**
- Forgot-password flow (emails print in the terminal – see `EMAIL_BACKEND` in settings.py)
- `?next=` redirect after login, unique email check, profile dashboard with stats and recent orders

**Other**
- Support page (FAQ + contact form saved to the admin) and About page
- Much improved Django admin (editable price/stock, order status actions, order items inline)
- Dark mode toggle, toast notifications, responsive design, new design system in `static/style.css`
- 20 new products with illustrated artwork in `static/images/product/`
- Fixes: deleted products no longer visible, checkout no longer crashes on bad input, 404 handling

Existing users, products, categories and orders are unchanged.
