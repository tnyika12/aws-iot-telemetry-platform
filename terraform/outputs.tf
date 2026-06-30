output "dynamodb_table_name" {
  description = "The DynamoDB table where telemetry is stored"
  value       = aws_dynamodb_table.telemetry.name
}

output "sns_topic_arn" {
  description = "Subscribe to this SNS topic to receive device alerts"
  value       = aws_sns_topic.alerts.arn
}

output "iot_topic" {
  description = "The MQTT topic devices should publish to"
  value       = "iot/telemetry"
}
