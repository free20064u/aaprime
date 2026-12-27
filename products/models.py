from django.db import models
from django.templatetags.static import static
from django.utils.text import slugify


class Category(models.Model):
    """Model representing a product category."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("sort_order", "name")
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Product(models.Model):
    """Model representing a product in the inventory."""

    name = models.CharField(max_length=160)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    pack_size = models.CharField(max_length=80, blank=True, default="")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock_quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=8)
    is_stocked = models.BooleanField(default=False)
    image = models.ImageField(upload_to="products/", blank=True)
    static_image = models.CharField(max_length=180, blank=True, default="")
    color = models.CharField(max_length=32, default="water")
    icon = models.CharField(max_length=64, default="bi-cup-straw")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=0),
                name="products_selling_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(cost_price__gte=0),
                name="products_cost_price_nonnegative",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def stock(self):
        return self.stock_quantity

    @property
    def price(self):
        return self.selling_price

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        if self.static_image:
            return static(self.static_image)
        return ""
