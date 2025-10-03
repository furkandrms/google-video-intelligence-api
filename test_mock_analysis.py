#!/usr/bin/env python3
"""
Mock analysis for testing without Google Cloud upload
"""
import json
from datetime import datetime
from pathlib import Path

# Mock analysis result
mock_result = {
    "object_tracking": [
        {
            "entity": {
                "description": "car",
                "confidence": 0.95
            },
            "segment": {
                "start_time": "0s",
                "end_time": "5s"
            },
            "frames": [
                {
                    "normalized_bounding_box": {
                        "left": 0.1,
                        "top": 0.2,
                        "right": 0.8,
                        "bottom": 0.9
                    },
                    "time_offset": "1s"
                }
            ]
        }
    ],
    "label_detection": [
        {
            "entity": {
                "description": "vehicle",
                "confidence": 0.98
            },
            "segments": [
                {
                    "segment": {
                        "start_time": "0s", 
                        "end_time": "8s"
                    },
                    "confidence": 0.98
                }
            ]
        }
    ],
    "processing_status": "completed"
}

# Save mock result
video_id = "c7cdb23b-228e-4a06-bf19-0f46dc1ff5b3"
output_file = f"uploads/{video_id}_analysis.json"

with open(output_file, 'w') as f:
    json.dump(mock_result, f, indent=2)

print(f"Mock analysis saved to: {output_file}")
print("You can now test the visualization with this data!")