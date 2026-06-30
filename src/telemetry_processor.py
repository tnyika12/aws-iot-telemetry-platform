import json
import os
import boto3
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
sns_client = boto3.client('sns')

table_name = os.environ.get('TELEMETRY_TABLE', 'IoTTelemetry')
table = dynamodb.Table(table_name)
sns_topic_arn = os.environ.get('ALERT_TOPIC_ARN')

# Thresholds for alerts
MAX_TEMPERATURE = 35.0  # Celsius
MIN_HUMIDITY = 20.0     # Percent

def lambda_handler(event, context):
    """
    Invoked by an AWS IoT Core Rule when a device publishes to the telemetry topic.
    Logs data to DynamoDB and sends an SNS alert if thresholds are breached.
    """
    print(f"Received IoT payload: {json.dumps(event)}")
    
    try:
        device_id = event.get('device_id', 'unknown_device')
        timestamp = event.get('timestamp', datetime.utcnow().isoformat())
        temperature = float(event.get('temperature', 0))
        humidity = float(event.get('humidity', 0))
        
        # 1. Store Telemetry in DynamoDB
        item = {
            'device_id': device_id,
            'timestamp': timestamp,
            'temperature': str(temperature),
            'humidity': str(humidity),
            'status': event.get('status', 'OK')
        }
        
        table.put_item(Item=item)
        print(f"Logged telemetry for {device_id} at {timestamp}")
        
        # 2. Check for Threshold Breaches
        alerts = []
        if temperature > MAX_TEMPERATURE:
            alerts.append(f"High Temperature: {temperature}°C (Threshold: {MAX_TEMPERATURE}°C)")
            
        if humidity < MIN_HUMIDITY:
            alerts.append(f"Low Humidity: {humidity}% (Threshold: {MIN_HUMIDITY}%)")
            
        # 3. Send SNS Alert if necessary
        if alerts:
            message = (
                f"⚠️ IoT DEVICE ALERT ⚠️\n\n"
                f"Device: {device_id}\n"
                f"Time: {timestamp}\n"
                f"Issues Detected:\n- " + "\n- ".join(alerts) + "\n\n"
                f"Please inspect the device immediately."
            )
            
            sns_client.publish(
                TopicArn=sns_topic_arn,
                Subject=f"Critical Alert: Device {device_id}",
                Message=message
            )
            print(f"Sent alert for {device_id}: {alerts}")
            
        return {
            'statusCode': 200,
            'body': json.dumps('Telemetry processed successfully')
        }
        
    except Exception as e:
        print(f"Error processing telemetry: {str(e)}")
        raise e
