#!/usr/bin/env bash
# Sao lưu Postgres: pg_dump nén gzip, giữ 7 bản cục bộ và đẩy lên S3 (backups/pg-<thứ>.sql.gz, tự ghi đè sau 7 ngày).
# Chạy tay: bash deploy/backup-postgres.sh   |   Cài cron hằng ngày: bash deploy/backup-postgres.sh --install-cron
set -euo pipefail
cd "$(dirname "$0")"

if [ "${1:-}" = "--install-cron" ]; then
  line="17 19 * * * $(pwd)/backup-postgres.sh >> /var/log/interview-backup.log 2>&1"  # 19:17 UTC = 02:17 giờ VN
  ( sudo crontab -l 2>/dev/null | grep -v backup-postgres.sh || true; echo "$line" ) | sudo crontab -
  echo "Đã cài cron: $line"; exit 0
fi

set -a; . ./.env; set +a
BUCKET="${AWS_S3_BUCKET:-interview-ai-audio-giang}"
DIR="${BACKUP_DIR:-/var/backups/interview}"
DAY="$(date -u +%a)"
FILE="$DIR/pg-$DAY.sql.gz"
sudo mkdir -p "$DIR"

sudo docker compose exec -T db pg_dump -U interview -d interview --no-owner | gzip -9 | sudo tee "$FILE.tmp" >/dev/null
# Bản rỗng hoặc hỏng thì không ghi đè bản cũ
[ "$(sudo gzip -dc "$FILE.tmp" | wc -c)" -gt 1000 ] || { echo "$(date -u +%FT%TZ) LỖI: dump quá nhỏ"; sudo rm -f "$FILE.tmp"; exit 1; }
sudo mv "$FILE.tmp" "$FILE"

# aws cli đọc khoá từ .env (IAM user interview-ai có quyền Put/Get/Delete trên bucket)
sudo env AWS_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID" AWS_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY" AWS_DEFAULT_REGION="${AWS_REGION:-ap-southeast-1}" \
  aws s3 cp "$FILE" "s3://$BUCKET/backups/pg-$DAY.sql.gz" --only-show-errors
echo "$(date -u +%FT%TZ) OK $FILE $(sudo stat -c %s "$FILE") bytes -> s3://$BUCKET/backups/pg-$DAY.sql.gz"
