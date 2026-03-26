# 快速开始指南

## 本地运行

### 1. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Node.js 依赖
npm install
```

### 2. 配置 vCenter 连接

vCenter 连接信息已配置在 `config/vcenter.json` 文件中：

```json
{
  "host": "10.169.26.247",
  "port": 443,
  "username": "aiici@vsphere.local",
  "password": "Lixin5468..321",
  "verify_ssl": false
}
```

### 3. 启动服务

```bash
# 启动生产环境版本
python run_production.py
```

服务启动后访问：http://localhost:5050

### 4. 执行巡检

在网页上：
1. 选择要执行的巡检任务
2. **取消勾选"Demo 模式"复选框**（关键！）
3. 点击"▶ 开始执行"按钮

系统会使用真实的 vCenter 连接进行巡检。

## 端点说明

### 健康检查
```bash
curl http://localhost:5050/api/health
```

### 获取配置
```bash
curl http://localhost:5050/api/config
```

### 开始巡检（真实 vCenter）
```bash
curl -X POST http://localhost:5050/api/start \
  -H "Content-Type: application/json" \
  -d '{
    "tasks": ["主机 CPU 使用率", "内存气球与交换"],
    "use_demo": false
  }'
```

### 开始巡检（Demo 模式）
```bash
curl -X POST http://localhost:5050/api/start \
  -H "Content-Type: application/json" \
  -d '{
    "tasks": ["主机 CPU 使用率", "内存气球与交换"],
    "use_demo": true
  }'
```

## 测试 vCenter 连接

运行测试脚本：

```bash
python test_vcenter.py
```

这将测试 vCenter 连接并显示基本的信息（主机、虚拟机、数据存储）。

## 常见问题

### Q: 还是运行在 Demo 模式？

**A:** 请确保在页面上**取消勾选"Demo 模式"复选框**，然后再点击开始执行。

### Q: vCenter 连接失败？

**A:** 检查以下几点：
1. 确认 `config/vcenter.json` 文件存在且配置正确
2. 确认网络可以访问 vCenter 服务器（10.169.26.247:443）
3. 确认用户名密码正确
4. 运行 `python test_vcenter.py` 测试连接

### Q: Word 报告生成失败？

**A:** 确保已安装 Node.js 依赖：
```bash
npm install
```

### Q: 如何查看日志？

日志文件位于 `logs/app.log`，可以使用以下命令查看：
```bash
# 实时查看
tail -f logs/app.log

# Windows PowerShell
Get-Content logs/app.log -Wait
```

## 巡检项目说明

当前已实现的检查项：

### ✅ 已实现
- 主机 CPU 使用率
- 内存气球与交换
- 数据存储容量
- 快照链深度
- ESXi 补丁级别
- SSH/Shell 访问
- NTP 时间同步
- syslog 集中配置

### 🔲 待实现
- NUMA 配置优化
- vCPU/pCPU 超分比
- 存储 I/O 延迟
- 孤立 VMDK 文件
- 精简磁盘超用
- vDS 上行链路冗余
- 网络包丢失率
- MTU 一致性
- VLAN 配置合规
- HA 准入控制
- DRS 负载均衡
- vMotion 兼容性
- vCenter 证书有效期
- VM Tools 版本
- 资源池配置
- VM 硬件版本

## 下一步

查看完整的部署文档：[DEPLOYMENT.md](../logs/DEPLOYMENT.md)
