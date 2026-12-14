import math
import random
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from products.models import Category, Occasion, Product, ProductImage


def _make_woven_saree_image(
    dest_path: Path,
    body_rgb: tuple,
    border_rgb: tuple,
    zari_rgb: tuple,
    motif_style: str = 'jamdani',
    variant_seed: int = 1,
):
    """Create a rich 900x1200 woven handloom saree textile composition using Pillow."""
    rng = random.Random(variant_seed)
    w, h = 900, 1200

    # Warm cream linen backdrop
    canvas = Image.new('RGB', (w, h), (244, 236, 222))
    draw = ImageDraw.Draw(canvas)

    # Soft studio shadow under folded saree
    shadow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle([95, 115, 815, 1095], radius=28, fill=(59, 35, 24, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), shadow).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    # Saree folded body rectangle
    x0, y0, x1, y1 = 110, 110, 790, 1080
    draw.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=body_rgb)

    # Subtle handloom warp/weft thread grain
    for y in range(y0 + 2, y1 - 2, 4):
        shade = rng.randint(-10, 10)
        line_col = tuple(max(0, min(255, c + shade)) for c in body_rgb)
        draw.line([(x0 + 4, y), (x1 - 4, y)], fill=line_col, width=1)
    for x in range(x0 + 2, x1 - 2, 6):
        shade = rng.randint(-8, 8)
        line_col = tuple(max(0, min(255, c + shade)) for c in body_rgb)
        draw.line([(x, y0 + 4), (x, y1 - 4)], fill=line_col, width=1)

    # Soft vertical drape pleats simulation
    pleat_overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(pleat_overlay)
    for px in range(x0 + 60, x1 - 40, 115):
        pdraw.rectangle([px, y0, px + 18, y1], fill=(20, 10, 8, 28))
        pdraw.rectangle([px + 18, y0, px + 32, y1], fill=(255, 248, 235, 20))
    pleat_overlay = pleat_overlay.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), pleat_overlay).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    # Traditional wide border along bottom & right edge
    border_h = 210
    draw.rectangle([x0, y1 - border_h, x1, y1], fill=border_rgb)
    # Zari bands
    draw.rectangle([x0, y1 - border_h, x1, y1 - border_h + 16], fill=zari_rgb)
    draw.rectangle([x0, y1 - border_h + 26, x1, y1 - border_h + 34], fill=zari_rgb)
    draw.rectangle([x0, y1 - 38, x1, y1 - 22], fill=zari_rgb)

    # Temple (Gopuram) motif triangles along upper border edge
    step = 36
    for tx in range(x0 + 18, x1 - 20, step):
        pts = [(tx, y1 - border_h), (tx + step // 2, y1 - border_h - 24), (tx + step, y1 - border_h)]
        draw.polygon(pts, fill=zari_rgb)

    # Motif style inside body
    if motif_style == 'jamdani':
        # Delicate scattered floral diamond buttis
        for row_idx, my in enumerate(range(y0 + 75, y1 - border_h - 50, 95)):
            offset = 45 if row_idx % 2 else 0
            for mx in range(x0 + 65 + offset, x1 - 55, 105):
                draw.polygon([(mx, my - 12), (mx + 10, my), (mx, my + 12), (mx - 10, my)], fill=zari_rgb)
                draw.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=border_rgb)
    elif motif_style == 'mangalagiri':
        # Classic Nizam stripes & fine checks
        for sy in range(y0 + 40, y1 - border_h - 20, 48):
            draw.line([(x0 + 10, sy), (x1 - 10, sy)], fill=zari_rgb, width=2)
        for sx in range(x0 + 45, x1 - 20, 64):
            draw.line([(sx, y0 + 10), (sx, y1 - border_h - 10)], fill=border_rgb, width=1)
    elif motif_style == 'kanchipuram':
        # Rudraksha & checks with rich gold zari coins
        for row_idx, my in enumerate(range(y0 + 70, y1 - border_h - 45, 90)):
            offset = 42 if row_idx % 2 else 0
            for mx in range(x0 + 60 + offset, x1 - 50, 96):
                draw.ellipse([mx - 11, my - 11, mx + 11, my + 11], outline=zari_rgb, width=3)
                draw.ellipse([mx - 4, my - 4, mx + 4, my + 4], fill=zari_rgb)
    elif motif_style == 'kalamkari':
        # Hand-painted botanical lotus & vine medallions
        for row_idx, my in enumerate(range(y0 + 90, y1 - border_h - 60, 130)):
            offset = 55 if row_idx % 2 else 0
            for mx in range(x0 + 80 + offset, x1 - 70, 140):
                for angle in range(0, 360, 45):
                    rad = math.radians(angle)
                    px = mx + int(18 * math.cos(rad))
                    py = my + int(18 * math.sin(rad))
                    draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=border_rgb, outline=zari_rgb, width=1)
                draw.ellipse([mx - 8, my - 8, mx + 8, my + 8], fill=zari_rgb)

    # Diagonal folded pallu sash across corner
    pallu_pts = [(x0 + 360, y0), (x1, y0), (x1, y0 + 420)]
    draw.polygon(pallu_pts, fill=border_rgb)
    draw.line([(x0 + 360, y0), (x1, y0 + 420)], fill=zari_rgb, width=10)
    draw.line([(x0 + 390, y0), (x1, y0 + 390)], fill=zari_rgb, width=4)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest_path, format='JPEG', quality=92)


def _create_gallery_variants(source_path: Path, out_dir: Path, slug: str, color_shift: float = 1.0) -> list:
    """Create 3 gallery views (full drape, weave close-up, border detail) from a base saree photo."""
    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.open(source_path).convert('RGB')
    if color_shift != 1.0:
        img = ImageEnhance.Color(img).enhance(color_shift)
        img = ImageEnhance.Brightness(img).enhance(0.95 if color_shift > 1 else 1.04)

    w, h = img.size
    paths = []

    # 1. Full studio view
    p1 = out_dir / f'{slug}-1.jpg'
    img.resize((900, 1200), Image.Resampling.LANCZOS).save(p1, format='JPEG', quality=90)
    paths.append(p1)

    # 2. Close-up weave texture crop
    crop_w, crop_h = int(w * 0.65), int(h * 0.65)
    left = (w - crop_w) // 2
    top = int(h * 0.14)
    p2 = out_dir / f'{slug}-2.jpg'
    img.crop((left, top, left + crop_w, top + crop_h)).resize(
        (900, 1200), Image.Resampling.LANCZOS
    ).save(p2, format='JPEG', quality=90)
    paths.append(p2)

    # 3. Border / pallu detail crop
    b_left = int(w * 0.15)
    b_top = int(h * 0.35)
    p3 = out_dir / f'{slug}-3.jpg'
    img.crop((b_left, b_top, min(w, b_left + crop_w), min(h, b_top + crop_h))).resize(
        (900, 1200), Image.Resampling.LANCZOS
    ).save(p3, format='JPEG', quality=90)
    paths.append(p3)

    return paths


class Command(BaseCommand):
    help = 'Seed authentic Indian handloom saree categories, occasions, and sample sarees.'

    def handle(self, *args, **options):
        static_img_dir = Path(settings.BASE_DIR) / 'static' / 'images'
        media_prod_dir = Path(settings.MEDIA_ROOT) / 'products'
        media_cat_dir = Path(settings.MEDIA_ROOT) / 'categories'
        media_prod_dir.mkdir(parents=True, exist_ok=True)
        media_cat_dir.mkdir(parents=True, exist_ok=True)

        # Prepare base images for the 4 categories without direct photo assets
        synth_bases = {
            'uppada_base.jpg': ((244, 236, 218), (112, 27, 42), (202, 158, 62), 'jamdani', 11),
            'mangalagiri_base.jpg': ((242, 234, 214), (92, 26, 36), (195, 148, 56), 'mangalagiri', 22),
            'kanchipuram_base.jpg': ((126, 22, 38), (64, 29, 20), (212, 166, 62), 'kanchipuram', 33),
            'kalamkari_base.jpg': ((226, 208, 178), (108, 34, 34), (176, 132, 54), 'kalamkari', 44),
        }
        for filename, params in synth_bases.items():
            target = static_img_dir / filename
            if not target.exists():
                _make_woven_saree_image(target, *params)

        occasions_data = [
            ('Bridal Trousseau', 'Heirloom silk sarees curated for Indian weddings and muhurthams.'),
            ('Festive & Puja', 'Luminous handwoven sarees ideal for Diwali, Dussehra, and family rituals.'),
            ('Heritage Collectibles', 'Rare master-weaver editions celebrating centuries-old regional techniques.'),
            ('Graceful Daily Wear', 'Breathable handspun cotton and cotton-silk sarees for timeless everyday drape.'),
        ]
        occasion_objs = {}
        for name, desc in occasions_data:
            occ, _ = Occasion.objects.update_or_create(name=name, defaults={'description': desc})
            occasion_objs[name] = occ

        categories_data = [
            {
                'name': 'Pochampally Ikat Sarees',
                'origin_region': 'Pochampally, Telangana',
                'description': 'Renowned for geometric double-ikat tie-and-dye motifs where warp and weft yarns are resist-dyed before weaving.',
                'base_img': 'pochampally_base.jpg',
                'display_order': 1,
            },
            {
                'name': 'Uppada Handloom Sarees',
                'origin_region': 'Uppada, Andhra Pradesh',
                'description': 'Featherlight silk sarees woven using the non-mechanical Jamdani extra-weft technique with delicate gold zari florals.',
                'base_img': 'uppada_base.jpg',
                'display_order': 2,
            },
            {
                'name': 'Gadwal Handloom Sarees',
                'origin_region': 'Gadwal, Telangana',
                'description': 'Celebrated for crisp cotton or silk bodies interlocked seamlessly to rich Kumbha temple zari borders via the kuttu technique.',
                'base_img': 'gadwal_base.jpg',
                'display_order': 3,
            },
            {
                'name': 'Mangalagiri Sarees',
                'origin_region': 'Mangalagiri, Andhra Pradesh',
                'description': 'Pure handspun combed cotton sarees distinguished by finely ribbed Nizam borders and understated gold zari elegance.',
                'base_img': 'mangalagiri_base.jpg',
                'display_order': 4,
            },
            {
                'name': 'Dharmavaram Sarees',
                'origin_region': 'Dharmavaram, Andhra Pradesh',
                'description': 'Regal bridal handloom silk sarees featuring broad solid-color borders, muted gold brocade, and grand ceremonial pallus.',
                'base_img': 'dharmavaram_base.jpg',
                'display_order': 5,
            },
            {
                'name': 'Kanchipuram Silk Sarees',
                'origin_region': 'Kanchipuram, Tamil Nadu',
                'description': 'Three-ply pure mulberry silk sarees woven with heavy temple korvai borders and luminous antique zari work.',
                'base_img': 'kanchipuram_base.jpg',
                'display_order': 6,
            },
            {
                'name': 'Banarasi Handloom Sarees',
                'origin_region': 'Varanasi, Uttar Pradesh',
                'description': 'Opulent Kadhua brocade and floral jangla sarees handwoven on pit looms in Varanasi.',
                'base_img': 'banarasi_base.jpg',
                'display_order': 7,
            },
            {
                'name': 'Kalamkari Handloom Sarees',
                'origin_region': 'Srikalahasti & Machilipatnam, Andhra Pradesh',
                'description': 'Handloom tussar and cotton sarees adorned with natural-dye motifs drawn with traditional bamboo kalam pens.',
                'base_img': 'kalamkari_base.jpg',
                'display_order': 8,
            },
        ]

        category_objs = {}
        for cat_info in categories_data:
            cat, _ = Category.objects.update_or_create(
                name=cat_info['name'],
                defaults={
                    'origin_region': cat_info['origin_region'],
                    'description': cat_info['description'],
                    'display_order': cat_info['display_order'],
                    'is_active': True,
                },
            )
            src_img = static_img_dir / cat_info['base_img']
            if src_img.exists() and not cat.image:
                cat_img_path = media_cat_dir / cat_info['base_img']
                Image.open(src_img).convert('RGB').resize((800, 1066), Image.Resampling.LANCZOS).save(
                    cat_img_path, format='JPEG', quality=90
                )
                with open(cat_img_path, 'rb') as f:
                    cat.image.save(cat_info['base_img'], File(f), save=True)
            category_objs[cat.name] = cat

        products_data = [
            # 1. Pochampally
            {
                'category': 'Pochampally Ikat Sarees',
                'name': 'Pochampally Maroon & Cream Double Ikat Silk Saree',
                'sku': 'HH-POC-001',
                'short_description': 'Hand-tied geometric double ikat patterns in deep maroon and ivory with antique gold zari border.',
                'description': 'Woven over 18 days on a traditional pit loom in Bhoodan Pochampally, this pure mulberry silk saree showcases precise double ikat diamond motifs where warp and weft threads align seamlessly.',
                'price': Decimal('14500.00'),
                'discount_price': Decimal('12800.00'),
                'stock': 6,
                'weaving_technique': 'Double Ikat Resist Tie-and-Dye on Pit Loom',
                'fabric_info': '100% Pure Mulberry Silk',
                'artisan_region': 'Bhoodan Pochampally, Yadadri Bhuvanagiri, Telangana',
                'color_palette': 'Deep Maroon, Ivory Cream, Antique Gold',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 95,
                'occasions': ['Festive & Puja', 'Heritage Collectibles'],
                'base_img': 'pochampally_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Pochampally Ikat Sarees',
                'name': 'Pochampally Navaratna Telia Rumal Handloom Saree',
                'sku': 'HH-POC-002',
                'short_description': 'Classic grid-framed double ikat weave in earthy maroon, charcoal, and cream.',
                'description': 'Inspired by archival Telia Rumal weaves, this handloom silk-cotton saree offers breathable comfort alongside sharp geometric ikat craftsmanship.',
                'price': Decimal('9800.00'),
                'discount_price': None,
                'stock': 8,
                'weaving_technique': 'Traditional Pit-Loom Double Ikat',
                'fabric_info': 'Pure Handloom Silk-Cotton Blend',
                'artisan_region': 'Koyyalagudem & Pochampally, Telangana',
                'color_palette': 'Maroon, Espresso Brown, Ivory',
                'is_featured': False,
                'is_bestseller': True,
                'popularity_score': 78,
                'occasions': ['Graceful Daily Wear', 'Heritage Collectibles'],
                'base_img': 'pochampally_base.jpg',
                'color_shift': 0.85,
            },
            # 2. Uppada
            {
                'category': 'Uppada Handloom Sarees',
                'name': 'Uppada Ivory Jamdani Floral Zari Silk Saree',
                'sku': 'HH-UPP-001',
                'short_description': 'Gossamer-light ivory silk hand-inlaid with delicate Jamdani floral buttis and maroon border.',
                'description': 'Crafted by master weavers along the Coromandel coast of Uppada, each floral motif is painstakingly inserted by hand with an extra weft needle during weaving.',
                'price': Decimal('18500.00'),
                'discount_price': Decimal('16400.00'),
                'stock': 4,
                'weaving_technique': 'Hand-Inlaid Jamdani Extra-Weft Technique',
                'fabric_info': 'Pure Organza-Soft Mulberry Silk',
                'artisan_region': 'Uppada, Kakinada District, Andhra Pradesh',
                'color_palette': 'Ivory Cream, Antique Gold, Crimson Border',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 91,
                'occasions': ['Bridal Trousseau', 'Festive & Puja'],
                'base_img': 'uppada_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Uppada Handloom Sarees',
                'name': 'Uppada Classic Tissue Zari Border Handloom Saree',
                'sku': 'HH-UPP-002',
                'short_description': 'Subtle champagne cream Uppada handloom saree with temple zari selvedge.',
                'description': 'An airy, effortless drape tailored for daytime ceremonies and summer celebrations, woven entirely without mechanized shuttles.',
                'price': Decimal('13200.00'),
                'discount_price': None,
                'stock': 7,
                'weaving_technique': 'Throw-Shuttle Jamdani Handloom',
                'fabric_info': 'Pure Mulberry Silk with Tested Zari',
                'artisan_region': 'Kothapalli & Uppada, Andhra Pradesh',
                'color_palette': 'Warm Cream, Rose Maroon, Gold',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 64,
                'occasions': ['Festive & Puja'],
                'base_img': 'uppada_base.jpg',
                'color_shift': 1.15,
            },
            # 3. Gadwal
            {
                'category': 'Gadwal Handloom Sarees',
                'name': 'Gadwal Kuttu Temple Border Maroon Silk-Cotton Saree',
                'sku': 'HH-GAD-001',
                'short_description': 'Hand-interlocked maroon body paired with a rich antique gold kuttu temple border.',
                'description': 'Known as Sico in traditional parlance, this Gadwal saree unites a crisp breathable cotton-silk body with a heavy pure silk-zari border joined by three-shuttle kuttu weaving.',
                'price': Decimal('11900.00'),
                'discount_price': Decimal('10490.00'),
                'stock': 5,
                'weaving_technique': 'Three-Shuttle Kuttu Border Interlock',
                'fabric_info': 'Handloom Cotton-Silk Body with Silk Zari Border',
                'artisan_region': 'Gadwal, Jogulamba Gadwal District, Telangana',
                'color_palette': 'Dark Brown, Royal Maroon, Temple Gold',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 88,
                'occasions': ['Festive & Puja', 'Heritage Collectibles'],
                'base_img': 'gadwal_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Gadwal Handloom Sarees',
                'name': 'Gadwal Royal Espresso Pure Silk Heritage Saree',
                'sku': 'HH-GAD-002',
                'short_description': 'Rich dark teak brown body with traditional Gadwal gopuram gold border.',
                'description': 'An understated heritage weave crafted for connoisseurs who appreciate classical Deccan color contrasts and crisp handloom pleats.',
                'price': Decimal('16800.00'),
                'discount_price': None,
                'stock': 3,
                'weaving_technique': 'Pit-Loom Kuttu Interlocking',
                'fabric_info': '100% Pure Mulberry Silk',
                'artisan_region': 'Gadwal Weaving Cluster, Telangana',
                'color_palette': 'Espresso Brown, Antique Gold',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 70,
                'occasions': ['Bridal Trousseau', 'Heritage Collectibles'],
                'base_img': 'gadwal_base.jpg',
                'color_shift': 0.9,
            },
            # 4. Mangalagiri
            {
                'category': 'Mangalagiri Sarees',
                'name': 'Mangalagiri Ivory Nizam Zari Border Cotton Saree',
                'sku': 'HH-MAN-001',
                'short_description': 'Breathable combed cotton handloom saree finished with signature ribbed Nizam border.',
                'description': 'Handwoven in the temple town of Mangalagiri using durable 80s count combed cotton yarn, offering unmatched comfort and dignified Nizam zari border detailing.',
                'price': Decimal('3950.00'),
                'discount_price': Decimal('3450.00'),
                'stock': 12,
                'weaving_technique': 'Pit-Loom Plain Weave with Ribbed Nizam Border',
                'fabric_info': '100% Handspun Combed Pure Cotton',
                'artisan_region': 'Mangalagiri, Guntur District, Andhra Pradesh',
                'color_palette': 'Off-White Ivory, Deep Maroon, Soft Gold',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 86,
                'occasions': ['Graceful Daily Wear', 'Festive & Puja'],
                'base_img': 'mangalagiri_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Mangalagiri Sarees',
                'name': 'Mangalagiri Handloom Pattu-Cotton Checks Saree',
                'sku': 'HH-MAN-002',
                'short_description': 'Fine woven checks on cream cotton-silk canvas with maroon selvedge.',
                'description': 'Combining the sheen of silk warp with the breathability of Mangalagiri cotton weft, this saree transitions effortlessly from workwear to evening gatherings.',
                'price': Decimal('5600.00'),
                'discount_price': None,
                'stock': 9,
                'weaving_technique': 'Handloom Pattu-Cotton Check Weave',
                'fabric_info': 'Mulberry Silk Warp & Combed Cotton Weft',
                'artisan_region': 'Mangalagiri, Andhra Pradesh',
                'color_palette': 'Cream, Maroon, Gold Stripes',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 62,
                'occasions': ['Graceful Daily Wear'],
                'base_img': 'mangalagiri_base.jpg',
                'color_shift': 1.1,
            },
            # 5. Dharmavaram
            {
                'category': 'Dharmavaram Sarees',
                'name': 'Dharmavaram Bridal Burgundy & Gold Brocade Silk Saree',
                'sku': 'HH-DHA-001',
                'short_description': 'Grand bridal Dharmavaram silk saree with intricate peacock brocade pallu.',
                'description': 'Celebrated across South Indian weddings for its muted antique gold sheen and sturdy double-twisted silk yarns, this Dharmavaram bridal saree radiates timeless grandeur.',
                'price': Decimal('24500.00'),
                'discount_price': Decimal('21900.00'),
                'stock': 4,
                'weaving_technique': 'Traditional Pit-Loom Brocade Pallu Weave',
                'fabric_info': '100% Heavy Pure Mulberry Silk',
                'artisan_region': 'Dharmavaram, Sri Sathya Sai District, Andhra Pradesh',
                'color_palette': 'Burgundy Maroon, Antique Gold',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 94,
                'occasions': ['Bridal Trousseau', 'Heritage Collectibles'],
                'base_img': 'dharmavaram_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Dharmavaram Sarees',
                'name': 'Dharmavaram Temple Pavilion Maroon Handloom Saree',
                'sku': 'HH-DHA-002',
                'short_description': 'Ceremonial maroon Dharmavaram silk featuring twin temple borders and gold buttis.',
                'description': 'Woven slowly over three weeks by master artisans in Dharmavaram, offering rich fall, structured pleats, and heirloom longevity.',
                'price': Decimal('19800.00'),
                'discount_price': None,
                'stock': 5,
                'weaving_technique': 'Two-Shuttle Dharmavaram Pit Loom',
                'fabric_info': '100% Pure Mulberry Silk',
                'artisan_region': 'Dharmavaram, Andhra Pradesh',
                'color_palette': 'Deep Maroon, Burnished Gold',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 71,
                'occasions': ['Bridal Trousseau', 'Festive & Puja'],
                'base_img': 'dharmavaram_base.jpg',
                'color_shift': 0.92,
            },
            # 6. Kanchipuram
            {
                'category': 'Kanchipuram Silk Sarees',
                'name': 'Kanchipuram Crimson Korvai Pure Mulberry Silk Saree',
                'sku': 'HH-KAN-001',
                'short_description': 'Heirloom three-ply Kanchipuram silk with hand-joined korvai border and chakram motifs.',
                'description': 'Woven with three-ply twisted mulberry silk in the body and an independently woven contrast border joined via the revered korvai technique.',
                'price': Decimal('28900.00'),
                'discount_price': Decimal('25900.00'),
                'stock': 3,
                'weaving_technique': 'Three-Shuttle Handloom Korvai Interlock',
                'fabric_info': 'Three-Ply Pure Mulberry Silk',
                'artisan_region': 'Kanchipuram, Tamil Nadu',
                'color_palette': 'Crimson Maroon, Dark Espresso, Gold Zari',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 98,
                'occasions': ['Bridal Trousseau', 'Heritage Collectibles'],
                'base_img': 'kanchipuram_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Kanchipuram Silk Sarees',
                'name': 'Kanchipuram Rudraksha Border Bridal Silk Saree',
                'sku': 'HH-KAN-002',
                'short_description': 'Traditional temple rudraksha border woven in rich maroon and gold.',
                'description': 'Featuring auspicious rudraksha bead borders and classic coin buttis across the body, created for sacred ceremonies and heirloom gifting.',
                'price': Decimal('22500.00'),
                'discount_price': None,
                'stock': 4,
                'weaving_technique': 'Throw-Shuttle Pit Loom with Korvai Border',
                'fabric_info': 'Pure Mulberry Silk',
                'artisan_region': 'Pillaiyarpalayam, Kanchipuram, Tamil Nadu',
                'color_palette': 'Maroon, Antique Gold',
                'is_featured': False,
                'is_bestseller': True,
                'popularity_score': 82,
                'occasions': ['Bridal Trousseau', 'Festive & Puja'],
                'base_img': 'kanchipuram_base.jpg',
                'color_shift': 1.12,
            },
            # 7. Banarasi
            {
                'category': 'Banarasi Handloom Sarees',
                'name': 'Banarasi Ivory Kadhua Jangla Pure Silk Saree',
                'sku': 'HH-BAN-001',
                'short_description': 'Luminous ivory Katan silk handwoven in Varanasi with floral jangla kadhua brocade.',
                'description': 'Each floral vine in this Banarasi saree is woven individually using the Kadhua technique—eliminating loose floating threads on the reverse and taking over a month to complete.',
                'price': Decimal('26400.00'),
                'discount_price': Decimal('23500.00'),
                'stock': 4,
                'weaving_technique': 'Handwoven Kadhua Brocade (No Floats)',
                'fabric_info': '100% Pure Katan Mulberry Silk',
                'artisan_region': 'Madanpura & Peelikothi, Varanasi, Uttar Pradesh',
                'color_palette': 'Ivory Cream, Antique Gold Zari',
                'is_featured': True,
                'is_bestseller': True,
                'popularity_score': 93,
                'occasions': ['Bridal Trousseau', 'Heritage Collectibles'],
                'base_img': 'banarasi_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Banarasi Handloom Sarees',
                'name': 'Banarasi Tanchoi Cream Heritage Handloom Saree',
                'sku': 'HH-BAN-002',
                'short_description': 'Supple satin-finish Banarasi silk with delicate all-over woven botanical motifs.',
                'description': 'Lighter than heavy bridal brocades yet richly detailed, this Banarasi handloom drape offers fluid pleats and luminous antique zari artistry.',
                'price': Decimal('17900.00'),
                'discount_price': None,
                'stock': 5,
                'weaving_technique': 'Traditional Pit-Loom Tanchoi Brocade',
                'fabric_info': 'Pure Katan Silk',
                'artisan_region': 'Varanasi, Uttar Pradesh',
                'color_palette': 'Warm Ivory, Champagne Gold',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 69,
                'occasions': ['Festive & Puja', 'Heritage Collectibles'],
                'base_img': 'banarasi_base.jpg',
                'color_shift': 0.93,
            },
            # 8. Kalamkari
            {
                'category': 'Kalamkari Handloom Sarees',
                'name': 'Srikalahasti Hand-Painted Kalamkari Tussar Silk Saree',
                'sku': 'HH-KAL-001',
                'short_description': 'Natural-dyed madder maroon and cream botanical motifs painted freehand on handloom tussar.',
                'description': 'Prepared through traditional milk-treatment and myrobalan washing before freehand drawing with a bamboo kalam pen using natural madder root, jaggery-iron black, and indigo.',
                'price': Decimal('13800.00'),
                'discount_price': Decimal('12200.00'),
                'stock': 5,
                'weaving_technique': 'Handspun Tussar Loom + Bamboo Kalam Pen Painting',
                'fabric_info': '100% Handspun Wild Tussar Silk',
                'artisan_region': 'Srikalahasti, Tirupati District, Andhra Pradesh',
                'color_palette': 'Natural Cream, Madder Maroon, Ochre Gold',
                'is_featured': True,
                'is_bestseller': False,
                'popularity_score': 84,
                'occasions': ['Heritage Collectibles', 'Festive & Puja'],
                'base_img': 'kalamkari_base.jpg',
                'color_shift': 1.0,
            },
            {
                'category': 'Kalamkari Handloom Sarees',
                'name': 'Machilipatnam Natural-Dye Kalamkari Cotton Saree',
                'sku': 'HH-KAL-002',
                'short_description': 'Hand-block printed Kalamkari floral vines on breathable handloom cotton.',
                'description': 'Hand-carved teakwood blocks and vegetable dyes bring timeless lotus and vine motifs onto crisp handloom cotton for effortless daytime elegance.',
                'price': Decimal('4850.00'),
                'discount_price': None,
                'stock': 10,
                'weaving_technique': 'Handloom Cotton + Carved Block Vegetable Dyeing',
                'fabric_info': '100% Pure Handloom Cotton',
                'artisan_region': 'Pedana, Machilipatnam, Andhra Pradesh',
                'color_palette': 'Earthy Cream, Madder Maroon, Antique Ochre',
                'is_featured': False,
                'is_bestseller': False,
                'popularity_score': 67,
                'occasions': ['Graceful Daily Wear'],
                'base_img': 'kalamkari_base.jpg',
                'color_shift': 1.08,
            },
        ]

        created_count = 0
        for pdata in products_data:
            cat = category_objs[pdata['category']]
            product, created = Product.objects.update_or_create(
                sku=pdata['sku'],
                defaults={
                    'category': cat,
                    'name': pdata['name'],
                    'short_description': pdata['short_description'],
                    'description': pdata['description'],
                    'price': pdata['price'],
                    'discount_price': pdata['discount_price'],
                    'stock': pdata['stock'],
                    'weaving_technique': pdata['weaving_technique'],
                    'fabric_info': pdata['fabric_info'],
                    'saree_length': '6.2 meters (5.4m saree + 0.8m blouse)',
                    'blouse_info': 'Includes 0.8m unstitched matching handloom blouse piece',
                    'artisan_region': pdata['artisan_region'],
                    'color_palette': pdata['color_palette'],
                    'is_featured': pdata['is_featured'],
                    'is_bestseller': pdata['is_bestseller'],
                    'popularity_score': pdata['popularity_score'],
                    'is_active': True,
                },
            )
            product.occasions.set([occasion_objs[o] for o in pdata['occasions']])

            if not product.images.exists():
                src_path = static_img_dir / pdata['base_img']
                if src_path.exists():
                    gallery_paths = _create_gallery_variants(
                        src_path,
                        media_prod_dir,
                        product.slug,
                        color_shift=pdata['color_shift'],
                    )
                    for idx, img_path in enumerate(gallery_paths):
                        with open(img_path, 'rb') as f:
                            p_img = ProductImage(
                                product=product,
                                alt_text=f'{product.name} - View {idx + 1}',
                                is_primary=(idx == 0),
                                display_order=idx,
                            )
                            p_img.image.save(img_path.name, File(f), save=True)
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully seeded {len(category_objs)} handloom categories and {len(products_data)} sarees ({created_count} newly created).'
            )
        )
