# vSphere Inspector

<div align="center">

![vSphere Inspector](https://img.shields.io/badge/vSphere-Inspector-blue)
![Python](https://img.shields.io/badge/Python-3.11+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

一个基于 vSphere API 的智能巡检系统，支持自动巡检、健康评分和报告生成

[功能特性](#-功能特性) • [快速开始](#-快速开始) • [文档](#-文档) • [贡献](#-贡献)

</div>

---

## 🚀 快速开始

### 方式一：Demo 模式（无需 vCenter）

```bash
python run.py
```

浏览器自动打开 http://localhost:5050，使用模拟数据体验所有功能。

### 方式二：生产模式（连接真实 vCenter）

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动生产环境
python run_production.py
```

访问 http://localhost:5000

### 方式三：Docker 部署

```bash
docker-compose up -d
```

---

## ✨ 功能特性

| 模块 | 功能 |
|------|------|
| 🤖 **智能巡检** | AI 自动生成 24 项巡检任务，按计算/存储/网络/安全/高可用分类，支持预设模板切换 |
| ⚡ **一键执行** | 顺序执行巡检任务，实时显示每项状态和详细日志 |
| 📊 **健康评分** | 自动计算健康评分，展示问题列表和主机资源概览 |
| 📄 **报告生成** | 自动生成专业 Word (.docx) 报告，含封面、问题详情、整改建议 |
| 🔐 **安全认证** | 支持 JWT 认证、加密配置、CORS 和安全中间件 |
| 🐳 **容器部署** | 支持 Docker 和 Docker Compose 一键部署 |

## 📸 界面展示

### 巡检任务详细
![巡检任务详细](images/1.png)

### 执行巡检和日志
![执行巡检和日志](images/2.png)

### 巡检报告查看和下载
![巡检报告查看和下载](images/3.png)

### 连接配置
![连接配置](images/4.png)

### Word报告文档
![Word报告文档](images/5.png)

## 巡检项目（24项）

### 计算资源
- 主机 CPU 使用率（CPU Ready、Co-Stop）
- 内存气球与交换（vmmemctl、swap）
- NUMA 配置优化
- vCPU/pCPU 超分比

### 存储资源
- 数据存储容量（精简置备告警）
- 存储 I/O 延迟（DAVG/KAVG）
- 孤立 VMDK 文件扫描
- 快照链深度检查
- 精简磁盘超用检测

### 网络资源
- vDS 上行链路冗余
- 网络包丢失率
- MTU 一致性
- VLAN 配置合规

### 高可用
- HA 准入控制
- DRS 负载均衡
- vMotion 兼容性

### 安全合规
- ESXi 补丁级别
- vCenter 证书有效期
- VM Tools 版本
- NTP 时间同步
- syslog 集中配置
- SSH/Shell 访问状态

### 容量规划
- 资源池配置
- VM 硬件版本

## 📚 文档

- 📖 [快速开始指南](docs/QUICKSTART.md) - 详细的安装和配置说明
- 🔧 [部署指南](logs/DEPLOYMENT.md) - 生产环境部署文档
- 🏭 [生产环境说明](docs/PRODUCTION_README.md) - 生产环境配置和优化
- 📝 [更新日志](docs/CHANGELOG.md) - 版本更新记录
- 🤝 [贡献指南](docs/CONTRIBUTING.md) - 如何参与项目开发

---

## 🔗 连接真实 vCenter

### 安装 pyVmomi
```bash
pip install pyVmomi
```

### 配置连接

在生产模式下，在"连接配置"页面填写 vCenter 地址和账号密码，或在配置文件中设置：

```python
# config/vcenter.json (已加密)
{
  "host": "your-vcenter-server",
  "username": "administrator@vsphere.local",
  "password": "encrypted_password"
}
```

---

## 📂 项目结构

```
vsphere-inspector/
├── app.py                     # Demo 版本 Flask 应用
├── app_production.py          # 生产环境 Flask 应用（带认证、日志等）
├── inspector.py               # Demo 巡检引擎（模拟数据）
├── production_inspector.py    # 生产环境巡检引擎（真实 vCenter 连接）
├── vsphere_client.py          # vCenter 客户端封装
├── config.py                  # 配置管理模块
├── logger.py                  # 日志系统模块
├── middleware.py              # 中间件（认证、CORS、安全）
├── gen_report.js              # Word 报告生成器
├── run.py                     # Demo 模式启动脚本
├── run_production.py          # 生产环境启动脚本
├── test_vcenter.py            # vCenter 连接测试脚本
│
├── static/
│   └── index.html             # 前端界面（响应式设计）
├── config/                    # 配置文件目录
│   ├── vcenter.json           # vCenter 连接配置（加密）
│   └── encryption.key         # 加密密钥（不提交到 Git）
├── logs/                      # 日志目录（不提交到 Git）
└── reports/                   # 报告目录（不提交到 Git）
│
├── requirements.txt           # Python 依赖
├── package.json               # Node.js 依赖配置
├── Dockerfile                 # Docker 镜像定义
├── docker-compose.yml         # Docker Compose 配置
├── .env.example               # 环境变量模板
└── .gitignore                 # Git 忽略规则
```

---

## 📊 健康评分算法

- 满分 100 分
- 每个"严重"问题 -15 分
- 每个"警告"问题 -5 分
- **90+**：优秀 | **75-89**：良好 | **60-74**：一般 | **<60**：需立即关注

---

## 🛠️ 技术栈

### 后端
- **Python 3.11+**
- **Flask** - Web 框架
- **pyVmomi** - vSphere API 客户端
- **Gunicorn** - 生产服务器
- **cryptography** - 加密库
- **PyJWT** - JWT 认证

### 前端
- **原生 JavaScript + CSS**
- **响应式设计**

### 报告生成
- **Node.js**
- **docx.js** - Word 文档生成

### 容器化
- **Docker**
- **Docker Compose**

---

## 🤝 贡献

欢迎贡献代码！请查看 [贡献指南](docs/CONTRIBUTING.md) 了解详情。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交变更 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

---

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源协议。

---

## ⚠️ 安全提示

- **不要提交敏感信息到 Git**（.env 文件、加密密钥等）
- vCenter 密码已加密存储
- 生产环境建议使用 HTTPS 和反向代理
- 定期更新依赖包，修复安全漏洞

---

## 📞 联系方式

- 项目地址：https://github.com/aiici/vsphere-inspector
- 问题反馈：[提交 Issue](https://github.com/aiici/vsphere-inspector/issues)

---

<div align="center">

如果这个项目对你有帮助，请给个 ⭐️ Star！

Made with ❤️ by vSphere Inspector Team

</div>
