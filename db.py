import os
from pymongo import MongoClient

MONGO_URI = os.environ.get(
    "MONGO_URI",
    "mongodb+srv://spidermanornot26_db_user:qQscp8mmaKPLlZQW@cluster0.khakd2d.mongodb.net/",
)

client = MongoClient(MONGO_URI)
db = client["my_herbaloils"]
products_col = db["products"]
orders_col = db["orders"]
reviews_col = db["reviews"]
users_col = db["users"]
counters_col = db["counters"]


def get_next_sequence(name):
    doc = counters_col.find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=True,
    )
    return doc["seq"]


def init_db():
    products_col.create_index("id", unique=True)
    products_col.create_index("slug", unique=True)
    orders_col.create_index("id", unique=True)
    orders_col.create_index("order_number", unique=True)
    users_col.create_index("id", unique=True)
    users_col.create_index("email", unique=True)

    if products_col.count_documents({}) == 0:
        seed_products = [
            {
                "id": get_next_sequence("product_id"),
                "name": "Cold-Pressed Rosemary Hair Oil",
                "slug": "cold-pressed-rosemary-hair-oil",
                "category": "Hair Care",
                "volume": "100 ml",
                "price": 24.99,
                "original_price": 29.99,
                "stock": 40,
                "badge": "Best Seller",
                "image_url": "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?auto=format&fit=crop&w=800&q=80",
                "short_desc": "100% pure steam-distilled rosemary infused in cold-pressed jojoba & castor oil for thicker, stronger hair.",
                "benefits": "Stimulates scalp circulation|Reduces hair fall|Adds natural shine",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Pure Lavender Essential Oil",
                "slug": "pure-lavender-essential-oil",
                "category": "Aromatherapy",
                "volume": "30 ml",
                "price": 18.50,
                "original_price": 22.00,
                "stock": 55,
                "badge": "Organic",
                "image_url": "https://images.unsplash.com/photo-1595981267035-7b04ca84a82d?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Therapeutic-grade French lavender oil for deep relaxation, restful sleep, and calming skin care.",
                "benefits": "Promotes deep sleep|Calms anxious mind|Soothes minor skin irritation",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Ayurvedic Bhringraj Scalp Elixir",
                "slug": "ayurvedic-bhringraj-scalp-elixir",
                "category": "Hair Care",
                "volume": "100 ml",
                "price": 28.00,
                "original_price": 34.00,
                "stock": 30,
                "badge": "Ayurvedic",
                "image_url": "https://images.unsplash.com/photo-1611073615830-9f76902c10fe?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Traditional slow-cooked infusion of Bhringraj, Amla, and Brahmi in virgin sesame oil.",
                "benefits": "Nourishes hair roots|Prevents premature greying|Deeply conditions dry scalp",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Rosehip & Saffron Glow Facial Oil",
                "slug": "rosehip-saffron-glow-facial-oil",
                "category": "Skin & Face",
                "volume": "50 ml",
                "price": 36.00,
                "original_price": 42.00,
                "stock": 22,
                "badge": "Luxury",
                "image_url": "https://images.unsplash.com/photo-1620916566398-39f1143ab7be?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Wild-harvested rosehip seed oil blended with Kashmiri saffron strands for radiant, even-toned skin.",
                "benefits": "Brightens dull complexion|Rich in Vitamin A & C|Non-comedogenic hydration",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Organic Tea Tree Purifying Oil",
                "slug": "organic-tea-tree-purifying-oil",
                "category": "Skin & Face",
                "volume": "30 ml",
                "price": 16.99,
                "original_price": 19.99,
                "stock": 60,
                "badge": "Pure",
                "image_url": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Australian Melaleuca alternifolia essential oil for blemish-prone skin and scalp clarifying.",
                "benefits": "Targets blemishes naturally|Clarifies oily scalp|Natural antibacterial",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Eucalyptus & Mint Relief Oil",
                "slug": "eucalyptus-mint-relief-oil",
                "category": "Wellness",
                "volume": "50 ml",
                "price": 21.00,
                "original_price": 25.00,
                "stock": 35,
                "badge": "Wellness",
                "image_url": "https://images.unsplash.com/photo-1515377905703-c4788e51af15?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Cooling blend of eucalyptus globulus and peppermint oil for muscle recovery and clear breathing.",
                "benefits": "Relieves muscle tension|Clears sinus congestion|Refreshing massage oil",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Sweet Almond & Vitamin E Body Oil",
                "slug": "sweet-almond-vitamin-e-body-oil",
                "category": "Skin & Face",
                "volume": "200 ml",
                "price": 26.50,
                "original_price": 31.00,
                "stock": 45,
                "badge": "Daily Care",
                "image_url": "https://images.unsplash.com/photo-1556228720-195a672e8a03?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Lightweight cold-pressed sweet almond oil enriched with natural tocopherol for silky-soft skin.",
                "benefits": "Locks in 24h moisture|Fast-absorbing & non-greasy|Safe for sensitive skin",
            },
            {
                "id": get_next_sequence("product_id"),
                "name": "Lemongrass & Cedarwood Diffuser Blend",
                "slug": "lemongrass-cedarwood-diffuser-blend",
                "category": "Aromatherapy",
                "volume": "30 ml",
                "price": 19.50,
                "original_price": 24.00,
                "stock": 50,
                "badge": "New",
                "image_url": "https://images.unsplash.com/photo-1600857544200-b2f666a9a2ec?auto=format&fit=crop&w=800&q=80",
                "short_desc": "Uplifting citrusy lemongrass balanced with grounding Himalayan cedarwood for home & studio.",
                "benefits": "Purifies indoor air|Boosts focus & mood|100% undiluted essential oils",
            },
        ]
        products_col.insert_many(seed_products)
