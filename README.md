# 🌾 农产品供应链数字化平台

> Agri-Supply-Chain — 端到端的农产品供应链数字孪生平台，覆盖从田间到餐桌的全链路可追溯管理。

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-green.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![Docker](https://img.shields.io/badge/docker-compose-2496ED.svg)](https://docs.docker.com/compose/)

---

## 📖 项目简介

本平台面向农产品供应链的 **种植、采购、仓储、冷链物流、销售** 全环节，提供一套完整的数字化管理解决方案。系统集成了 **IoT 实时监测**、**MILP 智能采购优化**、**区块链溯源**、**冷链监控** 等核心技术模块，帮助企业实现供应链透明化、决策智能化。

### 核心能力

| 模块 | 说明 |
|------|------|
| 🌱 **农田 & 传感器监测** | 实时采集土壤墒情（水分/pH/NPK）、气象（温湿度/光照/CO₂）及植被指数（NDVI），通过 MQTT 协议上报 |
| 📊 **智能采购优化** | 基于混合整数线性规划（MILP）在多供应商、多约束条件下最小化总采购成本 |
| 🔗 **区块链溯源** | SHA-256 链式哈希确保每批次产品从种植、加工到出口的全程不可篡改 |
| 🚛 **冷链物流监控** | 实时追踪运输车辆的温度、湿度、车门状态、振动冲击，异常即时告警 |
| 🏭 **仓库管理** | RFID 标签管理、分区/货架定位、库存状态与临期预警 |
| 📈 **可视化管理驾驶舱** | KPI 总览 + ECharts 图表 + Leaflet 地图叠加，一目了然 |
| ⚡ **实时推送** | WebSocket 实现告警与传感器数据的毫秒级实时推送 |

---

## 🏗️ 技术架构

```
┌──────────────────────────────────────────────────────────────┐
│                      Nginx (反向代理)                         │
├──────────────────────────────────────────────────────────────┤
│  Frontend (React 18 + Ant Design 5 + Vite + ECharts + Map)   │
├──────────────────────────────────────────────────────────────┤
│  Backend (FastAPI + SQLAlchemy Async + Redis + MQTT)         │
│  ├─ Auth (JWT)          ├─ Procurement (MILP/PuLP)           │
│  ├─ IoT (MQTT Ingestion)├─ Traceability (Blockchain)         │
│  ├─ Warehouse           ├─ Cold Chain                        │
│  └─ Dashboard + WebSocket                                    │
├────────────┬──────────────┬──────────────┬───────────────────┤
│ PostgreSQL │    Redis     │  Mosquitto   │  IoT Simulator    │
│  (主库)    │   (缓存)     │  (MQTT)      │  (数据仿真)       │
└────────────┴──────────────┴──────────────┴───────────────────┘
```

### 技术栈

| 层级 | 技术选型 |
|------|----------|
| **后端框架** | FastAPI 0.111 + Uvicorn |
| **ORM** | SQLAlchemy 2.0 (async) + asyncpg |
| **认证** | JWT (python-jose + passlib/bcrypt) |
| **数据库** | PostgreSQL 15 + PostGIS 扩展 |
| **缓存** | Redis 7 (LRU 内存淘汰) |
| **消息队列** | Eclipse Mosquitto 2 (MQTT 3.1.1) |
| **优化引擎** | PuLP + CBC Solver (MILP) |
| **前端框架** | React 18 + Vite 5 |
| **UI 组件** | Ant Design 5 + Ant Design Icons |
| **可视化** | ECharts 5 + react-leaflet (地图) |
| **区块链** | 自研 SHA-256 链式哈希 + 合规性规则引擎 |
| **部署** | Docker Compose + 多阶段构建 |

---

## 🚀 快速启动

### 前置要求

- [Docker](https://docs.docker.com/get-docker/) ≥ 20.10
- [Docker Compose](https://docs.docker.com/compose/install/) ≥ 2.0

### 1. 克隆仓库

```bash
git clone https://github.com/wangdajin062/agri_postgres.git
cd agri_postgres
```

### 2. 配置环境变量

```bash
cp .env.xeample .env
# 编辑 .env，修改生产环境的密钥和密码
```

> ⚠️ **重要**：`.env.xeample` 仅包含示例值，**生产环境务必更换** `JWT_SECRET_KEY`、`ADMIN_PASSWORD`、`POSTGRES_PASSWORD`。

### 3. 一键启动

```bash
docker-compose up -d
```

服务启动顺序由 `depends_on` + `healthcheck` 保证：PostgreSQL → Redis / Mosquitto → Backend → IoT Simulator / Frontend → Nginx。

### 4. 访问系统

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端页面 | http://localhost | Nginx 反向代理 |
| API 文档 (Swagger) | http://localhost/api/docs | FastAPI 自动生成 |
| API 文档 (ReDoc) | http://localhost/api/redoc | 备选文档风格 |
| 健康检查 | http://localhost/api/health | 服务状态 |

### 5. 默认账户

| 用户名 | 密码 | 角色 |
|--------|------|------|
| `admin` | `Admin@2024!` | 管理员 |

---

## 📁 项目结构

```
agri-supply-chain/
├── backend/                        # FastAPI 后端
│   ├── app/
│   │   ├── routers/                # API 路由
│   │   │   ├── auth.py             #   认证接口
│   │   │   ├── iot.py              #   IoT 数据采集
│   │   │   ├── procurement.py      #   采购优化
│   │   │   ├── traceability.py     #   区块链溯源
│   │   │   ├── warehouse.py        #   仓库管理
│   │   │   ├── coldchain.py        #   冷链监控
│   │   │   ├── dashboard.py        #   管理驾驶舱
│   │   │   └── ws.py               #   WebSocket 推送
│   │   ├── services/               # 业务逻辑层
│   │   │   ├── milp_service.py     #   MILP 优化引擎
│   │   │   ├── blockchain_service.py # 区块链哈希服务
│   │   │   └── alert_service.py    #   告警服务
│   │   ├── models.py               # SQLAlchemy 数据模型
│   │   ├── schemas.py              # Pydantic 校验模型
│   │   ├── database.py             # 数据库连接管理
│   │   ├── config.py               # 配置管理
│   │   └── utils/                  # 工具模块 (MQTT, Auth)
│   ├── scripts/seed.py             # 演示数据初始化
│   ├── main.py                     # FastAPI 入口
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                       # React 前端
│   ├── src/
│   │   ├── pages/                  # 页面组件
│   │   │   ├── Dashboard.jsx       #   驾驶舱
│   │   │   ├── IoTMonitor.jsx      #   IoT 监控
│   │   │   ├── Procurement.jsx     #   采购优化
│   │   │   ├── Traceability.jsx    #   溯源查询
│   │   │   ├── Warehouse.jsx       #   仓库管理
│   │   │   ├── ColdChain.jsx       #   冷链追踪
│   │   │   └── Login.jsx           #   登录
│   │   ├── api/client.js           # Axios HTTP 封装
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── iot-simulator/                  # IoT 数据仿真器
│   ├── simulator.py                # 传感器 + 冷链仿真逻辑
│   └── Dockerfile
├── db/init.sql                     # 数据库扩展初始化
├── mosquitto/config/               # MQTT Broker 配置
├── nginx/nginx.conf                # Nginx 反向代理配置
├── docker-compose.yml              # 服务编排
├── deploy.sh                       # 一键部署脚本
└── .env.xeample                    # 环境变量模板
```

---

## 🔑 核心功能详解

### 1. 智能采购优化 (MILP)

系统基于 **混合整数线性规划（Mixed-Integer Linear Programming）** 引擎，在多供应商场景下自动求解最优采购方案：

- **目标函数**：最小化 `Σ (单价 + 物流成本) × (1 + 0.2 × 风险系数) × 采购量`
- **约束条件**：
  - 总供货量（扣除损耗率）≥ 需求量
  - 质量评分 < 0.6 的供应商自动排除
  - 单一供应商占比 ≤ 60%（分散风险）

```
POST /api/procurement/optimize?crop_type=大米&demand_tons=100&period_days=30
```

### 2. 区块链溯源

自研 SHA-256 链式哈希确保溯源不可篡改：

```
Block[i] = SHA256(index || prev_hash || data || timestamp)
          prev_hash = Block[i-1].hash
```

通过 API 可验证整条链的完整性，并支持多市场合规性自动判定（EU GAP / FDA FSMA 204 / JAS / GB 标准）。

### 3. IoT 实时监测

IoT Simulator 每 60 秒模拟真实传感器数据并通过 MQTT + REST 双通道上报：

| 传感器指标 | 模拟范围 | 异常触发周期 |
|-----------|---------|------------|
| 土壤水分 (soil_moisture) | μ=58, σ=6 → 15.0 (异常) | 每 20 周期 |
| 土壤 pH | μ=6.5, σ=0.3 | — |
| NPK (氮/磷/钾) | N:100, P:50, K:180 | — |
| 空气温湿度 | T:25°C, H:68% | — |
| 光照强度 | 40k + 35k·sin(t) 模拟昼夜 | — |
| NDVI 植被指数 | μ=0.70, σ=0.05 | — |

冷链车辆每 15 周期触发温度异常（12.5°C 远超标准 4°C），每 30 周期触发车门开启事件，每 50 周期触发震动冲击。

### 4. 实时告警

MQTT 数据接入后，Alert Service 根据阈值规则自动生成告警（info / warning / critical 三级），并通过 WebSocket 实时推送到前端。

---

## 🔧 开发指南

### 本地开发

**后端：**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**前端：**
```bash
cd frontend
npm install
npm run dev          # 启动在 http://localhost:3000
```

### 数据库迁移

系统使用 SQLAlchemy `create_all` 自动建表，初始化脚本在 `db/init.sql`（启用 `uuid-ossp` 和 `pg_trgm` 扩展）。演示数据通过 `backend/scripts/seed.py` 自动填充。

---

## 📜 License

MIT © 2024

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) — 现代化的 Python Web 框架
- [Ant Design](https://ant.design/) — 企业级 UI 设计语言
- [ECharts](https://echarts.apache.org/) — 强大的数据可视化图表库
- [PuLP](https://coin-or.github.io/pulp/) — Python 运筹优化建模工具
- [Eclipse Mosquitto](https://mosquitto.org/) — 轻量级 MQTT Broker
