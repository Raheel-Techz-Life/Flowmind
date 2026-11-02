#!/bin/bash
# Flowmind Backend Startup Script for Unix/Linux/macOS
# Run: chmod +x start_server.sh && ./start_server.sh

echo "================================================"
echo "  Flowmind FastAPI Backend Server"
echo "================================================"
echo ""

# Check if Python is installed
echo "Checking Python installation..."
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "❌ Python is not installed or not in PATH"
    echo "Please install Python 3.8+ from https://www.python.org/"
    exit 1
fi

PYTHON=$(command -v python3 || command -v python)
PYTHON_VERSION=$($PYTHON --version)
echo "✅ Found: $PYTHON_VERSION"

# Check if requirements are installed
echo ""
echo "Checking dependencies..."
REQUIRED_PACKAGES=("fastapi" "uvicorn" "sqlalchemy")
MISSING_PACKAGES=()

for package in "${REQUIRED_PACKAGES[@]}"; do
    if $PYTHON -c "import $package" 2>/dev/null; then
        echo "✅ $package is installed"
    else
        echo "❌ $package is NOT installed"
        MISSING_PACKAGES+=("$package")
    fi
done

# Install missing packages if any
if [ ${#MISSING_PACKAGES[@]} -gt 0 ]; then
    echo ""
    echo "Installing missing dependencies..."
    echo "Command: pip install -r requirements.txt"
    pip install -r requirements.txt
    
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install dependencies"
        exit 1
    fi
fi

# Start the server
echo ""
echo "================================================"
echo "  Starting FastAPI Server..."
echo "================================================"
echo ""
echo "📍 API Base URL: http://localhost:8001"
echo "📚 Swagger UI: http://localhost:8001/docs"
echo "📚 ReDoc: http://localhost:8001/redoc"
echo ""
echo "To test the API, open a new terminal and run:"
echo "  python test_api.py"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run the server
$PYTHON main.py
