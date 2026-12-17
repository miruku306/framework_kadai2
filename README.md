# 第4回の開始地点（第3回までの完成版）

第3回の備品貸出管理アプリ（カテゴリ・貸出履歴・自分の貸出）が、環境ごとそのまま動く状態です。
第3回が終わっていない人、環境が壊れた人は、このフォルダから始めてください。

1. このフォルダを OneDrive の外に置き、VS Code で開く
2. Docker Desktop を起動し、F1 → **Reopen in Container**
3. .envを用意し、シークレットキーを生成する。
4. コンテナ内のターミナルで実行する

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

管理画面でカテゴリと備品を登録してから、一覧と「自分の貸出」を確認してください。



## 成績用課題②実装したもの
### 課題の内容
### 難易度1
- カテゴリ API（/api/categories/）
  - 完了
- 備品の検索（?search=ノート）
  - 完了
 
### 難易度2
- 自分の貸出を ?returned=false で絞る
  - 完了
- 貸出の日数を指定する（POST で days ）
  - 完了
 
### 難易度3
- 期限切れの貸出一覧 API（スタッフ専用）
  - 完了
- API のテスト（3つ以上）
  - 完了
