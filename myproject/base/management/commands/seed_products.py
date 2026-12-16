"""
Adds a set of ready-made demo products (with artwork in static/images/product/).

    python manage.py seed_products

It is safe to run more than once – a product is only created when no product with the
same name exists yet.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from base.models import Category, Product

# category name -> list of (name, image, price, mrp, stock, description)
CATALOG = {
    'Electronics': [
        ('Wireless Noise-Cancelling Headphones', 'headphones.svg', 12999, 17999, 18,
         'Over-ear Bluetooth 5.3 headphones with hybrid active noise cancellation, 40-hour battery life, '
         'fast USB-C charging and plush memory-foam ear cushions. Switch to transparency mode with one tap '
         'and take calls with a built-in 4-mic array.'),
        ('Smart Watch Pro', 'smartwatch.svg', 8499, 11999, 25,
         'A bright AMOLED smartwatch that tracks heart rate, SpO2, sleep and 100+ workout modes. Get call and '
         'message alerts on your wrist, built-in GPS and up to 7 days of battery on a single charge. Water resistant to 5 ATM.'),
        ('Portable Bluetooth Speaker', 'speaker.svg', 3499, 4999, 30,
         'Room-filling 360° stereo sound with deep bass from a dual-driver design. IPX7 waterproof, 20 hours of '
         'playtime and a built-in mic for hands-free calls. Pair two speakers together for true stereo.'),
        ('Mechanical Gaming Keyboard', 'keyboard.svg', 5999, 7999, 12,
         'Hot-swappable mechanical keyboard with tactile switches, per-key RGB lighting and a sturdy aluminium '
         'top plate. Anti-ghosting, N-key rollover and a detachable USB-C cable make it perfect for gaming and typing alike.'),
    ],
    'Fashion': [
        ('Urban White Sneakers', 'sneakers.svg', 3299, 4499, 20,
         'Clean, minimal low-top sneakers in premium vegan leather with a cushioned insole and a durable '
         'rubber outsole. They look just as good with jeans as they do with chinos – an everyday essential.'),
        ('Classic Aviator Sunglasses', 'sunglasses.svg', 1499, 2499, 40,
         'Timeless metal-frame aviators with UV400 polarised lenses that cut glare and protect your eyes. '
         'Lightweight, adjustable nose pads and a hard case included.'),
        ('Men’s Denim Jacket', 'denim_jacket.svg', 2799, 3999, 14,
         'A rugged-yet-refined trucker jacket cut from 100% cotton denim with a soft wash, chest pockets and '
         'brushed-metal buttons. Layer it over a tee or a hoodie – it only gets better with age.'),
        ('Genuine Leather Bi-fold Wallet', 'wallet.svg', 999, 1499, 35,
         'Hand-stitched full-grain leather wallet with 8 card slots, 2 note compartments and a snap-button coin pocket. '
         'RFID-blocking lining keeps your cards safe. Slim enough for any pocket.'),
    ],
    'Sports & Fitness': [
        ('Non-Slip Yoga Mat (6mm)', 'yoga_mat.svg', 899, 1299, 50,
         'Extra-thick 6mm eco-friendly TPE yoga mat with a double-sided anti-slip texture that grips in every pose. '
         'Lightweight, easy to clean and comes with a carry strap.'),
        ('Adjustable Dumbbell Set (20 kg)', 'dumbbell.svg', 3999, 5499, 10,
         'Build the weight you need from 2 kg up to 20 kg with this easy-lock adjustable set. Anti-roll, '
         'knurled steel handles and chrome plates give a secure grip for every workout.'),
        ('Pro Badminton Racket Set', 'racket.svg', 1899, 2699, 22,
         'Graphite-shaft racket with a wide sweet spot and a head-heavy balance for powerful smashes. '
         'Includes a padded cover and 3 shuttlecocks. Great for club players and beginners.'),
        ('Insulated Sports Bottle (750ml)', 'bottle.svg', 799, 1099, 60,
         'Double-wall stainless steel bottle keeps drinks ice-cold for 24 hours or piping hot for 12. '
         'Leak-proof lid, wide mouth for ice cubes and a sweat-free powder-coated finish.'),
    ],
    'Beauty': [
        ('Matte Velvet Lipstick – Ruby Red', 'lipstick.svg', 599, 899, 45,
         'Highly pigmented, long-wear matte lipstick that glides on smoothly and never feels dry. Enriched with '
         'vitamin E and shea butter. A bold classic shade that flatters every skin tone.'),
        ('Vitamin C Brightening Serum', 'serum.svg', 799, 1199, 32,
         'A lightweight 10% Vitamin C serum with hyaluronic acid that fades dark spots, evens skin tone and '
         'boosts natural glow. Dermatologist tested and suitable for all skin types. 30 ml.'),
        ('Rose Water Face Mist', 'face_mist.svg', 349, 499, 70,
         'Refresh and hydrate your skin any time of day with this pure, alcohol-free rose water mist. '
         'Sets makeup, soothes irritation and instantly cools. 100 ml fine-spray bottle.'),
        ('Professional Makeup Brush Set (12 pcs)', 'brushes.svg', 1299, 1999, 18,
         'Twelve super-soft vegan-bristle brushes for foundation, powder, blush, contour and eyes. '
         'Ergonomic handles and sturdy ferrules that will not shed. Comes in a zip pouch.'),
    ],
    'Home & Kitchen Decor': [
        ('Ceramic Table Lamp', 'lamp.svg', 2199, 2999, 16,
         'A handcrafted ceramic base in deep teal topped with a warm linen shade that gives your room a soft, '
         'cosy glow. Fits any E27 bulb. Perfect for bedside tables, desks and living-room corners.'),
        ('Scented Soy Candle Set (3 pcs)', 'candles.svg', 749, 1099, 40,
         'Three hand-poured soy wax candles in reusable glass jars – lavender, rose and mint. Clean-burning '
         'cotton wicks and up to 35 hours of burn time each.'),
        ('Minimal Silent Wall Clock', 'wall_clock.svg', 1299, 1799, 28,
         'A 30 cm modern wall clock with a clean white dial, bold markers and a whisper-quiet sweep movement '
         'so you never hear a tick. Looks great in living rooms, offices and kitchens.'),
        ('Glass Flower Vase with Faux Blooms', 'vase.svg', 899, 1399, 26,
         'A hand-blown glass vase arranged with lifelike faux flowers that never wilt. A fuss-free way to add '
         'a pop of colour to a dining table, shelf or entryway.'),
    ],
}


class Command(BaseCommand):
    help = 'Create demo products (idempotent).'

    def handle(self, *args, **options):
        created = 0
        for cat_name, rows in CATALOG.items():
            category = Category.objects.filter(cname=cat_name).first()
            if not category:
                self.stdout.write(self.style.WARNING(f'Category "{cat_name}" not found - skipping its products.'))
                continue
            for name, image, price, mrp, stock, desc in rows:
                _, was_created = Product.objects.get_or_create(
                    pname=name,
                    defaults=dict(category=category, pdescription=desc, price=Decimal(price), mrp=Decimal(mrp),
                                  stock=stock, pimage=f'product/{image}'))
                created += was_created
        self.stdout.write(self.style.SUCCESS(f'Done - {created} new product(s) added.'))
