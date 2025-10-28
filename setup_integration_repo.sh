#!/bin/bash
# setup_integration_repo.sh
# Script to setup example Middesk integration code in your GitHub repository

set -e  # Exit on error

echo "=============================================="
echo "Middesk Integration Setup Script"
echo "=============================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in a git repository
if ! git rev-parse --git-dir > /dev/null 2>&1; then
    echo -e "${RED}Error: Not in a git repository!${NC}"
    echo "Please run this script from the root of your git repository."
    echo ""
    echo "To initialize a new repo:"
    echo "  git init"
    echo "  git remote add origin https://github.com/YOUR-ORG/YOUR-REPO.git"
    exit 1
fi

echo -e "${GREEN}✓${NC} Git repository detected"
echo ""

# Create directory structure
echo "Creating directory structure..."
mkdir -p src/integrations/middesk
mkdir -p src/services
mkdir -p tests/integrations/middesk
mkdir -p tests/services

echo -e "${GREEN}✓${NC} Directories created"
echo ""

# Create __init__.py files
echo "Creating Python package files..."
touch src/__init__.py
touch src/integrations/__init__.py
touch src/integrations/middesk/__init__.py
touch src/services/__init__.py
touch tests/__init__.py
touch tests/integrations/__init__.py
touch tests/integrations/middesk/__init__.py
touch tests/services/__init__.py

echo -e "${GREEN}✓${NC} Package files created"
echo ""

# Check if integration files exist
INTEGRATION_FILES=(
    "business_verification.py"
    "models.py"
    "onboarding_service.py"
    "INTEGRATION_README.md"
)

echo "Checking for integration files..."
MISSING_FILES=()

for file in "${INTEGRATION_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        MISSING_FILES+=("$file")
    fi
done

if [ ${#MISSING_FILES[@]} -ne 0 ]; then
    echo -e "${YELLOW}⚠${NC} Missing files:"
    for file in "${MISSING_FILES[@]}"; do
        echo "  - $file"
    done
    echo ""
    echo "Please download these files from the Breaking Changes Tracker output:"
    echo "  - business_verification.py"
    echo "  - models.py"
    echo "  - onboarding_service.py"
    echo "  - INTEGRATION_README.md"
    echo ""
    echo "Place them in the same directory as this script."
    exit 1
fi

echo -e "${GREEN}✓${NC} All integration files found"
echo ""

# Copy files to correct locations
echo "Copying integration files..."

if [ -f "business_verification.py" ]; then
    cp business_verification.py src/integrations/middesk/
    echo -e "${GREEN}✓${NC} Copied business_verification.py"
fi

if [ -f "models.py" ]; then
    cp models.py src/integrations/middesk/
    echo -e "${GREEN}✓${NC} Copied models.py"
fi

if [ -f "onboarding_service.py" ]; then
    cp onboarding_service.py src/services/
    echo -e "${GREEN}✓${NC} Copied onboarding_service.py"
fi

if [ -f "INTEGRATION_README.md" ]; then
    cp INTEGRATION_README.md src/integrations/middesk/README.md
    echo -e "${GREEN}✓${NC} Copied README"
fi

echo ""

# Create requirements.txt
echo "Creating requirements.txt..."
cat > requirements.txt <<EOF
# Middesk Integration Requirements

# Core dependencies
requests>=2.31.0
pydantic>=2.0.0
python-dotenv>=1.0.0
loguru>=0.7.0

# Development dependencies
pytest>=7.4.0
pytest-cov>=4.1.0
black>=23.7.0
mypy>=1.5.0
EOF

echo -e "${GREEN}✓${NC} requirements.txt created"
echo ""

# Create example .env file
echo "Creating .env.example..."
cat > .env.example <<EOF
# Middesk Integration Configuration

# Middesk API Key (get from https://app.middesk.com/settings/developer)
MIDDESK_API_KEY=your-middesk-api-key-here

# API Base URL (default: production)
# For sandbox testing: https://api-sandbox.middesk.com/v1
MIDDESK_API_BASE_URL=https://api.middesk.com/v1

# Logging
LOG_LEVEL=INFO
EOF

echo -e "${GREEN}✓${NC} .env.example created"
echo ""

# Create .gitignore if it doesn't exist
if [ ! -f ".gitignore" ]; then
    echo "Creating .gitignore..."
    cat > .gitignore <<EOF
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
dist/
*.egg-info/
.venv/
venv/

# Environment
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Testing
.pytest_cache/
.coverage
htmlcov/
EOF
    echo -e "${GREEN}✓${NC} .gitignore created"
else
    echo -e "${YELLOW}⚠${NC} .gitignore already exists, skipping"
fi

echo ""

# Summary
echo "=============================================="
echo -e "${GREEN}Setup Complete!${NC}"
echo "=============================================="
echo ""
echo "Directory structure:"
echo "  src/"
echo "    ├── integrations/"
echo "    │   └── middesk/"
echo "    │       ├── business_verification.py"
echo "    │       ├── models.py"
echo "    │       └── README.md"
echo "    └── services/"
echo "        └── onboarding_service.py"
echo ""
echo "Next steps:"
echo ""
echo "1. Configure your environment:"
echo "   cp .env.example .env"
echo "   # Edit .env with your Middesk API key"
echo ""
echo "2. Install dependencies:"
echo "   pip install -r requirements.txt"
echo ""
echo "3. Test the integration:"
echo "   python src/integrations/middesk/business_verification.py"
echo ""
echo "4. Commit to GitHub:"
echo "   git add src/ requirements.txt .env.example .gitignore"
echo "   git commit -m 'Add Middesk integration code'"
echo "   git push origin main"
echo ""
echo "5. Update Breaking Changes Tracker vendors.yaml:"
echo "   Edit: src/breaking_changes_tracker/config/vendors.yaml"
echo "   Update github_integration.repo to: YOUR-ORG/YOUR-REPO"
echo ""
echo -e "${GREEN}Ready to go!${NC} 🚀"
