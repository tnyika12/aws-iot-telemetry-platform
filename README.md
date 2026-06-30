# IoT Smart Device Telemetry & Monitoring Platform (AWS)

A serverless Internet of Things (IoT) platform built on AWS. This project demonstrates how to ingest, process, and store time-series telemetry from connected smart devices (like temperature and humidity sensors) and trigger real-time alerts when thresholds are breached.

The entire infrastructure is provisioned using **Terraform**.

## Architecture

1. **AWS IoT Core:** Acts as the secure MQTT message broker. Devices publish their telemetry data to a specific topic (`iot/telemetry`).
2. **AWS IoT Rule:** An SQL-based routing rule that listens to the MQTT topic and forwards incoming messages to a Lambda function.
3. **AWS Lambda (Processor):** Parses the telemetry payload, logs it to the database, and checks the values against predefined thresholds (e.g., Temp > 35°C).
4. **Amazon DynamoDB:** Stores the time-series telemetry data, using `device_id` as the partition key and `timestamp` as the sort key.
5. **Amazon SNS:** Dispatches real-time alerts (SMS/Email) to technicians if a device reports anomalous data.
6. **Python Simulator:** A local script that mimics a physical smart sensor, publishing data directly to AWS IoT Core to test the pipeline.

## Project Structure

```text
.
├── src/
│   └── telemetry_processor.py   # Lambda function for data processing
├── scripts/
│   └── device_simulator.py      # Python script to simulate a smart sensor
├── terraform/
│   ├── main.tf                  # Infrastructure definition
│   ├── variables.tf
│   └── outputs.tf
└── README.md
```

## Prerequisites

- An AWS Account
- [AWS CLI](https://aws.amazon.com/cli/) configured
- [Terraform](https://www.terraform.io/downloads.html) installed
- Python 3.9+ with `boto3` installed (`pip install boto3`)

## Deployment

1. **Initialize and apply Terraform:**
   ```bash
   cd terraform
   terraform init
   terraform apply
   ```
   *Note the `sns_topic_arn` in the output.*

2. **Subscribe to the SNS Topic:**
   To receive alerts during testing, subscribe your email to the SNS topic:
   ```bash
   aws sns subscribe \
       --topic-arn <sns_topic_arn> \
       --protocol email \
       --notification-endpoint your-email@example.com
   ```
   *(Be sure to click the confirmation link sent to your email).*

## Usage / Testing

Use the provided Python script to simulate a smart device sending telemetry.

1. **Run the simulator:**
   ```bash
   cd ../scripts
   python device_simulator.py --device sensor-101 --count 15 --delay 1.0
   ```

2. **Watch the pipeline in action:**
   - The script will publish 15 telemetry readings to AWS IoT Core.
   - It will randomly inject anomalous readings (e.g., Temperature > 35°C).
   - AWS IoT Core routes the messages to the Lambda function.
   - Check the DynamoDB table in the AWS Console to see the stored time-series data.
   - Check your Email — you will receive an SNS alert for every anomalous reading detected.

## Cleanup

To destroy all resources and avoid charges:
```bash
cd terraform
terraform destroy
```
