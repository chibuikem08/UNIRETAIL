from rest_framework                 import generics, status
from rest_framework.views           import APIView
from rest_framework.response        import Response
from rest_framework.permissions     import IsAuthenticated, AllowAny
from rest_framework.authtoken.models import Token
from django.contrib.auth            import authenticate, get_user_model
from django.shortcuts               import get_object_or_404

from shops.models  import Shop, Product
from orders.models import Order, OrderItem, Cart, CartItem
from .serializers  import (
    UserSerializer, RegisterSerializer,
    ShopSerializer, ProductSerializer, ProductWriteSerializer,
    CartSerializer, CartItemSerializer,
    OrderSerializer, OrderItemSerializer,
)

User = get_user_model()


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user  = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data},
                        status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user     = authenticate(username=username, password=password)
        if not user:
            return Response({'error': 'Invalid credentials'},
                            status=status.HTTP_401_UNAUTHORIZED)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UserSerializer(user).data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response({'detail': 'Logged out.'}, status=status.HTTP_200_OK)


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


# ── Shops ────────────────────────────────────────────────────────────────────

class ShopListView(generics.ListAPIView):
    serializer_class   = ShopSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Shop.objects.filter(vendor__is_approved_vendor=True)
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)
        return qs


class ShopDetailView(generics.RetrieveAPIView):
    serializer_class   = ShopSerializer
    permission_classes = [AllowAny]
    lookup_field       = 'slug'

    def get_queryset(self):
        return Shop.objects.filter(vendor__is_approved_vendor=True)


class ShopProductsView(generics.ListAPIView):
    serializer_class   = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        shop = get_object_or_404(Shop, slug=self.kwargs['slug'])
        return Product.objects.filter(shop=shop, is_available=True)


# ── Products ─────────────────────────────────────────────────────────────────

class ProductListView(generics.ListAPIView):
    serializer_class   = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Product.objects.filter(is_available=True, shop__vendor__is_approved_vendor=True)
        q        = self.request.query_params.get('q')
        category = self.request.query_params.get('category')
        if q:
            qs = qs.filter(name__icontains=q)
        if category:
            qs = qs.filter(category=category)
        return qs


class ProductDetailView(generics.RetrieveAPIView):
    serializer_class   = ProductSerializer
    permission_classes = [AllowAny]
    queryset           = Product.objects.filter(is_available=True)


# ── Cart ─────────────────────────────────────────────────────────────────────

class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return Response(CartSerializer(cart).data)


class CartAddView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        product_id = request.data.get('product_id')
        quantity   = int(request.data.get('quantity', 1))
        product    = get_object_or_404(Product, pk=product_id, is_available=True)
        cart, _    = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created:
            item.quantity += quantity
        else:
            item.quantity = quantity
        item.save()
        return Response(CartSerializer(cart).data)


class CartRemoveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        item_id = request.data.get('item_id')
        cart, _ = Cart.objects.get_or_create(user=request.user)
        CartItem.objects.filter(pk=item_id, cart=cart).delete()
        return Response(CartSerializer(cart).data)


class CartClearView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.clear()
        return Response(CartSerializer(cart).data)


# ── Orders ───────────────────────────────────────────────────────────────────

class OrderListView(generics.ListAPIView):
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user)


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user)


class PlaceOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart = get_object_or_404(Cart, user=request.user)
        if not cart.cart_items.exists():
            return Response({'error': 'Your cart is empty.'},
                            status=status.HTTP_400_BAD_REQUEST)

        note  = request.data.get('note', '')
        order = Order.objects.create(buyer=request.user, note=note)

        for cart_item in cart.cart_items.select_related('product'):
            OrderItem.objects.create(
                order      = order,
                product    = cart_item.product,
                quantity   = cart_item.quantity,
                unit_price = cart_item.product.price,
            )

        order.compute_total()
        cart.clear()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class CancelOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk, buyer=request.user)
        if not order.can_cancel:
            return Response({'error': 'Only pending orders can be cancelled.'},
                            status=status.HTTP_400_BAD_REQUEST)
        order.status = Order.Status.CANCELLED
        order.save()
        return Response(OrderSerializer(order).data)


# ── Vendor Dashboard ─────────────────────────────────────────────────────────

class VendorDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_vendor:
            return Response({'error': 'Vendor access only.'},
                            status=status.HTTP_403_FORBIDDEN)
        shop = get_object_or_404(Shop, vendor=request.user)
        orders = Order.objects.filter(items__product__shop=shop).distinct()
        return Response({
            'shop':           ShopSerializer(shop).data,
            'total_products': shop.products.count(),
            'total_orders':   orders.count(),
            'pending_orders': orders.filter(status='PENDING').count(),
            'total_revenue':  sum(o.total_price for o in orders.filter(status='COMPLETED')),
        })


class VendorProductListView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ProductWriteSerializer
        return ProductSerializer

    def get_queryset(self):
        shop = get_object_or_404(Shop, vendor=self.request.user)
        return Product.objects.filter(shop=shop)

    def perform_create(self, serializer):
        shop = get_object_or_404(Shop, vendor=self.request.user)
        serializer.save(shop=shop)


class VendorProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return ProductWriteSerializer
        return ProductSerializer

    def get_queryset(self):
        shop = get_object_or_404(Shop, vendor=self.request.user)
        return Product.objects.filter(shop=shop)


class VendorOrderListView(generics.ListAPIView):
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        shop = get_object_or_404(Shop, vendor=self.request.user)
        return Order.objects.filter(
            items__product__shop=shop
        ).distinct().order_by('-created_at')

class VendorShopUpdateView(generics.RetrieveUpdateAPIView):
    serializer_class = ShopSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return get_object_or_404(Shop, vendor=self.request.user)