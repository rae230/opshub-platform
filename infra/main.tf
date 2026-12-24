terraform {
  required_version = ">= 1.10, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "stage", "prod"], var.environment)
    error_message = "Use dev, stage or prod."
  }
}
variable "region" {
  type    = string
  default = "eu-west-2"
}
provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "opshub", Environment = var.environment }
  }
}
locals {
  name = "opshub-${var.environment}"
}
module "network" {
  source = "./modules/network"
  name   = local.name
}
