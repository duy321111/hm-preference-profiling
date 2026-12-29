[CmdletBinding()]
param(
    [ValidateSet('all', 'ingest', 'validate', 'clean', 'eda', 'query', 'checks')]
    [string] $Step = 'all',

    [ValidateSet('Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6')]
    [string[]] $Questions
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$compose = Join-Path $root 'compose.spark.yaml'
$paths = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root 'config/paths.json') | ConvertFrom-Json
$outputRoot = Join-Path $root 'spark_output'

function Test-LayerReady([string] $Folder, [string] $Source) {
    $base = Join-Path $outputRoot $Folder
    if (-not (Test-Path -LiteralPath $base)) { return $false }
    if (-not (Get-ChildItem -LiteralPath $base -Force | Select-Object -First 1)) { return $false }

    # Dữ liệu tạo trước khi có script chỉ có _SUCCESS ở từng bảng.
    $record = Join-Path $base '_pipeline.json'
    if (Test-Path -LiteralPath $record) {
        $state = Get-Content -LiteralPath $record -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($state.complete -ne $true -or $state.source -ne $Source) {
            throw "$base chưa hoàn thành hoặc khác nguồn $Source. Kiểm tra $record hoặc chọn thư mục mới."
        }
    }

    foreach ($table in 'articles', 'customers', 'transactions') {
        $dir = Join-Path $base $table
        if (-not (Test-Path -LiteralPath (Join-Path $dir '_SUCCESS') -PathType Leaf) -or
            -not (Get-ChildItem -LiteralPath $dir -File -Recurse -Filter '*.parquet' | Select-Object -First 1)) {
            throw "Dữ liệu chưa đầy đủ tại $dir. Kiểm tra đầu ra hoặc chọn thư mục mới trong config/paths.json."
        }
    }
    return $true
}

function Start-SparkCluster {
    docker compose -f $compose up -d
    if ($LASTEXITCODE -ne 0) { throw 'Không khởi động được Spark. Kiểm tra Docker Desktop.' }

    Write-Host 'Đang chờ 2 Worker kết nối với Spark Master...'
    $deadline = (Get-Date).AddSeconds(90)
    do {
        try {
            $master = Invoke-RestMethod -Uri 'http://127.0.0.1:8080/json/' -TimeoutSec 3
            if ($master.aliveworkers -ge 2) { return }
        } catch {
            # Master có thể chưa mở cổng Web UI khi container vừa khởi động.
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw 'Chưa đủ 2 Worker sau 90 giây. Kiểm tra http://127.0.0.1:8080 và log Docker Compose.'
}

function Invoke-SparkJob([string] $Script, [string[]] $JobArgs = @()) {
    Write-Host "[RUN] $Script"
    docker compose -f $compose exec -T spark-master /opt/spark/bin/spark-submit `
        --master spark://spark-master:7077 `
        --conf spark.driver.host=spark-master `
        --executor-memory 512m `
        "/workspace/src/$Script" @JobArgs
    if ($LASTEXITCODE -ne 0) { throw "$Script thất bại (mã $LASTEXITCODE). Dừng pipeline." }
}

function Invoke-LayerJob([string] $Script, [string] $Folder, [string] $Source) {
    if (Test-LayerReady $Folder $Source) {
        Write-Host "[SKIP] Đã có $Folder."
        return
    }
    # Một bảng có thể đã có _SUCCESS dù kiểm tra sau ghi chưa hoàn tất.
    $dir = Join-Path $outputRoot $Folder
    [void][System.IO.Directory]::CreateDirectory($dir)
    $record = Join-Path $dir '_pipeline.json'
    $state = @{ source = $Source; complete = $false }
    $state | ConvertTo-Json | Set-Content -LiteralPath $record -Encoding UTF8
    Invoke-SparkJob $Script
    $state.complete = $true
    $state | ConvertTo-Json | Set-Content -LiteralPath $record -Encoding UTF8
}

if ($Questions -and $Step -ne 'checks') { throw 'Chỉ dùng -Questions với -Step checks.' }
foreach ($name in 'raw', 'bronze', 'silver') {
    if ($paths.$name -notmatch '^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$') {
        throw "Cần một tên thư mục cho $name trong config/paths.json."
    }
}
if ($paths.bronze -eq $paths.silver) { throw 'Bronze và Silver phải là hai thư mục khác nhau.' }

if ($Step -ne 'eda') {
    $hasBronze = Test-LayerReady $paths.bronze $paths.raw
    if (-not $hasBronze) {
        if ($Step -notin 'all', 'ingest') { throw 'Chưa có Bronze. Chạy -Step ingest trước.' }
        $raw = Join-Path $root $paths.raw
        foreach ($file in 'articles.csv', 'customers.csv', 'transactions_train.csv') {
            if (-not (Test-Path -LiteralPath (Join-Path $raw $file) -PathType Leaf)) {
                throw "Thiếu $file trong $raw."
            }
        }
    }
}
if ($Step -in 'all', 'clean', 'eda' -or ($Step -eq 'ingest' -and -not $hasBronze)) {
    $hasSilver = Test-LayerReady $paths.silver $paths.bronze
    if ($Step -eq 'eda' -and -not $hasSilver) { throw 'Chưa có Silver. Chạy -Step clean trước.' }
    if ($Step -in 'all', 'ingest' -and -not $hasBronze -and $hasSilver) {
        throw 'Đã có Silver nhưng thiếu Bronze. Chọn thư mục Silver mới để tránh dùng nhầm dữ liệu cũ.'
    }
}

Start-SparkCluster
if ($Step -in 'all', 'ingest') {
    Invoke-LayerJob 'ingest_spark.py' $paths.bronze $paths.raw
}
if ($Step -in 'all', 'validate', 'clean') {
    Invoke-SparkJob 'validate_input.py'
}
if ($Step -in 'all', 'clean') {
    Invoke-LayerJob 'clean_spark.py' $paths.silver $paths.bronze
}
if ($Step -in 'all', 'eda') { Invoke-SparkJob 'eda_spark.py' }
if ($Step -eq 'query') { Invoke-SparkJob 'query_spark.py' }
if ($Step -eq 'checks') {
    $jobArgs = @("/output/$($paths.bronze)")
    if ($Questions) { $jobArgs += $Questions.ToUpperInvariant() }
    Invoke-SparkJob 'query_spark_checks.py' $jobArgs
}
Write-Host "[OK] $Step"
