# src/integrations/middesk/business_verification.py
# SecureBank Regional - Middesk Business Verification Integration
# This module handles business identity verification using Middesk API

"""
Middesk Business Verification Integration

This module provides the core integration with Middesk's Business Identity API
for KYB (Know Your Business) compliance during customer onboarding.

Key Features:
- Create business verification requests
- Retrieve verification results
- Monitor verification status
- Handle verification decisions

API Documentation: https://docs.middesk.com/reference/introduction
"""

import os
import requests
from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger

from .models import (
    BusinessVerificationRequest,
    BusinessVerificationResponse,
    VerificationStatus,
    RiskLevel
)


class MiddeskClient:
    """
    Middesk API Client for Business Verification
    
    This client handles all interactions with the Middesk API including:
    - Business creation and verification
    - Status polling
    - Result retrieval
    - Error handling
    
    Environment Variables Required:
        MIDDESK_API_KEY: Your Middesk API key
        MIDDESK_API_BASE_URL: Base API URL (default: https://api.middesk.com/v1)
    """
    
    # API Configuration
    DEFAULT_BASE_URL = "https://api.middesk.com/v1"
    TIMEOUT_SECONDS = 30
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """
        Initialize Middesk client.
        
        Args:
            api_key: Middesk API key (if not provided, reads from env)
            base_url: API base URL (if not provided, uses default)
        """
        self.api_key = api_key or os.getenv("MIDDESK_API_KEY")
        if not self.api_key:
            raise ValueError("MIDDESK_API_KEY not found in environment")
        
        self.base_url = base_url or os.getenv("MIDDESK_API_BASE_URL", self.DEFAULT_BASE_URL)
        
        # Setup session with authentication
        self.session = requests.Session()
        self.session.auth = (self.api_key, "")  # Basic auth with API key as username
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "SecureBank-KYB/1.0"
        })
        
        logger.info("Middesk client initialized")
    
    def create_business_verification(
        self,
        request: BusinessVerificationRequest
    ) -> BusinessVerificationResponse:
        """
        Create a new business verification request with Middesk.
        
        This is the primary integration point. Called during business onboarding
        to verify the business identity, TIN, address, and other key information.
        
        Args:
            request: Business verification request with customer data
        
        Returns:
            BusinessVerificationResponse with verification results
        
        Raises:
            MiddeskAPIError: If API call fails
            ValidationError: If request data is invalid
        
        Example:
            request = BusinessVerificationRequest(
                name="Acme Corp",
                ein="12-3456789",
                address="123 Main St, San Francisco, CA 94110"
            )
            response = client.create_business_verification(request)
            if response.verification_status == VerificationStatus.APPROVED:
                # Proceed with onboarding
        """
        logger.info(f"Creating business verification for: {request.name}")
        
        try:
            # Build API request payload
            # NOTE: This structure matches Middesk API as of 2024
            # CRITICAL: If Middesk changes field names or requirements, this breaks!
            payload = {
                "name": request.name,
                "tin": {
                    "tin": request.ein  # ⚠️ BREAKING CHANGE RISK: Field structure
                },
                "website": {
                    "url": request.website
                } if request.website else None,
                "addresses": [{
                    "address_line1": request.address_line1,
                    "address_line2": request.address_line2,
                    "city": request.city,
                    "state": request.state,
                    "postal_code": request.postal_code
                }]
            }
            
            # Remove None values
            payload = {k: v for k, v in payload.items() if v is not None}
            
            # Make API call
            # ⚠️ BREAKING CHANGE RISK: Endpoint URL
            response = self.session.post(
                f"{self.base_url}/businesses",  # Primary endpoint
                json=payload,
                timeout=self.TIMEOUT_SECONDS
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Parse response
            # ⚠️ BREAKING CHANGE RISK: Response field names
            verification_response = self._parse_verification_response(data)
            
            logger.success(
                f"Business verification created: {verification_response.business_id} "
                f"(status: {verification_response.verification_status})"
            )
            
            return verification_response
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"Middesk API HTTP error: {e.response.status_code} - {e.response.text}")
            raise MiddeskAPIError(f"API request failed: {e.response.text}")
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Middesk API request error: {e}")
            raise MiddeskAPIError(f"Network error: {str(e)}")
    
    def get_verification_status(self, business_id: str) -> BusinessVerificationResponse:
        """
        Retrieve current verification status for a business.
        
        Used to poll for verification completion since Middesk processing
        is asynchronous (can take seconds to minutes).
        
        Args:
            business_id: Middesk business ID
        
        Returns:
            Current verification status and results
        
        Example:
            status = client.get_verification_status("biz_abc123")
            if status.verification_status == VerificationStatus.COMPLETED:
                # Verification complete, make decision
        """
        logger.info(f"Retrieving verification status for: {business_id}")
        
        try:
            # ⚠️ BREAKING CHANGE RISK: Endpoint URL pattern
            response = self.session.get(
                f"{self.base_url}/businesses/{business_id}",
                timeout=self.TIMEOUT_SECONDS
            )
            
            response.raise_for_status()
            data = response.json()
            
            return self._parse_verification_response(data)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to retrieve verification status: {e}")
            raise MiddeskAPIError(f"Failed to get status: {str(e)}")
    
    def _parse_verification_response(self, data: Dict[str, Any]) -> BusinessVerificationResponse:
        """
        Parse Middesk API response into our internal model.
        
        This method is critical - it maps Middesk's response format to our models.
        Any API changes to field names or structure will break here!
        
        Args:
            data: Raw API response dictionary
        
        Returns:
            Parsed BusinessVerificationResponse
        """
        # ⚠️ BREAKING CHANGE RISK: All these field names could change!
        return BusinessVerificationResponse(
            business_id=data.get("id"),
            name=data.get("name"),
            verification_status=self._map_status(data.get("status")),  # ⚠️ Field: "status"
            risk_level=self._assess_risk(data),
            
            # TIN verification
            # ⚠️ BREAKING CHANGE RISK: Nested structure could change
            tin_verified=data.get("tin", {}).get("verification_status") == "success",
            tin_status=data.get("tin", {}).get("verification_status"),
            
            # Name verification
            name_match_score=data.get("name_match_score"),
            
            # Address verification  
            address_verified=self._is_address_verified(data),
            
            # Timestamps
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            
            # Raw response for debugging
            raw_response=data
        )
    
    def _map_status(self, middesk_status: str) -> VerificationStatus:
        """
        Map Middesk status values to our internal enum.
        
        ⚠️ CRITICAL: If Middesk adds new status values or changes existing ones,
        this mapping breaks and could cause incorrect decisions!
        
        Args:
            middesk_status: Status from Middesk API
        
        Returns:
            Our internal VerificationStatus enum
        """
        # ⚠️ BREAKING CHANGE RISK: Status value changes
        status_map = {
            "pending": VerificationStatus.PENDING,
            "in_review": VerificationStatus.IN_REVIEW,
            "approved": VerificationStatus.APPROVED,      # ⚠️ Could be renamed
            "rejected": VerificationStatus.REJECTED,
            "requires_review": VerificationStatus.MANUAL_REVIEW,
        }
        
        return status_map.get(
            middesk_status,
            VerificationStatus.UNKNOWN
        )
    
    def _assess_risk(self, data: Dict[str, Any]) -> RiskLevel:
        """
        Assess risk level based on Middesk verification results.
        
        Combines multiple signals to determine overall risk.
        
        Args:
            data: Verification response data
        
        Returns:
            Risk level assessment
        """
        # Check for high-risk indicators
        # ⚠️ BREAKING CHANGE RISK: Field names in risk assessment
        risk_indicators = data.get("risk_indicators", [])
        
        if any(indicator.get("severity") == "high" for indicator in risk_indicators):
            return RiskLevel.HIGH
        
        if any(indicator.get("severity") == "medium" for indicator in risk_indicators):
            return RiskLevel.MEDIUM
        
        return RiskLevel.LOW
    
    def _is_address_verified(self, data: Dict[str, Any]) -> bool:
        """
        Check if address verification passed.
        
        Args:
            data: Verification response data
        
        Returns:
            True if address verified
        """
        # ⚠️ BREAKING CHANGE RISK: Address verification structure
        addresses = data.get("addresses", [])
        
        if not addresses:
            return False
        
        # Check first address verification status
        primary_address = addresses[0]
        verification_status = primary_address.get("verification_status")
        
        return verification_status in ["verified", "confirmed"]


class MiddeskAPIError(Exception):
    """Exception raised for Middesk API errors."""
    pass


# Example usage and testing
if __name__ == "__main__":
    """
    Example usage of Middesk integration.
    
    This demonstrates how the onboarding service would use this client.
    """
    from dotenv import load_dotenv
    load_dotenv()
    
    # Initialize client
    client = MiddeskClient()
    
    # Example verification request
    test_request = BusinessVerificationRequest(
        name="Test Business Inc",
        ein="12-3456789",
        address_line1="2180 Bryant St",
        address_line2="Unit 210",
        city="San Francisco",
        state="CA",
        postal_code="94110",
        website="https://www.testbusiness.com"
    )
    
    print("\n" + "="*80)
    print("MIDDESK INTEGRATION TEST")
    print("="*80)
    
    try:
        # Create verification
        print(f"\n✓ Creating verification for: {test_request.name}")
        response = client.create_business_verification(test_request)
        
        print(f"\n✓ Verification created:")
        print(f"  Business ID: {response.business_id}")
        print(f"  Status: {response.verification_status.value}")
        print(f"  Risk Level: {response.risk_level.value}")
        print(f"  TIN Verified: {response.tin_verified}")
        
        # Poll for completion (in production, use webhooks instead)
        print(f"\n✓ Checking status...")
        current_status = client.get_verification_status(response.business_id)
        print(f"  Current Status: {current_status.verification_status.value}")
        
        print("\n✓ Test completed successfully!")
        
    except MiddeskAPIError as e:
        print(f"\n✗ API Error: {e}")
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}")