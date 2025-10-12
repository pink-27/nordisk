# Audit Readiness Chatbot - Backend

FastAPI-based backend for the Audit Readiness Chatbot system.

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Run the application:
```bash
python run.py
```

The API will be available at `http://localhost:8000`

## API Documentation

- Interactive API docs: `http://localhost:8000/docs`
- ReDoc documentation: `http://localhost:8000/redoc`

## Project Structure

```
backend/
├── app/
│   ├── core/           # Core configuration and utilities
│   ├── db/             # Database configuration
│   ├── models/         # SQLAlchemy models
│   ├── routers/        # FastAPI route handlers
│   ├── services/       # Business logic services
│   └── main.py         # FastAPI application
├── tests/              # Test files
├── requirements.txt    # Python dependencies
└── run.py             # Application entry point
```

## Development

- The application runs in debug mode by default
- Auto-reload is enabled for development
- CORS is configured for frontend development servers