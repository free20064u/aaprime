from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.test import override_settings
from django.templatetags.static import static
from django.urls import reverse
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from audit_log.models import AuditEvent
from .models import Category, Product


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ProductViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="catalog-user",
            email="catalog@example.com",
            password="test-password",
        )
        self.client.force_login(self.user)
        self.category = Category.objects.create(name="Water", slug="water")

    def test_category_view_creates_category(self):
        response = self.client.post(reverse("products:categories"), {
            "name": "Juices",
            "sort_order": "3",
        })

        self.assertRedirects(response, reverse("products:categories"))
        category = Category.objects.get(name="Juices")
        self.assertEqual(category.sort_order, 3)
        self.assertEqual(category.slug, "juices")
        self.assertEqual(AuditEvent.objects.filter(title="Category added").count(), 1)

    def test_product_form_creates_catalogue_record(self):
        response = self.client.post(reverse("products:create"), {
            "name": "Sample Spring Water",
            "category": self.category.pk,
            "pack_size": "500ml × 12",
            "selling_price": "4.50",
            "cost_price": "3.00",
            "reorder_level": "8",
            "color": "water",
            "icon": "bi-droplet-fill",
        })

        self.assertRedirects(response, reverse("products:products"))
        product = Product.objects.get(name="Sample Spring Water")
        self.assertEqual(product.stock_quantity, 0)
        self.assertFalse(product.is_stocked)
        self.assertEqual(product.selling_price, 4.50)
        self.assertEqual(AuditEvent.objects.filter(title="Product added").count(), 1)

    def test_product_can_be_marked_for_inventory_tracking(self):
        response = self.client.post(reverse("products:create"), {
            "name": "Tracked Water",
            "category": self.category.pk,
            "selling_price": "4.50",
            "cost_price": "3.00",
            "reorder_level": "8",
            "is_stocked": "on",
            "color": "water",
            "icon": "bi-droplet-fill",
        })

        self.assertRedirects(response, reverse("products:products"))
        product = Product.objects.get(name="Tracked Water")
        self.assertTrue(product.is_stocked)

    def test_static_product_image_is_rendered_from_staticfiles(self):
        Product.objects.create(
            name="Static Water",
            category=self.category,
            selling_price="2.00",
            static_image="drink_images/belaqua_500ml.png",
        )

        response = self.client.get(reverse("products:products"))

        self.assertContains(response, static("drink_images/belaqua_500ml.png"))

    def test_product_with_existing_stock_cannot_be_untracked(self):
        product = Product.objects.create(
            name="Stocked Water",
            category=self.category,
            selling_price="4.50",
            stock_quantity=3,
            is_stocked=True,
        )

        response = self.client.post(reverse("products:edit", args=(product.pk,)), {
            "name": product.name,
            "category": self.category.pk,
            "pack_size": product.pack_size,
            "selling_price": "4.50",
            "cost_price": "0.00",
            "reorder_level": "8",
            "color": "water",
            "icon": "bi-cup-straw",
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Remove this product's stock before turning off inventory tracking.",
            response.context["form"].errors["is_stocked"],
        )
        product.refresh_from_db()
        self.assertTrue(product.is_stocked)

    def test_product_form_accepts_uploaded_image(self):
        image_buffer = BytesIO()
        Image.new("RGB", (20, 20), color="orange").save(image_buffer, format="PNG")

        response = self.client.post(reverse("products:create"), {
            "name": "Photo Sample",
            "category": self.category.pk,
            "pack_size": "330ml",
            "selling_price": "5.00",
            "cost_price": "3.00",
            "reorder_level": "8",
            "color": "orange",
            "icon": "bi-cup-straw",
            "image": SimpleUploadedFile(
                "sample.png",
                image_buffer.getvalue(),
                content_type="image/png",
            ),
        })

        self.assertRedirects(response, reverse("products:products"))
        product = Product.objects.get(name="Photo Sample")
        self.assertTrue(product.image)
        self.assertTrue(product.image.storage.exists(product.image.name))
        product.image.delete(save=False)

    def test_editing_product_replaces_uploaded_image(self):
        product = Product.objects.create(
            name="Editable Sample",
            category=self.category,
            selling_price="4.00",
            cost_price="2.00",
        )
        image_buffer = BytesIO()
        Image.new("RGB", (20, 20), color="blue").save(image_buffer, format="PNG")

        response = self.client.post(reverse("products:edit", args=(product.pk,)), {
            "name": product.name,
            "category": self.category.pk,
            "pack_size": product.pack_size,
            "selling_price": "4.00",
            "cost_price": "2.00",
            "reorder_level": "8",
            "color": "water",
            "icon": "bi-cup-straw",
            "image": SimpleUploadedFile(
                "replacement.png",
                image_buffer.getvalue(),
                content_type="image/png",
            ),
        })

        self.assertRedirects(response, reverse("products:products"))
        product.refresh_from_db()
        self.assertTrue(product.image.name.endswith("replacement.png"))
        product.image.delete(save=False)

    def test_product_search_finds_items_on_later_pages(self):
        juice_category = Category.objects.create(name="Juice", slug="juice")
        for index in range(1, 12):
            Product.objects.create(
                name=f"Drink {index:02d}",
                category=self.category,
                selling_price="2.00",
            )
        target = Product.objects.create(
            name="Zesty Mango",
            category=juice_category,
            pack_size="750ml",
            selling_price="5.00",
        )

        first_page = self.client.get(reverse("products:products"))
        self.assertNotIn(target, list(first_page.context["products"]))

        by_name = self.client.get(reverse("products:products"), {"q": "zesty"})
        self.assertEqual(list(by_name.context["products"]), [target])
        self.assertEqual(by_name.context["product_count"], 12)
        self.assertContains(by_name, 'value="zesty"')

        by_category = self.client.get(reverse("products:products"), {"q": "juice"})
        self.assertEqual(list(by_category.context["products"]), [target])

        by_pack = self.client.get(reverse("products:products"), {"q": "750ml"})
        self.assertEqual(list(by_pack.context["products"]), [target])

    def test_product_search_preserves_query_across_pagination_links(self):
        for index in range(1, 13):
            Product.objects.create(
                name=f"Fizz {index:02d}",
                category=self.category,
                selling_price="3.00",
            )
        Product.objects.create(
            name="Other Drink",
            category=self.category,
            selling_price="3.00",
        )

        page_one = self.client.get(reverse("products:products"), {"q": "Fizz"})
        self.assertEqual(page_one.context["page_obj"].paginator.count, 12)
        self.assertContains(page_one, 'href="?q=Fizz&amp;page=2"')

        page_two = self.client.get(reverse("products:products"), {"q": "Fizz", "page": 2})
        self.assertEqual(page_two.context["page_obj"].number, 2)
        self.assertEqual(len(page_two.context["products"]), 2)
        self.assertContains(page_two, 'href="?q=Fizz&amp;page=1"')

    def test_product_search_empty_state(self):
        response = self.client.get(reverse("products:products"), {"q": "nonexistent"})

        self.assertEqual(list(response.context["products"]), [])
        self.assertContains(response, "No products match")

    def test_products_page_edit_link_allows_renaming_and_toggling_stocked(self):
        product = Product.objects.create(
            name="Old Name",
            category=self.category,
            selling_price="4.00",
            cost_price="2.50",
            is_stocked=False,
        )

        list_response = self.client.get(reverse("products:products"))
        self.assertContains(list_response, f'href="{reverse("products:edit", args=(product.pk,))}"')

        response = self.client.post(reverse("products:edit", args=(product.pk,)), {
            "name": "New Name",
            "category": self.category.pk,
            "pack_size": product.pack_size,
            "selling_price": "4.00",
            "cost_price": "2.50",
            "reorder_level": "8",
            "is_stocked": "on",
            "color": "water",
            "icon": "bi-cup-straw",
        })

        self.assertRedirects(response, reverse("products:products"))
        product.refresh_from_db()
        self.assertEqual(product.name, "New Name")
        self.assertTrue(product.is_stocked)
