#!/bin/bash

# Rasa Training and Deployment Script
# This script helps you train and run your Rasa + LLM bot

set -e  # Exit on error

echo "=================================="
echo "Rasa + LLM Bot Training Script"
echo "=================================="
echo ""

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check dependencies
echo "Checking dependencies..."
if ! command_exists rasa; then
    echo "❌ Rasa not found. Installing..."
    pip install rasa rasa-sdk
else
    echo "✅ Rasa found"
fi

# Parse command line arguments
ACTION=$1

case $ACTION in
    "train")
        echo ""
        echo "🎓 Training Rasa model..."
        echo "This will use data from data/nlu.yml and data/stories.yml"
        echo ""
        rasa train
        echo ""
        echo "✅ Training complete! Model saved in models/"
        echo ""
        echo "Next steps:"
        echo "  1. Run: ./train_rasa.sh actions (start action server)"
        echo "  2. Run: ./train_rasa.sh server (start Rasa server)"
        echo "  3. Run: python main.py (start your bot)"
        ;;
    
    "actions")
        echo ""
        echo "🚀 Starting Rasa Action Server on port 5055..."
        echo "This runs your custom actions from actions/actions.py"
        echo ""
        rasa run actions --port 5055
        ;;
    
    "server")
        echo ""
        echo "🚀 Starting Rasa Server on port 5005..."
        echo "This handles NLU and dialogue management"
        echo ""
        rasa run --enable-api --cors "*" --port 5005
        ;;
    
    "test")
        echo ""
        echo "🧪 Testing Rasa NLU..."
        echo "Type messages to see what intents and entities Rasa detects"
        echo "Press Ctrl+C to exit"
        echo ""
        rasa shell nlu
        ;;
    
    "interactive")
        echo ""
        echo "💬 Starting interactive testing..."
        echo "Chat with your bot to test the full flow"
        echo "Press Ctrl+C to exit"
        echo ""
        rasa shell
        ;;
    
    "all")
        echo ""
        echo "🚀 Starting all services..."
        echo ""
        echo "This will start:"
        echo "  1. Rasa Action Server (port 5055)"
        echo "  2. Rasa Server (port 5005)"
        echo ""
        echo "You'll need to run 'python main.py' in another terminal"
        echo ""
        
        # Start action server in background
        echo "Starting action server..."
        rasa run actions --port 5055 &
        ACTION_PID=$!
        
        # Wait a bit for action server to start
        sleep 5
        
        # Start Rasa server in background
        echo "Starting Rasa server..."
        rasa run --enable-api --cors "*" --port 5005 &
        RASA_PID=$!
        
        echo ""
        echo "✅ All services started!"
        echo "   Action Server PID: $ACTION_PID"
        echo "   Rasa Server PID: $RASA_PID"
        echo ""
        echo "To stop services, run: kill $ACTION_PID $RASA_PID"
        echo ""
        echo "Now run: python main.py --platform telegram"
        echo ""
        
        # Wait for user to stop
        wait
        ;;
    
    "stop")
        echo ""
        echo "🛑 Stopping Rasa services..."
        pkill -f "rasa run" || echo "No Rasa processes found"
        echo "✅ Services stopped"
        ;;
    
    "validate")
        echo ""
        echo "🔍 Validating Rasa configuration..."
        rasa data validate
        ;;
    
    *)
        echo "Usage: ./train_rasa.sh [command]"
        echo ""
        echo "Commands:"
        echo "  train        - Train Rasa model with your NLU data"
        echo "  actions      - Start Rasa action server (port 5055)"
        echo "  server       - Start Rasa server (port 5005)"
        echo "  test         - Test NLU intent detection"
        echo "  interactive  - Interactive testing with full bot"
        echo "  all          - Start both action server and Rasa server"
        echo "  stop         - Stop all Rasa services"
        echo "  validate     - Validate your Rasa configuration"
        echo ""
        echo "Example workflow:"
        echo "  1. ./train_rasa.sh train"
        echo "  2. ./train_rasa.sh all"
        echo "  3. python main.py --platform telegram"
        ;;
esac
