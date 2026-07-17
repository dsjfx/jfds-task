#!/bin/bash

PROJECT_NAME="test-task"
VERSION="0.1.0"
DEPLOY_DIR="/opt/deploy"

# 1. 解压源码
cd $DEPLOY_DIR
tar -xzf ${PROJECT_NAME}-${VERSION}.tar.gz
cd ${PROJECT_NAME}-${VERSION}

# 2. 安装依赖
poetry config virtualenvs.in-project true
poetry install --only main

# 3. 创建 .env（从模板生成）
cat > .env << EOF
DATABASE_URL=${DATABASE_URL:-postgresql://localhost:5432/mydb}
JWT_SECRET_KEY=${JWT_SECRET_KEY:-$(openssl rand -hex 32)}
DEBUG=False
EOF
chmod 600 .env

# 4. 测试运行
poetry run python -c "import test_task; print('OK')"

# 5. 创建 Systemd 服务
sudo cat > /etc/systemd/system/${PROJECT_NAME}.service << EOF
[Unit]
Description=${PROJECT_NAME}
After=network.target

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=${DEPLOY_DIR}/${PROJECT_NAME}-${VERSION}
EnvironmentFile=${DEPLOY_DIR}/${PROJECT_NAME}-${VERSION}/.env
ExecStart=${DEPLOY_DIR}/${PROJECT_NAME}-${VERSION}/.venv/bin/python -m test_task.main
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# 6. 启动服务
sudo systemctl daemon-reload
sudo systemctl restart ${PROJECT_NAME}
sudo systemctl enable ${PROJECT_NAME}