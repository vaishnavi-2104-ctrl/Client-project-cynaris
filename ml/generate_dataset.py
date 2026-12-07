"""
generate_dataset.py
Generates a realistic synthetic e-commerce product dataset with ~5000 records
across 12 categories. Run this once to create the base dataset.
"""

import os
import random
import pandas as pd
import numpy as np

random.seed(42)
np.random.seed(42)

CATEGORIES = {
    "Electronics": {
        "titles": [
            "Samsung Galaxy S23 Ultra 5G Smartphone",
            "Apple iPhone 15 Pro Max 256GB",
            "Sony WH-1000XM5 Wireless Headphones",
            "LG 55 inch 4K OLED Smart TV",
            "Dell XPS 15 Laptop Intel Core i9",
            "Apple MacBook Pro 14 inch M3 Chip",
            "JBL Charge 5 Portable Bluetooth Speaker",
            "Canon EOS R6 Mark II Mirrorless Camera",
            "iPad Air 5th Generation 64GB WiFi",
            "Bose QuietComfort 45 Noise Cancelling Headphones",
            "OnePlus 11 5G Smartphone 16GB RAM",
            "Sony PlayStation 5 Digital Edition",
            "Microsoft Xbox Series X 1TB Console",
            "Kindle Paperwhite 11th Generation",
            "GoPro HERO12 Black Action Camera",
            "Fitbit Charge 6 Health Fitness Tracker",
            "Apple Watch Series 9 GPS 45mm",
            "Nvidia GeForce RTX 4090 Graphics Card",
            "Logitech MX Master 3S Wireless Mouse",
            "Razer BlackWidow V4 Mechanical Keyboard",
            "Anker USB-C Hub 10-in-1 Multiport Adapter",
            "Western Digital 4TB External Hard Drive",
            "Samsung 970 EVO Plus 1TB NVMe SSD",
            "Acer Predator Helios 300 Gaming Laptop",
            "Motorola Edge 40 Pro 5G Android Phone",
        ],
        "descriptions": [
            "High-performance smartphone with advanced AI camera system and ultra-fast 5G connectivity.",
            "Professional-grade mirrorless camera with full-frame sensor and 8K video recording capability.",
            "Industry-leading noise cancellation headphones with 30-hour battery life and premium audio.",
            "Crystal clear 4K display with HDR support, smart home integration, and streaming apps built-in.",
            "Powerful laptop with latest generation processor, dedicated GPU, and long-lasting battery.",
            "Compact wireless speaker with 360-degree sound, waterproof design, and deep bass.",
            "Smartwatch with comprehensive health monitoring, ECG, blood oxygen, and GPS tracking.",
            "Gaming console with ultra-fast SSD, ray tracing graphics, and immersive 4K gaming experience.",
            "Action camera with HyperSmooth stabilization, waterproof housing, and 5.3K video.",
            "Fitness tracker with continuous heart rate monitoring, sleep tracking, and 7-day battery.",
        ]
    },
    "Clothing": {
        "titles": [
            "Levi's 501 Original Fit Men's Jeans",
            "Nike Air Force 1 Low White Sneakers",
            "Adidas Ultraboost 23 Running Shoes",
            "Women's Winter Puffer Jacket Hooded",
            "Ralph Lauren Classic Fit Polo Shirt",
            "Zara Premium Slim Fit Chinos Men",
            "H&M Floral Print Summer Dress Women",
            "Under Armour HeatGear Compression Shirt",
            "Columbia Fleece Zip Up Jacket Men",
            "Tommy Hilfiger Formal Dress Shirt White",
            "Champion Reverse Weave Hoodie Sweatshirt",
            "New Balance 574 Classic Sneakers",
            "Women's High Waist Yoga Leggings",
            "Carhartt Heavyweight Cotton Crewneck Sweatshirt",
            "Brooks Ghost 15 Running Shoes Women",
            "Patagonia Better Sweater Fleece Jacket",
            "Calvin Klein Slim Straight Fit Jeans",
            "Vans Old Skool Classic Skate Shoes",
            "Women's Midi Wrap Dress Floral Pattern",
            "Men's Waterproof Hiking Boots Ankle Support",
        ],
        "descriptions": [
            "Classic denim jeans with straight leg cut and durable cotton fabric for everyday wear.",
            "Iconic low-top sneakers with premium leather upper and Air-Sole cushioning for comfort.",
            "High-performance running shoes with Boost cushioning and breathable Primeknit upper.",
            "Warm insulated winter jacket with adjustable hood, zippered pockets, and water-resistant shell.",
            "Premium cotton polo shirt with embroidered logo, ribbed collar, and tailored fit.",
            "Moisture-wicking compression shirt that keeps you cool and dry during intense workouts.",
            "Soft fleece hoodie with kangaroo pocket, drawstring hood, and cozy interior.",
            "Lightweight yoga pants with four-way stretch fabric, hidden waistband pocket, and flatlock seams.",
            "Waterproof hiking boots with ankle support, cushioned insole, and durable rubber outsole.",
            "Slim-fit chinos made from stretch cotton blend with clean lines and versatile styling.",
        ]
    },
    "Home & Kitchen": {
        "titles": [
            "Instant Pot Duo 7-in-1 Electric Pressure Cooker",
            "Dyson V15 Detect Cordless Vacuum Cleaner",
            "KitchenAid Stand Mixer 5 Quart Artisan",
            "Ninja Foodi 10-in-1 XL Pro Air Fry Oven",
            "Vitamix 5200 Professional Blender",
            "Cuisinart 14 Cup Food Processor",
            "Le Creuset Enameled Cast Iron Dutch Oven",
            "Nespresso Vertuo Next Coffee Machine",
            "Shark Navigator Lift-Away Upright Vacuum",
            "iRobot Roomba 960 Robot Vacuum Cleaner",
            "Breville Barista Express Espresso Machine",
            "Lodge 10 Inch Cast Iron Skillet Pre-Seasoned",
            "Rubbermaid Brilliance Food Storage Containers Set",
            "Oxo Good Grips Stainless Steel Cookware Set",
            "Calphalon Premier Hard Anodized 10 Piece Cookware",
            "Philips Air Fryer XXL Digital",
            "Hamilton Beach 2-Way Brewer Coffee Maker",
            "Zojirushi NS-ZCC10 Neuro Fuzzy Rice Cooker",
            "All-Clad D3 Stainless Cookware Set 10 Piece",
            "Keurig K-Elite Single Serve Coffee Maker",
        ],
        "descriptions": [
            "Multi-use pressure cooker with 7 functions including slow cook, rice cooker, steamer, and more.",
            "Powerful cordless vacuum with laser detection, HEPA filter, and 60-minute run time.",
            "Professional stand mixer with 10-speed settings, tilt-head design, and multiple attachments.",
            "Versatile countertop oven that air fries, bakes, roasts, dehydrates, and more.",
            "High-performance blender with aircraft-grade stainless steel blades and variable speed control.",
            "Espresso machine with built-in grinder, steam wand, and precise temperature control.",
            "Pre-seasoned cast iron skillet for even heat distribution, oven-safe up to 500 degrees.",
            "Smart robot vacuum with multi-surface brushes, mapping technology, and automatic dirt disposal.",
            "Coffee maker that brews a full carafe or single travel mug with programmable timer.",
            "Rice cooker with fuzzy logic technology for perfectly cooked rice every time.",
        ]
    },
    "Books": {
        "titles": [
            "Atomic Habits by James Clear Paperback",
            "The Psychology of Money by Morgan Housel",
            "Rich Dad Poor Dad Financial Education Book",
            "Harry Potter Complete Collection Box Set",
            "The Alchemist Novel by Paulo Coelho",
            "Sapiens A Brief History of Humankind",
            "Think and Grow Rich by Napoleon Hill",
            "The 7 Habits of Highly Effective People",
            "Deep Work by Cal Newport Productivity",
            "Educated A Memoir by Tara Westover",
            "The Lean Startup by Eric Ries Business",
            "To Kill a Mockingbird Harper Lee Classic",
            "1984 by George Orwell Dystopian Novel",
            "The Great Gatsby F Scott Fitzgerald",
            "Zero to One Notes on Startups by Peter Thiel",
            "Becoming by Michelle Obama Autobiography",
            "The Power of Now by Eckhart Tolle",
            "Thinking Fast and Slow Daniel Kahneman",
            "The Subtle Art of Not Giving a F by Mark Manson",
            "Good to Great by Jim Collins Business Leadership",
        ],
        "descriptions": [
            "Groundbreaking guide on building good habits and breaking bad ones with proven strategies.",
            "Comprehensive exploration of how money works and the psychology behind financial decisions.",
            "Classic personal finance book teaching the difference between assets and liabilities.",
            "Complete seven-book fantasy series following Harry Potter through Hogwarts adventures.",
            "Philosophical novel about a young shepherd's journey to find his personal legend.",
            "Brief history of humankind from ancient ancestors to modern civilization and beyond.",
            "Timeless principles for achieving success and wealth through positive thinking and action.",
            "Powerful lessons for personal and professional effectiveness based on universal principles.",
            "Argument for deep focused work in an increasingly distracted world of technology.",
            "Compelling memoir about growing up in a survivalist family and pursuing education.",
        ]
    },
    "Sports & Fitness": {
        "titles": [
            "Bowflex SelectTech 552 Adjustable Dumbbells",
            "Peloton Bike+ Indoor Stationary Cycling",
            "TRX All-in-One Suspension Training System",
            "Resistance Bands Set Heavy Duty Loop Bands",
            "NordicTrack Commercial 1750 Treadmill",
            "Yoga Mat Non-Slip 6mm Thick Premium",
            "Pull Up Bar Doorway No Screws Required",
            "Jump Rope Speed Cable Adjustable",
            "Foam Roller High Density Muscle Recovery",
            "Kettlebell Cast Iron 35 Pounds",
            "Battle Rope Exercise Training Rope Anchor",
            "Weight Bench Adjustable FID for Home Gym",
            "Massage Gun Deep Tissue Percussion Therapy",
            "Ab Roller Wheel Core Strength Training",
            "Skipping Rope Weighted Training Cardio",
            "Boxing Gloves Training Heavy Bag MMA",
            "Ankle Weights Adjustable Leg Weights Set",
            "Exercise Ball Anti-Burst Swiss Balance Ball",
            "Swim Goggles Anti Fog UV Protection",
            "Cycling Helmet Road Bike Lightweight",
        ],
        "descriptions": [
            "Adjustable dumbbells that replace 15 sets of weights with quick dial system from 5 to 52 pounds.",
            "Indoor cycling bike with live and on-demand classes, automatic resistance adjustment.",
            "Full-body suspension training system using bodyweight for hundreds of exercise variations.",
            "Heavy-duty resistance bands for strength training, stretching, and physical therapy rehabilitation.",
            "Motorized treadmill with incline, speed range, and interactive training programs.",
            "Non-slip yoga mat with alignment lines, moisture-wicking surface, and carrying strap.",
            "Doorway pull-up bar requiring no screws that supports multiple grip positions.",
            "Professional foam roller for myofascial release and deep tissue muscle recovery.",
            "Cast iron kettlebell with flat base and smooth handle for a variety of strength exercises.",
            "Percussion massage gun with multiple attachments and variable speed settings for recovery.",
        ]
    },
    "Beauty & Personal Care": {
        "titles": [
            "Dyson Supersonic Hair Dryer Professional",
            "CeraVe Moisturizing Cream Face and Body",
            "Olaplex No 3 Hair Perfector Treatment",
            "Neutrogena Hydro Boost Water Gel Moisturizer",
            "Maybelline Sky High Mascara Waterproof",
            "The Ordinary Niacinamide 10% Zinc 1% Serum",
            "L'Oreal Paris Revitalift Triple Power Serum",
            "Foreo Luna 3 Facial Cleansing Brush",
            "Clinique Moisture Surge 72 Hour Auto Replenishing",
            "MAC Studio Fix Fluid SPF 15 Foundation",
            "Urban Decay Naked Eyeshadow Palette",
            "Fenty Beauty Pro Filt'r Foundation",
            "NARS Blush Orgasm Cheek Color",
            "Sunday Riley Good Genes Lactic Acid Treatment",
            "Tatcha The Water Cream Oil Free Moisturizer",
            "Bioderma Micellar Water Sensibio H2O",
            "Dove Beauty Bar Sensitive Skin Soap",
            "Pantene Pro V Daily Moisture Renewal Shampoo",
            "OGX Argan Oil of Morocco Extra Strength Serum",
            "Philips Norelco Shaver 9300 Electric Razor",
        ],
        "descriptions": [
            "Professional hair dryer with intelligent heat control, magnetic attachments, and fast drying.",
            "Gentle moisturizing cream with hyaluronic acid and ceramides for all skin types.",
            "Reparative hair treatment that reduces breakage and improves shine in one easy step.",
            "Lightweight water gel moisturizer with hyaluronic acid for plump hydrated skin.",
            "Buildable waterproof mascara with extending wand for dramatic length and volume.",
            "Niacinamide serum that minimizes pores, brightens skin, and controls oil production.",
            "Anti-aging serum with vitamin C, hyaluronic acid, and pro-xylane for firmer skin.",
            "Silicone facial cleansing brush with 16 intensities for deep pore cleansing.",
            "Oil-free moisturizer with hyaluronic acid spheres that continuously release hydration.",
            "Full coverage foundation with SPF protection and natural finish for all day wear.",
        ]
    },
    "Toys & Games": {
        "titles": [
            "LEGO Technic Bugatti Chiron 42083 Set",
            "Monopoly Classic Board Game Family",
            "Barbie Dreamhouse Playset 2023",
            "Hot Wheels 20 Car Gift Pack Toy Cars",
            "Fisher Price Little People School Bus",
            "Play-Doh Ultimate Color Collection 65 Cans",
            "Nerf Elite 2.0 Commander Blaster",
            "Nintendo Switch Lite Console Yellow",
            "Jenga Classic Game Wooden Blocks",
            "Uno Card Game Family Party 2 to 10 Players",
            "Funko Pop Marvel Avengers Figure Set",
            "Melissa Doug Wooden Puzzles Set",
            "Kinetic Sand 6 Pound Bag Moldable",
            "Rubik's Cube 3x3 Original Classic",
            "LEGO Creator Expert Big Ben 10253",
            "Paw Patrol Mission Cruiser Toy Vehicle",
            "Transformers Optimus Prime G1 Figure",
            "Risk Classic Strategy Board Game",
            "Catan Board Game Strategy Resource Trading",
            "Magna-Tiles Clear Colors 100 Piece Set",
        ],
        "descriptions": [
            "Advanced LEGO Technic building set with working engine, steering, and suspension system.",
            "Classic property trading board game for 2-6 players with updated tokens and rules.",
            "Three-story dollhouse with furniture, lights, sounds, and accessories for imaginative play.",
            "Collection of die-cast metal toy cars with different styles and colors for racing fun.",
            "Wooden building blocks set with 48 stacking pieces for hand-eye coordination development.",
            "Colorful modeling compound set with tools for creative sculpting and imaginative play.",
            "High-performance foam dart blaster with slam-fire action and 12-dart drum magazine.",
            "Portable gaming console with touch screen, long battery, and access to Nintendo game library.",
            "Classic wooden block stacking game for 2 or more players that tests steady hands.",
            "Card game where players match colors and numbers, with action cards for strategic play.",
        ]
    },
    "Automotive": {
        "titles": [
            "NOCO Genius BOOST HD GB70 Jump Starter",
            "Armor All Car Care Gift Pack Cleaning",
            "Garmin Drive 55 GPS Navigator 5 Inch",
            "Chemical Guys Complete Car Wash Kit",
            "WeatherTech Floor Mats Custom Fit All Weather",
            "Black Decker 20V MAX Cordless Drill Driver",
            "Meguiar's Complete Car Care Kit Detailing",
            "Thule Roof Rack Crossbar System",
            "Dash Cam Front Rear 4K UHD Dual Camera",
            "OBD2 Scanner Bluetooth Car Diagnostic Tool",
            "Rain-X Latitude Water Repellency Wiper Blades",
            "K&N Engine Air Filter High Performance",
            "Car Phone Mount Magnetic Dashboard Holder",
            "Turtle Wax Ice Car Wax and Sealant",
            "DEWALT 1/2 Inch Drive Impact Wrench 20V",
            "Bridgestone Potenza Sport High Performance Tire",
            "BFGoodrich All-Terrain KO2 Truck Tire",
            "Bosch AGM Premium Automotive Battery",
            "Lucas Oil Treatment Engine Oil Supplement",
            "3M Headlight Restoration Kit Complete",
        ],
        "descriptions": [
            "Portable lithium jump starter that can jump start vehicles up to 20 times on a single charge.",
            "Complete car care kit with protectant, cleaner, tire foam, and glass cleaner.",
            "GPS navigator with real-time traffic, speed limit alerts, and voice-activated navigation.",
            "Complete car wash kit with shampoo, wax, wheel cleaner, and microfiber towels.",
            "Custom-fit floor mats providing maximum interior protection from dirt, mud, and spills.",
            "Front and rear dash camera with 4K recording, night vision, and G-sensor impact detection.",
            "Bluetooth OBD2 scanner that reads and clears engine trouble codes on any vehicle.",
            "High-performance replacement wiper blades with water repellent coating for clear visibility.",
            "Washable and reusable high-flow air filter for increased engine performance and fuel economy.",
            "Magnetic phone mount with strong magnets that securely holds phones on any surface.",
        ]
    },
    "Health & Wellness": {
        "titles": [
            "Omron Blood Pressure Monitor Upper Arm",
            "Withings Body+ Smart Digital Scale WiFi",
            "Theragun Prime Percussive Therapy Device",
            "Optimum Nutrition Gold Standard 100% Whey Protein",
            "Garden of Life Multivitamin Whole Food",
            "Nordic Naturals Ultimate Omega Fish Oil",
            "Vitamix FoodCycler FC-50 Nutrient Recycler",
            "Instant Pot Pro Plus Smart Programmable",
            "NeilMed Sinus Rinse Complete Kit",
            "Philips Sonicare ProtectiveClean Toothbrush",
            "COSORI Air Purifier for Large Room",
            "Doctor's Best High Absorption Magnesium",
            "Nature Made Vitamin D3 2000 IU Softgels",
            "Probiotic 50 Billion CFU Daily Formula",
            "Melatonin 10mg Fast Dissolve Sleep Aid",
            "Blood Glucose Monitor Kit Diabetic Testing",
            "RENPHO Smart Body Fat Scale BMI",
            "TheraBand Resistance Band Set Physical Therapy",
            "Cold Therapy Ice Pack Reusable Gel Pack",
            "Himalayan Salt Lamp Natural Glow Mood",
        ],
        "descriptions": [
            "Clinically validated upper arm blood pressure monitor with large display and irregular heartbeat detection.",
            "Smart scale measuring body weight, fat, water, muscle mass, and bone density with app sync.",
            "Percussive therapy device with 16mm amplitude for deep muscle treatment and recovery.",
            "High-quality whey protein powder with 24g protein per serving, low sugar, and multiple flavors.",
            "Certified organic whole food multivitamin with probiotics and enzymes for complete nutrition.",
            "Concentrated omega-3 fish oil with high EPA and DHA for heart and brain health support.",
            "Smart toothbrush with pressure sensor, timer, and multiple brushing modes for optimal clean.",
            "HEPA air purifier removing 99.97% of dust, pollen, smoke, and other airborne particles.",
            "High-absorption magnesium supplement for muscle function, sleep quality, and nerve health.",
            "Smart body scale with 13 essential body composition measurements and free app integration.",
        ]
    },
    "Office Products": {
        "titles": [
            "HP LaserJet Pro M404n Monochrome Printer",
            "Brother HL-L2350DW Wireless Laser Printer",
            "Fellowes Powershred 99Ci 100% Jam Proof Shredder",
            "AmazonBasics High-Back Mesh Office Chair",
            "Steelcase Leap V2 Ergonomic Office Chair",
            "BIC Round Stic Ballpoint Pens 60 Count",
            "Moleskine Classic Notebook Hard Cover",
            "Avery Easy Peel Return Address Labels",
            "Swingline Electric Stapler Premium",
            "3M Post-it Notes Original Canary Yellow",
            "Expo Low Odor Dry Erase Markers Chisel Tip",
            "HP 61 Ink Cartridge Combo Pack Black Tri Color",
            "Scotch Magic Tape Invisible Matte Finish",
            "Staples Arc Customizable Notebook System",
            "Quartet Glass Whiteboard Desktop Easel",
            "Ergotron LX Desk Mount Monitor Arm",
            "LX Premium Mesh Back Office Chair Arms",
            "Pilot G2 Premium Gel Pens Fine Point",
            "Pendaflex SureHook Reinforced Hanging Folders",
            "Fellowes Cosmic 2 95 Laminator Machine",
        ],
        "descriptions": [
            "Fast monochrome laser printer with wired network connectivity and mobile printing capabilities.",
            "Wireless compact laser printer with duplex printing, mobile device printing, and toner save mode.",
            "Professional cross-cut shredder with jam-proof technology, shredding 18 sheets at a time.",
            "High-back mesh office chair with lumbar support, adjustable armrests, and breathable back.",
            "Ergonomic task chair with adjustable seat depth, lumbar support, and flexible recline.",
            "Smooth ballpoint pens with comfortable grip, medium point, and long-lasting black ink.",
            "Classic ruled notebook with 240 pages, pocket, and elastic closure for professional note-taking.",
            "Smooth gel ink pens with comfortable rubber grip and retractable design for smooth writing.",
            "Laminator for documents up to 9 inches wide with auto-shutoff and jam release mechanism.",
            "Monitor arm with full articulation, easy height adjustment, and cable management system.",
        ]
    },
    "Food & Grocery": {
        "titles": [
            "Starbucks Pike Place Medium Roast Coffee",
            "Kirkland Signature Colombian Coffee Medium Roast",
            "Quaker Old Fashioned Oats 10 Pound Bag",
            "Amazon Fresh Organic Extra Virgin Olive Oil",
            "KIND Dark Chocolate Nuts Bars 24 Count",
            "Clif Bar Variety Pack Energy Bars 24 Count",
            "Optimum Nutrition Serious Mass Weight Gainer",
            "Green Tea Bags Organic Ceremonial Grade",
            "McCormick Spice Cabinet Gift Set 24 Jars",
            "Olipop Sparkling Tonic Variety Pack 12 Cans",
            "RXBAR Protein Bar Variety Pack 24 Count",
            "MadeGood Granola Bars Variety Pack",
            "Nuts.com Mixed Nuts Roasted Salted Variety",
            "Amy's Organic Soups Lentil Vegetable",
            "Honey Nut Cheerios Cereal Large Size Box",
            "Ghirardelli Chocolate Premium Assortment Box",
            "Keurig K-Cup Pods Variety Pack 100 Count",
            "LaCroix Sparkling Water Variety Pack",
            "Bob's Red Mill Protein Powder Vanilla",
            "Trader Joe's Almond Butter Creamy Unsalted",
        ],
        "descriptions": [
            "Smooth medium roast coffee with subtle notes of cocoa and praline, ground for drip brewers.",
            "100% Colombian Arabica coffee with rich medium roast flavor, available in bulk size.",
            "Whole grain oats for a nutritious and filling breakfast, free from artificial flavors.",
            "Cold-pressed extra virgin olive oil from certified organic olives with fruity fresh flavor.",
            "Nutritious whole grain granola bars with no gluten-containing ingredients and vitamins.",
            "Energy bars with whole food ingredients, balanced nutrition, and variety of natural flavors.",
            "High-calorie weight gainer powder with protein, carbohydrates, and essential nutrients.",
            "Premium ceremonial grade matcha green tea with smooth umami flavor and health benefits.",
            "Variety pack of sparkling water with natural flavors, zero calories, and no sweeteners.",
            "Protein bars with whole food ingredients, egg whites, and nuts for clean energy on the go.",
        ]
    },
    "Pet Supplies": {
        "titles": [
            "Royal Canin Breed Specific Dog Food",
            "IAMS Proactive Health Adult Dry Dog Food",
            "Purina Pro Plan High Protein Cat Food",
            "Whisker City Luxury Cat Condo Tree Tower",
            "KONG Classic Dog Chew Toy Rubber",
            "Frisco Orthopedic Dog Bed Memory Foam",
            "PetSafe Automatic Pet Feeder Smart Feed",
            "FURminator Deshedding Tool for Dogs",
            "Burt's Bees Natural Tearless Puppy Shampoo",
            "Chuckit Ultra Ball Launcher Dog Toy",
            "Nylabone Power Chew Dog Bone Flavored",
            "Petmate Two Door Training Retreat Dog Crate",
            "Aqueon LED MiniBow Kit Fish Aquarium",
            "Kaytee Clean and Cozy Small Animal Bedding",
            "PetSafe ScoopFree Ultra Self Cleaning Cat Litter",
            "Zesty Paws Omega 3 Salmon Fish Oil Dogs",
            "Halo Purely for Pets Holistic Dog Food",
            "Wellness Core Natural Grain Free Dog Food",
            "Greenies Dental Chews Treats for Dogs",
            "Arm Hammer for Pets Super Deodorizing Spray",
        ],
        "descriptions": [
            "Breed-specific dry dog food formulated with precise nutritional balance for optimal health.",
            "Complete adult dog food with real chicken as first ingredient for healthy muscles and energy.",
            "High-protein cat food with real salmon, chicken, or turkey for lean muscle development.",
            "Multi-level cat tree with plush platforms, scratching posts, and hanging toys for cats.",
            "Classic rubber chew toy that can be stuffed with treats to keep dogs entertained for hours.",
            "Orthopedic dog bed with memory foam for joint support and pressure relief during sleep.",
            "Smart automatic pet feeder with app control, programmable feeding schedule, and portion control.",
            "Deshedding tool that reduces shedding by up to 90% with stainless steel edge and skin guard.",
            "Natural tearless puppy shampoo with gentle formula, beeswax, and honey for soft coat.",
            "Automatic dog ball launcher that lets your dog play fetch independently at multiple distances.",
        ]
    }
}

def generate_dataset(n_samples: int = 5000, output_path: str = None) -> pd.DataFrame:
    records = []
    categories = list(CATEGORIES.keys())

    # Distribute samples across categories
    per_category = n_samples // len(categories)
    extra = n_samples % len(categories)

    product_id = 1
    for i, category in enumerate(categories):
        count = per_category + (1 if i < extra else 0)
        titles = CATEGORIES[category]["titles"]
        descs = CATEGORIES[category]["descriptions"]

        for _ in range(count):
            title = random.choice(titles)
            # Add slight variation to avoid exact duplicates
            variations = [
                f"{title}",
                f"{title} - Best Seller",
                f"Premium {title}",
                f"{title} 2024 Edition",
                f"Top Rated {title}",
                f"{title} Value Pack",
                f"New {title}",
                f"{title} Pro Version",
            ]
            final_title = random.choice(variations)

            desc = random.choice(descs)
            # Augment description slightly
            augments = [
                f"{desc} Free shipping with Prime membership.",
                f"{desc} Satisfaction guaranteed or money back.",
                f"{desc} Trusted by millions of customers worldwide.",
                f"{desc} Award-winning design and quality.",
                f"{desc} Expert recommended for best results.",
                f"{desc} Available in multiple colors and sizes.",
                f"{desc} Limited time offer with bundle discount.",
                f"{desc}",
            ]
            final_desc = random.choice(augments)

            price = round(random.uniform(5.99, 999.99), 2)
            rating = round(random.uniform(3.0, 5.0), 1)
            reviews = random.randint(50, 50000)

            records.append({
                "product_id": product_id,
                "product_title": final_title,
                "description": final_desc,
                "category": category,
                "price": price,
                "rating": rating,
                "num_reviews": reviews,
            })
            product_id += 1

    df = pd.DataFrame(records)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Dataset saved to {output_path}: {len(df)} records, {df['category'].nunique()} categories")

    return df


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(base, "dataset", "raw", "products.csv")
    df = generate_dataset(5000, out)
    print(df["category"].value_counts())
    print(f"\nTotal records: {len(df)}")
