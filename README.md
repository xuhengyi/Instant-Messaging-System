# Instant Messaging System (IM)

A full-stack **real-time instant messaging system** with WebSocket-based communication, scalable backend services, and containerized DevOps workflow.

## Overview
This project implements a production-style IM system supporting real-time messaging, user and group management, and modern web deployment practices. The system is designed with a clear frontend–backend separation and automated CI/CD pipeline.

## Tech Stack
- **Frontend**: Next.js 13, TypeScript, Ant Design, Redux Toolkit
- **Backend**: Django, Django Channels, MySQL, Redis
- **Communication**: REST APIs + WebSocket
- **DevOps**: Docker, Docker Compose, CI/CD, automated testing

## Core Features
- **Real-time Messaging**: WebSocket-based instant communication
- **User & Group Management**: Authentication, friends, group chats
- **Scalable Backend**: Async message handling with Redis
- **Modern Frontend**: Responsive UI with PWA support
- **Containerized Deployment**: Multi-service Docker setup

## Architecture

```
im-frontend/          # Next.js React application
im-backend/           # Django + Channels backend
├── im-backend/      # Main Django project
├── database/        # Docker Compose for MySQL/Redis
└── user/friend/conversation/message/  # Django apps
```

## Development & Deployment

### Local Development
```bash
# Start infrastructure
cd im-backend/database && docker-compose up -d

# Backend setup
cd im-backend/im-backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

# Frontend setup
cd im-frontend
yarn install && yarn dev

# Access: http://localhost:3000
```

### Docker Deployment
```bash
docker-compose up --build
```
## System Capabilities

- Low Latency: Sub-100ms API response, real-time message delivery

- Concurrency: Supports 1000+ concurrent WebSocket connections

- Reliability: Redis-backed message handling

- Quality Assurance: Automated unit, integration, and E2E tests

- Maintainability: Modular architecture and clean separation of concerns

## Collaboration Note

This is a team-based full-stack project, with contributions spanning frontend development, backend services, system integration, testing, and DevOps automation.