# 贡献指南

感谢你考虑为 vSphere Inspector 做出贡献！

## 如何贡献

### 报告 Bug
1. 在 [Issues](https://github.com/aiici/vsphere-inspector/issues) 页面点击 "New Issue"
2. 选择 "Bug 报告" 模板
3. 详细描述问题，包括复现步骤和环境信息

### 提出新功能
1. 在 [Issues](https://github.com/aiici/vsphere-inspector/issues) 页面点击 "New Issue"
2. 选择 "功能建议" 模板
3. 详细描述功能需求和使用场景

### 提交代码
1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交变更 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 代码规范

### Python 代码
- 遵循 PEP 8 规范
- 使用 4 个空格缩进
- 添加必要的注释和文档字符串
- 函数名使用蛇形命名法 (snake_case)

### JavaScript 代码
- 使用 2 个空格缩进
- 添加必要的注释
- 函数名使用驼峰命名法 (camelCase)

## 开发环境设置

### 1. 克隆仓库
```bash
git clone https://github.com/aiici/vsphere-inspector.git
cd vsphere-inspector
```

### 2. 安装 Python 依赖
```bash
pip install -r requirements.txt
```

### 3. 安装 Node.js 依赖
```bash
npm install
```

### 4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，填写相关配置
```

### 5. 运行开发环境
```bash
python run.py
```

## 测试

### 运行测试
```bash
# Python 测试
pytest

# 连接测试
python test_vcenter.py
```

### 代码风格检查
```bash
# Python 代码检查
flake8 .
black .
```

## 提交 PR 前的检查清单

- [ ] 代码通过所有测试
- [ ] 代码符合项目风格规范
- [ ] 更新了相关文档
- [ ] 添加了必要的注释
- [ ] 没有引入新的警告或错误
- [ ] PR 描述清晰完整

## 问题反馈

如有任何问题，请通过以下方式联系：
- 提交 [Issue](https://github.com/aiici/vsphere-inspector/issues)
- 发送邮件到项目维护者

## 许可证

通过贡献代码，你同意你的贡献将在 [MIT License](../LICENSE) 下授权。
