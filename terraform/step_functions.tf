locals {
  sfn_def = jsonencode({
    Comment = "Project-scoped prior art pipeline (CSE-only)",
    StartAt = "CSECandidates",
    States = {
      CSECandidates = {
        Type       = "Task",
        Resource   = aws_lambda_function.cse_candidates.arn,
        ResultPath = "$.candidates",
        Next       = "IndexClaims"
      },
      IndexClaims = {
        Type       = "Task",
        Resource   = aws_lambda_function.index_claims.arn,
        ResultPath = "$.index",
        Next       = "Compare"
      },
      Compare = {
        Type       = "Task",
        Resource   = aws_lambda_function.compare.arn,
        ResultPath = "$.compare",
        Next       = "Export"
      },
      Export = {
        Type       = "Task",
        Resource   = aws_lambda_function.export.arn,
        ResultPath = "$.report",
        End        = true
      }
    }
  })
}

resource "aws_sfn_state_machine" "project_pipeline" {
  name       = "${local.name_prefix}-pipeline"
  role_arn   = aws_iam_role.sfn_role.arn
  definition = local.sfn_def
}
