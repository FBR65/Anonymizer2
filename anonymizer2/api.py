"""
FastAPI Web API for Anonymizer2
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional, Union
import tempfile
import os
import json
import uuid
from pathlib import Path
import asyncio
from datetime import datetime

from .main import Anonymizer2
from .entity_recognizer import Entity
from .anonymizer import EntityMapping


# Pydantic models for API
class AnonymizeRequest(BaseModel):
    text: str
    reversible: bool = False
    entity_types: Optional[List[str]] = None
    dry_run: bool = False


class AnonymizeResponse(BaseModel):
    anonymized_text: str
    statistics: Dict[str, int]
    mappings: Optional[Dict[str, Dict[str, Any]]] = None
    dry_run: bool = False
    entities: Optional[List[Dict[str, Any]]] = None


class EntityRecognitionRequest(BaseModel):
    text: str


class EntityRecognitionResponse(BaseModel):
    entities: List[Dict[str, Any]]
    statistics: Dict[str, int]


class FileProcessRequest(BaseModel):
    reversible: bool = False
    output_format: str = "text"


class BatchProcessRequest(BaseModel):
    files: List[str]
    reversible: bool = False
    output_format: str = "text"


class ConfigUpdateRequest(BaseModel):
    reversible: Optional[bool] = None
    entity_types: Optional[List[str]] = None
    batch_size: Optional[int] = None


# Global variables
app = FastAPI(
    title="Anonymizer2 API",
    description="REST API for text anonymization with entity recognition",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global anonymizer instance
global_anonymizer = Anonymizer2()


# Helper functions
def entity_to_dict(entity: Entity) -> Dict[str, Any]:
    """Convert Entity object to dictionary"""
    return {
        "text": entity.text,
        "entity_type": entity.entity_type,
        "start_pos": entity.start_pos,
        "end_pos": entity.end_pos,
        "confidence": entity.confidence,
    }


def mapping_to_dict(mapping: EntityMapping) -> Dict[str, Any]:
    """Convert EntityMapping object to dictionary"""
    return {
        "original_text": mapping.original_text,
        "anonymized_text": mapping.anonymized_text,
        "entity_type": mapping.entity_type,
        "counter": mapping.counter,
    }


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Anonymizer2 API",
        "version": "1.0.0",
        "endpoints": {
            "anonymize": "/anonymize",
            "recognize": "/recognize",
            "restore": "/restore",
            "config": "/config",
            "statistics": "/statistics",
            "health": "/health",
        },
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/anonymize", response_model=AnonymizeResponse)
async def anonymize_text(request: AnonymizeRequest):
    """
    Anonymize text entities

    Args:
        request: Anonymization request with text and options

    Returns:
        Anonymized text and statistics
    """
    try:
        # Create anonymizer with specified config
        config = {}
        if request.reversible:
            config["reversible"] = True

        anonymizer = Anonymizer2(config=config)

        if request.dry_run:
            # Perform dry run
            dry_run_result = anonymizer.dry_run(request.text)
            return AnonymizeResponse(
                anonymized_text="",
                statistics=dry_run_result["statistics"],
                dry_run=True,
                entities=dry_run_result["entities_by_type"],
            )
        else:
            # Perform actual anonymization
            anonymized_text = anonymizer.anonymize_text(request.text)
            statistics = anonymizer.get_statistics()
            mappings = anonymizer.get_mappings()

            # Convert mappings to serializable format
            serializable_mappings = {}
            for entity_type, entity_mappings in mappings.items():
                serializable_mappings[entity_type] = {
                    key: mapping_to_dict(mapping)
                    for key, mapping in entity_mappings.items()
                }

            return AnonymizeResponse(
                anonymized_text=anonymized_text,
                statistics=statistics,
                mappings=serializable_mappings if mappings else None,
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/recognize", response_model=EntityRecognitionResponse)
async def recognize_entities(request: EntityRecognitionRequest):
    """
    Recognize entities in text without anonymization

    Args:
        request: Entity recognition request with text

    Returns:
        List of recognized entities and statistics
    """
    try:
        anonymizer = Anonymizer2()
        entities = anonymizer.recognize_entities(request.text)

        # Convert entities to dictionaries
        entity_dicts = [entity_to_dict(entity) for entity in entities]

        # Group by type for statistics
        entities_by_type = {}
        for entity in entities:
            entity_type = entity.entity_type
            if entity_type not in entities_by_type:
                entities_by_type[entity_type] = []
            entities_by_type[entity_type].append(entity)

        statistics = {
            entity_type: len(entities)
            for entity_type, entities in entities_by_type.items()
        }

        return EntityRecognitionResponse(entities=entity_dicts, statistics=statistics)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/restore")
async def restore_text(
    anonymized_text: str, mappings: Dict[str, Dict[str, str]], format: str = "text"
):
    """
    Restore original text from anonymized text

    Args:
        anonymized_text: Anonymized text to restore
        mappings: Entity mappings for restoration
        format: Output format (text or json)

    Returns:
        Restored original text
    """
    try:
        anonymizer = Anonymizer2(config={"reversible": True})
        anonymizer.anonymizer.reverse_mappings = mappings

        restored_text = anonymizer.restore_text(anonymized_text)

        if format == "json":
            return JSONResponse(content={"restored_text": restored_text})
        else:
            return {"restored_text": restored_text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/config")
async def update_config(request: ConfigUpdateRequest):
    """
    Update global configuration

    Args:
        request: Configuration update request

    Returns:
        Updated configuration
    """
    try:
        updates = {}
        if request.reversible is not None:
            updates["reversible"] = request.reversible
        if request.entity_types is not None:
            updates["entity_types"] = request.entity_types
        if request.batch_size is not None:
            updates["batch_size"] = request.batch_size

        success = global_anonymizer.update_config(**updates)

        if success:
            config = global_anonymizer.get_config()
            return {
                "message": "Configuration updated successfully",
                "config": {
                    "reversible": config.reversible,
                    "entity_types": config.entity_types,
                    "batch_size": config.batch_size,
                },
            }
        else:
            raise HTTPException(
                status_code=400, detail="Failed to update configuration"
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/config")
async def get_config():
    """Get current configuration"""
    try:
        config = global_anonymizer.get_config()
        return {
            "reversible": config.reversible,
            "entity_types": config.entity_types,
            "batch_size": config.batch_size,
            "output_format": config.output_format,
            "supported_formats": config.supported_formats,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/statistics")
async def get_statistics():
    """Get current anonymization statistics"""
    try:
        statistics = global_anonymizer.get_statistics()
        return {"statistics": statistics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/mappings")
async def get_mappings():
    """Get current entity mappings"""
    try:
        mappings = global_anonymizer.get_mappings()
        serializable_mappings = {}

        for entity_type, entity_mappings in mappings.items():
            serializable_mappings[entity_type] = {
                key: mapping_to_dict(mapping)
                for key, mapping in entity_mappings.items()
            }

        return {"mappings": serializable_mappings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mappings/save")
async def save_mappings(filename: str = Form(...)):
    """Save current mappings to file"""
    try:
        success = global_anonymizer.save_mappings(filename)
        if success:
            return {"message": f"Mappings saved to {filename}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to save mappings")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mappings/load")
async def load_mappings(file: UploadFile = File(...)):
    """Load mappings from uploaded file"""
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=Path(file.filename).suffix
        ) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        # Load mappings
        success = global_anonymizer.load_mappings(tmp_file_path)

        # Clean up temporary file
        os.unlink(tmp_file_path)

        if success:
            return {"message": f"Mappings loaded from {file.filename}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to load mappings")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mappings/clear")
async def clear_mappings():
    """Clear all stored mappings"""
    try:
        global_anonymizer.clear_mappings()
        return {"message": "Mappings cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/file/upload")
async def upload_and_anonymize(
    file: UploadFile = File(...),
    reversible: bool = Form(False),
    output_format: str = Form("text"),
):
    """Upload and anonymize a file"""
    try:
        # Read file content
        content = await file.read()
        text = content.decode("utf-8")

        # Anonymize
        anonymizer = Anonymizer2(config={"reversible": reversible})
        anonymized_text = anonymizer.anonymize_text(text)

        # Return based on format
        if output_format == "json":
            return JSONResponse(
                content={
                    "original_filename": file.filename,
                    "anonymized_text": anonymized_text,
                    "statistics": anonymizer.get_statistics(),
                }
            )
        else:
            return {"anonymized_text": anonymized_text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/batch/process")
async def batch_process_files(
    files: List[UploadFile] = File(...),
    reversible: bool = Form(False),
    output_format: str = Form("text"),
):
    """Process multiple files in batch"""
    try:
        results = []

        for file in files:
            # Read file content
            content = await file.read()
            text = content.decode("utf-8")

            # Anonymize
            anonymizer = Anonymizer2(config={"reversible": reversible})
            anonymized_text = anonymizer.anonymize_text(text)

            results.append(
                {
                    "filename": file.filename,
                    "anonymized_text": anonymized_text,
                    "statistics": anonymizer.get_statistics(),
                }
            )

        return {"results": results}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/supported-types")
async def get_supported_types():
    """Get supported entity types"""
    try:
        types = global_anonymizer.get_supported_entity_types()
        return {"supported_entity_types": types}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
