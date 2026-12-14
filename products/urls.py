from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('shop/', views.shop, name='shop'),
    path('collections/', views.collections, name='collections'),
    path('saree/<slug:slug>/', views.product_detail, name='product_detail'),
]
