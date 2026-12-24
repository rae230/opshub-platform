variable "kubernetes_version" { type = string }
resource "aws_iam_role" "eks" {
  for_each           = { cluster = "eks.amazonaws.com", node = "ec2.amazonaws.com" }
  name               = "${local.name}-${each.key}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = each.value } }] })
}
resource "aws_iam_role_policy_attachment" "eks" {
  for_each   = { AmazonEKSClusterPolicy = "cluster", AmazonEKSWorkerNodePolicy = "node", AmazonEC2ContainerRegistryPullOnly = "node", AmazonEKS_CNI_Policy = "node" }
  role       = aws_iam_role.eks[each.value].name
  policy_arn = "arn:aws:iam::aws:policy/${each.key}"
}
resource "aws_kms_key" "platform" {
  enable_key_rotation     = true
  deletion_window_in_days = 30
}
resource "aws_eks_cluster" "this" {
  name                      = local.name
  version                   = var.kubernetes_version
  role_arn                  = aws_iam_role.eks["cluster"].arn
  enabled_cluster_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]
  encryption_config {
    resources = ["secrets"]
    provider { key_arn = aws_kms_key.platform.arn }
  }
  vpc_config {
    endpoint_private_access = true
    endpoint_public_access  = false
    subnet_ids              = module.network.private
  }
  depends_on = [aws_iam_role_policy_attachment.eks]
}
resource "aws_launch_template" "worker" {
  name_prefix = local.name
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      encrypted   = true
      volume_size = 30
      volume_type = "gp3"
    }
  }
}
resource "aws_eks_node_group" "this" {
  cluster_name    = aws_eks_cluster.this.name
  node_group_name = local.name
  node_role_arn   = aws_iam_role.eks["node"].arn
  subnet_ids      = module.network.private
  instance_types  = ["t3.medium"]
  launch_template {
    id      = aws_launch_template.worker.id
    version = aws_launch_template.worker.latest_version
  }
  scaling_config {
    min_size     = 1
    desired_size = 2
    max_size     = 3
  }
}
resource "aws_security_group" "database" {
  name        = local.name
  description = "PostgreSQL from EKS nodes only"
  vpc_id      = module.network.vpc
}
resource "aws_vpc_security_group_ingress_rule" "postgres" {
  security_group_id            = aws_security_group.database.id
  referenced_security_group_id = aws_eks_cluster.this.vpc_config[0].cluster_security_group_id
  from_port                    = 5432
  to_port                      = 5432
  ip_protocol                  = "tcp"
  description                  = "EKS to RDS"
}
resource "aws_db_subnet_group" "db" {
  name       = local.name
  subnet_ids = module.network.private
}
resource "aws_db_instance" "postgres" {
  identifier                            = local.name
  db_name                               = "opshub"
  engine                                = "postgres"
  engine_version                        = "17"
  database_insights_mode                = "standard"
  performance_insights_enabled          = true
  performance_insights_retention_period = 7
  performance_insights_kms_key_id       = aws_kms_key.platform.arn
  instance_class                        = "db.t4g.micro"
  allocated_storage                     = 20
  storage_type                          = "gp3"
  storage_encrypted                     = true
  kms_key_id                            = aws_kms_key.platform.arn
  username                              = "opshub_owner"
  manage_master_user_password           = true
  iam_database_authentication_enabled   = true
  publicly_accessible                   = false
  multi_az                              = var.environment == "prod"
  backup_retention_period               = 14
  deletion_protection                   = true
  skip_final_snapshot                   = false
  final_snapshot_identifier             = "${local.name}-final"
  copy_tags_to_snapshot                 = true
  db_subnet_group_name                  = aws_db_subnet_group.db.name
  vpc_security_group_ids                = [aws_security_group.database.id]
}
resource "aws_ecr_repository" "apps" {
  for_each             = toset(["api", "web"])
  name                 = "${local.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.platform.arn
  }
}
output "repositories" { value = { for k, r in aws_ecr_repository.apps : k => r.repository_url } }
output "cluster" { value = aws_eks_cluster.this.name }
output "database" { value = aws_db_instance.postgres.address }
