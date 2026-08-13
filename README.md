# CLDAE-MHS 情绪辅助筛查 · 本地演示管理系统

基于论文第五章功能模块设计的 **本地 Web 管理后台**，用于演示来访者管理、筛查会话、CLDAE 情绪识别、健康评估、筛查报告、设备接入与模型配置等业务流程。

> **定位说明**：本系统为辅助筛查演示原型，**不能替代临床诊断**。

## 功能模块

| 模块 | 说明 |
|------|------|
| 仪表盘 | 数据统计、最近会话、风险分布 |
| 来访者管理 | 增删改查、搜索筛选 |
| 筛查会话 | 初筛/复筛/随访，PHQ-9/GAD-7 量表分 |
| 情绪识别 | CLDAE 推理记录（感动/愤怒/紧张） |
| 健康评估 | 负性占比、三色风险提示 |
| 筛查报告 | 报告查看与导出内容 |
| 设备接入 | EEG 设备状态管理 |
| 模型管理 | CLDAE 权重配置与激活 |
| 系统配置 | 阈值参数、免责声明 |

## 环境要求

- Python 3.8+
- 无需 Node.js，无需 Docker，无需联网（CDN 仅用于 Bootstrap 样式，离线时可改本地静态文件）

## 快速启动

```bash
cd /Users/bytedance/Desktop/cldae-mhs-admin

# 1. 创建虚拟环境（推荐）
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务
python3 run.py
```

浏览器访问：**http://127.0.0.1:5000**

## 演示账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| counselor | counselor123 | 咨询师 |
| viewer | viewer123 | 只读 |

## 演示数据

首次启动自动创建 SQLite 数据库 `data/cldae_mhs.db` 并写入演示数据：

- 5 名来访者
- 多条筛查会话、情绪识别记录
- 健康评估与筛查报告
- 3 台 EEG 设备、2 套 CLDAE 模型配置

## 重置数据库

删除数据库文件后重启即可重新初始化：

```bash
rm -f data/cldae_mhs.db
python3 run.py
```

## 项目结构

```
cldae-mhs-admin/
├── run.py              # 启动入口
├── requirements.txt
├── data/               # SQLite 数据库（运行后生成）
└── app/
    ├── __init__.py     # 应用工厂
    ├── models.py       # 数据模型
    ├── routes.py       # 路由与业务逻辑
    ├── seed.py         # 演示数据初始化
    ├── templates/      # 页面模板
    └── static/css/     # 样式
```

## 后续扩展建议

- 对接真实 Emotiv SDK 与 CLDAE PyTorch 推理
- 增加 PDF 报告导出
- 增加角色权限控制（只读用户禁止编辑）
- 将 Bootstrap CDN 替换为本地静态资源以完全离线运行
