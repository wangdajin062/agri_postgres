#!/usr/bin/env bash
# =============================================================================
# 农产品供应链数字化平台 — 本地化部署脚本
# Agricultural Supply Chain Platform — Local Deployment Script
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# --------------------------------------------------------------------------
# Prerequisite checks
# --------------------------------------------------------------------------
check_prerequisites() {
  info "检查系统依赖..."
  command -v docker  >/dev/null 2>&1 || error "Docker 未安装，请先安装: https://docs.docker.com/get-docker/"
  command -v docker-compose >/dev/null 2>&1 || \
    docker compose version >/dev/null 2>&1   || \
    error "Docker Compose 未安装"

  local docker_version
  docker_version=$(docker --version | grep -oP '\d+\.\d+' | head -1)
  info "Docker 版本: $docker_version"

  # Check available disk space (need at least 5GB)
  local free_gb
  free_gb=$(df -BG . | awk 'NR==2 {print $4}' | tr -d 'G')
  if (( free_gb < 5 )); then
    warn "可用磁盘空间 ${free_gb}GB，建议至少 5GB"
  fi
}

# --------------------------------------------------------------------------
# Setup .env file
# --------------------------------------------------------------------------
setup_env() {
  if [ ! -f .env ]; then
    info "生成 .env 配置文件..."
    cp .env.example .env

    # Generate a random JWT secret
    if command -v openssl >/dev/null 2>&1; then
      local secret
      secret=$(openssl rand -hex 32)
      sed -i "s|change-this-to-a-random-256-bit-secret-key-in-production|${secret}|g" .env
      info "JWT密钥已自动生成"
    else
      warn "请手动修改 .env 中的 JWT_SECRET_KEY"
    fi
  else
    info ".env 文件已存在，跳过生成"
  fi
}

# --------------------------------------------------------------------------
# Docker Compose wrapper (supports both v1 and v2)
# --------------------------------------------------------------------------
dc() {
  if command -v docker-compose >/dev/null 2>&1; then
    docker-compose "$@"
  else
    docker compose "$@"
  fi
}

# --------------------------------------------------------------------------
# Build and start services
# --------------------------------------------------------------------------
deploy() {
  info "拉取基础镜像..."
  dc pull postgres redis mosquitto nginx 2>/dev/null || true

  info "构建应用镜像..."
  dc build --parallel

  info "启动所有服务..."
  dc up -d

  info "等待服务就绪..."
  wait_for_health
}

wait_for_health() {
  local max_wait=120
  local elapsed=0
  local interval=5

  while (( elapsed < max_wait )); do
    if dc ps | grep -q "agri_backend" && \
       curl -sf http://localhost/api/health >/dev/null 2>&1; then
      echo ""
      info "所有服务启动成功！"
      return 0
    fi
    printf "."
    sleep $interval
    elapsed=$(( elapsed + interval ))
  done

  echo ""
  warn "等待超时，请检查日志: ./deploy.sh logs"
}

# --------------------------------------------------------------------------
# Health check
# --------------------------------------------------------------------------
check_health() {
  info "运行健康检查..."

  local services=("postgres" "redis" "mosquitto" "backend" "frontend" "nginx")
  for svc in "${services[@]}"; do
    local status
    status=$(dc ps "$svc" 2>/dev/null | grep "$svc" | awk '{print $NF}' || echo "unknown")
    if dc ps "$svc" 2>/dev/null | grep -q "Up"; then
      echo -e "  ${GREEN}✓${NC} $svc: 运行中"
    else
      echo -e "  ${RED}✗${NC} $svc: 异常 ($status)"
    fi
  done

  echo ""
  info "API健康检查:"
  if curl -sf http://localhost/api/health | python3 -m json.tool 2>/dev/null; then
    info "后端API正常"
  else
    warn "后端API暂不可达"
  fi
}

# --------------------------------------------------------------------------
# Show logs
# --------------------------------------------------------------------------
show_logs() {
  local service="${1:-}"
  if [ -n "$service" ]; then
    dc logs -f --tail=100 "$service"
  else
    dc logs -f --tail=50
  fi
}

# --------------------------------------------------------------------------
# Stop services
# --------------------------------------------------------------------------
stop() {