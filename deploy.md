# 华为云部署指南

本文说明如何将 ALRW 复现系统部署到华为云 ECS 并通过公网访问。

## 1. 购买与配置 ECS

- 控制台：华为云 ECS（弹性云服务器），地域选择离用户较近的区域。
- 规格建议：2 核 4G（通用型），系统盘 40GB。预算 500 元可覆盖数月包月或按需计费。
- 操作系统：Ubuntu 22.04（或 CentOS）。
- 绑定弹性公网 IP（EIP），便于外部访问。

## 2. 安全组开放端口

在 ECS 安全组入方向规则中添加：

| 协议 | 端口 | 来源 | 用途 |
|---|---|---|---|
| TCP | 8000 | 0.0.0.0/0 | Web 服务访问 |
| TCP | 22 | 0.0.0.0/0（或限制 IP） | SSH 管理 |

> 若需域名访问且走 80/443，可加 Nginx 反代；演示用 IP:8000 即可。

## 3. 安装依赖

SSH 登录云主机后：

```bash
sudo apt update
sudo apt install -y python3 python3-pip
pip3 install -r requirements.txt
```

## 4. 上传项目

```bash
# 本地上传（在项目目录执行）
scp -r . ubuntu@<公网IP>:/home/ubuntu/alrw
```

或用 Git 拉取仓库。

## 5. 运行服务

方式 A：直接运行

```bash
cd /home/ubuntu/alrw
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

方式 B：Docker 部署

```bash
cd /home/ubuntu/alrw
docker build -t alrw .
docker run -d -p 8000:8000 --name alrw alrw
```

## 6. 验证

浏览器访问 `http://<公网IP>:8000`，按页面流程：
① 上传音频嵌入水印 → ② 攻击模拟 → ③ 提取水印与恢复。

## 7. 长期运行（可选）

用 systemd 或 nohup 保持服务：

```bash
nohup python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &
```
