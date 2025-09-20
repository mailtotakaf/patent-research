variable "region" {
type = string
default = "ap-northeast-1"
}


variable "project_name" {
type = string
default = "patent-research"
}


variable "env" {
type = string
default = "dev"
}


variable "enable_opensearch_zone_awareness" {
type = bool
default = false # MVPは単AZでコスト低減
}