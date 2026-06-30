provider "aws" {
  region = var.aws_region
}

# -----------------------------------------------------------------------------
# DynamoDB Table (Telemetry Storage)
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "telemetry" {
  name           = "${var.project_prefix}-telemetry"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "device_id"
  range_key      = "timestamp"

  attribute {
    name = "device_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "S"
  }

  tags = {
    Project = "IoTTelemetryPlatform"
  }
}

# -----------------------------------------------------------------------------
# SNS Topic (Device Alerts)
# -----------------------------------------------------------------------------
resource "aws_sns_topic" "alerts" {
  name = "${var.project_prefix}-alerts"
}

# -----------------------------------------------------------------------------
# AWS Lambda (Telemetry Processor)
# -----------------------------------------------------------------------------
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/../src/telemetry_processor.py"
  output_path = "${path.module}/telemetry_processor.zip"
}

resource "aws_iam_role" "lambda_exec_role" {
  name = "${var.project_prefix}-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_prefix}-lambda-policy"
  role = aws_iam_role.lambda_exec_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { 
        Effect = "Allow", 
        Action = ["dynamodb:PutItem"], 
        Resource = aws_dynamodb_table.telemetry.arn 
      },
      { 
        Effect = "Allow", 
        Action = ["sns:Publish"], 
        Resource = aws_sns_topic.alerts.arn 
      },
      { 
        Effect = "Allow", 
        Action = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], 
        Resource = "arn:aws:logs:*:*:*" 
      }
    ]
  })
}

resource "aws_lambda_function" "processor" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = "${var.project_prefix}-processor"
  role             = aws_iam_role.lambda_exec_role.arn
  handler          = "telemetry_processor.lambda_handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime          = "python3.9"

  environment {
    variables = {
      TELEMETRY_TABLE = aws_dynamodb_table.telemetry.name
      ALERT_TOPIC_ARN = aws_sns_topic.alerts.arn
    }
  }
}

# -----------------------------------------------------------------------------
# AWS IoT Core Rule (Route MQTT to Lambda)
# -----------------------------------------------------------------------------
resource "aws_iot_topic_rule" "telemetry_rule" {
  name        = replace("${var.project_prefix}_telemetry_rule", "-", "_")
  description = "Routes incoming telemetry to the processor Lambda"
  enabled     = true
  sql         = "SELECT * FROM 'iot/telemetry'"
  sql_version = "2016-03-23"

  lambda {
    function_arn = aws_lambda_function.processor.arn
  }
}

resource "aws_lambda_permission" "allow_iot" {
  statement_id  = "AllowExecutionFromIoTCore"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.processor.function_name
  principal     = "iot.amazonaws.com"
  source_arn    = aws_iot_topic_rule.telemetry_rule.arn
}
