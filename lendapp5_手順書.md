# lendapp 第5回：入力するコードと場所

出発点は `lendapp_week4_full` です。STEP 0 から順に進めます。

## STEP 0：準備

フォルダを `lendapp5` という名前で複製します。Git を使う人は、コミットしてから `lendapp5` ブランチを作っても大丈夫です。

**`requirements.txt`（ファイル全体をこの内容にする）**

```text
Django==6.1.3
psycopg[binary]
django-environ
djangorestframework
django-cors-headers
```

**Rebuild Container** のあと、コンテナのターミナルで実行します。

```bash
pip show djangorestframework django-cors-headers #インストールを確認
python manage.py makemigrations #model.pyに変更がある場合は必須
python manage.py migrate
python manage.py createsuperuser   # ユーザーがまだ無い場合
python manage.py runserver 0.0.0.0:8000
```

管理画面（`/admin/`）でカテゴリと備品を登録し、ユーザー `yamada` と `sato` を追加します（スタッフ権限は付けません）。

## STEP 1：一覧と詳細の API

DRF を登録し、モデルを JSON にする Serializer、処理をまとめる ViewSet、URL を作る Router を用意します。

**`config/settings.py`（`INSTALLED_APPS` を置き換える）**

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'equipment',
]
```

**`config/settings.py`（ファイルの一番下に追加）**

GETのAPIを実行するとデフォルトで指定したページ数に応じて表示される項目数が変わります。

今回はPAGE_SIZEを10に指定したので一覧で10表示されます。


```python
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,  # 1ページ10件
}
```

新しいファイルを2つ作ります。

**`equipment/serializers.py`（ファイル全体をこの内容にする）**

```python
from rest_framework import serializers

from .models import Equipment


class EquipmentSerializer(serializers.ModelSerializer):
    category_name = serializers.StringRelatedField(source="category", read_only=True)
    borrower = serializers.SerializerMethodField()  # 計算して返す項目
    due_date = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = ["id", "name", "location", "category", "category_name", "status", "borrower", "due_date"]

    def get_borrower(self, obj):
        loan = obj.current_loan
        return loan.borrower.username if loan else None

    def get_due_date(self, obj):
        loan = obj.current_loan
        return loan.due_date if loan else None
```

**`equipment/api.py`（ファイル全体をこの内容にする）**

```python
from rest_framework import viewsets
from rest_framework.routers import DefaultRouter

from .models import Equipment
from .serializers import EquipmentSerializer


class EquipmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Equipment.objects.select_related("category")
    serializer_class = EquipmentSerializer


router = DefaultRouter()
router.register("equipment", EquipmentViewSet, basename="equipment")
```

**`equipment/urls.py`（ファイル全体をこの内容にする）**

前回のDRFのapiに任せるので前回のurlは不要です。

```python
from django.urls import include, path

from . import views
from .api import router

app_name = "equipment"

urlpatterns = [
    path("", views.equipment_list, name="list"),
    path("new/", views.equipment_create, name="create"),
    path("<int:pk>/edit/", views.equipment_update, name="update"),
    path("<int:pk>/delete/", views.equipment_delete, name="delete"),
    path("<int:pk>/lend/", views.equipment_lend, name="lend"),
    path("<int:pk>/return/", views.equipment_return, name="return"),
    path("my/", views.my_loans, name="my_loans"),
    path("api/", include(router.urls)),  # DRF の API
]
```

**`equipment/views.py`（削除する）**

- 先頭の `from django.http import JsonResponse` の行を消します。
- `# ---- JSON API` のコメントから、ファイルの最後までを消します。
```
# ---- JSON API（HTML ではなく、データだけを返す） ----
JSON_OPTIONS = {"ensure_ascii": False}  # 日本語をそのまま表示する

def _to_dict(item):
    loan = item.current_loan
    return {
        "id": item.pk,
        "name": item.name,
        "location": item.location,
        "category": item.category.name if item.category else None,
        "status": item.status,
        "borrower": loan.borrower.username if loan else None,
        "due_date": loan.due_date.isoformat() if loan else None,
    }

def api_equipment_list(request):
    items = Equipment.objects.select_related("category")
    data = {"count": items.count(), "results": [_to_dict(i) for i in items]}
    return JsonResponse(data, json_dumps_params=JSON_OPTIONS)


def api_equipment_detail(request, pk):
    item = Equipment.objects.filter(pk=pk).first()
    if item is None:
        return JsonResponse(
            {"error": "見つかりません"}, status=404, json_dumps_params=JSON_OPTIONS
        )
    return JsonResponse(_to_dict(item), json_dumps_params=JSON_OPTIONS)


def api_my_loans(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "ログインが必要です"}, status=403, json_dumps_params=JSON_OPTIONS
        )
    loans = Loan.objects.filter(borrower=request.user).select_related("equipment")
    results = [
        {
            "id": loan.pk,
            "equipment": loan.equipment.name,
            "due_date": loan.due_date.isoformat(),
            "returned": loan.returned_at is not None,
        }
        for loan in loans
    ]
    return JsonResponse({"results": results}, json_dumps_params=JSON_OPTIONS)

```

ほかの画面用の処理は残します。`/api/my-loans/` は STEP 4 まで 404 になります。

**確認：** `/api/equipment/` に `count` と `results` が出て、`/` と `/my/` が今までどおり動く。

## STEP 2：登録・更新・削除と権限

`ModelViewSet` に変えると、登録・更新・削除ができるようになります。権限の設定と入力チェックも足します。

**`config/settings.py`（`REST_FRAMEWORK` を置き換える）**

```python
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,  # 1ページ10件
    "DEFAULT_PERMISSION_CLASSES": [
        # 読むのは誰でも、書くのはログイン中だけ
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
}
```

**`equipment/serializers.py`（ファイル全体をこの内容にする）**

```python
from rest_framework import serializers

from .models import Equipment


class EquipmentSerializer(serializers.ModelSerializer):
    category_name = serializers.StringRelatedField(source="category", read_only=True)
    borrower = serializers.SerializerMethodField()  # 計算して返す項目
    due_date = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = ["id", "name", "location", "category", "category_name", "status", "borrower", "due_date"]
        read_only_fields = ["status"]  # 状態は貸出・返却で変える

    # 備品名の入力チェック（validate_ + 項目名）
    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("備品名は2文字以上にしてください")
        return value

    def get_borrower(self, obj):
        loan = obj.current_loan
        return loan.borrower.username if loan else None

    def get_due_date(self, obj):
        loan = obj.current_loan
        return loan.due_date if loan else None
```

**`equipment/api.py`（ファイル全体をこの内容にする）**

```python
from rest_framework import viewsets
from rest_framework.routers import DefaultRouter

from .models import Equipment
from .serializers import EquipmentSerializer


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.select_related("category")
    serializer_class = EquipmentSerializer


router = DefaultRouter()
router.register("equipment", EquipmentViewSet, basename="equipment")
```

**確認：** `/accounts/login/` でログインしてから試します。

- POST は `/api/equipment/` の下のフォームから行います。
- PATCH は `/api/equipment/番号/` の「Raw data」タブで行います。例：`{"location": "倉庫2"}`
- DELETE は同じ詳細ページの DELETE ボタンです。
- ログアウト中の POST は 403、名前が1文字なら 400 です。`status` は送っても変わりません。

**フォームが見当たりません**`equipment/api.py`の以下のコードが反映されているかチェックしましょう。
```
class EquipmentViewSet(viewsets.ModelViewSet): 
```
- `ReadOnlyModelViewSet` だとフォームは出ない
- `ModelViewSet` だとフォームが出る

## STEP 3：貸出と返却

`@action` で、ViewSet に独自の操作を足します。メソッドはクラスの中に字下げして書きます。

**`equipment/api.py`（ファイル全体をこの内容にする）**

```python
from datetime import timedelta

from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from .models import Equipment, Loan
from .serializers import EquipmentSerializer


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.select_related("category")
    serializer_class = EquipmentSerializer

    @action(detail=True, methods=["post"])  # /api/equipment/1/lend/
    def lend(self, request, pk=None):
        item = self.get_object()
        if item.status != "available":
            return Response({"detail": "すでに貸出中です"}, status=400)
        Loan.objects.create(
            equipment=item,
            borrower=request.user,
            due_date=timezone.localdate() + timedelta(days=7),
        )
        item.status = "lent"
        item.save()
        return Response(self.get_serializer(item).data)

    @action(detail=True, methods=["post"], url_path="return")  # /api/equipment/1/return/
    def return_(self, request, pk=None):  # return は予約語なので return_
        item = self.get_object()
        loan = item.current_loan
        if loan is None:
            return Response({"detail": "貸出中ではありません"}, status=400)
        if loan.borrower != request.user and not request.user.is_staff:
            return Response({"detail": "借りた本人だけが返却できます"}, status=403)
        loan.returned_at = timezone.now()
        loan.save()
        item.status = "available"
        item.save()
        return Response(self.get_serializer(item).data)


router = DefaultRouter()
router.register("equipment", EquipmentViewSet, basename="equipment")
```

**確認：** `/api/equipment/1/lend/` を開き、下の POST ボタンを押します。（項目に何も入力せずにPOSTを押してください。）返却は `/api/equipment/1/return/` です。

- `yamada` で lend すると 200、もう一度で 400 です。
- `sato` が return すると 403、`yamada` が return すると 200 です。スタッフは他人の分も返却できます。
- 画面を開いた直後の「GET は許可されていません」という表示は正常です。

## STEP 4：自分の貸出と CORS

ログイン中の本人の貸出だけを返す API と、React（5173番）からの呼び出しを許可する設定を足します。

**`equipment/serializers.py`（ファイル全体をこの内容にする）**

```python
from rest_framework import serializers

from .models import Equipment, Loan


class EquipmentSerializer(serializers.ModelSerializer):
    category_name = serializers.StringRelatedField(source="category", read_only=True)
    borrower = serializers.SerializerMethodField()  # 計算して返す項目
    due_date = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = ["id", "name", "location", "category", "category_name", "status", "borrower", "due_date"]
        read_only_fields = ["status"]  # 状態は貸出・返却で変える

    # 備品名の入力チェック（validate_ + 項目名）
    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("備品名は2文字以上にしてください")
        return value

    def get_borrower(self, obj):
        loan = obj.current_loan
        return loan.borrower.username if loan else None

    def get_due_date(self, obj):
        loan = obj.current_loan
        return loan.due_date if loan else None


class LoanSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(source="equipment.name", read_only=True)

    class Meta:
        model = Loan
        fields = ["id", "equipment", "equipment_name", "borrowed_at", "due_date", "returned_at"]
```

**`equipment/api.py`（ファイル全体をこの内容にする）**

```python
from datetime import timedelta

from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from .models import Equipment, Loan
from .serializers import EquipmentSerializer, LoanSerializer


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.select_related("category")
    serializer_class = EquipmentSerializer

    @action(detail=True, methods=["post"])  # /api/equipment/1/lend/
    def lend(self, request, pk=None):
        item = self.get_object()
        if item.status != "available":
            return Response({"detail": "すでに貸出中です"}, status=400)
        Loan.objects.create(
            equipment=item,
            borrower=request.user,
            due_date=timezone.localdate() + timedelta(days=7),
        )
        item.status = "lent"
        item.save()
        return Response(self.get_serializer(item).data)

    @action(detail=True, methods=["post"], url_path="return")  # /api/equipment/1/return/
    def return_(self, request, pk=None):  # return は予約語なので return_
        item = self.get_object()
        loan = item.current_loan
        if loan is None:
            return Response({"detail": "貸出中ではありません"}, status=400)
        if loan.borrower != request.user and not request.user.is_staff:
            return Response({"detail": "借りた本人だけが返却できます"}, status=403)
        loan.returned_at = timezone.now()
        loan.save()
        item.status = "available"
        item.save()
        return Response(self.get_serializer(item).data)


class MyLoanViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LoanSerializer
    permission_classes = [permissions.IsAuthenticated]  # ログイン必須

    def get_queryset(self):
        return Loan.objects.filter(borrower=self.request.user).select_related("equipment")


router = DefaultRouter()
router.register("equipment", EquipmentViewSet, basename="equipment")
router.register("my-loans", MyLoanViewSet, basename="my-loan")
```

**`config/settings.py`（`INSTALLED_APPS` を置き換える）**

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'equipment',
]
```

**`config/settings.py`（`MIDDLEWARE` を置き換える）**

```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

**`config/settings.py`（ファイルの一番下に追加）**

```python
CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
CORS_ALLOW_CREDENTIALS = True  # Cookie を使う呼び出しも許可する
```

**確認：** `runserver` を動かしたまま、別のターミナルで実行します。`http://localhost:5173` と表示されれば成功です。

```bash
python -c "import urllib.request as u; r=u.urlopen(u.Request('http://127.0.0.1:8000/api/equipment/', headers={'Origin':'http://localhost:5173'})); print(r.headers['Access-Control-Allow-Origin'])"
```

`/api/my-loans/` は、ログアウト中は 403、ログイン中は自分の分だけが返ります。

> React からログイン中の POST をするには、`CSRF_TRUSTED_ORIGINS` などの追加設定が必要です（今回は扱いません）。
