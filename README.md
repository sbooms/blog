# Blog Automation System

자동화 블로그 포스팅 시스템 - 트렌드/뉴스 수집, LLM 가공, 블로그 포맷 출력

## Quick Start

```bash
# 1. 환경 변수 설정
cp .env.example .env
# .env 파일을 열어 실제 값 입력 (POSTGRES_PASSWORD, SECRET_KEY, GEMINI_API_KEY 등)

# 2. 실행
docker-compose up -d --build

# 3. 접속
# http://localhost:3000
```

## Architecture

| Service | Port | Description |
|---|---|---|
| Frontend | 3000 | React + MUI (Nginx) |
| Backend | 8000 | FastAPI + SQLAlchemy |
| Crawler | 8001 | FastAPI + Playwright |
| Database | 5432 | PostgreSQL 16 |

## Development

```bash
# 전체 재빌드
docker-compose up -d --build

# 특정 서비스만 재빌드
docker-compose up -d --build backend

# 로그 확인
docker-compose logs -f backend
docker-compose logs -f crawler

# DB 접속
docker-compose exec db psql -U blogadmin -d blog_automation
```

## Default Credentials

- Username: `admin`
- Password: `.env`의 `ADMIN_PASSWORD` 값
