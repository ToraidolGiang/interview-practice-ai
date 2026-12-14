#!/bin/bash
# Sinh deploy/.env trên EC2: giá trị bí mật đọc từ SSM Parameter Store (đường dẫn /interview-ai/, SecureString),
# POSTGRES_PASSWORD và JWT_SECRET tự sinh lần đầu rồi giữ nguyên (đổi mật khẩu Postgres sau khi đã có dữ liệu sẽ làm backend mất kết nối).
# DOMAIN mặc định là <ip-gạch-ngang>.sslip.io; ghi đè bằng tham số /interview-ai/DOMAIN.
set -euo pipefail
cd "$(dirname "$0")"
export AWS_DEFAULT_REGION=ap-southeast-1
umask 077

old() { [ -f .env ] && grep -E "^$1=" .env | cut -d= -f2- || true; }
PG=$(old POSTGRES_PASSWORD); PG=${PG:-$(openssl rand -hex 24)}
JWT=$(old JWT_SECRET); JWT=${JWT:-$(openssl rand -base64 48 | tr -d '\n')}

TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')
IP=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/public-ipv4)

{
  echo "DOMAIN=${IP//./-}.sslip.io"
  echo "POSTGRES_PASSWORD=$PG"
  echo "JWT_SECRET=$JWT"
  # Tham số sau cùng thắng khi trùng khoá (docker compose lấy dòng cuối)
  aws ssm get-parameters-by-path --path /interview-ai/ --with-decryption \
    --query 'Parameters[].[Name,Value]' --output text | awk -F'\t' '{n=$1; sub(".*/","",n); print n "=" $2}'
} > .env.new
mv .env.new .env
echo "Đã ghi deploy/.env với các khoá: $(cut -d= -f1 .env | tr '\n' ' ')"
