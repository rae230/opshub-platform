mock_provider "aws" {
  mock_data "aws_availability_zones" {
    defaults = { names = ["REGIONa", "REGIONb", "REGIONc"] }
  }
  mock_data "aws_region" {
    defaults = { region = "REGION" }
  }
  mock_data "aws_caller_identity" {
    defaults = { account_id = "000000000000" }
  }
}
run "preview" {
  command = plan
  variables {
    environment        = "ENVIRONMENT"
    region             = "REGION"
    kubernetes_version = "VERSION"
  }
}
