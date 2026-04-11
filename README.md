# 即时通讯系统

一个面向小团队协作场景的全栈即时通讯系统，前端基于 Next.js，后端基于 Django Channels，支持单聊、群聊、实时消息、已读回执、群成员审批流，以及本地开发、开发态容器和试运行部署方式。

## 功能特性

- 用户注册、登录、资料修改、密码修改
- 好友申请与联系人管理
- 好友通过后自动创建唯一单聊会话
- 群聊创建、成员管理、群主 / 管理员权限控制、群公告
- 公开群发现与审批式入群流程
- 文本、回复、链接预览、图片、文件消息
- 已读回执、未读计数、实时会话更新
- 会话置顶、免打扰、归档、搜索与筛选
- 移动端核心聊天流程可用
- 健康检查、请求指标、审计日志、限流与压测产物

## 技术栈

### 前端

- Next.js 13
- TypeScript
- React 18
- Ant Design
- Redux Toolkit
- Dexie / IndexedDB

### 后端

- Django 4.1
- Django Channels
- Daphne
- JWT 风格令牌鉴权

### 数据与基础设施

- SQLite：默认本地与默认 Docker 运行方式
- MySQL：进阶试运行 / 多实例部署场景
- Redis：多实例实时 fanout 场景
- Docker：默认栈、开发态栈、多实例试运行栈

## 项目结构

```text
im-frontend/                 Next.js 前端
im-backend/im-backend/       Django + Channels 后端
deploy/nginx/                多实例网关配置
scripts/                     烟测、压测、验收、容器辅助脚本
docker-compose*.yml          默认 / 开发态 / 集群试运行编排文件
```

## 架构说明

后端按领域划分为：

- `user`：认证、资料、用户目录
- `friend`：好友申请与联系人关系
- `conversation`：单聊 / 群聊、成员关系、偏好设置、审批流
- `message`：消息、回执、编辑删除、实时扇出
- `common`：认证、校验、HTTP 工具、事件、指标、限流、审计

前端保留 `pages` 路由结构，在现有产品壳上补齐：

- 统一请求处理
- 登录态守卫
- 本地消息缓存收敛
- WebSocket 实时事件消费
- 会话搜索、筛选与偏好展示

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 20+

### 本地开发

后端：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r im-backend/im-backend/requirements.txt

cd im-backend/im-backend
python manage.py migrate
python manage.py runserver 127.0.0.1:8000 --noreload
```

前端：

```bash
cd im-frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3000
```

访问地址：

- 前端：`http://127.0.0.1:3000`
- 后端健康检查：`http://127.0.0.1:8000/health/`
- 后端就绪检查：`http://127.0.0.1:8000/ready/`
- 前端健康检查：`http://127.0.0.1:3000/api/health`

## Docker 运行方式

### 默认运行栈

默认 Docker 栈优先保证本地功能验收稳定：

```bash
./scripts/compose.sh up --build
```

启动后：

- 后端：`8000`
- 前端：`3000`

默认栈特点：

- 后端使用 SQLite
- 单实例实时链路不依赖外部 Redis
- 适合本地体验、验收和演示

### 开发态栈

如果需要不重建镜像、直接热更新迭代：

```bash
./scripts/compose.sh -f docker-compose.dev.yml up
```

启动后：

- 前端：`13000`
- 后端：`18000`

开发态栈特点：

- 代码目录直接挂载进容器
- 后端运行 Django `runserver`
- 前端运行 `next dev`
- 适合持续调试和验收

### 多实例试运行栈

如果要体验更接近多实例的部署拓扑：

```bash
./scripts/compose.sh -f docker-compose.cluster.yml up --build
```

该栈会启动：

- MySQL
- Redis
- 两个后端实例
- Nginx 网关
- 前端

## 镜像源说明

默认 Dockerfile 和编排文件使用 `docker.m.daocloud.io` 代理镜像，以降低 Docker Hub 拉取超时概率。

如果你的环境直连 Docker Hub 更稳定，可在执行前覆盖：

```bash
export IM_PYTHON_BASE_IMAGE=python:3.12-slim
export IM_NODE_BASE_IMAGE=node:20
export IM_MYSQL_IMAGE=mysql:8.0
export IM_REDIS_IMAGE=redis:7-alpine
export IM_NGINX_IMAGE=nginx:1.27-alpine
```

## 测试

后端测试：

```bash
cd im-backend/im-backend
source ../../.venv/bin/activate
pytest
```

前端构建：

```bash
cd im-frontend
npm run build
```

前端测试：

```bash
cd im-frontend
CI=1 npm test -- --runInBand
```

浏览器烟测：

```bash
source .venv/bin/activate
python scripts/smoke_im.py
```

基础压测：

```bash
source .venv/bin/activate
LOAD_TEST_API_URL=http://127.0.0.1:8010 \
LOAD_TEST_WS_URL=ws://127.0.0.1:8010/ws/ \
python3 scripts/load_test_im.py
```

## 项目亮点

- 会话列表、未读数、消息详情之间的实时状态收敛
- 基于 `clientMessageId` 的消息幂等与去重
- 将“邀请入群”“审批式入群”“公开群申请加入”建模为不同业务路径
- 仓库内直接提供健康检查、指标、审计日志、限流与压测脚本
- 支持默认运行、开发态热更新、多实例试运行三类 Docker 工作流

