
from datetime import date, timedelta

from django.contrib.auth.models import User

from rest_framework.test import APITestCase

from .models import Category, Equipment, Loan


class EquipmentAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="yamada",
            password="yamada"
        )

        self.category = Category.objects.create(
            name="PC"
        )

        self.equipment = Equipment.objects.create(
            name="ノートPC",
            location="倉庫A",
            status="available",
            category=self.category
        )

    # テスト1：カテゴリAPI
    def test_category_api(self):
        response = self.client.get("/api/categories/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "PC")

    # テスト2：備品検索API
    def test_equipment_search(self):
        response = self.client.get(
            "/api/equipment/?search=ノート"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    # テスト3：ログアウト中は自分の貸出APIを使えない
    def test_my_loans_requires_login(self):
        response = self.client.get("/api/my-loans/")

        self.assertEqual(response.status_code, 403)

    # テスト4：他人の貸出履歴は表示されない
    def test_my_loans_only_own_records(self):
        other_user = User.objects.create_user(
            username="sato",
            password="sato"
        )

        Loan.objects.create(
            equipment=self.equipment,
            borrower=self.user,
            due_date=date.today() + timedelta(days=7)
        )

        self.client.force_authenticate(user=other_user)

        response = self.client.get("/api/my-loans/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    # テスト5：貸出日数が15日なら400
    def test_lend_days_over_14_is_rejected(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/api/equipment/{self.equipment.pk}/lend/",
            {"days": 15},
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    # テスト6：貸出日数7日なら200
    def test_lend_days_7_is_accepted(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/api/equipment/{self.equipment.pk}/lend/",
            {"days": 7},
            format="json"
        )

        self.assertEqual(response.status_code, 200)

    # テスト7：一般ユーザーは期限切れAPIを使えない
    def test_overdue_requires_staff(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/api/overdue-loans/")

        self.assertEqual(response.status_code, 403)
