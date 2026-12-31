from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountProfile
from deliveries.models import Delivery, MatchDecline, Notification
from inventory.models import StockItem
from needs.models import Need, NeedComment, NeedInterest

User = get_user_model()


class DryRunRollback(Exception):
    pass


class Command(BaseCommand):
    help = "Create or refresh clearly labeled ReliefMatch demo accounts and 30-day sample activity."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Shared password for the DEMO-only accounts.")
        parser.add_argument("--dry-run", action="store_true", help="Build the seed inside a transaction and roll it back.")

    def handle(self, *args, **options):
        password = options["password"]
        if len(password) < 12:
            raise CommandError("Use a demo password of at least 12 characters.")

        now = timezone.now()
        point = lambda days: now - timedelta(days=days)
        account_specs = [
            {"key": "admin", "email": "demo.admin@reliefmatch.test", "first": "DEMO", "last": "Admin", "role": AccountProfile.Role.ADMIN, "staff": True, "days": 29},
            {"key": "ops", "email": "demo.ops@reliefmatch.test", "first": "DEMO", "last": "Operations", "role": AccountProfile.Role.ADMIN, "staff": True, "days": 24},
            {"key": "member1", "email": "demo.member01@reliefmatch.test", "first": "DEMO", "last": "Community 01", "role": AccountProfile.Role.USER, "days": 26},
            {"key": "member2", "email": "demo.member02@reliefmatch.test", "first": "DEMO", "last": "Community 02", "role": AccountProfile.Role.USER, "days": 19},
            {"key": "vol1", "email": "demo.volunteer01@reliefmatch.test", "first": "DEMO", "last": "Volunteer 01", "role": AccountProfile.Role.VOLUNTEER, "days": 25, "skills": "First aid, delivery coordination", "areas": "Bhola, Barishal", "availability": "available"},
            {"key": "vol2", "email": "demo.volunteer02@reliefmatch.test", "first": "DEMO", "last": "Volunteer 02", "role": AccountProfile.Role.VOLUNTEER, "days": 18, "skills": "Water distribution, field reporting", "areas": "Sunamganj, Sylhet", "availability": "available"},
            {"key": "vol3", "email": "demo.volunteer03@reliefmatch.test", "first": "DEMO", "last": "Volunteer 03", "role": AccountProfile.Role.VOLUNTEER, "days": 14, "skills": "Shelter setup, transport", "areas": "Satkhira, Khulna", "availability": "limited"},
            {"key": "ngo1", "email": "demo.ngo.river@reliefmatch.test", "first": "DEMO", "last": "NGO River Aid", "role": AccountProfile.Role.NGO, "organization": "DEMO · River Aid Collective", "days": 28},
            {"key": "ngo2", "email": "demo.ngo.health@reliefmatch.test", "first": "DEMO", "last": "NGO Health Link", "role": AccountProfile.Role.NGO, "organization": "DEMO · Health Link Network", "days": 23},
            {"key": "ngo3", "email": "demo.ngo.coastal@reliefmatch.test", "first": "DEMO", "last": "NGO Coastal Aid", "role": AccountProfile.Role.NGO, "organization": "DEMO · Coastal Aid Group", "days": 17},
        ]

        need_specs = [
            {"key": "food_pending", "title": "DEMO · Food packs requested near Char Fasson", "description": "DEMO DATA — simulated community report for interface review. This is not a live emergency.", "category": Need.Category.FOOD, "quantity": 35, "people": 62, "unit": "food packs", "urgency": Need.Urgency.HIGH, "place": "Char Fasson", "district": "Bhola", "upazila": "Char Fasson", "coords": (22.1870, 90.7530), "status": Need.Status.PENDING, "owner": "member1", "days": 27},
            {"key": "water_pending", "title": "DEMO · Drinking water for Tanguar Haor families", "description": "DEMO DATA — fictional flood response scenario. Awaiting administrator review.", "category": Need.Category.WATER, "quantity": 48, "people": 96, "unit": "water kits", "urgency": Need.Urgency.CRITICAL, "place": "Tahirpur riverside", "district": "Sunamganj", "upazila": "Tahirpur", "coords": (25.0910, 91.1170), "status": Need.Status.PENDING, "owner": "member2", "days": 24},
            {"key": "medicine_verified", "title": "DEMO · First-aid kits for a temporary shelter", "description": "DEMO DATA — simulated need. The shelter and people count are fictional.", "category": Need.Category.MEDICINE, "quantity": 24, "people": 31, "unit": "medicine kits", "urgency": Need.Urgency.HIGH, "place": "Dowarabazar shelter", "district": "Sunamganj", "upazila": "Dowarabazar", "coords": (25.0330, 91.5640), "status": Need.Status.VERIFIED, "owner": "member1", "days": 21},
            {"key": "shelter_verified", "title": "DEMO · Tarpaulins for displaced households", "description": "DEMO DATA — sample request created for testing NGO match suggestions.", "category": Need.Category.SHELTER, "quantity": 18, "people": 54, "unit": "tarpaulins", "urgency": Need.Urgency.NORMAL, "place": "Shyamnagar community hall", "district": "Satkhira", "upazila": "Shyamnagar", "coords": (22.3370, 89.1020), "status": Need.Status.VERIFIED, "owner": "member2", "days": 19},
            {"key": "food_assigned", "title": "DEMO · Family food kits assigned for delivery", "description": "DEMO DATA — an example accepted NGO match with volunteer assignment.", "category": Need.Category.FOOD, "quantity": 40, "people": 72, "unit": "food kits", "urgency": Need.Urgency.HIGH, "place": "Chilmari relief point", "district": "Kurigram", "upazila": "Chilmari", "coords": (25.5570, 89.6720), "status": Need.Status.ASSIGNED, "owner": "member1", "days": 16},
            {"key": "water_progress", "title": "DEMO · Water delivery currently in progress", "description": "DEMO DATA — sample operation with a volunteer en route.", "category": Need.Category.WATER, "quantity": 30, "people": 45, "unit": "water kits", "urgency": Need.Urgency.CRITICAL, "place": "Tazumuddin school yard", "district": "Bhola", "upazila": "Tazumuddin", "coords": (22.4620, 90.8320), "status": Need.Status.IN_PROGRESS, "owner": "member2", "days": 12},
            {"key": "medicine_done", "title": "DEMO · First-aid supplies delivered", "description": "DEMO DATA — completed sample handoff; not a real delivery report.", "category": Need.Category.MEDICINE, "quantity": 20, "people": 20, "unit": "medicine kits", "urgency": Need.Urgency.NORMAL, "place": "Gowainghat clinic point", "district": "Sylhet", "upazila": "Gowainghat", "coords": (25.1070, 92.0120), "status": Need.Status.RESOLVED, "owner": "member1", "days": 9, "resolved_days": 3},
            {"key": "food_done", "title": "DEMO · Dry food handoff confirmed", "description": "DEMO DATA — completed sample handoff for product demonstration.", "category": Need.Category.FOOD, "quantity": 30, "people": 48, "unit": "food packs", "urgency": Need.Urgency.NORMAL, "place": "Derai market shelter", "district": "Sunamganj", "upazila": "Derai", "coords": (25.1270, 91.4070), "status": Need.Status.RESOLVED, "owner": "member2", "days": 6, "resolved_days": 2},
            {"key": "clothes_rejected", "title": "DEMO · Duplicate clothing request (reviewed)", "description": "DEMO DATA — example rejected duplicate for admin review UI.", "category": Need.Category.CLOTHING, "quantity": 15, "people": 18, "unit": "clothing bundles", "urgency": Need.Urgency.LOW, "place": "Demo review location", "district": "Sylhet", "upazila": "Sylhet Sadar", "coords": (24.8940, 91.8680), "status": Need.Status.REJECTED, "owner": "member1", "days": 5},
        ]

        stock_specs = [
            {"key": "food_assignment", "ngo": "ngo1", "name": "DEMO · Family food kits", "category": StockItem.Category.FOOD, "quantity": 80, "reserved": 40, "unit": "food kits", "place": "Chilmari depot", "district": "Kurigram", "upazila": "Chilmari", "coords": (25.5550, 89.6700), "expiry": 80, "days": 26},
            {"key": "water_progress", "ngo": "ngo1", "name": "DEMO · Emergency water kits", "category": StockItem.Category.WATER, "quantity": 50, "reserved": 30, "unit": "water kits", "place": "Tazumuddin supply point", "district": "Bhola", "upazila": "Tazumuddin", "coords": (22.4600, 90.8300), "expiry": 120, "days": 18},
            {"key": "medicine_active", "ngo": "ngo2", "name": "DEMO · First-aid medicine kits", "category": StockItem.Category.MEDICINE, "quantity": 60, "reserved": 0, "unit": "medicine kits", "place": "Sunamganj health desk", "district": "Sunamganj", "upazila": "Sunamganj Sadar", "coords": (25.0650, 91.3950), "expiry": 50, "days": 22},
            {"key": "medicine_done", "ngo": "ngo2", "name": "DEMO · Clinic first-aid kits", "category": StockItem.Category.MEDICINE, "quantity": 40, "reserved": 0, "unit": "medicine kits", "place": "Gowainghat clinic point", "district": "Sylhet", "upazila": "Gowainghat", "coords": (25.1090, 92.0100), "expiry": 35, "days": 20},
            {"key": "shelter_active", "ngo": "ngo3", "name": "DEMO · Family shelter tarpaulins", "category": StockItem.Category.SHELTER, "quantity": 42, "reserved": 0, "unit": "tarpaulins", "place": "Shyamnagar store", "district": "Satkhira", "upazila": "Shyamnagar", "coords": (22.3390, 89.1040), "expiry": None, "days": 15},
            {"key": "food_done", "ngo": "ngo3", "name": "DEMO · Dry food packs (remaining)", "category": StockItem.Category.FOOD, "quantity": 25, "reserved": 0, "unit": "food packs", "place": "Derai depot", "district": "Sunamganj", "upazila": "Derai", "coords": (25.1290, 91.4050), "expiry": 65, "days": 12},
            {"key": "water_active", "ngo": "ngo3", "name": "DEMO · Sealed drinking-water jerrycans", "category": StockItem.Category.WATER, "quantity": 75, "reserved": 0, "unit": "water kits", "place": "Bhola coastal store", "district": "Bhola", "upazila": "Bhola Sadar", "coords": (22.6850, 90.6480), "expiry": 100, "days": 10},
        ]

        try:
            with transaction.atomic():
                users = {}
                for spec in account_specs:
                    user, _ = User.objects.get_or_create(username=spec["email"], defaults={"email": spec["email"]})
                    user.email = spec["email"]
                    user.first_name = spec["first"]
                    user.last_name = spec["last"]
                    user.is_active = True
                    user.is_staff = spec.get("staff", False)
                    user.is_superuser = spec.get("staff", False)
                    user.set_password(password)
                    user.save()
                    created_at = point(spec["days"])
                    User.objects.filter(pk=user.pk).update(date_joined=created_at)
                    profile, _ = AccountProfile.objects.update_or_create(
                        user=user,
                        defaults={
                            "role": spec["role"],
                            "organization_name": spec.get("organization", ""),
                            "phone": "DEMO-000-0000",
                            "skills": spec.get("skills", ""),
                            "preferred_areas": spec.get("areas", ""),
                            "availability": spec.get("availability", "available"),
                            "is_verified": spec["role"] == AccountProfile.Role.NGO,
                        },
                    )
                    AccountProfile.objects.filter(pk=profile.pk).update(created_at=created_at)
                    users[spec["key"]] = user

                needs = {}
                for spec in need_specs:
                    created_at = point(spec["days"])
                    need, _ = Need.objects.update_or_create(
                        title=spec["title"],
                        created_by=users[spec["owner"]],
                        defaults={
                            "description": spec["description"],
                            "source_text": "DEMO DATA — fictional report, seeded for product demonstration.",
                            "category": spec["category"],
                            "quantity": spec["quantity"],
                            "people_affected": spec["people"],
                            "unit": spec["unit"],
                            "urgency": spec["urgency"],
                            "location_name": spec["place"],
                            "district": spec["district"],
                            "upazila": spec["upazila"],
                            "latitude": spec["coords"][0],
                            "longitude": spec["coords"][1],
                            "status": spec["status"],
                            "resolved_at": point(spec["resolved_days"]) if spec.get("resolved_days") else None,
                        },
                    )
                    Need.objects.filter(pk=need.pk).update(created_at=created_at, updated_at=created_at)
                    needs[spec["key"]] = need

                stocks = {}
                for spec in stock_specs:
                    stock, _ = StockItem.objects.update_or_create(
                        organization=users[spec["ngo"]],
                        name=spec["name"],
                        defaults={
                            "category": spec["category"],
                            "quantity": spec["quantity"],
                            "unit": spec["unit"],
                            "reserved_quantity": spec["reserved"],
                            "expiry_date": timezone.localdate() + timedelta(days=spec["expiry"]) if spec["expiry"] else None,
                            "location_name": spec["place"],
                            "district": spec["district"],
                            "upazila": spec["upazila"],
                            "latitude": spec["coords"][0],
                            "longitude": spec["coords"][1],
                        },
                    )
                    StockItem.objects.filter(pk=stock.pk).update(created_at=point(spec["days"]), updated_at=point(spec["days"]))
                    stocks[spec["key"]] = stock

                delivery_specs = [
                    {"need": "food_assigned", "stock": "food_assignment", "volunteer": "vol1", "quantity": 40, "status": Delivery.Status.ASSIGNED, "days": 14},
                    {"need": "water_progress", "stock": "water_progress", "volunteer": "vol2", "quantity": 30, "status": Delivery.Status.IN_PROGRESS, "days": 10},
                    {"need": "medicine_done", "stock": "medicine_done", "volunteer": "vol2", "quantity": 20, "status": Delivery.Status.RESOLVED, "days": 4},
                    {"need": "food_done", "stock": "food_done", "volunteer": "vol3", "quantity": 30, "status": Delivery.Status.RESOLVED, "days": 2},
                ]
                deliveries = {}
                for spec in delivery_specs:
                    need = needs[spec["need"]]
                    stock = stocks[spec["stock"]]
                    delivery, _ = Delivery.objects.update_or_create(
                        need=need,
                        stock_item=stock,
                        defaults={
                            "organization": stock.organization,
                            "assigned_volunteer": users[spec["volunteer"]],
                            "quantity": spec["quantity"],
                            "status": spec["status"],
                            "completed_at": point(spec["days"]) if spec["status"] == Delivery.Status.RESOLVED else None,
                        },
                    )
                    Delivery.objects.filter(pk=delivery.pk).update(created_at=point(spec["days"]), updated_at=point(spec["days"]))
                    deliveries[spec["need"]] = delivery

                interest_specs = [
                    ("water_pending", "vol1", NeedInterest.State.INTERESTED, 22),
                    ("water_pending", "member1", NeedInterest.State.GOING, 20),
                    ("medicine_verified", "vol2", NeedInterest.State.GOING, 18),
                    ("medicine_verified", "member2", NeedInterest.State.INTERESTED, 17),
                    ("shelter_verified", "vol3", NeedInterest.State.INTERESTED, 15),
                    ("shelter_verified", "member1", NeedInterest.State.GOING, 14),
                    ("food_assigned", "vol1", NeedInterest.State.GOING, 13),
                    ("water_progress", "vol2", NeedInterest.State.HELPED, 8),
                    ("medicine_done", "member1", NeedInterest.State.HELPED, 3),
                    ("food_done", "member2", NeedInterest.State.HELPED, 2),
                ]
                for need_key, user_key, state, days in interest_specs:
                    row, _ = NeedInterest.objects.update_or_create(
                        need=needs[need_key], user=users[user_key],
                        defaults={"state": state, "note": "DEMO activity record."},
                    )
                    NeedInterest.objects.filter(pk=row.pk).update(created_at=point(days), updated_at=point(days))

                comment_specs = [
                    ("water_pending", "vol1", "DEMO update: a volunteer is checking the route and access point." , 21),
                    ("water_pending", "member1", "DEMO update: the temporary collection point is beside the school gate." , 20),
                    ("medicine_verified", "vol2", "DEMO update: available kits are being checked with the shelter contact." , 17),
                    ("shelter_verified", "ngo3", "DEMO update: stock availability has been reviewed for this sample request." , 14),
                    ("food_assigned", "vol1", "DEMO update: delivery assignment accepted; departure time is simulated." , 13),
                    ("water_progress", "vol2", "DEMO update: sample operation marked in progress for workflow review." , 9),
                    ("medicine_done", "member1", "DEMO update: sample handoff confirmed for this product scenario." , 3),
                    ("food_done", "vol3", "DEMO update: sample delivery completion recorded." , 2),
                ]
                for need_key, user_key, body, days in comment_specs:
                    comment, _ = NeedComment.objects.get_or_create(need=needs[need_key], author=users[user_key], body=body)
                    NeedComment.objects.filter(pk=comment.pk).update(created_at=point(days))

                notification_specs = [
                    ("member1", "DEMO · Request submitted", "DEMO DATA: your sample request is waiting for review.", "request", "/needs", 27),
                    ("admin", "DEMO · Review queue", "DEMO DATA: a sample request is ready for administrator review.", "request", "/needs", 27),
                    ("ngo1", "DEMO · Verified request available", "DEMO DATA: a sample food request is available for match review.", "request", "/matches", 20),
                    ("vol1", "DEMO · Sample assignment", "DEMO DATA: a food kit delivery is assigned in the demo scenario.", "assignment", "/tasks", 14),
                    ("vol2", "DEMO · Sample operation update", "DEMO DATA: a water delivery scenario is in progress.", "assignment", "/tasks", 10),
                    ("member1", "DEMO · Delivery confirmed", "DEMO DATA: a sample medicine handoff is marked resolved.", "request", "/activity", 3),
                    ("ngo2", "DEMO · Match accepted", "DEMO DATA: a sample match was accepted for workflow demonstration.", "assignment", "/tasks", 4),
                ]
                for user_key, title, body, kind, target, days in notification_specs:
                    notification, _ = Notification.objects.get_or_create(
                        recipient=users[user_key], title=title, body=body, kind=kind, target=target,
                    )
                    Notification.objects.filter(pk=notification.pk).update(created_at=point(days), is_read=days > 10)

                MatchDecline.objects.get_or_create(
                    need=needs["medicine_verified"], stock_item=stocks["medicine_active"], organization=users["ngo2"],
                )

                counts = {
                    "users": len(users),
                    "needs": len(needs),
                    "stock": len(stocks),
                    "deliveries": len(delivery_specs),
                    "interests": len(interest_specs),
                    "comments": len(comment_specs),
                    "notifications": len(notification_specs),
                }
                if options["dry_run"]:
                    raise DryRunRollback(counts)
        except DryRunRollback as result:
            self.stdout.write(self.style.WARNING(f"Dry run rolled back; database unchanged. Intended demo rows: {result.args[0]}"))
            return

        self.stdout.write(self.style.SUCCESS("Seeded/updated labeled DEMO records (older rows preserved):"))
        self.stdout.write(f"  Accounts: {len(users)} (2 admins, 2 community users, 3 volunteers, 3 verified NGOs)")
        self.stdout.write(f"  Needs: {len(needs)} across pending, verified, assigned, in-progress, resolved, and rejected")
        self.stdout.write(f"  Stock: {len(stocks)} · deliveries: {len(delivery_specs)} · interests: {len(interest_specs)} · comments: {len(comment_specs)} · notifications: {len(notification_specs)}")
