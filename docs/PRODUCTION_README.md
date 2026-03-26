# vSphere AI 智能巡检系统 - 生产环境版本

## 概述

本项目是从 Demo 版本升级为生产环境版本，增加了以下功能：

### ✨ 新增功能

1. **真实 vCenter 连接**
   - 使用 pyVmomi 库连接真实 vCenter
   - 支持连接池和重试机制
   - 完整的 24 项巡检检查

2. **配置管理**
   - 支持环境变量和配置文件
   - 敏感信息加密存储
   - 多环境配置分离

3. **安全增强**
   - JWT 认证机制
   - CORS 支持
   - 请求验证和错误处理
   - HTTPS 支持（需配置）

4. **日志系统**
   - 结构化 JSON 日志
   - 日志轮转和归档
   - 多级别日志输出

5. **部署支持**
   - Docker 容器化
   - Docker Compose 编排
   - Gunicorn 生产服务器
   - 健康检查端点

6. **运维功能**
   - 优雅关闭
   - 自动清理过期报告
   - 性能监控指标

## 快速开始

### 方式 1：Demo 模式（快速体验）

```bash
# 安装依赖
pip install -r requirements.txt
npm install

# 启动 Demo 模式
python run.py
```

访问 http://localhost:5050 即可使用 Demo 模式。

### 方式 2：生产环境部署

#### 本地部署

```bash
# 1. 配置环境
cp .env.example .env
vim .env  # 修改配置

# 2. 启动服务
python run_production.py
```

#### Docker 部署（推荐）

```bash
# 1. 构建并启动
docker-compose up -d

# 2. 查看日志
docker-compose logs -f

# 3. 停止服务
docker-compose down
```

详细部署步骤请参考 [DEPLOYMENT.md](../logs/DEPLOYMENT.md)

## 配置说明

### 必需配置

```env
# Flask 配置
FLASK_HOST=0.0.0.0
FLASK_PORT=5050

# 安全配置
SECRET_KEY=your-secret-key-here  # 必须修改
```

### 可选配置

```env
# vCenter 配置（也可通过 Web 界面配置）
VCENTER_HOST=vcenter.example.com
VCENTER_USERNAME=administrator@vsphere.local
VCENTER_PASSWORD=your-password
VCENTER_VERIFY_SSL=false

# 认证配置
ENABLE_AUTH=false

# 日志配置
LOG_LEVEL=INFO

# 巡检配置
INSPECTION_TIMEOUT=1800
```

## API 文档

### 健康检查
```
GET /api/health
```

### 获取配置
```
GET /api/config
```

### 保存 vCenter 配置
```
POST /api/config/vcenter
Content-Type: application/json

{
  "host": "vcenter.example.com",
  "port": 443,
  "username": "administrator@vsphere.local",
  "password": "your-password",
  "verify_ssl": false
}
```

### 登录（启用认证后）
```
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "admin"
}
```

### 开始巡检
```
POST /api/start
Content-Type: application/json

{
  "tasks": ["主机 CPU 使用率", "内存气球与交换"],
  "use_demo": false
}
```

### 获取巡检状态
```
GET /api/status
```

### 获取巡检报告
```
GET /api/report
```

### 下载报告
```
GET /api/download
```

## 项目结构

```
vsphere-inspector/
├── app.py                    # Demo 版本 Flask 应用
├── app_production.py         # 生产环境 Flask 应用
├── inspector.py              # Demo 巡检引擎
├── production_inspector.py   # 生产环境巡检引擎（真实 vCenter）
├── vsphere_client.py         # vCenter 客户端
├── config.py                 # 配置管理
├── logger.py                 # 日志系统
├── middleware.py             # 中间件（认证、CORS、安全）
├── run.py                    # Demo 启动脚本
├── run_production.py         # 生产环境启动脚本
├── gen_report.js             # Word 报告生成器
├── Dockerfile                # Docker 镜像定义
├── docker-compose.yml        # Docker Compose 配置
├── requirements.txt          # Python 依赖
├── package.json              # Node.js 依赖
├── .env.example              # 环境变量模板
├── .gitignore               # Git 忽略文件
├── README.md                # 项目说明
├── DEPLOYMENT.md            # 部署指南
├── PRODUCTION_README.md      # 本文件
├── static/
│   └── index.html           # 前端界面
├── config/                   # 配置目录（自动创建）
│   ├── config.json         # 应用配置
│   ├── vcenter.json        # vCenter 配置（加密）
│   └── encryption.key      # 加密密钥
├── logs/                    # 日志目录（自动创建）
│   └── app.log            # 应用日志
└── reports/                 # 报告目录（自动创建）
    └── report_*.docx      # 生成的报告
```

## 巡检项目（24项）

### 计算资源
- ✅ 主机 CPU 使用率
- ✅ 内存气球与交换
- 🔲 NUMA 配置优化（待实现）
- 🔲 vCPU/pCPU 超分比（待实现）

### 存储资源
- ✅ 数据存储容量
- 🔲 存储 I/O 延迟（待实现）
- 🔲 孤立 VMDK 文件（待实现）
- ✅ 快照链深度
- 🔲 精简磁盘超用（待实现）

### 网络资源
- 🔲 vDS 上行链路冗余（待实现）
- 🔲 网络包丢失率（待实现）
- 🔲 MTU 一致性（待实现）
- 🔲 VLAN 配置合规（待实现）

### 高可用
- 🔲 HA 准入控制（待实现）
- 🔲 DRS 负载均衡（待实现）
- 🔲 vMotion 兼容性（待实现）

### 安全合规
- ✅ ESXi 补丁级别
- 🔲 vCenter 证书有效期（待实现）
- 🔲 VM Tools 版本（待实现）
- ✅ NTP 时间同步
- ✅ syslog 集中配置
- ✅ SSH/Shell 访问

### 容量规划
- 🔲 资源池配置（待实现）
- 🔲 VM 硬件版本（待实现）

**说明：** ✅ 已实现 | 🔲 待实现

## 开发指南

### 添加新的巡检项

1. 在 `inspector.py` 中的 `TASK_CATALOG` 添加任务定义
2. 在 `production_inspector.py` 的 `_check_task` 方法添加检查逻辑
3. 实现具体的检查方法（如 `_check_xxx`）

### 运行测试

```bash
# 运行 Demo 模式测试
python -m pytest tests/

# 运行生产环境测试
python -m pytest tests/ -m production
```

## 安全注意事项

1. **修改默认密码**：启用认证后立即修改 admin 密码
2. **使用 HTTPS**：生产环境必须启用 SSL/TLS
3. **保护密钥**：不要将 `SECRET_KEY` 和 `encryption.key` 提交到版本控制
4. **限制访问**：通过防火墙限制访问 IP
5. **定期更新**：及时更新依赖库版本
6. **审计日志**：定期检查操作日志

## 故障排查

### vCenter 连接失败
- 检查网络连通性：`ping vcenter.example.com`
- 检查端口开放：`telnet vcenter.example.com 443`
- 查看日志：`tail -f logs/app.log`

### Word 报告生成失败
- 检查 Node.js 环境：`node --version`
- 检查依赖安装：`npm install`
- 手动测试：`node gen_report.js test.json output.docx`

### 巡检超时
- 增加超时时间：`INSPECTION_TIMEOUT=3600`
- 检查 vCenter 性能
- 减少巡检任务数量

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 项目
2. 创建特性分支：`git checkout -b feature/new-feature`
3. 提交更改：`git commit -am 'Add new feature'`
4. 推送到分支：`git push origin feature/new-feature`
5. 提交 Pull Request

## 许可证

MIT License

## 联系方式

- Issues: GitHub Issues
- 邮箱: support@example.com

## 更新日志

### v1.0.0 (2026-03-25)
- ✅ 真实 vCenter 连接支持
- ✅ 配置管理系统
- ✅ 结构化日志
- ✅ JWT 认证
- ✅ Docker 部署支持
- ✅ 健康检查端点
- ✅ 优雅关闭
- ✅ 自动清理过期报告
