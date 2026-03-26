# vSphere Inspector 项目结构说明

## 📋 项目概述

vSphere Inspector 是一个基于 vSphere API 的智能巡检系统，支持自动巡检、健康评分和报告生成。项目采用前后端分离架构，支持 Docker 容器化部署。

---

## 🗂️ 目录结构

```
vsphere-inspector/
│
├── 📁 应用核心 (Application Core)
│   ├── app.py                     # Demo 版本 Flask 应用 (6.48 KB)
│   ├── app_production.py          # 生产环境 Flask 应用 (18.52 KB)
│   ├── inspector.py               # Demo 巡检引擎 - 模拟数据 (11.08 KB)
│   ├── production_inspector.py    # 生产环境巡检引擎 - 真实 vCenter 连接 (20.84 KB)
│   ├── vsphere_client.py          # vCenter API 客户端封装 (11.48 KB)
│   ├── config.py                  # 配置管理模块 (8.94 KB)
│   ├── logger.py                  # 日志系统模块 (3.54 KB)
│   └── middleware.py              # 中间件 - 认证/CORS/安全 (7.17 KB)
│
├── 📁 启动脚本 (Startup Scripts)
│   ├── run.py                     # Demo 模式启动脚本 (3.69 KB)
│   ├── run_production.py          # 生产环境启动脚本 (1.42 KB)
│   ├── start.sh                   # Shell 启动脚本 (1.66 KB)
│   └── test_vcenter.py            # vCenter 连接测试脚本 (2 KB)
│
├── 📁 前端资源 (Frontend)
│   └── static/
│       └── index.html             # 前端主界面 - 响应式设计 (42.38 KB)
│
├── 📁 报告生成 (Report Generation)
│   ├── gen_report.js              # Word 报告生成器 (18.32 KB)
│   ├── package.json               # Node.js 依赖配置 (347 B)
│   └── package-lock.json          # Node.js 依赖锁定 (6.7 KB)
│
├── 📁 配置文件 (Configuration)
│   ├── requirements.txt           # Python 依赖列表 (169 B)
│   ├── .env.example               # 环境变量模板 (402 B)
│   ├── .gitignore                 # Git 忽略规则 (501 B)
│   └── config/                    # 配置文件目录
│       ├── vcenter.json           # vCenter 连接配置 (密码已加密)
│       └── encryption.key         # 加密密钥 (已在 .gitignore 中)
│
├── 📁 容器化 (Containerization)
│   ├── Dockerfile                 # Docker 镜像定义 (790 B)
│   └── docker-compose.yml         # Docker Compose 编排配置 (1.52 KB)
│
├── 📁 文档 (Documentation)
│   ├── README.md                  # 项目主文档
│   ├── PRODUCTION_README.md       # 生产环境文档 (7.24 KB)
│   ├── DEPLOYMENT.md              # 部署指南 (6.91 KB)
│   ├── QUICKSTART.md              # 快速开始指南 (2.89 KB)
│   ├── CHANGELOG.md               # 更新日志 (1.77 KB)
│   ├── CONTRIBUTING.md            # 贡献指南
│   └── PROJECT_STRUCTURE.md       # 本文档 - 项目结构说明
│
├── 📁 GitHub 模板 (GitHub Templates)
│   └── .github/
│       ├── ISSUE_TEMPLATE/
│       │   ├── bug-report.md      # Bug 报告模板
│       │   └── feature-request.md # 功能建议模板
│       └── PULL_REQUEST_TEMPLATE.md  # PR 模板
│
├── 📁 运行时目录 (Runtime Directories)
│   ├── logs/                      # 日志目录 (不提交到 Git)
│   └── reports/                   # 报告目录 (不提交到 Git)
│
├── LICENSE                        # MIT 开源协议
│
└── .env                           # 环境变量文件 (敏感，已在 .gitignore 中)
```

---

## 📊 文件分类说明

### ✅ 核心代码文件 (必须保留)

| 文件 | 说明 | 大小 |
|------|------|------|
| `app_production.py` | 生产环境 Flask 应用，包含认证、日志、CORS | 18.52 KB |
| `production_inspector.py` | 真实 vCenter 巡检引擎 | 20.84 KB |
| `vsphere_client.py` | vCenter API 客户端封装 | 11.48 KB |
| `config.py` | 配置管理模块，支持加密配置 | 8.94 KB |
| `logger.py` | 日志系统模块 | 3.54 KB |
| `middleware.py` | 认证、安全、CORS 中间件 | 7.17 KB |
| `gen_report.js` | Word 报告生成器 | 18.32 KB |
| `static/index.html` | 前端界面（响应式设计） | 42.38 KB |
| `run_production.py` | 生产环境启动脚本 | 1.42 KB |
| `requirements.txt` | Python 依赖列表 | 169 B |
| `package.json` | Node.js 依赖配置 | 347 B |
| `package-lock.json` | Node.js 依赖锁定 | 6.7 KB |
| `Dockerfile` | Docker 镜像定义 | 790 B |
| `docker-compose.yml` | Docker Compose 配置 | 1.52 KB |
| `.gitignore` | Git 忽略规则 | 501 B |
| `.env.example` | 环境变量模板 | 402 B |
| `config/vcenter.json` | vCenter 配置（密码已加密） | 228 B |
| `config/encryption.key` | 加密密钥（已在 .gitignore 中） | 44 B |

### 🎯 Demo/测试文件 (可选保留)

| 文件 | 说明 | 大小 | 建议 |
|------|------|------|------|
| `app.py` | Demo 版本 Flask 应用 | 6.48 KB | 保留（便于演示） |
| `inspector.py` | Demo 巡检引擎（模拟数据） | 11.08 KB | 保留（便于演示） |
| `run.py` | Demo 模式启动脚本 | 3.69 KB | 保留（便于演示） |
| `test_vcenter.py` | vCenter 连接测试脚本 | 2 KB | 保留（调试用） |

### 📖 文档文件 (必须保留)

| 文件 | 说明 | 大小 |
|------|------|------|
| `README.md` | 项目主文档 | - |
| `PRODUCTION_README.md` | 生产环境文档 | 7.24 KB |
| `DEPLOYMENT.md` | 部署指南 | 6.91 KB |
| `QUICKSTART.md` | 快速开始指南 | 2.89 KB |
| `CHANGELOG.md` | 更新日志 | 1.77 KB |
| `CONTRIBUTING.md` | 贡献指南 | - |
| `LICENSE` | MIT 开源协议 | - |
| `PROJECT_STRUCTURE.md` | 项目结构说明 | - |

### 🔒 敏感配置文件 (已在 .gitignore 中)

| 文件 | 说明 | 状态 |
|------|------|------|
| `.env` | 环境变量（包含敏感信息） | ✅ 已忽略 |
| `config/encryption.key` | 加密密钥 | ✅ 已忽略 |
| `logs/*` | 日志文件 | ✅ 已忽略 |
| `reports/*` | 报告文件 | ✅ 已忽略 |

---

## 🏗️ 项目架构

### 技术栈

#### 后端 (Backend)
- **Python 3.11+**
- **Flask 2.3.2** - Web 框架
- **pyVmomi ≥7.0.3** - vSphere API 客户端
- **Gunicorn ≥21.2.0** - 生产服务器
- **cryptography ≥41.0.0** - 加密库
- **PyJWT ≥2.8.0** - JWT 认证
- **python-dotenv ≥1.0.0** - 环境变量管理
- **flask-cors ≥4.0.0** - CORS 支持

#### 前端 (Frontend)
- **原生 JavaScript**
- **原生 CSS**
- **响应式设计**

#### 报告生成
- **Node.js**
- **docx ^8.2.2** - Word 文档生成

#### 容器化
- **Docker**
- **Docker Compose**

### 模块说明

#### 1. 应用层 (Application Layer)
- `app_production.py`：主应用入口，包含所有路由和业务逻辑
- `app.py`：Demo 版本，使用模拟数据

#### 2. 巡检引擎 (Inspector Engine)
- `production_inspector.py`：真实 vCenter 巡检，连接真实 vCenter API
- `inspector.py`：Demo 模式巡检，返回模拟数据

#### 3. 客户端层 (Client Layer)
- `vsphere_client.py`：vCenter API 客户端封装，处理认证和连接

#### 4. 配置层 (Configuration Layer)
- `config.py`：配置管理，支持加密配置存储
- `.env` / `.env.example`：环境变量配置

#### 5. 中间件层 (Middleware Layer)
- `middleware.py`：认证、安全、CORS 中间件
  - `AuthMiddleware`：JWT 认证
  - `SecurityMiddleware`：请求日志、JSON 验证、限流
  - `CORSMiddleware`：跨域资源共享
  - `ErrorHandler`：统一错误处理

#### 6. 日志层 (Logging Layer)
- `logger.py`：日志系统，支持文件日志和控制台日志

#### 7. 报告生成层 (Report Generation Layer)
- `gen_report.js`：Node.js 报告生成器，生成 Word 文档

---

## 🔄 运行模式

### 1. Demo 模式
- **入口**：`run.py`
- **应用**：`app.py`
- **巡检引擎**：`inspector.py`
- **端口**：5050
- **特点**：无需 vCenter，使用模拟数据，适合演示和测试

### 2. 生产模式
- **入口**：`run_production.py`
- **应用**：`app_production.py`
- **巡检引擎**：`production_inspector.py`
- **端口**：5000
- **特点**：连接真实 vCenter，支持认证、日志、CORS

### 3. Docker 模式
- **入口**：`docker-compose up -d`
- **配置**：`docker-compose.yml`
- **特点**：容器化部署，便于生产环境使用

---

## 🔐 安全机制

### 1. 认证机制
- **JWT Token**：基于 JWT 的身份认证
- **Session 超时**：可配置的会话超时时间

### 2. 加密机制
- **密码加密**：vCenter 密码使用 AES 加密存储
- **加密密钥**：独立的加密密钥文件

### 3. 安全中间件
- **请求日志**：记录所有请求和响应
- **JSON 验证**：验证 JSON 格式
- **限流**：防止恶意请求
- **CORS**：跨域资源共享控制

### 4. Git 安全
- **敏感文件忽略**：.env、加密密钥、日志、报告
- **配置加密**：vCenter 密码加密存储

---

## 📝 代码规范

### Python 代码
- 遵循 PEP 8 规范
- 使用 4 个空格缩进
- 函数名使用蛇形命名法 (snake_case)
- 添加必要的注释和文档字符串

### JavaScript 代码
- 使用 2 个空格缩进
- 函数名使用驼峰命名法 (camelCase)
- 添加必要的注释

---

## 🚀 部署建议

### 开发环境
1. 克隆仓库
2. 安装 Python 依赖：`pip install -r requirements.txt`
3. 安装 Node.js 依赖：`npm install`
4. 配置环境变量：`cp .env.example .env`
5. 启动 Demo 模式：`python run.py`

### 生产环境
1. 配置 `config/vcenter.json`（加密密码）
2. 配置 `.env` 文件
3. 使用 Gunicorn 启动：`gunicorn -w 4 -b 0.0.0.0:5000 app_production:app`
4. 配置 Nginx 反向代理
5. 配置 HTTPS

### Docker 部署
1. 配置 `.env` 文件
2. 启动服务：`docker-compose up -d`
3. 查看日志：`docker-compose logs -f`

---

## 📊 巡检项目清单 (24项)

### 计算资源 (4项)
- 主机 CPU 使用率（CPU Ready、Co-Stop）
- 内存气球与交换（vmmemctl、swap）
- NUMA 配置优化
- vCPU/pCPU 超分比

### 存储资源 (5项)
- 数据存储容量（精简置备告警）
- 存储 I/O 延迟（DAVG/KAVG）
- 孤立 VMDK 文件扫描
- 快照链深度检查
- 精简磁盘超用检测

### 网络资源 (4项)
- vDS 上行链路冗余
- 网络包丢失率
- MTU 一致性
- VLAN 配置合规

### 高可用 (3项)
- HA 准入控制
- DRS 负载均衡
- vMotion 兼容性

### 安全合规 (6项)
- ESXi 补丁级别
- vCenter 证书有效期
- VM Tools 版本
- NTP 时间同步
- syslog 集中配置
- SSH/Shell 访问状态

### 容量规划 (2项)
- 资源池配置
- VM 硬件版本

---

## 📈 健康评分算法

- **满分**：100 分
- **扣分规则**：
  - 每个"严重"问题：-15 分
  - 每个"警告"问题：-5 分
- **评分等级**：
  - **90+**：优秀
  - **75-89**：良好
  - **60-74**：一般
  - **<60**：需立即关注

---

## 🎯 项目特点

1. **双模式运行**：支持 Demo 模式和生产模式
2. **智能巡检**：AI 自动生成 24 项巡检任务
3. **健康评分**：自动计算健康评分
4. **报告生成**：自动生成专业 Word 报告
5. **安全可靠**：支持 JWT 认证、加密配置、CORS
6. **容器化**：支持 Docker 和 Docker Compose
7. **文档完善**：包含开发、部署、生产环境文档
8. **开源友好**：MIT 协议，欢迎贡献

---

## 📞 维护说明

### 定期维护任务
- 更新依赖包：`pip install --upgrade -r requirements.txt`
- 更新 Node.js 依赖：`npm update`
- 检查安全漏洞：`pip-audit`
- 备份配置文件：`config/` 和 `.env`

### 日志管理
- 日志文件位置：`logs/`
- 建议定期清理旧日志
- 配置日志轮转（如 logrotate）

---

## 📚 相关资源

- [vSphere API 文档](https://developer.vmware.com/apis/vsphere/)
- [pyVmomi 文档](https://github.com/vmware/pyvmomi)
- [Flask 文档](https://flask.palletsprojects.com/)
- [Docker 文档](https://docs.docker.com/)

---

最后更新：2026-03-26
