import json
import time
import random
import argparse
from datetime import datetime
import boto3

def get_iot_client(region):
    return boto3.client('iot-data', region_name=region)

def generate_telemetry(device_id, trigger_alert=False):
    """Generates a mock telemetry payload for a smart sensor."""
    
    if trigger_alert:
        # Generate out-of-bounds data to trigger an SNS alert
        temp = round(random.uniform(36.0, 45.0), 1) # High temp
        humidity = round(random.uniform(5.0, 19.0), 1) # Low humidity
        status = "WARNING"
    else:
        # Generate normal operating data
        temp = round(random.uniform(20.0, 25.0), 1)
        humidity = round(random.uniform(40.0, 60.0), 1)
        status = "OK"
        
    return {
        "device_id": device_id,
        "timestamp": datetime.utcnow().isoformat(),
        "temperature": temp,
        "humidity": humidity,
        "status": status
    }

def main():
    parser = argparse.ArgumentParser(description="IoT Device Simulator (AWS API Mode)")
    parser.add_argument("--device", default="sensor-101", help="Device ID")
    parser.add_argument("--topic", default="iot/telemetry", help="MQTT Topic to publish to")
    parser.add_argument("--region", default="us-east-1", help="AWS Region")
    parser.add_argument("--count", type=int, default=10, help="Number of messages to send")
    parser.add_argument("--delay", type=float, default=2.0, help="Delay between messages (seconds)")
    args = parser.parse_args()

    # Note: In a real IoT scenario, devices use MQTT with X.509 certificates.
    # For this simulation/portfolio demo, we use the boto3 iot-data API to publish 
    # directly to the topic without needing to manage local certs.
    iot_client = get_iot_client(args.region)
    print(f"Starting IoT simulation. Publishing {args.count} messages to topic '{args.topic}'...")

    for i in range(args.count):
        # Inject an anomaly randomly (~15% chance)
        is_anomaly = random.random() < 0.15
        payload = generate_telemetry(args.device, trigger_alert=is_anomaly)
        
        print(f"[{i+1}/{args.count}] Publishing: Temp={payload['temperature']}°C, Humidity={payload['humidity']}% | Anomaly: {is_anomaly}")
        
        try:
            iot_client.publish(
                topic=args.topic,
                qos=1,
                payload=json.dumps(payload)
            )
        except Exception as e:
            print(f"Error publishing to IoT Core: {e}")
            
        time.sleep(args.delay)
        
    print("Simulation complete.")

if __name__ == "__main__":
    main()
