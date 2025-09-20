resource "aws_opensearch_domain" "claims" {
domain_name = "${local.project}-${local.env}-claims"
engine_version = "OpenSearch_2.11"


cluster_config {
instance_type = "t3.small.search"
instance_count = 1
zone_awareness_enabled = var.enable_opensearch_zone_awareness
}


ebs_options { ebs_enabled = true, volume_size = 20, volume_type = "gp3" }


encrypt_at_rest { enabled = true }
node_to_node_encryption { enabled = true }
domain_endpoint_options { enforce_https = true, tls_security_policy = "Policy-Min-TLS-1-2-2019-07" }


access_policies = jsonencode({
Version = "2012-10-17",
Statement = [
{
Effect = "Allow",
Principal = { AWS = "*" },
Action = ["es:ESHttp*"],
Resource = "arn:aws:es:${var.region}:${local.account_id}:domain/${local.project}-${local.env}-claims/*",
Condition = { IpAddress = { "aws:SourceIp" = ["0.0.0.0/0"] } } # ★本番はVPC/特定IPに制限
}
]
})
}