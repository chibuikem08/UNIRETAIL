from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('auth/register/', views.RegisterView.as_view(),  name='api-register'),
    path('auth/login/',    views.LoginView.as_view(),     name='api-login'),
    path('auth/logout/',   views.LogoutView.as_view(),    name='api-logout'),
    path('auth/profile/',  views.ProfileView.as_view(),   name='api-profile'),

    # Shops
    path('shops/',                      views.ShopListView.as_view(),     name='api-shops'),
    path('shops/<slug:slug>/',          views.ShopDetailView.as_view(),   name='api-shop-detail'),
    path('shops/<slug:slug>/products/', views.ShopProductsView.as_view(), name='api-shop-products'),

    # Products
    path('products/',        views.ProductListView.as_view(),   name='api-products'),
    path('products/<int:pk>/', views.ProductDetailView.as_view(), name='api-product-detail'),

    # Cart
    path('cart/',        views.CartView.as_view(),      name='api-cart'),
    path('cart/add/',    views.CartAddView.as_view(),   name='api-cart-add'),
    path('cart/remove/', views.CartRemoveView.as_view(), name='api-cart-remove'),
    path('cart/clear/',  views.CartClearView.as_view(), name='api-cart-clear'),

    # Orders
    path('orders/',              views.OrderListView.as_view(),   name='api-orders'),
    path('orders/<int:pk>/',     views.OrderDetailView.as_view(), name='api-order-detail'),
    path('orders/place/',        views.PlaceOrderView.as_view(),  name='api-order-place'),
    path('orders/<int:pk>/cancel/', views.CancelOrderView.as_view(), name='api-order-cancel'),

    # Vendor
    path('vendor/dashboard/',          views.VendorDashboardView.as_view(),     name='api-vendor-dashboard'),
    path('vendor/products/',           views.VendorProductListView.as_view(),   name='api-vendor-products'),
    path('vendor/products/<int:pk>/',  views.VendorProductDetailView.as_view(), name='api-vendor-product-detail'),
    path('vendor/orders/',             views.VendorOrderListView.as_view(),     name='api-vendor-orders'),
    path('vendor/shop/', views.VendorShopUpdateView.as_view(), name='api-vendor-shop-update'),
]