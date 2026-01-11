#!/bin/bash

# Podcast Shorts - Environment Setup Script

echo "========================================"
echo "  Podcast Shorts - Setup"
echo "========================================"
echo ""

# Check if OPENAI_API_KEY is already set
if [ -n "$OPENAI_API_KEY" ]; then
    echo "✅ OPENAI_API_KEY is already set"
    echo ""
else
    echo "❌ OPENAI_API_KEY is not set"
    echo ""
    echo "Please set your OpenAI API key:"
    echo ""
    echo "  export OPENAI_API_KEY=\"your-api-key-here\""
    echo ""
    echo "To get an API key, visit: https://platform.openai.com/api-keys"
    echo ""
    echo "To make it permanent, add to your shell config:"
    echo "  echo 'export OPENAI_API_KEY=\"your-key\"' >> ~/.zshrc"
    echo ""
    exit 1
fi

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "✅ Python 3 is installed: $(python3 --version)"
echo ""

# Install dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "========================================"
echo "  Setup Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. (Optional) Choose podcast config:"
echo "     cp config_50_podcasts.json config.json"
echo ""
echo "  2. Run the processing pipeline:"
echo "     python process_pipeline.py"
echo ""
echo "  3. Start the backend server:"
echo "     python -m backend.main"
echo ""
echo "  4. Open frontend/index.html in your browser"
echo ""
