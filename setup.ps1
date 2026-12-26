# Windows version of setup.sh (PowerShell 5.1 or 7). Run it from the repo folder:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
# 1. creates the key pair that encrypts results (private half stays on this PC)
# 2. sets the ARTIFACT_PASSPHRASE secret
# 3. asks for a Claude token or a model provider key and stores it as a secret
# 4. commits and pushes the public key
$ErrorActionPreference = "Continue"
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { Write-Host "Install the GitHub CLI: winget install --id GitHub.cli"; exit 1 }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Host "Install Git: winget install --id Git.Git"; exit 1 }
gh auth status *> $null; if ($LASTEXITCODE -ne 0) { Write-Host "Run: gh auth login"; exit 1 }

# openssl ships with Git for Windows
$openssl = (Get-Command openssl -ErrorAction SilentlyContinue).Source
if (-not $openssl) {
  $gitDir = Split-Path (Split-Path (Get-Command git).Source)
  $openssl = @("$gitDir\usr\bin\openssl.exe", "$env:ProgramFiles\Git\usr\bin\openssl.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $openssl) { Write-Host "openssl not found: install Git for Windows (winget install --id Git.Git)"; exit 1 }

$repo = gh repo view --json nameWithOwner -q .nameWithOwner
Write-Host "Setting up agent testers for $repo"
if ((gh repo view --json visibility -q .visibility) -eq "PRIVATE") {
  Write-Host "Note: $repo is private. GitHub's runners are only free for public repos: here each macOS minute counts ten times against your Actions minutes."
}
$keyDir = Join-Path $HOME ".mobile-agent-testers"
New-Item -ItemType Directory -Force -Path $keyDir | Out-Null
$priv = Join-Path $keyDir (($repo -replace "/", "_") + ".pem")
if (-not (Test-Path $priv)) {
  & $openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out $priv
  Write-Host "Private key created: $priv (keep it safe, never commit it)"
}
& $openssl pkey -in $priv -pubout -out results_public.pem

$secrets = (gh secret list --json name -q ".[].name") -split "`n"
if ($secrets -notcontains "ARTIFACT_PASSPHRASE") {
  $bytes = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  $passphrase = ($bytes | ForEach-Object { $_.ToString("x2") }) -join ""
  $passphrase | gh secret set ARTIFACT_PASSPHRASE
  Remove-Variable passphrase
  Write-Host "Secret ARTIFACT_PASSPHRASE set"
}
$choice = ""
$demoArgs = ""
if (($secrets -notcontains "CLAUDE_CODE_OAUTH_TOKEN") -and ($secrets -notcontains "ANTHROPIC_API_KEY")) {
  $providers = @("openai", "deepseek", "gemini", "kimi", "kimi-cn", "agnes")
  $choice = $providers | Where-Object { $secrets -contains (($_ -replace "-", "_").ToUpperInvariant() + "_API_KEY") } | Select-Object -First 1
  if ((-not $choice) -and ($secrets -contains "LLM_API_KEY")) { $choice = "existing" }
  if (-not $choice) {
    Write-Host "Model access"
    Write-Host "  1) a Claude Pro/Max subscription: run 'claude setup-token' in another terminal and paste the token"
    Write-Host "  2) an Anthropic API key (pay per token)"
    Write-Host "  Or type a provider name: openai (ChatGPT API), deepseek, gemini, kimi, kimi-cn or agnes"
    Write-Host "  For a CLI demo choose codex, gemini-cli or codex-deepseek (docs/agent-cli.md)"
    do { $choice = (Read-Host "Choose 1, 2 or a provider").Trim().ToLowerInvariant() }
    while (($providers + @("1", "2", "chatgpt", "codex", "gemini-cli", "codex-deepseek")) -notcontains $choice)
    if ($choice -eq "chatgpt") { $choice = "openai" }
  }
  $prefix = ""
  if ($choice -eq "1") { $name = "CLAUDE_CODE_OAUTH_TOKEN"; $prefix = "sk-ant-oat" }
  elseif ($choice -eq "2") { $name = "ANTHROPIC_API_KEY"; $prefix = "sk-ant-api" }
  elseif ($choice -eq "codex") { $name = "OPENAI_API_KEY"; $demoArgs = " -f model=codex:gpt-5" }
  elseif ($choice -eq "gemini-cli") { $name = "GEMINI_API_KEY"; $demoArgs = " -f model=gemini:gemini-2.5-flash" }
  elseif ($choice -eq "codex-deepseek") { $name = "LLM_API_KEY"; $demoArgs = " -f model=codex:deepseek-flash" }
  elseif ($choice -eq "existing") { $name = "LLM_API_KEY" }
  else {
    $name = ($choice -replace "-", "_").ToUpperInvariant() + "_API_KEY"
    $demoArgs = " -f llm_base_url=$choice"
  }
  if ($secrets -notcontains $name) {
    $kind = if ($choice -eq "2") { "Anthropic API key" } else { "token from claude setup-token" }
    if (($choice -eq "1") -and -not (Get-Command claude -ErrorAction SilentlyContinue)) {
      Write-Host "Claude Code is not installed here: npm install -g @anthropic-ai/claude-code, then claude setup-token"
    }
    while ($true) {
      $secure = Read-Host "Paste it (hidden)" -AsSecureString
      $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
      try { $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) -replace '\s', '' }
      finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
      if (-not $plain) { Write-Host "Nothing pasted, try again."; continue }
      if ($prefix -and -not $plain.StartsWith($prefix)) { Write-Host "Warning: it does not start with $prefix, like a $kind does." }
      if ($choice -eq "2") {
        # free endpoint, no tokens used; the key goes in a request header, not on a command line
        $status = 0
        try {
          $status = [int](Invoke-WebRequest -Uri "https://api.anthropic.com/v1/models" -Headers @{ "x-api-key" = $plain; "anthropic-version" = "2023-06-01" } -TimeoutSec 15 -UseBasicParsing -ErrorAction Stop).StatusCode
        } catch {
          if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
        }
        if (($status -eq 401) -or ($status -eq 403)) { Write-Host "Anthropic refused this key ($status): paste another one."; continue }
        if ($status -eq 200) { Write-Host "Key checked with Anthropic." }
      }
      break
    }
    $plain | gh secret set $name
    Remove-Variable plain
    Write-Host "Secret $name set"
  }
}

git add results_public.pem
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -qm "Add results public key"; git push -q; Write-Host "Public key committed and pushed" }
Write-Host ""
if ($choice -eq "existing") {
  Write-Host "LLM_API_KEY already exists. Choose the matching provider and model in Agent testers."
  exit 0
}
Write-Host "Done. Run the demo (2 Android + 2 iOS testers on the demo app, about 20 min):"
Write-Host "  gh workflow run agent-testers.yml$demoArgs"
Write-Host "Follow it:"
Write-Host "  gh run watch"
Write-Host "Then download and decrypt the reports:"
Write-Host "  bash scripts/collect.sh (gh run list --workflow agent-testers.yml -L 1 --json databaseId -q '.[0].databaseId')"
