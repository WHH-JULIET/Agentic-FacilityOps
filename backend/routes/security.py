
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

from services.security_service import SecurityService


router = APIRouter(
    prefix="/api/security",
    tags=["Security Intelligence"]
)


class AlertStatusUpdate(BaseModel):
    status: str


# --------------------------------------------------
# SECURITY DASHBOARD SUMMARY
# --------------------------------------------------

@router.get("/summary")
def get_security_summary(
    facility_id: Optional[str] = None
):
    service = SecurityService()

    try:
        return service.get_security_summary(facility_id)
    finally:
        service.close()


# --------------------------------------------------
# GENERATE SECURITY ALERTS
# --------------------------------------------------

@router.post("/generate-alerts")
def generate_security_alerts():
    service = SecurityService()

    try:
        return service.generate_alerts()
    finally:
        service.close()


# --------------------------------------------------
# GET SECURITY ALERTS
# --------------------------------------------------

@router.get("/alerts")
def get_security_alerts(
    facility_id: Optional[str] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):
    service = SecurityService()

    try:
        return {
            "total_returned": len(
                service.get_alerts(
                    facility_id=facility_id,
                    status=status,
                    severity=severity,
                    limit=limit
                )
            ),
            "alerts": service.get_alerts(
                facility_id=facility_id,
                status=status,
                severity=severity,
                limit=limit
            ),
            "data_source": "simulated"
        }
    finally:
        service.close()


# --------------------------------------------------
# GET SINGLE ALERT
# --------------------------------------------------

@router.get("/alerts/{alert_id}")
def get_security_alert(alert_id: str):
    service = SecurityService()

    try:
        alert = service.get_alert_by_id(alert_id)

        if alert is None:
            raise HTTPException(
                status_code=404,
                detail="Security alert not found"
            )

        return alert

    finally:
        service.close()


# --------------------------------------------------
# UPDATE ALERT STATUS
# --------------------------------------------------

@router.patch("/alerts/{alert_id}/status")
def update_security_alert_status(
    alert_id: str,
    payload: AlertStatusUpdate
):
    service = SecurityService()

    try:
        if payload.status != "Acknowledged":
            raise HTTPException(
                status_code=400,
                detail="Only the Acknowledged status is currently supported"
            )

        result = service.acknowledge_alert(alert_id)

        if not result["success"]:
            if result["message"] == "Alert not found":
                raise HTTPException(
                    status_code=404,
                    detail=result["message"]
                )

            raise HTTPException(
                status_code=409,
                detail=result["message"]
            )

        return result

    finally:
        service.close()


# --------------------------------------------------
# GET SECURITY RULES
# --------------------------------------------------

@router.get("/rules")
def get_security_rules(
    enabled_only: bool = False
):
    service = SecurityService()

    try:
        query = {}

        if enabled_only:
            query["enabled"] = True

        rules = list(
            service.rules.find(query).sort("rule_id", 1)
        )

        for rule in rules:
            rule["_id"] = str(rule["_id"])

        return {
            "total_rules": len(rules),
            "rules": rules,
            "data_source": "simulated"
        }

    finally:
        service.close()


# --------------------------------------------------
# GET SECURITY EVENTS
# --------------------------------------------------

@router.get("/events")
def get_security_events(
    facility_id: Optional[str] = None,
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):
    service = SecurityService()

    try:
        events = service.get_security_events(
            facility_id=facility_id,
            event_type=event_type,
            severity=severity,
            limit=limit
        )

        return {
            "total_returned": len(events),
            "events": events,
            "data_source": "simulated"
        }

    finally:
        service.close()
