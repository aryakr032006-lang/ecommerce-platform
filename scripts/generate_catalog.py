"""Generate 108 ShopCore DB products, 432 multi-angle studio SVG images, and seed_data.sql."""

from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parent.parent
IMG_ROOT = ROOT / "static" / "images" / "products"
SEED_SQL = ROOT / "seed_data.sql"
DEMO_JS = ROOT / "static" / "demo_catalog.js"

CATEGORIES = [
    ("Electronics", "electronics"),
    ("Clothing", "clothing"),
    ("Home & Kitchen", "home-kitchen"),
    ("Audio & Wearables", "audio-wearables"),
    ("Footwear", "footwear"),
    ("Office & Desk", "office-desk"),
    ("Fitness & Outdoors", "fitness-outdoors"),
    ("Bags & Travel", "bags-travel"),
]

# Colorways (primary, secondary, accent, backdrop tint)
PALETTES = [
    ("#1e293b", "#334155", "#38bdf8", "#0f172a"),
    ("#1e1b4b", "#312e81", "#818cf8", "#111827"),
    ("#14532d", "#166534", "#34d399", "#052e16"),
    ("#7c2d12", "#9a3412", "#fb923c", "#1c1917"),
    ("#4c1d95", "#5b21b6", "#c084fc", "#1e1b4b"),
    ("#831843", "#9d174d", "#f472b6", "#1f2937"),
    ("#0f766e", "#115e59", "#2dd4bf", "#042f2e"),
    ("#374151", "#4b5563", "#facc15", "#111827"),
    ("#1d4ed8", "#2563eb", "#93c5fd", "#0f172a"),
    ("#3f3f46", "#52525b", "#f87171", "#18181b"),
]

# Catalog templates: (category_slug, archetype, base_name, sku_prefix, base_price, variants)
CATALOG_SPECS = [
    # Electronics (16 items, includes original ELEC-WH-001 & ELEC-MK-002)
    ("electronics", "headphones", "Wireless Headphones", "ELEC-WH", 99.99, [
        ("Wireless Headphones", "ELEC-WH-001", 99.99, 50),
        ("Studio Monitor Headphones", "ELEC-WH-002", 149.00, 34),
        ("ANC Travel Headphones", "ELEC-WH-003", 189.99, 28),
    ]),
    ("electronics", "keyboard", "Mechanical Keyboard", "ELEC-MK", 129.50, [
        ("Mechanical Keyboard", "ELEC-MK-002", 129.50, 30),
        ("Compact 65% Mechanical Keyboard", "ELEC-MK-003", 109.00, 42),
        ("Low-Profile Wireless Keyboard", "ELEC-MK-004", 139.00, 25),
    ]),
    ("electronics", "laptop", "Ultrabook Laptop", "ELEC-LP", 899.00, [
        ("AeroBook 14 Laptop", "ELEC-LP-001", 899.00, 18),
        ("ProWork 16 Workstation", "ELEC-LP-002", 1349.00, 12),
        ("Creator OLED Laptop 15", "ELEC-LP-003", 1199.00, 15),
    ]),
    ("electronics", "monitor", "Display Monitor", "ELEC-MN", 299.00, [
        ("27-Inch 4K IPS Monitor", "ELEC-MN-001", 349.00, 22),
        ("34-Inch Ultrawide Curved Monitor", "ELEC-MN-002", 499.00, 14),
        ("24-Inch 165Hz Gaming Monitor", "ELEC-MN-003", 229.00, 31),
    ]),
    ("electronics", "camera", "Mirrorless Camera", "ELEC-CM", 649.00, [
        ("Alpha 24MP Mirrorless Camera", "ELEC-CM-001", 749.00, 16),
        ("4K Action Vlog Camera", "ELEC-CM-002", 289.00, 27),
    ]),
    ("electronics", "mouse", "Precision Mouse", "ELEC-MS", 59.00, [
        ("Ergonomic Wireless Mouse", "ELEC-MS-001", 59.99, 64),
        ("Ultralight Esports Mouse", "ELEC-MS-002", 79.99, 45),
    ]),

    # Clothing (14 items, includes original CLTH-TS-001)
    ("clothing", "tshirt", "Crewneck T-Shirt", "CLTH-TS", 24.99, [
        ("Cotton Crewneck T-Shirt", "CLTH-TS-001", 24.99, 100),
        ("Heavyweight Supima Tee", "CLTH-TS-002", 32.00, 80),
        ("Relaxed Pocket T-Shirt", "CLTH-TS-003", 28.50, 74),
        ("Organic Waffle Knit Tee", "CLTH-TS-004", 36.00, 58),
    ]),
    ("clothing", "hoodie", "Fleece Hoodie", "CLTH-HD", 58.00, [
        ("Pullover Fleece Hoodie", "CLTH-HD-001", 58.00, 62),
        ("Zip-Up Tech Hoodie", "CLTH-HD-002", 68.00, 49),
        ("Oversized French Terry Hoodie", "CLTH-HD-003", 72.00, 40),
    ]),
    ("clothing", "jacket", "Outerwear Jacket", "CLTH-JK", 119.00, [
        ("All-Weather Shell Jacket", "CLTH-JK-001", 129.00, 35),
        ("Insulated Puffer Jacket", "CLTH-JK-002", 149.00, 29),
        ("Canvas Chore Jacket", "CLTH-JK-003", 112.00, 33),
        ("Windbreaker Packable Jacket", "CLTH-JK-004", 88.00, 52),
    ]),
    ("clothing", "shirt", "Button-Down Shirt", "CLTH-SH", 54.00, [
        ("Oxford Tailored Shirt", "CLTH-SH-001", 54.00, 60),
        ("Linen Summer Overshirt", "CLTH-SH-002", 64.00, 44),
        ("Brushed Flannel Shirt", "CLTH-SH-003", 59.00, 55),
    ]),

    # Home & Kitchen (14 items, includes original HOME-KT-001)
    ("home-kitchen", "kettle", "Electric Kettle", "HOME-KT", 45.00, [
        ("Stainless Steel Kettle", "HOME-KT-001", 45.00, 40),
        ("Gooseneck Pour-Over Kettle", "HOME-KT-002", 69.00, 33),
        ("Digital Temp-Control Kettle", "HOME-KT-003", 79.00, 28),
    ]),
    ("home-kitchen", "coffee", "Coffee Brewer", "HOME-CF", 119.00, [
        ("Precision Espresso Machine", "HOME-CF-001", 299.00, 19),
        ("Thermal Drip Coffee Maker", "HOME-CF-002", 119.00, 36),
        ("Conical Burr Coffee Grinder", "HOME-CF-003", 139.00, 30),
        ("Cold Brew Glass Carafe", "HOME-CF-004", 34.00, 68),
    ]),
    ("home-kitchen", "lamp", "Ambient Lamp", "HOME-LP", 49.00, [
        ("Minimalist Brass Table Lamp", "HOME-LP-001", 64.00, 42),
        ("Smart RGB Ambient Desk Lamp", "HOME-LP-002", 52.00, 50),
        ("Matte Ceramic Bedside Lamp", "HOME-LP-003", 48.00, 37),
    ]),
    ("home-kitchen", "mug", "Insulated Drinkware", "HOME-MG", 22.00, [
        ("Ceramic Matte Coffee Mug Set", "HOME-MG-001", 28.00, 85),
        ("Double-Wall Vacuum Tumbler", "HOME-MG-002", 26.00, 92),
        ("Cast Iron Teapot Set", "HOME-MG-003", 54.00, 31),
        ("Artisan Stoneware Bowl Set", "HOME-MG-004", 46.00, 47),
    ]),

    # Audio & Wearables (14 items)
    ("audio-wearables", "watch", "Smartwatch", "AUDI-WT", 179.00, [
        ("Pulse Pro GPS Smartwatch", "AUDI-WT-001", 219.00, 38),
        ("AMOLED Fitness Watch", "AUDI-WT-002", 159.00, 46),
        ("Titanium Trail Watch", "AUDI-WT-003", 329.00, 21),
        ("Minimalist Hybrid Watch", "AUDI-WT-004", 139.00, 41),
    ]),
    ("audio-wearables", "speaker", "Wireless Speaker", "AUDI-SP", 89.00, [
        ("360 Portable Bluetooth Speaker", "AUDI-SP-001", 89.00, 55),
        ("Hi-Fi Bookshelf Speaker Pair", "AUDI-SP-002", 249.00, 24),
        ("Waterproof Outdoor Soundbar", "AUDI-SP-003", 129.00, 39),
        ("Smart Voice Tabletop Speaker", "AUDI-SP-004", 79.00, 61),
    ]),
    ("audio-wearables", "earbuds", "Wireless Earbuds", "AUDI-EB", 69.00, [
        ("True Wireless ANC Earbuds", "AUDI-EB-001", 119.00, 67),
        ("Sport Earhook Wireless Buds", "AUDI-EB-002", 79.00, 53),
        ("Open-Ear Bone Conduction Audio", "AUDI-EB-003", 109.00, 35),
    ]),
    ("audio-wearables", "headphones", "DAC & Audio Gear", "AUDI-HP", 149.00, [
        ("Planar Magnetic Audiophile Headset", "AUDI-HP-001", 349.00, 17),
        ("USB-C Hi-Res DAC Amplifier", "AUDI-HP-002", 95.00, 44),
        ("Podcast USB Condenser Mic", "AUDI-HP-003", 115.00, 38),
    ]),

    # Footwear (12 items)
    ("footwear", "sneaker", "Performance Sneaker", "FOOT-SN", 89.00, [
        ("CloudStride Running Sneakers", "FOOT-SN-001", 118.00, 54),
        ("Court Classic Leather Sneakers", "FOOT-SN-002", 95.00, 63),
        ("Knit Slip-On Trainers", "FOOT-SN-003", 84.00, 71),
        ("Retro Suede Low-Tops", "FOOT-SN-004", 105.00, 48),
        ("Carbon-Plate Marathon Shoes", "FOOT-SN-005", 179.00, 26),
        ("All-Terrain Trail Runners", "FOOT-SN-006", 129.00, 42),
    ]),
    ("footwear", "boot", "Rugged Boot", "FOOT-BT", 139.00, [
        ("Waterproof Hiking Boots", "FOOT-BT-001", 159.00, 32),
        ("Chelsea Full-Grain Boots", "FOOT-BT-002", 169.00, 29),
        ("Insulated Winter Snow Boots", "FOOT-BT-003", 145.00, 36),
        ("Urban Moc-Toe Work Boots", "FOOT-BT-004", 155.00, 27),
        ("Lightweight Desert Chukka", "FOOT-BT-005", 115.00, 44),
        ("Gore-Tex Alpine Trekker", "FOOT-BT-006", 199.00, 20),
    ]),

    # Office & Desk (12 items)
    ("office-desk", "chair", "Ergonomic Chair", "OFFC-CH", 249.00, [
        ("Mesh Lumbar Ergonomic Chair", "OFFC-CH-001", 289.00, 24),
        ("Executive High-Back Task Chair", "OFFC-CH-002", 359.00, 16),
        ("Active Kneeling Posture Stool", "OFFC-CH-003", 139.00, 31),
    ]),
    ("office-desk", "lamp", "Desk Lighting", "OFFC-LT", 44.00, [
        ("Monitor Light Bar Pro", "OFFC-LT-001", 59.00, 58),
        ("Architect Swing-Arm Desk Lamp", "OFFC-LT-002", 68.00, 41),
        ("Wireless Charging LED Lamp", "OFFC-LT-003", 54.00, 49),
    ]),
    ("office-desk", "keyboard", "Desk Peripherals", "OFFC-DP", 49.00, [
        ("Aluminum Laptop Riser Stand", "OFFC-DP-001", 44.00, 76),
        ("Thunderbolt 4 Docking Hub", "OFFC-DP-002", 169.00, 29),
        ("Wool Felt Extended Desk Mat", "OFFC-DP-003", 32.00, 88),
        ("Dual-Monitor Gas Spring Arm", "OFFC-DP-004", 94.00, 35),
        ("Magnetic Desk Cable Organizer", "OFFC-DP-005", 24.00, 95),
        ("Numeric Wireless Keypad", "OFFC-DP-006", 39.00, 52),
    ]),

    # Fitness & Outdoors (14 items)
    ("fitness-outdoors", "dumbbell", "Strength Gear", "FITN-DB", 69.00, [
        ("Adjustable Hex Dumbbell Pair", "FITN-DB-001", 129.00, 34),
        ("Powder-Coated Kettlebell 16kg", "FITN-DB-002", 64.00, 46),
        ("Cast Iron Weight Plate Set", "FITN-DB-003", 149.00, 22),
        ("Doorway Pull-Up Chin Bar", "FITN-DB-004", 42.00, 57),
    ]),
    ("fitness-outdoors", "yogamat", "Mobility & Recovery", "FITN-YM", 38.00, [
        ("Cork Non-Slip Yoga Mat", "FITN-YM-001", 54.00, 68),
        ("High-Density Foam Roller", "FITN-YM-002", 29.00, 82),
        ("Fabric Resistance Band Trio", "FITN-YM-003", 24.00, 94),
        ("Deep Tissue Percussion Gun", "FITN-YM-004", 119.00, 37),
        ("Speed Jump Rope Aluminum", "FITN-YM-005", 22.00, 89),
    ]),
    ("fitness-outdoors", "bottle", "Outdoor Hydration & Camp", "FITN-OT", 29.00, [
        ("Insulated Trail Flask 1L", "FITN-OT-001", 32.00, 96),
        ("Ultralight Carbon Trekking Poles", "FITN-OT-002", 79.00, 38),
        ("Rechargeable Camping Lantern", "FITN-OT-003", 44.00, 51),
        ("Compact 2-Person Dome Tent", "FITN-OT-004", 159.00, 21),
        ("All-Season Ripstop Sleeping Pad", "FITN-OT-005", 89.00, 33),
    ]),

    # Bags & Travel (12 items)
    ("bags-travel", "backpack", "Everyday Backpack", "BAGS-BP", 79.00, [
        ("Commuter 24L Tech Backpack", "BAGS-BP-001", 89.00, 47),
        ("Rolltop Waterproof Cycling Pack", "BAGS-BP-002", 109.00, 35),
        ("Camera Modular Travel Pack", "BAGS-BP-003", 159.00, 26),
        ("Slim Minimalist Laptop Sleeve", "BAGS-BP-004", 39.00, 79),
        ("Hiking 40L Expedition Pack", "BAGS-BP-005", 145.00, 29),
        ("Convertible Briefcase Pack", "BAGS-BP-006", 118.00, 33),
    ]),
    ("bags-travel", "luggage", "Travel & Carry", "BAGS-LG", 139.00, [
        ("Hardshell Carry-On Spinner", "BAGS-LG-001", 189.00, 25),
        ("Weekender Canvas Duffel Bag", "BAGS-LG-002", 94.00, 44),
        ("Compression Packing Cube Set", "BAGS-LG-003", 36.00, 84),
        ("Crossbody Anti-Theft Sling", "BAGS-LG-004", 49.00, 66),
        ("Leather Passport & Tech Folio", "BAGS-LG-005", 58.00, 53),
        ("Gym Ventilated Duffel 35L", "BAGS-LG-006", 69.00, 48),
    ]),
]


def _shape_for_archetype(archetype: str, angle: str, primary: str, secondary: str, accent: str) -> str:
    """Return distinct SVG geometry representing the requested product archetype and viewing angle."""
    # Angle transforms give true geometric variety alongside angle-specific silhouettes
    if angle == "front":
        wrap_start, wrap_end = '<g transform="translate(200,150)">', "</g>"
    elif angle == "side":
        wrap_start, wrap_end = '<g transform="translate(200,150) scale(0.72, 1.0) skewY(-8)">', "</g>"
    elif angle == "three_quarter":
        wrap_start, wrap_end = '<g transform="translate(200,150) rotate(-12) skewX(12) scale(0.95)">', "</g>"
    else:  # detail / top
        wrap_start, wrap_end = '<g transform="translate(200,150) scale(1.26) rotate(8)">', "</g>"

    # Distinct detailed vector silhouettes per archetype + angle-aware extra details
    if archetype in ("headphones",):
        if angle == "side":
            body = f"""
              <path d="M -22,-80 C -22,-110 25,-110 25,-80 L 25,10" fill="none" stroke="{primary}" stroke-width="18" stroke-linecap="round"/>
              <ellipse cx="10" cy="30" rx="46" ry="54" fill="{primary}" stroke="{accent}" stroke-width="4"/>
              <ellipse cx="14" cy="30" rx="28" ry="34" fill="{secondary}"/>
              <circle cx="14" cy="30" r="10" fill="{accent}"/>
            """
        elif angle == "detail":
            body = f"""
              <ellipse cx="0" cy="0" rx="74" ry="82" fill="{primary}" stroke="{accent}" stroke-width="5"/>
              <ellipse cx="0" cy="0" rx="50" ry="56" fill="{secondary}"/>
              <circle cx="0" cy="0" r="22" fill="{accent}" opacity="0.85"/>
              <path d="M -32,-48 L 32,-48" stroke="#ffffff" stroke-width="3" opacity="0.35" stroke-linecap="round"/>
            """
        else:
            body = f"""
              <path d="M -72,10 C -72,-92 72,-92 72,10" fill="none" stroke="{primary}" stroke-width="16" stroke-linecap="round"/>
              <path d="M -52,-52 C -20,-75 20,-75 52,-52" fill="none" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>
              <rect x="-86" y="4" width="32" height="66" rx="16" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="54" y="4" width="32" height="66" rx="16" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-64" y="14" width="14" height="46" rx="7" fill="{secondary}"/>
              <rect x="50" y="14" width="14" height="46" rx="7" fill="{secondary}"/>
            """
    elif archetype in ("keyboard",):
        if angle == "side":
            body = f"""
              <polygon points="-95,28 95,8 95,26 -95,38" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-80" y="12" width="24" height="10" rx="2" fill="{secondary}" transform="rotate(-5)"/>
              <rect x="-45" y="9" width="24" height="10" rx="2" fill="{secondary}" transform="rotate(-5)"/>
              <rect x="-10" y="6" width="24" height="10" rx="2" fill="{accent}" transform="rotate(-5)"/>
              <rect x="25" y="3" width="24" height="10" rx="2" fill="{secondary}" transform="rotate(-5)"/>
            """
        else:
            keys = ""
            for r in range(4):
                for c in range(9):
                    kx = -86 + c * 19
                    ky = -34 + r * 18
                    w = 34 if (r == 3 and c == 3) else 15
                    fill = accent if (r == 0 and c == 0) or (r == 3 and c == 3) else "#e2e8f0"
                    if r == 3 and c in (4, 5):
                        continue
                    keys += f'<rect x="{kx}" y="{ky}" width="{w}" height="13" rx="3" fill="{fill}" opacity="0.92"/>'
            body = f"""
              <rect x="-100" y="-48" width="200" height="96" rx="12" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-92" y="-40" width="184" height="80" rx="8" fill="{secondary}"/>
              {keys}
            """
    elif archetype in ("laptop", "monitor"):
        if angle == "side":
            body = f"""
              <polygon points="-28,-78 -14,-78 16,42 2,42" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="2" y="36" width="88" height="12" rx="5" fill="{secondary}" stroke="{accent}" stroke-width="2"/>
            """
        else:
            stand = (
                f'<rect x="-16" y="42" width="32" height="24" fill="{secondary}"/><rect x="-48" y="64" width="96" height="10" rx="5" fill="{primary}"/>'
                if archetype == "monitor"
                else f'<polygon points="-110,42 110,42 126,64 -126,64" fill="{secondary}" stroke="{accent}" stroke-width="2"/><rect x="-32" y="50" width="64" height="8" rx="3" fill="{primary}"/>'
            )
            body = f"""
              <rect x="-102" y="-68" width="204" height="114" rx="10" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-92" y="-58" width="184" height="94" rx="5" fill="#0f172a"/>
              <circle cx="-62" cy="-24" r="22" fill="{accent}" opacity="0.28"/>
              <path d="M -76,18 L -20,-18 L 28,12 L 76,-28" fill="none" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>
              {stand}
            """
    elif archetype in ("camera",):
        body = f"""
          <rect x="-86" y="-46" width="172" height="102" rx="14" fill="{primary}" stroke="{accent}" stroke-width="3"/>
          <rect x="-34" y="-64" width="68" height="22" rx="6" fill="{secondary}"/>
          <circle cx="0" cy="6" r="38" fill="{secondary}" stroke="{accent}" stroke-width="4"/>
          <circle cx="0" cy="6" r="24" fill="#0f172a" stroke="#ffffff" stroke-width="2" opacity="0.9"/>
          <circle cx="-8" cy="-2" r="7" fill="{accent}" opacity="0.7"/>
          <circle cx="62" cy="-28" r="8" fill="{accent}"/>
        """
    elif archetype in ("mouse",):
        body = f"""
          <rect x="-44" y="-74" width="88" height="148" rx="44" fill="{primary}" stroke="{accent}" stroke-width="3"/>
          <line x1="0" y1="-74" x2="0" y2="-16" stroke="{secondary}" stroke-width="3"/>
          <rect x="-6" y="-52" width="12" height="26" rx="6" fill="{accent}"/>
          <path d="M -26,28 Q 0,48 26,28" fill="none" stroke="{accent}" stroke-width="3" opacity="0.7"/>
        """
    elif archetype in ("tshirt", "hoodie", "jacket", "shirt"):
        hood = f'<path d="M -34,-72 Q 0,-106 34,-72" fill="{secondary}" stroke="{accent}" stroke-width="3"/>' if archetype == "hoodie" else ""
        zipper = f'<line x1="0" y1="-64" x2="0" y2="76" stroke="{accent}" stroke-width="4"/>' if archetype in ("jacket", "shirt") else ""
        pocket = f'<rect x="-32" y="20" width="64" height="34" rx="10" fill="{secondary}" opacity="0.85"/>' if archetype == "hoodie" else ""
        body = f"""
          {hood}
          <path d="M -38,-72 L -94,-40 L -74,0 L -50,-12 L -50,78 L 50,78 L 50,-12 L 74,0 L 94,-40 L 38,-72 Q 0,-52 -38,-72 Z"
                fill="{primary}" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>
          {zipper}
          {pocket}
          <rect x="-20" y="-22" width="40" height="8" rx="4" fill="{accent}" opacity="0.65"/>
        """
    elif archetype in ("sneaker", "boot"):
        top_y = -62 if archetype == "boot" else -26
        body = f"""
          <path d="M -78,42 L -66,{top_y} L -16,{top_y} L 14,2 L 84,18 C 96,22 98,42 84,48 L -78,48 Z"
                fill="{primary}" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>
          <rect x="-82" y="42" width="172" height="18" rx="8" fill="#f8fafc" stroke="{secondary}" stroke-width="2"/>
          <path d="M -10,-4 L 28,6 M -2,8 L 36,16" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>
          <circle cx="-42" cy="18" r="10" fill="{accent}" opacity="0.8"/>
        """
    elif archetype in ("watch",):
        body = f"""
          <rect x="-26" y="-96" width="52" height="44" rx="8" fill="{secondary}"/>
          <rect x="-26" y="52" width="52" height="44" rx="8" fill="{secondary}"/>
          <rect x="-46" y="-56" width="92" height="112" rx="26" fill="{primary}" stroke="{accent}" stroke-width="4"/>
          <rect x="-36" y="-44" width="72" height="88" rx="18" fill="#0f172a"/>
          <circle cx="0" cy="0" r="24" fill="none" stroke="{accent}" stroke-width="4" stroke-dasharray="110 40"/>
          <line x1="0" y1="0" x2="0" y2="-16" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
          <line x1="0" y1="0" x2="14" y2="8" stroke="{accent}" stroke-width="3" stroke-linecap="round"/>
        """
    elif archetype in ("speaker", "earbuds"):
        if archetype == "earbuds":
            body = f"""
              <rect x="-56" y="-52" width="112" height="104" rx="28" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <line x1="-56" y1="-10" x2="56" y2="-10" stroke="{secondary}" stroke-width="3"/>
              <circle cx="-22" cy="22" r="14" fill="{accent}" opacity="0.85"/>
              <circle cx="22" cy="22" r="14" fill="{accent}" opacity="0.85"/>
              <circle cx="0" cy="-28" r="4" fill="#34d399"/>
            """
        else:
            body = f"""
              <rect x="-48" y="-82" width="96" height="164" rx="20" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <circle cx="0" cy="-30" r="22" fill="{secondary}" stroke="{accent}" stroke-width="3"/>
              <circle cx="0" cy="30" r="30" fill="{secondary}" stroke="{accent}" stroke-width="3"/>
              <circle cx="0" cy="30" r="12" fill="{accent}"/>
            """
    elif archetype in ("kettle", "coffee", "mug", "bottle"):
        if archetype == "coffee":
            body = f"""
              <rect x="-62" y="-76" width="124" height="152" rx="14" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-46" y="-56" width="92" height="34" rx="6" fill="{secondary}"/>
              <rect x="-32" y="10" width="54" height="52" rx="8" fill="#e2e8f0" opacity="0.9"/>
              <circle cx="0" cy="-39" r="8" fill="{accent}"/>
            """
        else:
            body = f"""
              <rect x="-42" y="-66" width="84" height="136" rx="18" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-26" y="-82" width="52" height="20" rx="6" fill="{secondary}"/>
              <path d="M 42,-36 C 72,-36 72,30 42,30" fill="none" stroke="{accent}" stroke-width="8" stroke-linecap="round"/>
              <rect x="-28" y="-22" width="56" height="14" rx="4" fill="{accent}" opacity="0.85"/>
            """
    elif archetype in ("lamp", "chair"):
        if archetype == "chair":
            body = f"""
              <rect x="-44" y="-86" width="88" height="92" rx="22" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-52" y="10" width="104" height="24" rx="10" fill="{secondary}" stroke="{accent}" stroke-width="2"/>
              <rect x="-8" y="34" width="16" height="34" fill="{secondary}"/>
              <path d="M -56,78 L 0,64 L 56,78" fill="none" stroke="{primary}" stroke-width="8" stroke-linecap="round"/>
            """
        else:
            body = f"""
              <polygon points="-58,-14 58,-14 38,-78 -38,-78" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-6" y="-14" width="12" height="72" fill="{secondary}"/>
              <ellipse cx="0" cy="64" rx="44" ry="12" fill="{primary}" stroke="{accent}" stroke-width="2"/>
              <ellipse cx="0" cy="-14" rx="34" ry="8" fill="{accent}" opacity="0.55"/>
            """
    elif archetype in ("dumbbell", "yogamat"):
        if archetype == "yogamat":
            body = f"""
              <rect x="-76" y="-34" width="152" height="68" rx="34" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <circle cx="52" cy="0" r="30" fill="{secondary}" stroke="{accent}" stroke-width="3"/>
              <circle cx="52" cy="0" r="14" fill="{accent}" opacity="0.7"/>
            """
        else:
            body = f"""
              <rect x="-54" y="-8" width="108" height="16" rx="6" fill="{secondary}"/>
              <rect x="-84" y="-44" width="32" height="88" rx="8" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="52" y="-44" width="32" height="88" rx="8" fill="{primary}" stroke="{accent}" stroke-width="3"/>
              <rect x="-62" y="-34" width="16" height="68" rx="4" fill="{accent}" opacity="0.85"/>
              <rect x="46" y="-34" width="16" height="68" rx="4" fill="{accent}" opacity="0.85"/>
            """
    else:  # backpack / luggage
        body = f"""
          <path d="M -22,-78 C -22,-98 22,-98 22,-78" fill="none" stroke="{accent}" stroke-width="8" stroke-linecap="round"/>
          <rect x="-58" y="-74" width="116" height="148" rx="24" fill="{primary}" stroke="{accent}" stroke-width="3"/>
          <rect x="-42" y="4" width="84" height="54" rx="14" fill="{secondary}" stroke="{accent}" stroke-width="2"/>
          <line x1="-38" y1="-22" x2="38" y2="-22" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>
        """

    return f"{wrap_start}{body}{wrap_end}"


def render_svg(product_name: str, sku: str, archetype: str, angle_key: str, angle_label: str, palette_idx: int) -> str:
    primary, secondary, accent, bg_dark = PALETTES[palette_idx % len(PALETTES)]
    shape = _shape_for_archetype(archetype, angle_key, primary, secondary, accent)
    safe_name = escape(product_name)
    safe_sku = escape(sku)
    safe_angle = escape(angle_label)

    # Distinct studio backdrop lighting angle per camera angle
    light_cx = {"front": "50%", "side": "28%", "three_quarter": "72%", "detail": "50%"}[angle_key]
    light_cy = {"front": "38%", "side": "45%", "three_quarter": "32%", "detail": "55%"}[angle_key]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" width="400" height="300" role="img" aria-label="{safe_name} - {safe_angle}">
  <defs>
    <radialGradient id="studio-{sku}-{angle_key}" cx="{light_cx}" cy="{light_cy}" r="70%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="{secondary}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{bg_dark}" stop-opacity="1"/>
    </radialGradient>
  </defs>
  <rect width="400" height="300" rx="18" fill="{bg_dark}"/>
  <rect width="400" height="300" rx="18" fill="url(#studio-{sku}-{angle_key})"/>
  <ellipse cx="200" cy="248" rx="115" ry="18" fill="#000000" opacity="0.35"/>
  {shape}
  <rect x="14" y="14" width="128" height="24" rx="12" fill="#0f172a" fill-opacity="0.72" stroke="{accent}" stroke-opacity="0.45"/>
  <text x="78" y="30" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="#f8fafc">{safe_angle}</text>
  <text x="384" y="284" text-anchor="end" font-family="Consolas, monospace" font-size="10" fill="#94a3b8">{safe_sku}</text>
</svg>
"""


def main() -> None:
    products = []
    idx = 0
    for cat_slug, archetype, _, _, _, variants in CATALOG_SPECS:
        for name, sku, price, stock in variants:
            idx += 1
            products.append({
                "id": idx,
                "name": name,
                "sku": sku,
                "price": price,
                "stock": stock,
                "category_slug": cat_slug,
                "archetype": archetype,
                "palette_idx": idx,
            })

    assert len(products) >= 100, f"Expected >= 100 products, got {len(products)}"

    angles = [
        ("front", "Front View", 1),
        ("side", "Side Angle", 2),
        ("three_quarter", "3/4 Profile", 3),
        ("detail", "Detail View", 4),
    ]

    IMG_ROOT.mkdir(parents=True, exist_ok=True)
    image_rows = []
    demo_products = []

    cat_map = {slug: (i + 1, cname) for i, (cname, slug) in enumerate(CATEGORIES)}

    for p in products:
        sku_dir = IMG_ROOT / p["sku"]
        sku_dir.mkdir(parents=True, exist_ok=True)
        prod_imgs = []
        for angle_key, angle_label, order in angles:
            filename = f"{angle_key}.svg"
            svg_content = render_svg(
                p["name"], p["sku"], p["archetype"], angle_key, angle_label, p["palette_idx"]
            )
            (sku_dir / filename).write_text(svg_content, encoding="utf-8")
            url = f"static/images/products/{p['sku']}/{filename}"
            image_rows.append((p["sku"], angle_label, url, order))
            prod_imgs.append({
                "angle_label": angle_label,
                "image_url": url,
                "display_order": order,
            })

        cid, cname = cat_map[p["category_slug"]]
        # Adjust stock for seed order #1 items in offline demo mode
        demo_stock = p["stock"]
        if p["sku"] == "ELEC-WH-001":
            demo_stock -= 1
        elif p["sku"] == "CLTH-TS-001":
            demo_stock -= 2
        demo_products.append({
            "id": p["id"],
            "name": p["name"],
            "sku": p["sku"],
            "price": p["price"],
            "stock": demo_stock,
            "category_id": cid,
            "category_name": cname,
            "category_slug": p["category_slug"],
            "images": prod_imgs,
        })

    # Write seed_data.sql
    lines = [
        "-- ShopCore DB - Expanded Catalog Seed Data (108 products, 432 multi-angle images)",
        "-- Note: Inserting into order_items automatically triggers decrement_stock().",
        "",
        "BEGIN;",
        "",
        "-- Categories",
        "INSERT INTO categories (name, slug) VALUES",
    ]
    lines.append(
        ",\n".join(f"    ('{cname.replace(chr(39), chr(39)*2)}', '{slug}')" for cname, slug in CATEGORIES)
        + "\nON CONFLICT (slug) DO NOTHING;"
    )
    lines.extend([
        "",
        "-- Users (placeholder bcrypt-style hashes; replace with real hashes in production)",
        "INSERT INTO users (name, email, password_hash, role) VALUES",
        "    ('Alice Johnson', 'alice@example.com', '$2b$12$examplehashalice000000000000000000000000000000000', 'customer'),",
        "    ('Bob Smith', 'bob@example.com', '$2b$12$examplehashbob00000000000000000000000000000000000', 'customer'),",
        "    ('Admin User', 'admin@shopcore.local', '$2b$12$examplehashadmin000000000000000000000000000000000', 'admin')",
        "ON CONFLICT (email) DO NOTHING;",
        "",
        "-- Products (108 items)",
        "INSERT INTO products (name, sku, price, stock, category_id) VALUES",
    ])
    prod_values = []
    for p in products:
        pname = p["name"].replace("'", "''")
        prod_values.append(
            f"    ('{pname}', '{p['sku']}', {p['price']:.2f}, {p['stock']}, "
            f"(SELECT id FROM categories WHERE slug = '{p['category_slug']}'))"
        )
    lines.append(",\n".join(prod_values) + "\nON CONFLICT (sku) DO NOTHING;")

    lines.extend([
        "",
        "-- Multi-angle Product Images (4 angles per product)",
        "INSERT INTO product_images (product_id, angle_label, image_url, display_order) VALUES",
    ])
    img_values = []
    for sku, angle_label, url, order in image_rows:
        img_values.append(
            f"    ((SELECT id FROM products WHERE sku = '{sku}'), '{angle_label}', '{url}', {order})"
        )
    lines.append(",\n".join(img_values) + "\nON CONFLICT (product_id, angle_label) DO NOTHING;")

    lines.extend([
        "",
        "-- User Addresses",
        "INSERT INTO user_addresses (user_id, label, street, city, state, postal_code, country, is_default)",
        "SELECT u.id, 'Home', '123 Maple Street', 'Seattle', 'WA', '98101', 'USA', TRUE",
        "FROM users u",
        "WHERE u.email = 'alice@example.com'",
        "  AND NOT EXISTS (SELECT 1 FROM user_addresses ua WHERE ua.user_id = u.id);",
        "",
        "-- Sample Order (only created if Alice has no orders yet)",
        "DO $$",
        "DECLARE",
        "    v_user_id    INT;",
        "    v_addr_id    INT;",
        "    v_order_id   INT;",
        "    v_prod1_id   INT;",
        "    v_prod2_id   INT;",
        "    v_subtotal   NUMERIC;",
        "    v_final_tot  NUMERIC;",
        "BEGIN",
        "    SELECT id INTO v_user_id FROM users WHERE email = 'alice@example.com';",
        "    SELECT id INTO v_addr_id FROM user_addresses WHERE user_id = v_user_id LIMIT 1;",
        "    SELECT id INTO v_prod1_id FROM products WHERE sku = 'ELEC-WH-001';",
        "    SELECT id INTO v_prod2_id FROM products WHERE sku = 'CLTH-TS-001';",
        "",
        "    IF v_user_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM orders WHERE user_id = v_user_id) THEN",
        "        INSERT INTO orders (user_id, address_id, total, status)",
        "        VALUES (v_user_id, v_addr_id, 0, 'paid')",
        "        RETURNING id INTO v_order_id;",
        "",
        "        INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES",
        "            (v_order_id, v_prod1_id, 1, 99.99),",
        "            (v_order_id, v_prod2_id, 2, 24.99);",
        "",
        "        v_subtotal := calculate_order_total(v_order_id);",
        "        v_final_tot := apply_discount(v_subtotal);",
        "",
        "        UPDATE orders SET total = v_final_tot WHERE id = v_order_id;",
        "",
        "        INSERT INTO payments (order_id, amount, status, provider_ref)",
        "        VALUES (v_order_id, v_final_tot, 'completed', 'PAY-SEED-1001');",
        "    END IF;",
        "END $$;",
        "",
        "COMMIT;",
        "",
    ])
    SEED_SQL.write_text("\n".join(lines), encoding="utf-8")

    # Write offline demo catalog JS
    demo_categories = [
        {"id": i + 1, "name": cname, "slug": slug} for i, (cname, slug) in enumerate(CATEGORIES)
    ]
    demo_js_content = (
        "window.SHOPCORE_DEMO_CATEGORIES = "
        + json.dumps(demo_categories, indent=2)
        + ";\nwindow.SHOPCORE_DEMO_PRODUCTS = "
        + json.dumps(demo_products, indent=2)
        + ";\n"
    )
    DEMO_JS.write_text(demo_js_content, encoding="utf-8")
    print(f"Generated {len(products)} products and {len(image_rows)} multi-angle images.")


if __name__ == "__main__":
    main()
