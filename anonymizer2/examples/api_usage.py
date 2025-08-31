"""
API usage examples for Anonymizer2
"""

import requests
import json
import time
import os
import subprocess
import sys


def start_api_server():
    """Start the API server in background"""
    # Start API server in background
    process = subprocess.Popen(
        [sys.executable, "-m", "anonymizer2.api"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    # Wait for server to start
    time.sleep(3)

    return process


def test_api_endpoints():
    """Test various API endpoints"""

    print("=== Anonymizer2 API Usage Examples ===\n")

    # API base URL
    base_url = "http://localhost:8000"

    # 1. Text anonymization
    print("1. Text Anonymization:")
    text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."

    response = requests.post(
        f"{base_url}/anonymize", json={"text": text, "reversible": False}
    )

    if response.status_code == 200:
        result = response.json()
        print(f"  Original: {text}")
        print(f"  Anonymized: {result['anonymized_text']}")
        print(f"  Statistics: {result['statistics']}")
    else:
        print(f"  Error: {response.status_code} - {response.text}")

    # 2. Entity recognition
    print("\n2. Entity Recognition:")

    response = requests.post(f"{base_url}/recognize", json={"text": text})

    if response.status_code == 200:
        result = response.json()
        print(f"  Found {len(result['entities'])} entities:")
        for entity in result["entities"]:
            print(f"    - {entity['text']} ({entity['entity_type']})")
    else:
        print(f"  Error: {response.status_code} - {response.text}")

    # 3. Reversible anonymization
    print("\n3. Reversible Anonymization:")

    response = requests.post(
        f"{base_url}/anonymize", json={"text": text, "reversible": True}
    )

    if response.status_code == 200:
        result = response.json()
        anonymized_text = result["anonymized_text"]
        print(f"  Original: {text}")
        print(f"  Anonymized: {anonymized_text}")

        # Restore text
        response = requests.post(
            f"{base_url}/restore",
            json={"anonymized_text": anonymized_text, "mappings": result["mappings"]},
        )

        if response.status_code == 200:
            restored = response.json()["restored_text"]
            print(f"  Restored: {restored}")
        else:
            print(f"  Restore error: {response.status_code} - {response.text}")
    else:
        print(f"  Error: {response.status_code} - {response.text}")

    # 4. File anonymization
    print("\n4. File Anonymization:")

    # Create a test file
    test_file = "test_input.txt"
    with open(test_file, "w", encoding="utf-8") as f:
        f.write("Max Müller wohnt in Berlin.")

    try:
        with open(test_file, "rb") as f:
            files = {"file": f}
            data = {"output_path": "test_output.txt"}

            response = requests.post(
                f"{base_url}/anonymize-file", files=files, data=data
            )

            if response.status_code == 200:
                result = response.json()
                print(f"  File anonymized: {result['message']}")
                print(f"  Output: {result['output_path']}")
            else:
                print(f"  Error: {response.status_code} - {response.text}")
    finally:
        # Cleanup
        if os.path.exists(test_file):
            os.remove(test_file)
        if os.path.exists("test_output.txt"):
            os.remove("test_output.txt")

    # 5. Configuration management
    print("\n5. Configuration Management:")

    # Get current configuration
    response = requests.get(f"{base_url}/config")

    if response.status_code == 200:
        config = response.json()
        print("  Current configuration:")
        for key, value in config.items():
            print(f"    {key}: {value}")

    # Update configuration
    new_config = {"reversible": True, "batch_size": 50}
    response = requests.post(f"{base_url}/config", json=new_config)

    if response.status_code == 200:
        print("  Configuration updated successfully")
    else:
        print(
            f"  Error updating configuration: {response.status_code} - {response.text}"
        )

    # 6. Batch processing via API
    print("\n6. Batch Processing via API:")

    batch_data = {
        "input_pattern": "*.txt",
        "output_dir": "./api_output",
        "reversible": True,
        "max_workers": 2,
    }

    response = requests.post(f"{base_url}/batch-process", json=batch_data)

    if response.status_code == 200:
        result = response.json()
        print(f"  Batch processing started: {result['message']}")
        print(f"  Results: {result['results']}")
    else:
        print(f"  Error: {response.status_code} - {response.text}")

    # 7. Health check
    print("\n7. Health Check:")

    response = requests.get(f"{base_url}/health")

    if response.status_code == 200:
        health = response.json()
        print(f"  Status: {health['status']}")
        print(f"  Version: {health.get('version', 'unknown')}")
        print(f"  Uptime: {health.get('uptime', 'unknown')}")
    else:
        print(f"  Error: {response.status_code} - {response.text}")

    print("\n=== API Examples completed ===")


def main():
    """Main function to run API examples"""
    print("Starting API server...")

    try:
        # Start API server
        api_process = start_api_server()

        # Run examples
        test_api_endpoints()

    except Exception as e:
        print(f"Error running API examples: {e}")
    finally:
        # Cleanup
        print("Stopping API server...")
        if "api_process" in locals():
            api_process.terminate()
            api_process.wait()


if __name__ == "__main__":
    main()
