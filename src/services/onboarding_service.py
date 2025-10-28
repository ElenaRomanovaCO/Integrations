# src/services/onboarding_service.py
# SecureBank Regional - Business Onboarding Service
# Main service orchestrating business customer onboarding with KYB verification

"""
Business Onboarding Service

This service manages the end-to-end business customer onboarding process
at SecureBank Regional, including:

1. Business information collection
2. KYB verification via Middesk integration
3. Risk assessment and decision-making
4. Account creation (if approved)
5. Audit trail and compliance logging

Key Integration Point:
- Uses Middesk API via business_verification module for KYB compliance
- This is where API changes would impact production onboarding flows

⚠️ CRITICAL: This service directly depends on Middesk API stability!
"""

import uuid
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from loguru import logger

# Internal imports
# These would break if paths change in the Middesk integration
from ..integrations.middesk.business_verification import (
    MiddeskClient,
    MiddeskAPIError
)
from ..integrations.middesk.models import (
    BusinessVerificationRequest,
    BusinessVerificationResponse,
    OnboardingDecision,
    VerificationStatus,
    RiskLevel
)


class OnboardingService:
    """
    Business Customer Onboarding Service
    
    This service handles the complete onboarding workflow for business
    customers applying for SecureBank products (checking, loans, etc.)
    
    Workflow:
    1. Validate application data
    2. Submit to Middesk for KYB verification
    3. Apply decision rules based on verification results
    4. Create account if approved, or route to manual review
    5. Log all steps for compliance audit
    
    Key Methods:
    - onboard_business(): Main onboarding orchestration
    - make_decision(): Apply risk-based decision rules
    - handle_approval(): Create account for approved customer
    - handle_rejection(): Process rejected application
    """
    
    def __init__(self):
        """Initialize the onboarding service with Middesk client."""
        self.middesk_client = MiddeskClient()
        logger.info("Onboarding service initialized")
    
    def onboard_business(
        self,
        application_data: Dict[str, Any]
    ) -> Tuple[OnboardingDecision, Optional[str]]:
        """
        Process a business customer onboarding application.
        
        This is the main entry point called when a business applies for
        an account. It orchestrates the entire KYB verification and
        decision-making process.
        
        Args:
            application_data: Business application information including:
                - business_name: Legal business name
                - ein: Employer ID Number
                - address: Business address components
                - product_type: Type of account/product requested
                - estimated_monthly_volume: Expected transaction volume
        
        Returns:
            Tuple of (OnboardingDecision, Optional[account_id])
            - Decision object with approve/reject/review
            - Account ID if approved, None otherwise
        
        Raises:
            OnboardingError: If onboarding process fails
        
        Example:
            decision, account_id = service.onboard_business({
                "business_name": "Acme Corp",
                "ein": "12-3456789",
                "address_line1": "123 Main St",
                ...
            })
            
            if decision.decision == OnboardingDecision.DecisionType.AUTO_APPROVE:
                print(f"Approved! Account: {account_id}")
        """
        application_id = str(uuid.uuid4())
        
        logger.info(
            f"Starting onboarding for: {application_data.get('business_name')} "
            f"(Application ID: {application_id})"
        )
        
        try:
            # Step 1: Validate application data
            self._validate_application_data(application_data)
            
            # Step 2: Create Middesk verification request
            verification_request = self._build_verification_request(
                application_data,
                application_id
            )
            
            # Step 3: Submit to Middesk for KYB verification
            # ⚠️ CRITICAL: This is where Middesk API is called!
            # Any API changes affect this call!
            logger.info("Submitting to Middesk for KYB verification...")
            verification_response = self.middesk_client.create_business_verification(
                verification_request
            )
            
            logger.info(
                f"Middesk verification received: "
                f"status={verification_response.verification_status.value}, "
                f"risk={verification_response.risk_level.value}"
            )
            
            # Step 4: Make onboarding decision based on verification results
            decision = self._make_decision(
                verification_response,
                application_data
            )
            
            logger.info(f"Onboarding decision: {decision.decision.value}")
            
            # Step 5: Execute decision
            account_id = None
            
            if decision.decision == OnboardingDecision.DecisionType.AUTO_APPROVE:
                account_id = self._handle_approval(
                    application_data,
                    verification_response,
                    application_id
                )
                logger.success(f"Business approved! Account created: {account_id}")
            
            elif decision.decision == OnboardingDecision.DecisionType.AUTO_REJECT:
                self._handle_rejection(
                    application_data,
                    verification_response,
                    decision.reason
                )
                logger.warning(f"Business rejected: {decision.reason}")
            
            else:  # MANUAL_REVIEW
                self._handle_manual_review(
                    application_data,
                    verification_response,
                    decision.reason
                )
                logger.info(f"Business routed to manual review: {decision.reason}")
            
            # Step 6: Log for compliance audit
            self._log_onboarding_event(
                application_id,
                application_data,
                verification_response,
                decision,
                account_id
            )
            
            return decision, account_id
            
        except MiddeskAPIError as e:
            logger.error(f"Middesk API error during onboarding: {e}")
            # In production: route to manual review rather than failing
            raise OnboardingError(f"KYB verification failed: {e}")
        
        except Exception as e:
            logger.exception(f"Unexpected error during onboarding: {e}")
            raise OnboardingError(f"Onboarding failed: {e}")
    
    def _make_decision(
        self,
        verification: BusinessVerificationResponse,
        application: Dict[str, Any]
    ) -> OnboardingDecision:
        """
        Make onboarding decision based on Middesk verification results.
        
        This implements SecureBank's risk-based decision rules:
        
        AUTO-APPROVE if:
        - Verification status is APPROVED
        - Risk level is LOW
        - TIN verified successfully
        - Name match score > 0.8
        
        AUTO-REJECT if:
        - Verification status is REJECTED
        - Risk level is CRITICAL
        - TIN verification failed
        
        MANUAL REVIEW otherwise
        
        ⚠️ CRITICAL: These rules depend on specific field values from Middesk!
        If Middesk changes status values or adds new fields, review this logic!
        
        Args:
            verification: Middesk verification response
            application: Original application data
        
        Returns:
            OnboardingDecision with recommended action
        """
        logger.info("Evaluating onboarding decision rules...")
        
        # Rule 1: Auto-approve criteria
        # ⚠️ These field checks could break if Middesk changes response structure
        if (
            verification.verification_status == VerificationStatus.APPROVED
            and verification.risk_level == RiskLevel.LOW
            and verification.tin_verified
            and (verification.name_match_score or 0) > 0.8
            and verification.address_verified
        ):
            return OnboardingDecision(
                decision=OnboardingDecision.DecisionType.AUTO_APPROVE,
                reason="All verification checks passed with high confidence",
                confidence_score=0.95,
                verification_response=verification,
                recommended_actions=[
                    "Create business checking account",
                    "Send welcome email with account details",
                    "Schedule onboarding call"
                ]
            )
        
        # Rule 2: Auto-reject criteria
        if (
            verification.verification_status == VerificationStatus.REJECTED
            or verification.risk_level == RiskLevel.CRITICAL
            or not verification.tin_verified
        ):
            reasons = []
            if verification.verification_status == VerificationStatus.REJECTED:
                reasons.append("Verification rejected by Middesk")
            if verification.risk_level == RiskLevel.CRITICAL:
                reasons.append("Critical risk level detected")
            if not verification.tin_verified:
                reasons.append("TIN verification failed")
            
            return OnboardingDecision(
                decision=OnboardingDecision.DecisionType.AUTO_REJECT,
                reason="; ".join(reasons),
                confidence_score=0.9,
                verification_response=verification,
                recommended_actions=[
                    "Send rejection notification",
                    "Log rejection reason for compliance"
                ]
            )
        
        # Rule 3: Manual review for everything else
        review_reasons = []
        
        if verification.verification_status == VerificationStatus.MANUAL_REVIEW:
            review_reasons.append("Middesk flagged for manual review")
        
        if verification.risk_level in [RiskLevel.MEDIUM, RiskLevel.HIGH]:
            review_reasons.append(f"Risk level: {verification.risk_level.value}")
        
        if (verification.name_match_score or 0) <= 0.8:
            review_reasons.append(
                f"Low name match score: {verification.name_match_score}"
            )
        
        if not verification.address_verified:
            review_reasons.append("Address verification failed")
        
        return OnboardingDecision(
            decision=OnboardingDecision.DecisionType.MANUAL_REVIEW,
            reason="; ".join(review_reasons) or "Standard manual review required",
            confidence_score=0.5,
            verification_response=verification,
            recommended_actions=[
                "Assign to compliance analyst for review",
                "Request additional documentation from customer",
                "Schedule call to verify business information"
            ]
        )
    
    def _build_verification_request(
        self,
        application: Dict[str, Any],
        application_id: str
    ) -> BusinessVerificationRequest:
        """
        Build Middesk verification request from application data.
        
        Maps our internal application format to Middesk's expected format.
        
        Args:
            application: Business application data
            application_id: Internal application tracking ID
        
        Returns:
            BusinessVerificationRequest for Middesk API
        """
        return BusinessVerificationRequest(
            name=application["business_name"],
            ein=application["ein"],
            address_line1=application["address_line1"],
            address_line2=application.get("address_line2"),
            city=application["city"],
            state=application["state"],
            postal_code=application["postal_code"],
            website=application.get("website"),
            phone=application.get("phone"),
            external_id=application_id
        )
    
    def _validate_application_data(self, data: Dict[str, Any]):
        """
        Validate required application data is present.
        
        Args:
            data: Application data dictionary
        
        Raises:
            ValueError: If required fields missing
        """
        required_fields = [
            "business_name", "ein", "address_line1",
            "city", "state", "postal_code"
        ]
        
        missing = [f for f in required_fields if not data.get(f)]
        
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
    
    def _handle_approval(
        self,
        application: Dict[str, Any],
        verification: BusinessVerificationResponse,
        application_id: str
    ) -> str:
        """
        Handle approved application - create account.
        
        In production, this would:
        - Create account in core banking system
        - Generate account number
        - Set up online banking access
        - Send welcome email
        
        Args:
            application: Application data
            verification: Verification results
            application_id: Application tracking ID
        
        Returns:
            New account ID
        """
        # Simulate account creation
        account_id = f"BIZ-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        
        logger.info(f"Creating business account: {account_id}")
        
        # In production: Call account creation service
        # account_service.create_business_account(...)
        
        return account_id
    
    def _handle_rejection(
        self,
        application: Dict[str, Any],
        verification: BusinessVerificationResponse,
        reason: str
    ):
        """Handle rejected application."""
        logger.warning(f"Application rejected: {reason}")
        
        # In production:
        # - Send rejection notification to applicant
        # - Log in compliance system
        # - Update CRM status
    
    def _handle_manual_review(
        self,
        application: Dict[str, Any],
        verification: BusinessVerificationResponse,
        reason: str
    ):
        """Route application to manual review queue."""
        logger.info(f"Routing to manual review: {reason}")
        
        # In production:
        # - Create task in review queue
        # - Assign to compliance analyst
        # - Send notification to applicant about review
    
    def _log_onboarding_event(
        self,
        application_id: str,
        application: Dict[str, Any],
        verification: BusinessVerificationResponse,
        decision: OnboardingDecision,
        account_id: Optional[str]
    ):
        """
        Log onboarding event for compliance audit trail.
        
        All KYB decisions must be logged for regulatory compliance.
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "application_id": application_id,
            "business_name": application["business_name"],
            "ein": application["ein"],
            "middesk_business_id": verification.business_id,
            "verification_status": verification.verification_status.value,
            "risk_level": verification.risk_level.value,
            "decision": decision.decision.value,
            "decision_reason": decision.reason,
            "account_id": account_id
        }
        
        logger.info(f"Compliance log: {log_entry}")
        
        # In production: Write to compliance database


class OnboardingError(Exception):
    """Exception raised for onboarding process errors."""
    pass


# Example usage
if __name__ == "__main__":
    """
    Example usage of the onboarding service.
    
    This demonstrates the typical onboarding flow.
    """
    from dotenv import load_dotenv
    load_dotenv()
    
    print("="*80)
    print("BUSINESS ONBOARDING SERVICE - Example")
    print("="*80)
    
    # Initialize service
    service = OnboardingService()
    
    # Example application
    sample_application = {
        "business_name": "Acme Corporation",
        "ein": "12-3456789",
        "address_line1": "2180 Bryant St",
        "address_line2": "Unit 210",
        "city": "San Francisco",
        "state": "CA",
        "postal_code": "94110",
        "website": "https://www.acmecorp.com",
        "phone": "415-555-0100",
        "product_type": "business_checking",
        "estimated_monthly_volume": 50000
    }
    
    print("\n📋 Application Details:")
    print(f"  Business: {sample_application['business_name']}")
    print(f"  EIN: {sample_application['ein']}")
    print(f"  Location: {sample_application['city']}, {sample_application['state']}")
    
    try:
        print("\n🚀 Processing onboarding...")
        
        decision, account_id = service.onboard_business(sample_application)
        
        print("\n✅ Onboarding Decision:")
        print(f"  Decision: {decision.decision.value}")
        print(f"  Reason: {decision.reason}")
        print(f"  Confidence: {decision.confidence_score}")
        
        if account_id:
            print(f"\n🎉 Account Created: {account_id}")
        else:
            print(f"\n📝 Next Steps: {', '.join(decision.recommended_actions)}")
        
    except OnboardingError as e:
        print(f"\n❌ Onboarding Failed: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")