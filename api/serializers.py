from rest_framework import serializers
from django.contrib.auth import get_user_model
from shops.models import Shop, Product
from orders.models import Order, OrderItem, Cart, CartItem
from payments.models import Payment

User = get_user_model()


# ── Auth ─────────────────────────────────────────────────────────────────────

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name',
                  'role', 'phone_number', 'profile_picture',
                  'is_approved_vendor']
        read_only_fields = ['id', 'role', 'is_approved_vendor']


class RegisterSerializer(serializers.ModelSerializer):
    password  = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model  = User
        fields = ['username', 'email', 'first_name', 'last_name',
                  'phone_number', 'role', 'password', 'password2']

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords do not match.")
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


# ── Shops ────────────────────────────────────────────────────────────────────

class ShopSerializer(serializers.ModelSerializer):
    vendor_name   = serializers.CharField(source='vendor.get_full_name', read_only=True)
    product_count = serializers.IntegerField(read_only=True)

    class Meta:
        model  = Shop
        fields = ['id', 'name', 'slug', 'shop_category', 'description',
                  'logo', 'is_open', 'vendor_name', 'product_count']


# ── Products ─────────────────────────────────────────────────────────────────

class ProductSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_id   = serializers.IntegerField(source='shop.id',   read_only=True)
    in_stock  = serializers.BooleanField(read_only=True)

    class Meta:
        model  = Product
        fields = ['id', 'name', 'slug', 'product_category', 'description',
                  'price', 'image', 'stock', 'is_available',
                  'shop_name', 'shop_id', 'in_stock']


class ProductWriteSerializer(serializers.ModelSerializer):
    """Used by vendors when creating / updating a product."""
    class Meta:
        model  = Product
        fields = ['name', 'product_category', 'description', 'price',
                  'image', 'stock', 'is_available']


# ── Cart ─────────────────────────────────────────────────────────────────────

class CartItemSerializer(serializers.ModelSerializer):
    product_name  = serializers.CharField(source='product.name',  read_only=True)
    product_image = serializers.ImageField(source='product.image', read_only=True)
    unit_price    = serializers.DecimalField(source='product.price',
                                             max_digits=10, decimal_places=2,
                                             read_only=True)
    subtotal      = serializers.DecimalField(max_digits=10, decimal_places=2,
                                             read_only=True)

    class Meta:
        model  = CartItem
        fields = ['id', 'product', 'product_name', 'product_image',
                  'unit_price', 'quantity', 'subtotal']


class CartSerializer(serializers.ModelSerializer):
    items      = CartItemSerializer(source='cart_items', many=True, read_only=True)
    total      = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model  = Cart
        fields = ['id', 'items', 'total', 'item_count']


# ── Orders ───────────────────────────────────────────────────────────────────

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    shop_name    = serializers.CharField(source='product.shop.name', read_only=True)
    subtotal     = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model  = OrderItem
        fields = ['id', 'product', 'product_name', 'shop_name', 'quantity',
                  'unit_price', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items      = OrderItemSerializer(many=True, read_only=True)
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model  = Order
        fields = ['id', 'status', 'note', 'total_price',
                  'item_count', 'items', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'total_price', 'created_at', 'updated_at']


# ── Payments ─────────────────────────────────────────────────────────────────

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Payment
        fields = ['id', 'order', 'amount', 'reference', 'status',
                  'paid_at', 'created_at']
        read_only_fields = fields