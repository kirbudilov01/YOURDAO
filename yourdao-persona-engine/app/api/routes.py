from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db
from app.models.entities import AnalysisJob, DigitalProfile, OnboardingAnswer, Profile, Source, SourceItem
from app.models.schemas import AnalyzeRequest, JobOut, OnboardingBatch, ProfileCreate, ProfileOut, SourceCreate, SourceOut
from app.parsers.registry import PARSERS
from app.services.analyzer import start_background_analysis
from app.services.showcase import mikhail_showcase


router = APIRouter()


def job_out(job: AnalysisJob) -> JobOut:
    try:
        result = json.loads(job.result_json or "{}")
    except json.JSONDecodeError:
        result = {}
    return JobOut(
        id=job.id,
        profile_id=job.profile_id,
        status=job.status,
        progress=job.progress,
        stage=job.stage,
        result=result,
        error=job.error,
    )


@router.get("/health")
def health() -> dict:
    return {"ok": True, "service": "yourdao-persona-engine"}


@router.post("/profiles", response_model=ProfileOut)
def create_profile(payload: ProfileCreate, db: Session = Depends(get_db)) -> Profile:
    profile = Profile(name=payload.name, description=payload.description)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/profiles", response_model=list[ProfileOut])
def list_profiles(db: Session = Depends(get_db)) -> list[Profile]:
    return db.query(Profile).order_by(Profile.id.desc()).limit(50).all()


@router.get("/profiles/{profile_id}", response_model=ProfileOut)
def get_profile(profile_id: int, db: Session = Depends(get_db)) -> Profile:
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    return profile


@router.post("/profiles/{profile_id}/sources", response_model=SourceOut)
def add_source(profile_id: int, payload: SourceCreate, db: Session = Depends(get_db)) -> Source:
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    source = Source(
        profile_id=profile_id,
        type=payload.type,
        label=payload.label,
        uri=payload.uri,
        meta_json=json.dumps(payload.meta, ensure_ascii=False),
        status="parsing",
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    parser = PARSERS[payload.type]
    try:
        items = parser.parse(payload.uri, text=payload.text, meta=payload.meta)
        for item in items:
            db.add(
                SourceItem(
                    source_id=source.id,
                    kind=item.kind,
                    title=item.title,
                    text=item.text,
                    url=item.url,
                    meta_json=json.dumps(item.meta, ensure_ascii=False),
                )
            )
        source.status = "parsed"
    except Exception as exc:
        source.status = "failed"
        source.meta_json = json.dumps({"error": str(exc), **payload.meta}, ensure_ascii=False)
    profile.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(source)
    return source


@router.get("/profiles/{profile_id}/sources", response_model=list[SourceOut])
def list_sources(profile_id: int, db: Session = Depends(get_db)) -> list[Source]:
    return db.query(Source).filter(Source.profile_id == profile_id).order_by(Source.id.desc()).all()


@router.post("/profiles/{profile_id}/analyze", response_model=JobOut)
def analyze_profile(profile_id: int, payload: AnalyzeRequest, db: Session = Depends(get_db)) -> JobOut:
    if not db.get(Profile, profile_id):
        raise HTTPException(404, "Profile not found")
    job = AnalysisJob(profile_id=profile_id, status="queued", progress=0, stage="queued")
    db.add(job)
    db.commit()
    db.refresh(job)
    start_background_analysis(job.id, SessionLocal)
    return job_out(job)


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)) -> JobOut:
    job = db.get(AnalysisJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job_out(job)


@router.get("/profiles/{profile_id}/map")
def get_profile_map(profile_id: int, db: Session = Depends(get_db)) -> dict:
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    digital = db.query(DigitalProfile).filter(DigitalProfile.profile_id == profile_id).first()
    if not digital:
        return {"profile": profile, "status": "not_analyzed"}
    return {
        "profile": {"id": profile.id, "name": profile.name, "description": profile.description},
        "digital_profile": json.loads(digital.identity_json),
        "ideas_and_opportunities": json.loads(digital.opportunities_json),
        "concrete_offers": json.loads(digital.offers_json),
        "sources": json.loads(digital.source_map_json),
    }


@router.get("/showcase/mikhail")
def showcase_mikhail() -> dict:
    return mikhail_showcase()


@router.post("/profiles/{profile_id}/onboarding")
def save_onboarding(profile_id: int, payload: OnboardingBatch, db: Session = Depends(get_db)) -> dict:
    if not db.get(Profile, profile_id):
        raise HTTPException(404, "Profile not found")
    for answer in payload.answers:
        db.add(OnboardingAnswer(profile_id=profile_id, question_key=answer.question_key, answer=answer.answer))
    db.commit()
    return {
        "ok": True,
        "next_questions": [
            "Можете ли вы сказать, что это про вас?",
            "Какие боли действительно ваши?",
            "Чего вы хотите больше всего: контент, продукт, курс, сервис, клуб или ясность?",
        ],
    }

