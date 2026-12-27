"""Create a small, auditable and entirely fictional local demonstration dataset."""

import os
import secrets
import uuid
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone, translation
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import AccountGuard, User
from apps.catalog.images import upload_photo
from apps.catalog.models import Category, Floor, Product, Supplier
from apps.catalog.services import ensure_registered as register_catalog
from apps.core.idempotency import execute_intent, register_intent
from apps.core.payloads import payload_hash
from apps.core.policies import ActorContext
from apps.inventory.models import StockBalance, StockEntry
from apps.inventory.services import ensure_registered as register_inventory
from apps.purchasing.models import OrderLine, PurchaseOrder
from apps.purchasing.services import ensure_registered as register_purchasing
from apps.receiving.models import Receipt
from apps.receiving.services import ensure_registered as register_receiving
from apps.requests.models import Delivery, InternalRequest, RequestLine
from apps.requests.services import ensure_registered as register_requests

SEED_CODE = "DEMO-ITEM-001"
PHOTOS = Path(__file__).resolve().parents[2] / "demo_photos"
DEMO_USERS = [
    ("demo_requester_a", User.Role.ASSISTANT, _("Demandeur A — démonstration"), "DEMO-UNIT-A"),
    ("demo_requester_b", User.Role.DOCTOR, _("Demandeur B — démonstration"), "DEMO-UNIT-B"),
    ("demo_preparer", User.Role.REPLENISHER, _("Préparateur — démonstration"), None),
]
FLOORS = [
    ("DEMO-UNIT-A", _("Accueil")),
    ("DEMO-UNIT-B", _("Atelier")),
    ("DEMO-UNIT-C", _("Salles de formation")),
]
OFFICE, PACKING = _("Fournitures de bureau"), _("Emballage")
HYGIENE, MAINTENANCE = _("Hygiène"), _("Maintenance")
# Code, name, category, unit, counted stock, minimum, target, departments that may request it.
PRODUCTS = [
    ("DEMO-ITEM-001", _("Boîte de rangement"), PACKING, _("boîtes"), 20, 3, 12, "AB"),
    ("DEMO-ITEM-002", _("Rouleau d’étiquettes"), PACKING, _("rouleaux"), 9, 2, 8, "B"),
    ("DEMO-ITEM-003", _("Marqueur effaçable"), OFFICE, _("pièces"), 24, 6, 30, "AC"),
    ("DEMO-ITEM-004", _("Papier A4 (500 feuilles)"), OFFICE, _("ramettes"), 36, 10, 40, "AC"),
    ("DEMO-ITEM-005", _("Gants en nitrile (boîte de 100)"), HYGIENE, _("boîtes"), 14, 6, 20, "B"),
    ("DEMO-ITEM-006", _("Gel hydroalcoolique 500 ml"), HYGIENE, _("flacons"), 5, 8, 24, "ABC"),
    ("DEMO-ITEM-007", _("Piles AA (lot de 10)"), MAINTENANCE, _("lots"), 0, 4, 12, "AB"),
    ("DEMO-ITEM-008", _("Ruban adhésif d’emballage"), PACKING, _("rouleaux"), 18, 5, 15, "AB"),
]
# Requests besides the one for SEED_CODE: requester, quantities, already handed out in full.
REQUESTS = [
    ("demo_requester_a", {"DEMO-ITEM-004": 4, "DEMO-ITEM-008": 2}, True),
    ("demo_requester_b", {"DEMO-ITEM-002": 2, "DEMO-ITEM-005": 1}, False),
]


def demo_password():
    """Random, short enough to read and retype, without characters that look alike."""
    characters = "abcdefghjkmnpqrstuvwxyz23456789"
    groups = ["".join(secrets.choice(characters) for _place in range(4)) for _group in range(3)]
    return "-".join(["Demo", *groups])


class Command(BaseCommand):
    help = "Create fictitious demo data in a confirmed, isolated local PostgreSQL database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--confirm-demo-database",
            required=True,
            help="Exact database name shown by SELECT current_database().",
        )
        parser.add_argument(
            "--language",
            choices=[code for code, _name in settings.LANGUAGES],
            default=settings.LANGUAGE_CODE,
            help="Language of the fictitious names. The interface language is chosen separately.",
        )

    def handle(self, *args, **options):
        database_name = self._current_database()
        self._check_target(database_name, options["confirm_demo_database"])
        if Product.objects.filter(code=SEED_CODE).exists():
            self._assert_complete_seed()
            self.stdout.write("The demo is already complete. No data was changed.")
            return
        manager = self._assert_empty_install()
        with translation.override(options["language"]):
            passwords = self._create(manager)
        self._assert_complete_seed()

        self.stdout.write(self.style.SUCCESS("Fictitious data created."))
        self.stdout.write("Demo accounts, with random passwords shown only once:")
        for username, password in passwords.items():
            self.stdout.write(f"{username}: {password}")
        self.stdout.write("Do not copy these passwords into a log or into Git.")

    def _create(self, manager):
        manager_context = ActorContext(manager.pk, manager.auth_version)
        register_catalog()
        register_inventory()
        register_requests()
        register_purchasing()
        register_receiving()

        created_passwords = {}
        floors = {
            code: self._run(
                manager_context, "catalog.floor.create", {"code": code, "name": str(name)}, 201
            )["resource"]["id"]
            for code, name in FLOORS
        }
        for username, role, display_name, floor_code in DEMO_USERS:
            password = demo_password()
            User.objects.create_user(
                username,
                password,
                display_name=str(display_name),
                role=role,
                floor_id=floors[floor_code] if floor_code else None,
                must_change_password=False,
            )
            created_passwords[username] = password
        demo_users = {username: User.objects.get(username=username) for username, *_ in DEMO_USERS}
        contexts = {
            username: ActorContext(user.pk, user.auth_version)
            for username, user in demo_users.items()
        }

        category_ids = {}
        for name in sorted({str(row[2]) for row in PRODUCTS}):
            result = self._run(manager_context, "catalog.category.create", {"name": name}, 201)
            category_ids[name] = result["resource"]["id"]
        supplier = self._run(
            manager_context,
            "catalog.supplier.create",
            {
                "code": "DEMO-SUP-001",
                "name": gettext("Fournisseur Exemple"),
                "website": "https://example.invalid",
            },
            201,
        )["resource"]

        products = []
        for code, name, category, unit, _counted, minimum, target, _floors in PRODUCTS:
            result = self._run(
                manager_context,
                "catalog.product.create",
                {
                    "code": code,
                    "name": str(name),
                    "category_id": category_ids[str(category)],
                    "unit": str(unit),
                    "minimum": minimum,
                    "target": target,
                },
                201,
            )
            products.append(Product.objects.get(pk=result["resource"]["id"]))

        initial_lines = []
        for product, row in zip(products, PRODUCTS, strict=True):
            balance = StockBalance.objects.get(product=product)
            initial_lines.append(
                {
                    "product_id": str(product.pk),
                    "expected_stock_version": balance.version,
                    "expected_product_version": product.version,
                    "counted_quantity": row[4],
                }
            )
        self._run(
            contexts["demo_preparer"],
            "inventory.initial",
            {"lines": initial_lines},
            201,
        )

        upload_request = SimpleNamespace(
            user=manager, user_session_id=None, correlation_id=uuid.uuid4()
        )
        for product in products:
            product.refresh_from_db()
            upload = SimpleUploadedFile(
                "fictitious-item.png",
                (PHOTOS / f"{product.code}.png").read_bytes(),
                content_type="image/png",
            )
            response = upload_photo(
                upload_request,
                product.pk,
                upload,
                expected_version=product.version,
                identifier=str(uuid.uuid4()),
                key=uuid.uuid4().hex,
            )
            self._expect(response.status, 200, "photo")
            product.refresh_from_db()
            self._run(
                manager_context,
                "catalog.product.activate",
                {
                    "expected_version": product.version,
                    "inventory_verified": True,
                    "photo_verified": True,
                },
                200,
                resource_id=product.pk,
            )

        for product, row in zip(products, PRODUCTS, strict=True):
            product.refresh_from_db()
            permissions = [
                {
                    "floor_id": floors[f"DEMO-UNIT-{letter}"],
                    "visible": True,
                    "demandable": True,
                    "maximum": 8,
                }
                for letter in row[7]
            ]
            self._run(
                manager_context,
                "catalog.product.permissions",
                {"expected_version": product.version, "permissions": permissions},
                200,
                resource_id=product.pk,
            )

        product = products[0]
        product.refresh_from_db()
        self._run(
            manager_context,
            "catalog.product.suppliers",
            {
                "expected_version": product.version,
                "suppliers": [
                    {
                        "supplier_id": supplier["id"],
                        "preferred": True,
                        "reference": "EXAMPLE-ITEM-01",
                        "website": "https://example.invalid/item",
                    }
                ],
            },
            200,
            resource_id=product.pk,
        )
        product.refresh_from_db()
        purchase = self._run(
            manager_context,
            "orders.create",
            {
                "supplier_id": supplier["id"],
                "purchased_on": timezone.localdate().isoformat(),
                "lines": [
                    {
                        "product_id": str(product.pk),
                        "quantity": 8,
                        "expected_product_version": product.version,
                    }
                ],
                "purchase_confirmed": True,
            },
            201,
        )
        order = PurchaseOrder.objects.get(pk=purchase["resource"]["id"])
        order_line = OrderLine.objects.get(order=order)
        balance = StockBalance.objects.get(product=product)
        self._run(
            contexts["demo_preparer"],
            "receipts.create",
            {
                "expected_version": order.version,
                "lines": [
                    {
                        "order_line_id": str(order_line.pk),
                        "conforming": 4,
                        "nonconforming": 0,
                        "nonconformity": "",
                        "expected_stock_version": balance.version,
                    }
                ],
            },
            201,
            resource_id=order.pk,
        )

        preparer = contexts["demo_preparer"]
        for username, quantities, handed_out in REQUESTS:
            request = self._request(contexts[username], quantities)
            if handed_out:
                self._hand_out(preparer, request, "COMPLETE", quantities)
        # Last, because a complete seed is recognised by this partially issued request.
        request = self._request(contexts["demo_requester_a"], {SEED_CODE: 3})
        self._hand_out(preparer, request, "LATER", {SEED_CODE: 2})
        return created_passwords

    def _request(self, context, quantities):
        products = Product.objects.in_bulk(quantities, field_name="code")
        result = self._run(
            context,
            "requests.create",
            {
                "lines": [
                    {"product_id": str(products[code].pk), "quantity": quantity}
                    for code, quantity in quantities.items()
                ]
            },
            201,
        )
        return InternalRequest.objects.get(pk=result["resource"]["id"])

    def _hand_out(self, context, request, mode, quantities):
        self._run(
            context,
            "requests.claim",
            {"expected_version": request.version},
            200,
            resource_id=request.pk,
        )
        request.refresh_from_db()
        self._run(
            context,
            "requests.deliver",
            {
                "expected_version": request.version,
                "mode": mode,
                "lines": [
                    {
                        "request_line_id": str(line.pk),
                        "delivered_quantity": quantities[line.product.code],
                        "missing_quantity": 0,
                    }
                    for line in request.lines.select_related("product")
                ],
            },
            201,
            resource_id=request.pk,
        )

    def _run(self, context, command_type, payload, expected_status, resource_id=None):
        intent_id, key = uuid.uuid4(), uuid.uuid4().hex
        register_intent(
            context,
            intent_id=intent_id,
            key=key,
            fingerprint=payload_hash(payload),
            command_type=command_type,
            resource_id=resource_id,
        )
        outcome = execute_intent(context, intent_id=intent_id, key=key, payload=payload)
        self._expect(outcome.status, expected_status, command_type)
        return outcome.body

    @staticmethod
    def _current_database():
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user")
            database_name, database_user = cursor.fetchone()
        if not database_name or not database_user:
            raise CommandError("The current PostgreSQL database cannot be identified.")
        return database_name

    def _check_target(self, database_name, confirmed):
        module = os.environ.get("DJANGO_SETTINGS_MODULE", "")
        test_mode = module == "config.settings.test" and settings.ROOT_URLCONF == "tests.urls"
        prefix = "test_stock_app_" if test_mode else "demo_stock_app_"
        expected_module = "config.settings.test" if test_mode else "config.settings.development"
        host = connection.settings_dict.get("HOST")
        owner = os.environ.get("DATABASE_USER")
        runtime = os.environ.get("RUNTIME_DATABASE_USER")
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_user")
            current_user = cursor.fetchone()[0]
        if (
            module != expected_module
            or not settings.DEBUG
            or connection.vendor != "postgresql"
            or host not in {"127.0.0.1", "localhost", "::1"}
            or not database_name.startswith(prefix)
            or confirmed != database_name
            or os.environ.get("ALLOW_FICTITIOUS_DEMO_SEED") != "1"
            or not owner
            or current_user != owner
            or current_user == runtime
            or settings.NOTIFICATION_EXTERNAL_ALLOWED
            or settings.NOTIFICATION_PUSH_ENABLED
            or settings.EMAIL_BACKEND != "django.core.mail.backends.locmem.EmailBackend"
        ):
            raise CommandError(
                "Nothing was created. The demo needs its own local PostgreSQL database, confirmed by its "
                "exact name, the development settings, and external sending turned off."
            )

    def _assert_empty_install(self):
        active_managers = User.objects.filter(role=User.Role.ADMIN, is_active=True)
        if active_managers.count() != 1:
            raise CommandError("First create a single local manager account.")
        manager = active_managers.get()
        guard = AccountGuard.objects.filter(pk=1, initialized=True).exists()
        business_rows = [
            Floor.objects.exists(),
            Category.objects.exists(),
            Supplier.objects.exists(),
            Product.objects.exists(),
            StockEntry.objects.exists(),
            InternalRequest.objects.exists(),
            PurchaseOrder.objects.exists(),
            Receipt.objects.exists(),
            User.objects.exclude(pk=manager.pk).exists(),
        ]
        if not guard or manager.must_change_password or any(business_rows):
            raise CommandError(
                "The database is not empty, or the manager still has to change the temporary password. "
                "No data was changed. Use a new database for the demo."
            )
        return manager

    @staticmethod
    def _expect(actual, expected, stage):
        if actual != expected:
            raise CommandError(
                f"The demo stopped at {stage} (HTTP {actual}). "
                "Nothing was deleted. Use a new database for the demo."
            )

    def _assert_complete_seed(self):
        from apps.receiving.models import Receipt as ReceivingReceipt

        codes = {row[0] for row in PRODUCTS}
        products = list(Product.objects.filter(code__in=codes).select_related("stock"))
        expected_users = {row[0] for row in DEMO_USERS}
        actual_users = set(
            User.objects.filter(username__in=expected_users).values_list("username", flat=True)
        )
        request = (
            InternalRequest.objects.filter(
                assistant__username="demo_requester_a", lines__product__code=SEED_CODE
            )
            .distinct()
            .first()
        )
        order = PurchaseOrder.objects.filter(lines__product__code=SEED_CODE).distinct().first()
        receipt_exists = (
            ReceivingReceipt.objects.filter(event__order=order).exists() if order else False
        )
        if (
            len(products) != len(PRODUCTS)
            or actual_users != expected_users
            or Floor.objects.filter(code__in=[row[0] for row in FLOORS]).count() != len(FLOORS)
            or request is None
            or not Delivery.objects.filter(request=request).exists()
            or order is None
            or not receipt_exists
        ):
            raise CommandError(
                "The demo is incomplete. Nothing was deleted. Use a new database for the demo."
            )
        for product in products:
            balance = product.stock
            if balance.physical is None or not 0 <= balance.reserved <= balance.physical:
                raise CommandError("The stock check of the demo failed.")
        request_line = RequestLine.objects.filter(request=request, product__code=SEED_CODE).get()
        if (
            request_line.quantity
            != request_line.delivered + request_line.closed + request_line.reservation.remaining
            or (
                request_line.quantity,
                request_line.delivered,
                request_line.closed,
                request_line.reservation.remaining,
            )
            != (3, 2, 0, 1)
        ):
            raise CommandError("The check of the request quantities failed.")
        order_line = OrderLine.objects.filter(order=order, product__code=SEED_CODE).get()
        if (
            order_line.quantity != order_line.received + order_line.cancelled + order_line.waiting
            or (order_line.quantity, order_line.received, order_line.cancelled, order_line.waiting)
            != (8, 4, 0, 4)
        ):
            raise CommandError("The check of the supplier order quantities failed.")
        demo_stock = StockBalance.objects.get(product__code=SEED_CODE)
        if (demo_stock.physical, demo_stock.reserved, demo_stock.available) != (22, 1, 21):
            raise CommandError("The check of the P/R/D balance failed.")
