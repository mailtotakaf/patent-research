## 実行方法

### destroy→apply後、正しい API キーと CX を SSM に入れ直す。
```powershell
$REGION = "us-west-2"
$NS = "/patent-research-dev"        # 名前空間
$APIKEY = "<PLEASE_CHANGE_YOUR_API_KEY>"   # 例: AIzaSy....
$CX     = "<PLEASE_CHANGE_YOUR_CX>"          # 例: 920d4....

# 1) SSM に格納（上書き）
aws ssm put-parameter --region $REGION `
  --name "$NS/CSE_API_KEY" `
  --type SecureString `
  --value $APIKEY `
  --overwrite

aws ssm put-parameter --region $REGION `
  --name "$NS/CSE_CX" `
  --type String `
  --value $CX `
  --overwrite

# 2) 念のため確認（復号して値を見る）
aws ssm get-parameter --region $REGION `
  --name "$NS/CSE_API_KEY" --with-decryption

aws ssm get-parameter --region $REGION `
  --name "$NS/CSE_CX"
```

### prompts/compare_claims.md を再アップ
```
$BUCKET = "patent-research-dev-data"
aws s3 cp ..\prompts\ s3://$BUCKET/prompts/ --recursive
aws s3 ls s3://$BUCKET/prompts/   # compare_claims.md が見えればOK

```
### 単体テスト（Lambda 直接）
{"candidates":[...]}
が返ってくれば OK
```
'{"query":"(image processing OR SLAM) site:patents.google.com"}' |
  Out-File -Encoding ascii .\payload.json

aws lambda invoke --region $REGION `
  --function-name patent-research-dev-cse-candidates `
  --payload fileb://payload.json out.json

Get-Content .\out.json

```

### パイプライン再実行
status: "RUNNING" → パイプラインが動作中
```
'{"project_id":"vision-202509","query":"(image processing OR SLAM) AND (camera OR stereo)","profile":{"name":"image-processing"}}' |
  Out-File -Encoding ascii .\input.json

$SM_ARN = (terraform output -raw state_machine_arn)

$exec = aws stepfunctions start-execution `
  --region $REGION `
  --state-machine-arn $SM_ARN `
  --input file://./input.json | ConvertFrom-Json

$EXEC_ARN = $exec.executionArn

aws stepfunctions describe-execution --region $REGION --execution-arn $EXEC_ARN

```

### 実行の進捗を確認（必要に応じて）：
```
aws logs tail "/aws/lambda/patent-research-dev-cse-candidates" --region $REGION --since 30m --follow
aws logs tail "/aws/lambda/patent-research-dev-index-claims"   --region $REGION --since 30m --follow
aws logs tail "/aws/lambda/patent-research-dev-compare"        --region $REGION --since 30m --follow
aws logs tail "/aws/lambda/patent-research-dev-export"         --region $REGION --since 30m --follow

```

### 成果物確認：
```
aws s3 ls s3://$BUCKET/reports/
aws s3 cp s3://$BUCKET/reports/vision-202509.md -

```

### API Gateway導入後のcurl
```powershell
$API = "<PLEASE_CHANGE_FOR_YOUR_API_URL"
$body = @{ query = "<PLEASE_CHANGE_FOR_YOUR_ORDER" } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri "$API/search" `
  -Headers @{ "Content-Type" = "application/json" } `
  -Body $body

```

===========================3つに分けた例S（未確認）
## デプロイ
### 1：core を作成
```
cd infra/stacks/core
terraform init
terraform apply
# → SSMにダミー値投入されるので、CSEキー/ CXはCLIで上書き
aws ssm put-parameter --region us-west-2 --name "/patent-research-dev/CSE_API_KEY" --type SecureString --value "<YOUR_API_KEY>" --overwrite
aws ssm put-parameter --region us-west-2 --name "/patent-research-dev/CSE_CX"      --type String       --value "<YOUR_CX>"      --overwrite
```

### 2：earch を作成
```
cd ../search
terraform init
terraform apply
```

### 3：app を作成（remote_state を読む版）
```
cd ../app
terraform init
terraform apply
```
以降は開発中、基本 stacks/app だけ apply すればOK。
OpenSearch だけ触るときは stacks/search、基盤だけ触るときは stacks/core。

===========================3つに分けた例E（未確認）

## AccessDenied対応
S3 側で “匿名ユーザーに読ませる設定” がまだ通っていないときの典型的な AccessDenied対応

追記：下記1～6 をTerraform で恒久化したい場合（推奨スニペット）あり。TODO:次回terraform apply前にやる。

### 1) “ウェブサイトエンドポイント”で開いてるか確認
静的サイトは http://<bucket>.s3-website-<region>.amazonaws.com を使います。
https://<bucket>.s3.<region>.amazonaws.com/ だと別の挙動で、ポリシーが未適用だと AccessDenied になりやすい。

### 2) Public Access Block を解除（バケット単位）
```powershell
$BUCKET="patent-research-dev-data"

@'
{
  "BlockPublicAcls": false,
  "IgnorePublicAcls": false,
  "BlockPublicPolicy": false,
  "RestrictPublicBuckets": false
}
'@ | Set-Content pab.json -Encoding ascii

aws s3api put-public-access-block `
  --bucket $BUCKET `
  --public-access-block-configuration file://pab.json
```
確認:
```powershell
aws s3api get-public-access-block --bucket $BUCKET
```

### 3) バケットポリシーで公開読み取りを許可
```
@"
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadForStaticSite",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::$BUCKET/*"
    }
  ]
}
"@ | Set-Content policy.json -Encoding ascii

aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json
aws s3api get-bucket-policy --bucket $BUCKET

```

### 4) ウェブサイトホスティングを有効化（index/error を指定）
```
@'
{
  "IndexDocument": { "Suffix": "index.html" },
  "ErrorDocument": { "Key": "error.html" }
}
'@ | Set-Content website.json -Encoding ascii

aws s3api put-bucket-website --bucket $BUCKET --website-configuration file://website.json
aws s3api get-bucket-website --bucket $BUCKET

```

### 5) オブジェクトの配置と Content-Type
```
aws s3 cp .\index.html s3://$BUCKET/ --content-type text/html
# 403 の出やすい /favicon.ico も置いておくと吉
' ' | Set-Content .\favicon.ico
aws s3 cp .\favicon.ico s3://$BUCKET/ --content-type image/x-icon

```

### 6) 無署名での閲覧テスト（匿名アクセスOK確認）
```
$WEBSITE="http://$BUCKET.s3-website-us-west-2.amazonaws.com"
# ブラウザで $WEBSITE を開く。もしくは:
curl "$WEBSITE/index.html"

```

### Terraform で恒久化したい場合（推奨スニペット）
```
resource "aws_s3_bucket" "site" {
  bucket = "patent-research-dev-data"
}

resource "aws_s3_bucket_public_access_block" "site" {
  bucket                  = aws_s3_bucket.site.id
  block_public_acls       = false
  ignore_public_acls      = false
  block_public_policy     = false
  restrict_public_buckets = false
}

resource "aws_s3_bucket_policy" "public_read" {
  bucket = aws_s3_bucket.site.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Sid       = "PublicReadForStaticSite",
      Effect    = "Allow",
      Principal = "*",
      Action    = "s3:GetObject",
      Resource  = "${aws_s3_bucket.site.arn}/*"
    }]
  })
  depends_on = [aws_s3_bucket_public_access_block.site]
}

resource "aws_s3_bucket_website_configuration" "site" {
  bucket = aws_s3_bucket.site.id
  index_document { suffix = "index.html" }
  error_document { key = "error.html" }
}

# （任意）index.html をアップするなら aws_s3_object を使う
resource "aws_s3_object" "index" {
  bucket       = aws_s3_bucket.site.id
  key          = "index.html"
  content_type = "text/html"
  source       = "${path.module}/../front/index.html"
  etag         = filemd5("${path.module}/../front/index.html")
}

```