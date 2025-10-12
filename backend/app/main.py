from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="An intelligent document processing and question-answering system for audit readiness",
    debug=settings.debug
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", 
        "http://localhost:3001", 
        "http://localhost:3002", 
        "http://localhost:3003", 
        "http://localhost:5173"
    ],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint for health check"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": settings.app_name}


# Include routers
from app.routers import documents, vector, query, confidence, audit_trail, compliance, gap_analysis, cross_document_validation, benchmarking, session

app.include_router(documents.router, prefix="/api")
app.include_router(vector.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(confidence.router, prefix="/api")
app.include_router(audit_trail.router, prefix="/api")
app.include_router(compliance.router, prefix="/api")
app.include_router(gap_analysis.router, prefix="/api")
app.include_router(cross_document_validation.router, prefix="/api")
app.include_router(benchmarking.router, prefix="/api")
app.include_router(session.router, prefix="/api")