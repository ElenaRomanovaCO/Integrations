# src/integrations/middesk/models.py
# SecureBank Regional - Middesk Data Models
# Pydantic models for type safety and validation

"""
Middesk Integration Data Models

This module defines all data structures used in the Middesk integration:
- Request models (what we send to Middesk)
- Response models (what we receive from Middesk)
- Internal enums and types

These models provide type safety and validation, and they match
Middesk's API schema as of 2024.

⚠️ CRITICAL: If Middesk changes their API schema, these models must be updated!
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator


# ============================================================================
# ENUMS
# ============================================================================

class VerificationStatus(str, Enum):
    """
    Business verification status.
    
    These values map to Middesk's status field in API responses.
    ⚠️ BREAKING CHANGE RISK: If Middesk adds/changes status values, update here!
    """
    PENDING = "pending"                    # Initial state
    IN_REVIEW = "in_review"               # Middesk analysts reviewing
    APPROVED = "approved"                  # ⚠️ Could be renamed to "verified"
    REJECTED = "rejected"                  # Failed verification
    MANUAL_REVIEW = "requires_review"      # Needs human review
    COMPLETED = "completed"                # Processing finished
    UNKNOWN = "unknown"                    # Unmapped status


class RiskLevel(str, Enum):
    """
    Risk assessment levels for business verification.
    
    Used internally to categorize verification results.
    """
    LOW = "low"          # Low risk, safe to onboard
    MEDIUM = "medium"    # Medium risk, additional review recommended
    HIGH = "high"        # High risk, reject or escalate
    CRITICAL = "critical"  # Critical risk, definitely reject


class TINVerificationStatus(str, Enum):
    """
    TIN (Tax ID Number) verification status.
    
    ⚠️ BREAKING CHANGE RISK: Middesk could change these status values!
    """
    SUCCESS = "success"              # TIN verified successfully
    WARNING = "warning"              # TIN found but with concerns
    FAILURE = "failure"              # TIN verification failed
    NOT_FOUND = "not_found"         # TIN not found in IRS database
    IRS_UNAVAILABLE = "irs_unavailable"  # IRS system temporarily down
    PENDING = "pending"              # Verification in progress


# ============================================================================
# REQUEST MODELS
# ============================================================================

class BusinessVerificationRequest(BaseModel):
    """
    Request model for creating a business verification.
    
    This represents the data we send to Middesk's Create Business endpoint.
    
    Required Fields:
    - name: Legal business name
    - ein: Employer Identification Number (TIN)
    - address fields: Primary business address
    
    Optional Fields:
    - website: Business website URL
    - phone: Business phone number
    
    ⚠️ BREAKING CHANGE RISK: If Middesk makes currently optional fields required,
    or changes field names, this model must be updated!
    """
    
    # Business Identity
    name: str = Field(
        ...,
        description="Legal business name",
        min_length=1,
        max_length=200
    )
    
    ein: str = Field(
        ...,
        description="Employer Identification Number (format: XX-XXXXXXX)",
        regex=r'^\d{2}-?\d{7}$'
    )
    
    # Address Information (Required)
    # ⚠️ BREAKING CHANGE RISK: Address structure could change
    address_line1: str = Field(
        ...,
        description="Street address line 1",
        max_length=100
    )
    
    address_line2: Optional[str] = Field(
        None,
        description="Street address line 2 (suite, unit, etc.)",
        max_length=100
    )
    
    city: str = Field(
        ...,
        description="City",
        max_length=50
    )
    
    state: str = Field(
        ...,
        description="State (2-letter code)",
        regex=r'^[A-Z]{2}$'
    )
    
    postal_code: str = Field(
        ...,
        description="ZIP/Postal code",
        regex=r'^\d{5}(-\d{4})?$'
    )
    
    # Optional Fields
    website: Optional[str] = Field(
        None,
        description="Business website URL"
    )
    
    phone: Optional[str] = Field(
        None,
        description="Business phone number"
    )
    
    # Internal tracking
    external_id: Optional[str] = Field(
        None,
        description="Our internal customer/application ID for reference"
    )
    
    @validator('ein')
    def format_ein(cls, v):
        """Ensure EIN is formatted correctly."""
        # Remove hyphen if present, then add it back
        clean = v.replace('-', '')
        if len(clean) == 9:
            return f"{clean[:2]}-{clean[2:]}"
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "name": "Acme Corporation",
                "ein": "12-3456789",
                "address_line1": "2180 Bryant St",
                "address_line2": "Unit 210",
                "city": "San Francisco",
                "state": "CA",
                "postal_code": "94110",
                "website": "https://www.acmecorp.com",
                "external_id": "CUST-2024-00123"
            }
        }


# ============================================================================
# RESPONSE MODELS
# ============================================================================

class BusinessVerificationResponse(BaseModel):
    """
    Response model from Middesk business verification.
    
    This represents what we receive back from Middesk after creating or
    retrieving a business verification.
    
    Key Fields:
    - business_id: Middesk's unique ID for this business
    - verification_status: Current verification status
    - risk_level: Our assessed risk level
    - tin_verified: Whether TIN verification succeeded
    - name_match_score: How well name matches official records
    
    ⚠️ BREAKING CHANGE RISK: Any field name changes in Middesk API break this!
    """
    
    # Core identifiers
    business_id: str = Field(
        ...,
        description="Middesk business ID"
    )
    
    name: str = Field(
        ...,
        description="Business name from verification"
    )
    
    # Verification results
    verification_status: VerificationStatus = Field(
        ...,
        description="Overall verification status"
    )
    
    risk_level: RiskLevel = Field(
        ...,
        description="Assessed risk level"
    )
    
    # Specific verification checks
    # ⚠️ BREAKING CHANGE RISK: Field names could change
    tin_verified: bool = Field(
        ...,
        description="Whether TIN was successfully verified"
    )
    
    tin_status: Optional[str] = Field(
        None,
        description="Detailed TIN verification status"
    )
    
    name_match_score: Optional[float] = Field(
        None,
        description="Name match score (0.0-1.0)",
        ge=0.0,
        le=1.0
    )
    
    address_verified: bool = Field(
        ...,
        description="Whether address was verified"
    )
    
    # Risk indicators
    risk_indicators: List[str] = Field(
        default_factory=list,
        description="List of risk factors identified"
    )
    
    # Metadata
    created_at: Optional[str] = Field(
        None,
        description="ISO timestamp when verification was created"
    )
    
    updated_at: Optional[str] = Field(
        None,
        description="ISO timestamp when verification was last updated"
    )
    
    # Raw response for debugging
    raw_response: Optional[Dict[str, Any]] = Field(
        None,
        description="Full raw API response for debugging"
    )
    
    def is_approved(self) -> bool:
        """Check if verification is approved."""
        return self.verification_status == VerificationStatus.APPROVED
    
    def requires_manual_review(self) -> bool:
        """Check if manual review is required."""
        return (
            self.verification_status == VerificationStatus.MANUAL_REVIEW
            or self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        )
    
    def is_high_risk(self) -> bool:
        """Check if business is high risk."""
        return self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
    
    class Config:
        use_enum_values = True


# ============================================================================
# DECISION MODELS
# ============================================================================

class OnboardingDecision(BaseModel):
    """
    Internal model for onboarding decision based on Middesk verification.
    
    This is our internal decision logic - not part of Middesk API.
    Used by the onboarding service to make approve/reject decisions.
    """
    
    class DecisionType(str, Enum):
        AUTO_APPROVE = "auto_approve"
        AUTO_REJECT = "auto_reject"
        MANUAL_REVIEW = "manual_review"
    
    decision: DecisionType = Field(
        ...,
        description="Automated decision"
    )
    
    reason: str = Field(
        ...,
        description="Reason for decision"
    )
    
    confidence_score: float = Field(
        ...,
        description="Confidence in decision (0.0-1.0)",
        ge=0.0,
        le=1.0
    )
    
    verification_response: BusinessVerificationResponse = Field(
        ...,
        description="Original Middesk verification response"
    )
    
    recommended_actions: List[str] = Field(
        default_factory=list,
        description="Recommended next steps"
    )
    
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When decision was made"
    )


# ============================================================================
# WEBHOOK MODELS
# ============================================================================

class MiddeskWebhookEvent(BaseModel):
    """
    Model for Middesk webhook events.
    
    Middesk sends webhooks when verification status changes.
    
    ⚠️ BREAKING CHANGE RISK: Webhook payload structure could change!
    """
    
    class EventType(str, Enum):
        BUSINESS_UPDATED = "business.updated"        # ⚠️ Could be renamed
        BUSINESS_COMPLETED = "business.completed"
        TIN_RETRIED = "tin.retried"
    
    event_type: EventType = Field(
        ...,
        alias="type",
        description="Type of webhook event"
    )
    
    business_id: str = Field(
        ...,
        description="Middesk business ID"
    )
    
    data: Dict[str, Any] = Field(
        ...,
        description="Event payload data"
    )
    
    created_at: str = Field(
        ...,
        description="When event was created"
    )
    
    class Config:
        allow_population_by_field_name = True


# ============================================================================
# ERROR MODELS
# ============================================================================

class MiddeskError(BaseModel):
    """
    Model for Middesk API errors.
    
    ⚠️ BREAKING CHANGE RISK: Error response structure could change!
    """
    
    error_code: str = Field(
        ...,
        description="Middesk error code"
    )
    
    error_message: str = Field(
        ...,
        description="Human-readable error message"
    )
    
    error_type: Optional[str] = Field(
        None,
        description="Type of error"
    )
    
    request_id: Optional[str] = Field(
        None,
        description="Request ID for debugging"
    )


# Example usage
if __name__ == "__main__":
    """
    Example usage of the models.
    """
    print("="*80)
    print("MIDDESK DATA MODELS - Examples")
    print("="*80)
    
    # Example request
    print("\n1. Business Verification Request:")
    request = BusinessVerificationRequest(
        name="Test Corp",
        ein="123456789",  # Will be formatted to 12-3456789
        address_line1="123 Main St",
        city="San Francisco",
        state="CA",
        postal_code="94110"
    )
    print(request.json(indent=2))
    
    # Example response
    print("\n2. Business Verification Response:")
    response = BusinessVerificationResponse(
        business_id="biz_abc123",
        name="Test Corp",
        verification_status=VerificationStatus.APPROVED,
        risk_level=RiskLevel.LOW,
        tin_verified=True,
        tin_status="success",
        name_match_score=0.95,
        address_verified=True,
        created_at="2024-01-15T10:30:00Z"
    )
    print(f"  Business ID: {response.business_id}")
    print(f"  Status: {response.verification_status.value}")
    print(f"  Is Approved: {response.is_approved()}")
    print(f"  Requires Review: {response.requires_manual_review()}")
    
    # Example decision
    print("\n3. Onboarding Decision:")
    decision = OnboardingDecision(
        decision=OnboardingDecision.DecisionType.AUTO_APPROVE,
        reason="All verification checks passed",
        confidence_score=0.95,
        verification_response=response,
        recommended_actions=["Create account", "Send welcome email"]
    )
    print(f"  Decision: {decision.decision.value}")
    print(f"  Confidence: {decision.confidence_score}")
    
    print("\n✓ Models validated successfully!")