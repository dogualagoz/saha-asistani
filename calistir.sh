#!/bin/bash
# Ekranı derler, uygulamayı tek adresten açar. Aynı Wi-Fi'daki telefonlar da bağlanabilir.
set -e
cd "$(dirname "$0")"

for name in GEMINI_API_KEY APP_PASSWORD; do
  if ! grep -qs "^$name=." backend/.env; then
    echo "backend/.env dosyasında $name yok, README'ye bak."
    exit 1
  fi
done
if [ -z "$DATABASE_URL" ] && ! nc -z localhost 5432 2>/dev/null; then
  echo "PostgreSQL kapalı. Açmak için: brew services start postgresql@17"
  exit 1
fi

(cd web && npm run build --silent > /dev/null)

ip=$(ipconfig getifaddr en0 || ipconfig getifaddr en1 || echo localhost)
echo "Uygulama:   http://$ip:8000/m/pres-3"
echo "QR etiketi: http://$ip:8000/m/pres-3/qr"
cd backend
exec .venv/bin/uvicorn assistant.main:app --host 0.0.0.0 --port 8000
