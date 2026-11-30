from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.resume import ParsedResumeResponse
from app.services.rate_limiter import rate_limit_resume
from app.services.resume_parser import (
    ResumeValidationError,
    extract_and_score_resume,
    read_bounded_upload,
)

resume_router = APIRouter()


@resume_router.post(
    "/parse-resume",
    response_model=ParsedResumeResponse,
    dependencies=[Depends(rate_limit_resume)],
)
async def parse_resume(
    request: Request,
    file: UploadFile = File(...),
    consent: bool = Form(default=False),
):
    if not consent:
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Explicit consent is required before sending resume text for AI skill extraction."
            },
        )

    parser = request.app.state.resume_parser

    try:
        file_bytes = await read_bounded_upload(file)
        parsed, _ = await run_in_threadpool(
            extract_and_score_resume,
            file_bytes=file_bytes,
            filename=file.filename,
            content_type=file.content_type,
            parser=parser,
        )
    except ResumeValidationError as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    return parsed
