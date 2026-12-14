from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from cart.models import Cart, CartItem
from core.models import ContactMessage, NewsletterSubscriber
from orders.models import Order, OrderItem
from products.models import Category, Occasion, Product


class HandloomHeritageStorefrontTests(TestCase):
    def setUp(self):
        self.cat_pochampally = Category.objects.create(
            name='Pochampally Ikat Sarees',
            origin_region='Pochampally, Telangana',
            description='Double ikat handloom sarees.',
        )
        self.cat_kanchipuram = Category.objects.create(
            name='Kanchipuram Silk Sarees',
            origin_region='Kanchipuram, Tamil Nadu',
            description='Pure mulberry korvai silk sarees.',
        )
        self.occasion_festive = Occasion.objects.create(name='Festive & Puja')

        self.saree_ikat = Product.objects.create(
            category=self.cat_pochampally,
            name='Pochampally Maroon Double Ikat Silk Saree',
            sku='TEST-POC-01',
            short_description='Handwoven double ikat silk.',
            description='Authentic pit loom double ikat saree.',
            price=Decimal('12000.00'),
            discount_price=Decimal('10000.00'),
            stock=5,
            weaving_technique='Double Ikat',
            fabric_info='Pure Mulberry Silk',
            artisan_region='Pochampally, Telangana',
            is_featured=True,
            is_bestseller=True,
            popularity_score=90,
        )
        self.saree_ikat.occasions.add(self.occasion_festive)

        self.saree_kanchi = Product.objects.create(
            category=self.cat_kanchipuram,
            name='Kanchipuram Crimson Korvai Silk Saree',
            sku='TEST-KAN-01',
            short_description='Three-ply korvai silk.',
            description='Authentic handloom korvai silk.',
            price=Decimal('4500.00'),
            stock=2,
            weaving_technique='Korvai Interlock',
            fabric_info='Mulberry Silk',
            artisan_region='Kanchipuram, Tamil Nadu',
            is_featured=True,
            popularity_score=50,
        )

    def test_public_pages_render_ok(self):
        urls = [
            reverse('core:home'),
            reverse('core:about'),
            reverse('core:contact'),
            reverse('products:shop'),
            reverse('products:collections'),
            self.saree_ikat.get_absolute_url(),
            reverse('cart:detail'),
            reverse('accounts:login'),
            reverse('accounts:register'),
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Failed on URL {url}')

    def test_shop_filtering_and_sorting(self):
        # Category filter
        resp = self.client.get(reverse('products:shop'), {'category': self.cat_pochampally.slug})
        self.assertContains(resp, self.saree_ikat.name)
        self.assertNotContains(resp, self.saree_kanchi.name)

        # Price filter (effective price 10000 vs 4500)
        resp_price = self.client.get(reverse('products:shop'), {'max_price': '5000'})
        self.assertContains(resp_price, self.saree_kanchi.name)
        self.assertNotContains(resp_price, self.saree_ikat.name)

        # Search query
        resp_q = self.client.get(reverse('products:shop'), {'q': 'Korvai'})
        self.assertContains(resp_q, self.saree_kanchi.name)
        self.assertNotContains(resp_q, self.saree_ikat.name)

    def test_contact_and_newsletter_forms(self):
        resp = self.client.post(
            reverse('core:contact'),
            {
                'name': 'Ananya Rao',
                'email': 'ananya@example.com',
                'subject': 'Bridal Kanchipuram Inquiry',
                'message': 'Please share availability for temple border sarees.',
            },
        )
        self.assertRedirects(resp, reverse('core:contact'))
        self.assertEqual(ContactMessage.objects.count(), 1)

        resp_news = self.client.post(
            reverse('core:newsletter_subscribe'),
            {'email': 'patron@example.com'},
        )
        self.assertEqual(resp_news.status_code, 302)
        self.assertEqual(NewsletterSubscriber.objects.filter(email='patron@example.com').count(), 1)

    def test_guest_cart_merge_and_checkout_order_flow(self):
        # 1. Protected routes require login
        self.assertEqual(self.client.get(reverse('orders:checkout')).status_code, 302)
        self.assertEqual(self.client.get(reverse('orders:my_orders')).status_code, 302)
        self.assertEqual(self.client.get(reverse('accounts:profile')).status_code, 302)

        # 2. Guest adds saree to session cart and increases qty
        self.client.post(reverse('cart:add', args=[self.saree_kanchi.id]), {'quantity': 1})
        cart_resp = self.client.get(reverse('cart:detail'))
        self.assertContains(cart_resp, self.saree_kanchi.name)
        guest_item = CartItem.objects.get(product=self.saree_kanchi)

        self.client.post(reverse('cart:update', args=[guest_item.id]), {'operation': 'increase'})
        guest_item.refresh_from_db()
        self.assertEqual(guest_item.quantity, 2)

        # 3. Register new customer; guest cart merges automatically
        reg_resp = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'meenakshi_weaver',
                'first_name': 'Meenakshi',
                'last_name': 'Devi',
                'email': 'meenakshi@example.com',
                'password1': 'HandloomSilk#2026',
                'password2': 'HandloomSilk#2026',
            },
        )
        self.assertEqual(reg_resp.status_code, 302)
        user = User.objects.get(username='meenakshi_weaver')
        user_cart = Cart.objects.get(user=user)
        self.assertEqual(user_cart.total_items, 2)

        # 4. Checkout via Cash on Delivery
        checkout_resp = self.client.post(
            reverse('orders:checkout'),
            {
                'full_name': 'Meenakshi Devi',
                'email': 'meenakshi@example.com',
                'mobile_number': '9876543210',
                'shipping_address': '14 Weaver Colony, Jubilee Hills',
                'city': 'Hyderabad',
                'state': 'Telangana',
                'pin_code': '500033',
                'payment_method': Order.PAYMENT_COD,
            },
        )
        self.assertEqual(Order.objects.filter(user=user).count(), 1)
        order = Order.objects.get(user=user)
        self.assertRedirects(checkout_resp, reverse('orders:order_detail', args=[order.order_id]))
        self.assertTrue(order.order_id.startswith('HH-'))
        self.assertEqual(order.subtotal, Decimal('9000.00'))
        self.assertEqual(order.shipping_charge, Decimal('0.00'))
        self.assertEqual(order.total_amount, Decimal('9000.00'))
        self.assertEqual(OrderItem.objects.filter(order=order).count(), 1)

        # Stock deducted and cart cleared
        self.saree_kanchi.refresh_from_db()
        self.assertEqual(self.saree_kanchi.stock, 0)
        self.assertEqual(user_cart.total_items, 0)

        # 5. Cancel pending order restores stock
        cancel_resp = self.client.post(reverse('orders:cancel_order', args=[order.order_id]))
        self.assertRedirects(cancel_resp, reverse('orders:order_detail', args=[order.order_id]))
        order.refresh_from_db()
        self.saree_kanchi.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCELLED)
        self.assertEqual(self.saree_kanchi.stock, 2)
