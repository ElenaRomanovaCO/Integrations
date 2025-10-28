#!/bin/bash
# setup_integration_repo.sh
# Script to complete Middesk integration setup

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
echo "Next steps:"
echo ""
echo "1. Configure your environment:"
echo "   cp .env.example .env"
echo "   # Edit .env with your Middesk API key"
echo ""
echo "2. Test the integration:"
echo "   python src/integrations/middesk/business_verification.py"
echo ""
echo "3. Commit to GitHub:"
echo "   git add ."
echo "   git commit -m 'Add Middesk integration code'"
echo "   git push origin main"
echo ""
echo "4. Update Breaking Changes Tracker vendors.yaml:"
echo "   Edit: src/breaking_changes_tracker/config/vendors.yaml"
echo "   Update github_integration.repo to: YOUR-ORG/YOUR-REPO"
echo ""
echo -e "${GREEN}Ready to go!${NC} 🚀"