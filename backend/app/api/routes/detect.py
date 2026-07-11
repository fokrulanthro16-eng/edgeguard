"""POST /detect/text, POST /detect/image -- on-demand detection endpoints.

These let the frontend (or a script, or a CLI) run the same pipeline used by
the background monitor loop against arbitrary text or an uploaded image,
without needing to start continuous monitoring.
"""

from __future__ import annotations

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.api.deps import get_detection_service
from app.api.schemas import DetectionResponse, DetectTextRequest, detection_to_response
from app.core.di import get_container
from app.core.security import validate_image_bytes, validate_text_input
from app.domain.entities import ScanRequest
from app.domain.enums import MonitorSource
from app.services.detection_service import DetectionService
from app.utils.text_utils import has_meaningful_content

router = APIRouter(prefix="/detect", tags=["detect"])


@router.post("/text", response_model=DetectionResponse, summary="Scan raw text for sensitive data")
async def detect_text(
    request: DetectTextRequest,
    detection_service: DetectionService = Depends(get_detection_service),
) -> DetectionResponse:
    text = validate_text_input(request.text)
    detection = await detection_service.scan(ScanRequest(text=text, source=MonitorSource.MANUAL))
    return detection_to_response(detection)


@router.post("/image", response_model=DetectionResponse, summary="OCR + scan an uploaded image")
async def detect_image(
    file: UploadFile,
    detection_service: DetectionService = Depends(get_detection_service),
) -> DetectionResponse:
    import cv2

    raw_bytes = validate_image_bytes(await file.read())

    buffer = np.frombuffer(raw_bytes, dtype=np.uint8)
    frame = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Could not decode image."
        )

    ocr_service = get_container().ocr_service
    if not await ocr_service.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OCR engine is not available on this device. Install Tesseract to enable image scanning.",
        )
    text = await ocr_service.extract_text(frame)

    if not has_meaningful_content(text):
        detection = await detection_service.scan(ScanRequest(text="", source=MonitorSource.MANUAL))
        return detection_to_response(detection)

    detection = await detection_service.scan(ScanRequest(text=text, source=MonitorSource.MANUAL))
    return detection_to_response(detection)
