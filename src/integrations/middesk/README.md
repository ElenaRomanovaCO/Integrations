# Middesk Integration - Example Code

## 📋 Overview

This directory contains **example integration code** that demonstrates how SecureBank Regional uses Middesk's Business Identity Verification API for KYB (Know Your Business) compliance.

**Purpose**: This code is what the Breaking Changes Tracker monitors. When Middesk's API changes, our agents analyze the impact on this code.

---

## 📁 File Structure

```
src/
├── integrations/
│   └── middesk/
│       ├── business_verification.py  # Main API client
│       └── models.py                 # Data models (requests/responses)
└── services/
    └── onboarding_service.py         # Business logic using integration
```

---

## 🔧 Files Explained

### 1. **business_verification.py**
**Main Middesk API Client**

This file contains the `MiddeskClient` class which:
- Connects to Middesk API
- Creates business verification requests
- Retrieves verification status
- Handles authentication and errors

**Key Methods**:
- `create_business_verification()` - Primary integration point
- `get_verification_status()` - Polls for completion
- `_parse_verification_response()` - Parses API response

**⚠️ Breaking Change Risks**:
- Line 65-79: API endpoint URL (`/v1/businesses`)
- Line 82-91: Request payload structure (field names)
- Line 108-120: Response field names and structure
- Line 180-195: Status value mappings

---

### 2. **models.py**
**Pydantic Data Models**

Defines all data structures for type safety:
- `BusinessVerificationRequest` - What we send to Middesk
- `BusinessVerificationResponse` - What we receive back
- `VerificationStatus` - Status enum values
- `RiskLevel` - Risk classification
- `OnboardingDecision` - Internal decision model

**⚠️ Breaking Change Risks**:
- Line 35-50: VerificationStatus enum values
- Line 80-130: Request field names and validations
- Line 160-220: Response field structure
- Any field marked as "required" could break if removed

---

### 3. **onboarding_service.py**
**Business Onboarding Service**

This service orchestrates the complete onboarding workflow:
- Validates application data
- Calls Middesk for verification
- Makes approve/reject decisions based on results
- Creates accounts for approved businesses

**Key Methods**:
- `onboard_business()` - Main orchestration (calls Middesk)
- `_make_decision()` - Decision logic based on verification
- `_handle_approval()` - Creates account for approved business

**⚠️ Breaking Change Risks**:
- Line 85-90: Middesk API call
- Line 140-200: Decision rules based on specific field values
- Line 250-270: Status and risk level comparisons

---

## 🎯 How This Code is Used

### Typical Flow:

1. **Customer applies** for business checking account
2. **Application captured** in web form
3. **onboarding_service.py** called with application data
4. **business_verification.py** submits to Middesk API
5. **Middesk verifies** business identity (TIN, name, address)
6. **Response parsed** using models.py
7. **Decision made** (approve/reject/review)
8. **Account created** if approved

### Example Usage:

```python
from services.onboarding_service import OnboardingService

# Initialize service
service = OnboardingService()

# Business application data
application = {
    "business_name": "Acme Corp",
    "ein": "12-3456789",
    "address_line1": "123 Main St",
    "city": "San Francisco",
    "state": "CA",
    "postal_code": "94110"
}

# Process onboarding
decision, account_id = service.onboard_business(application)

if decision.decision == "auto_approve":
    print(f"Approved! Account: {account_id}")
else:
    print(f"Not approved: {decision.reason}")
```

---

## ⚠️ What Could Break?

### If Middesk Changes Their API:

**Scenario 1: Field Renamed**
```yaml
# Before
{"status": "approved"}

# After  
{"verification_status": "approved"}

# Impact: business_verification.py line 108 breaks
# Error: KeyError: 'status'
```

**Scenario 2: New Required Field**
```yaml
# Before (optional)
{"phone": "..."}

# After (required)
{"phone": "...", "business_type": "llc"}  # NEW REQUIRED

# Impact: Requests fail with 400 Bad Request
# Fix: Update BusinessVerificationRequest model
```

**Scenario 3: Status Values Changed**
```yaml
# Before
{"status": "approved"}

# After
{"status": "verified"}  # Renamed!

# Impact: Decision logic breaks, all approvals fail
# Fix: Update VerificationStatus enum
```

**Scenario 4: Endpoint URL Changed**
```yaml
# Before
POST /v1/businesses

# After
POST /v2/business-verifications  # New version!

# Impact: All API calls return 404
# Fix: Update base_url in client
```

---

## 🔍 How Breaking Changes Tracker Helps

When our AI agents detect changes in Middesk documentation, they:

1. **Identify what changed** (e.g., "Field 'status' renamed to 'verification_status'")
2. **Read this code** via GitHub integration
3. **Find affected lines** (e.g., "Line 108 uses 'status' field")
4. **Classify severity** (Breaking/Non-breaking)
5. **Generate report** with exact locations to fix
6. **Send email alert** if breaking

---

## 📝 Deployment Instructions

### For Your GitHub Repository:

1. **Create Repository Structure**:
```bash
mkdir -p src/integrations/middesk
mkdir -p src/services
```

2. **Copy Files**:
```bash
# Copy integration files
cp business_verification.py src/integrations/middesk/
cp models.py src/integrations/middesk/
cp onboarding_service.py src/services/

# Create __init__.py files
touch src/__init__.py
touch src/integrations/__init__.py
touch src/integrations/middesk/__init__.py
touch src/services/__init__.py
```

3. **Update vendors.yaml**:
```yaml
github_integration:
  repo: "YOUR-ORG/YOUR-REPO"  # Update this!
  branch: "main"
  paths:
    - "src/integrations/middesk/business_verification.py"
    - "src/integrations/middesk/models.py"
    - "src/services/onboarding_service.py"
```

4. **Commit to GitHub**:
```bash
git add src/
git commit -m "Add Middesk integration code"
git push origin main
```

5. **Verify Access**:
```bash
# Test GitHub token can read the repo
curl -H "Authorization: token YOUR_GITHUB_TOKEN" \
  https://api.github.com/repos/YOUR-ORG/YOUR-REPO/contents/src/integrations/middesk/business_verification.py
```

---

## 🧪 Testing the Integration

Each file has standalone test code:

```bash
# Test Middesk client
python src/integrations/middesk/business_verification.py

# Test models
python src/integrations/middesk/models.py

# Test onboarding service
python src/services/onboarding_service.py
```

**Requirements**:
- Set `MIDDESK_API_KEY` in your .env
- Use test/sandbox API key (not production!)

---

## 📊 Critical Code Locations

These are the exact lines our AI agents analyze:

| File | Lines | What's There | Why Critical |
|------|-------|--------------|--------------|
| business_verification.py | 65-79 | API endpoint | Could change to /v2/ |
| business_verification.py | 82-91 | Request payload | Field names could change |
| business_verification.py | 108-120 | Response parsing | Field structure dependency |
| business_verification.py | 180-195 | Status mapping | Status values could change |
| models.py | 35-50 | Status enum | New values could be added |
| models.py | 80-130 | Request model | New required fields |
| models.py | 160-220 | Response model | Field renames break this |
| onboarding_service.py | 85-90 | API call | Integration point |
| onboarding_service.py | 140-200 | Decision rules | Based on specific values |

---

## 🚨 Emergency Response Plan

If Breaking Changes Tracker alerts you:

### 1. **Read the Alert Email**
- What changed?
- Severity level?
- Affected files?

### 2. **Review Impact Report**
- Check `output/reports/middesk/`
- Read analysis of affected code
- Note which lines need updating

### 3. **Update Integration Code**
- Fix affected lines in this code
- Update models if schema changed
- Update decision logic if needed

### 4. **Test Thoroughly**
```bash
# Run unit tests
pytest tests/test_middesk_integration.py

# Test in sandbox environment
python test_integration.py --sandbox
```

### 5. **Deploy**
```bash
git commit -m "Fix: Update Middesk integration for API changes"
git push
# Deploy to staging → Test → Deploy to production
```

---

## 📚 Related Documentation

- **Middesk API Docs**: https://docs.middesk.com/reference
- **Middesk Changelog**: https://docs.middesk.com/changelog
- **Breaking Changes Tracker**: See main project README

---

## ✅ Verification Checklist

Before deploying to production:

- [ ] All files committed to GitHub
- [ ] GitHub token has read access to repo
- [ ] vendors.yaml points to correct repo/paths
- [ ] Breaking Changes Tracker can read files
- [ ] Integration code tested in sandbox
- [ ] Error handling covers API failures
- [ ] Logging in place for debugging

---

## 🤝 Support

For questions about this integration:
- **Platform Engineering**: engineering@securebank.com
- **Compliance**: compliance@securebank.com
- **Middesk Support**: [email protected]

---

**This is example code for POC demonstration. Adapt to your actual integration!** 🚀