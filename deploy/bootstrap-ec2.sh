#!/bin/bash
# Chạy một lần khi khởi tạo EC2 (user-data hoặc tay) trên Amazon Linux 2023: cài Docker, compose, git và clone repo.
set -euo pipefail
dnf install -y docker git
systemctl enable --now docker
mkdir -p /usr/local/lib/docker/cli-plugins
curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
usermod -aG docker ec2-user
# Docker 25 của Amazon Linux thiếu buildx; compose build cần buildx >= 0.17
BX=$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/docker/buildx/releases/latest | sed 's#.*/##')
curl -fsSL "https://github.com/docker/buildx/releases/download/${BX}/buildx-${BX}.linux-amd64" \
  -o /usr/local/lib/docker/cli-plugins/docker-buildx
chmod +x /usr/local/lib/docker/cli-plugins/docker-buildx
# Swap 2 GB: build Maven/npm trên máy nhỏ dễ thiếu RAM
if [ ! -f /swapfile ]; then
  dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
BRANCH="${BRANCH:-main}"
sudo -u ec2-user git clone --branch "$BRANCH" https://github.com/ToraidolGiang/interview-practice-ai.git /home/ec2-user/app
