@echo off
cd /d E:\scaler
"C:\Users\dej13\AppData\Local\Programs\Python\Python313\python.exe" "E:\scaler\medislot_backend\manage.py" runserver 127.0.0.1:8000 --noreload > "E:\scaler\medislot_backend\server.log" 2>&1
