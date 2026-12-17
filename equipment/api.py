
from datetime import timedelta

from django.utils import timezone
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from .models import Equipment, Loan, Category
from .serializers import (
    EquipmentSerializer,
    LoanSerializer,
    CategorySerializer,
)


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer

    # 備品検索API
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "location", "category__name"]

    # 貸出API
    @action(detail=True, methods=["post"])
    def lend(self, request, pk=None):
        equipment = self.get_object()

        if equipment.status != "available":
            return Response(
                {"error": "この備品は貸出中です。"},
                status=400
            )

        days = request.data.get("days", 7)

        try:
            days = int(days)
        except (TypeError, ValueError):
            return Response(
                {"error": "daysは1〜14の整数で指定してください。"},
                status=400
            )

        if days < 1 or days > 14:
            return Response(
                {"error": "貸出日数は1〜14日で指定してください。"},
                status=400
            )

        Loan.objects.create(
            equipment=equipment,
            borrower=request.user,
            due_date=timezone.now().date() + timedelta(days=days)
        )

        equipment.status = "lent"
        equipment.save()

        return Response(
            {"message": f"{days}日間貸出しました。"},
            status=200
        )

    # 返却API
    @action(detail=True, methods=["post"], url_path="return")
    def return_(self, request, pk=None):
        equipment = self.get_object()

        loan = Loan.objects.filter(
            equipment=equipment,
            returned_at__isnull=True
        ).first()

        if loan is None:
            return Response(
                {"error": "貸出履歴がありません。"},
                status=400
            )

        if loan.borrower != request.user:
            return Response(
                {"error": "借りた本人のみ返却できます。"},
                status=403
            )

        loan.returned_at = timezone.now()
        loan.save()

        equipment.status = "available"
        equipment.save()

        return Response({"message": "返却しました。"})


# 自分の貸出履歴API
class MyLoanViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LoanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Loan.objects.filter(
            borrower=self.request.user
        ).select_related("equipment", "borrower")

        returned = self.request.query_params.get("returned")

        if returned == "false":
            queryset = queryset.filter(returned_at__isnull=True)

        elif returned == "true":
            queryset = queryset.filter(returned_at__isnull=False)

        return queryset


# カテゴリAPI
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all().order_by("id")
    serializer_class = CategorySerializer


# 期限切れ貸出一覧API（スタッフ専用）
class OverdueLoanViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LoanSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        today = timezone.now().date()

        return Loan.objects.filter(
            due_date__lt=today,
            returned_at__isnull=True
        ).select_related("equipment", "borrower")
