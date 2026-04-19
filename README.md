# Quantify 股票分析平台

这是一个包含后台（FastAPI）和前台（React + Vite）的股票分析全栈项目。

## 项目结构
- `backend/`: FastAPI Python 后端服务
- `frontend/`: React + Vite 前端界面

---

## 如何运行项目

我们需要分别启动后端和前端服务。

### 1. 启动后端 (Backend)

建议使用 Python 虚拟环境来管理依赖，避免命令找不到或者系统环境冲突。

```bash
# 1. 进入后端目录
cd backend

# 2. 创建虚拟环境 (建议命名为 venv)
python3 -m venv venv

# 3. 激活虚拟环境
# macOS / Linux:
source venv/bin/activate
# Windows:
# .\venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动开发服务器 (默认端口 8000)
uvicorn main:app --reload
# 如果遇到 uvicorn 命令找不到的问题，可以使用：
# python -m uvicorn main:app --reload
```

后端 API 文档（Swagger UI）可以在启动后访问：[http://localhost:8000/docs](http://localhost:8000/docs)

### 2. 启动前端 (Frontend)

前端使用的是 Node.js 的前端打包工具 Vite。

```bash
# 1. 打开一个新的终端窗口，进入前端目录
cd frontend

# 2. 安装项目依赖 (推荐使用 npm，也可使用 pnpm/yarn)
npm install

# 3. 启动开发服务器
npm run dev
```

启动成功后，浏览器访问终端中输出的本地地址，一般为：[http://localhost:5173](http://localhost:5173)
