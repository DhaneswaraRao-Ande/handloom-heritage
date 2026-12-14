from decimal import Decimal
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    """Traditional Indian handloom saree category (e.g., Pochampally Ikat, Kanchipuram Silk)."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    origin_region = models.CharField(
        max_length=120,
        help_text='Primary Indian weaving region or town (e.g., Pochampally, Telangana).',
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('products:shop')}?category={self.slug}"

    def __str__(self):
        return self.name


class Occasion(models.Model):
    """Weave collection or occasion tag for handloom sarees (ManyToMany with Product)."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    """Authentic handmade Indian handloom saree."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
    )
    occasions = models.ManyToManyField(
        Occasion,
        blank=True,
        related_name='products',
        help_text='Occasions or curated collections suited for this saree.',
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sku = models.CharField(max_length=40, unique=True)
    short_description = models.CharField(max_length=280, blank=True)
    description = models.TextField()

    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        help_text='Optional discounted selling price. Leave blank if not discounted.',
    )
    stock = models.PositiveIntegerField(default=1)

    # Handloom saree craftsmanship details
    weaving_technique = models.CharField(
        max_length=160,
        help_text='E.g. Double Ikat Tie-and-Dye, Pit-Loom Jamdani, Korvai Interlock',
    )
    fabric_info = models.CharField(
        max_length=160,
        help_text='E.g. 100% Pure Mulberry Silk, Handspun Mercerized Cotton',
    )
    saree_length = models.CharField(
        max_length=80,
        default='6.2 meters (5.4m saree + 0.8m blouse)',
    )
    blouse_info = models.CharField(
        max_length=160,
        default='Includes 0.8m unstitched matching handloom blouse piece',
    )
    artisan_region = models.CharField(
        max_length=160,
        help_text='Weaving village/cluster and state.',
    )
    color_palette = models.CharField(max_length=120, blank=True)
    care_instructions = models.CharField(
        max_length=220,
        default='Dry clean recommended for silk sarees; gentle hand wash for pure cotton.',
    )

    is_featured = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    popularity_score = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def effective_price(self) -> Decimal:
        if self.discount_price and self.discount_price < self.price:
            return self.discount_price
        return self.price

    @property
    def has_discount(self) -> bool:
        return bool(self.discount_price and self.discount_price < self.price)

    @property
    def discount_percentage(self) -> int:
        if self.has_discount and self.price > 0:
            diff = self.price - self.discount_price
            return int(round((diff / self.price) * 100))
        return 0

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def primary_image(self):
        primary = self.images.filter(is_primary=True).first()
        return primary or self.images.first()

    def get_absolute_url(self):
        return reverse('products:product_detail', kwargs={'slug': self.slug})

    def __str__(self):
        return f'{self.name} ({self.category.name})'


class ProductImage(models.Model):
    """Gallery images for a handloom saree product."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'display_order', 'id']

    def save(self, *args, **kwargs):
        if not self.alt_text and self.product_id:
            self.alt_text = self.product.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Image for {self.product.name}'
