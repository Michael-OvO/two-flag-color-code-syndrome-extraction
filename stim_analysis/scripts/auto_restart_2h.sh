#!/bin/bash

# Auto-restart script for D5 analysis
# Restarts the Python script every 2 hours to prevent memory buildup

echo "Starting auto-restart script for D5 analysis"
echo "Will restart every 2 hours to maintain performance"
echo "Press Ctrl+C to stop completely"

while true; do
    echo "=================================================="
    echo "Starting new run at: $(date)"
    echo "=================================================="
    
    # Run the Python script for 2 hours (7200 seconds)
    # timeout will gracefully terminate the process after 2 hours
    timeout 2h python optimized_script.py --resume
    
    # Check exit status
    EXIT_STATUS=$?
    
    if [ $EXIT_STATUS -eq 124 ]; then
        echo "Process terminated by timeout after 2 hours (expected behavior)"
    elif [ $EXIT_STATUS -eq 0 ]; then
        echo "Process completed successfully"
        # If it completed successfully, we might want to exit
        # Uncomment the next line if you want to stop when done
        # break
    else
        echo "Process exited with error code: $EXIT_STATUS"
    fi
    
    echo "Cooling down for 5 minutes before restart..."
    echo "Next restart at: $(date -d '+5 minutes')"
    
    # Sleep for 5 minutes to let system recover
    sleep 300
done

echo "Auto-restart script finished"