from rest_framework import serializers
from .models import Equipment, Loan, Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class EquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Equipment
        fields = ['id', 'name', 'location', 'status']
        read_only_fields = ['status']

    def validate_name(self, value):
        if len(value) < 2:
            raise serializers.ValidationError(
                "備品名は2文字以上で入力してください。"
            )
        return value


class LoanSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(
        source="equipment.name",
        read_only=True
    )
    borrower_name = serializers.CharField(
        source="borrower.username",
        read_only=True
    )

    class Meta:
        model = Loan
        fields = [
            'id',
            'equipment',
            'equipment_name',
            'borrower',
            'borrower_name',
            'due_date',
            'returned_at',
            'created_at',
        ]
        read_only_fields = fields