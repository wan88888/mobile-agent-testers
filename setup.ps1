# Windows version of setup.sh (PowerShell 5.1 or 7). Run it from the repo folder:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
# 1. creates the key pair that encrypts results (private half stays on this PC)
# 2. sets the ARTIFACT_PASSPHRASE secret
# 3. asks for a model credential and stores it as a secret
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
$credentials = @{
  "1" = "CLAUDE_CODE_OAUTH_TOKEN"
  "2" = "ANTHROPIC_API_KEY"
  "openai" = "OPENAI_API_KEY"
  "gemini" = "GEMINI_API_KEY"
  "deepseek" = "LLM_API_KEY"
}
if (-not ($secrets | Where-Object { $credentials.ContainsValue($_) })) {
  Write-Host "Choose a credential (see docs/agent-cli.md for supported models)"
  Write-Host "  1) Claude subscription token from claude setup-token"
  Write-Host "  2) Anthropic API key"
  Write-Host "  openai, gemini or deepseek) Provider API key"
  do { $choice = Read-Host "Choose 1, 2, openai, gemini or deepseek" } until ($credentials.ContainsKey($choice))
  $name = $credentials[$choice]
  $prefix = switch ($choice) { "1" { "sk-ant-oat" } "2" { "sk-ant-api" } }
  do {
    $secure = Read-Host "Paste it (hidden)" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $plain = ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)).Trim() }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if (-not $plain) { Write-Host "Nothing pasted, try again." }
  } while (-not $plain)
  if ($prefix -and (-not $plain.StartsWith($prefix))) { Write-Host "Warning: it does not start with $prefix." }
  $plain | gh secret set $name
  Remove-Variable plain
  Write-Host "Secret $name set"
  $secrets = @($name)
}

git add results_public.pem
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -qm "Add results public key"; git push -q; Write-Host "Public key committed and pushed" }
Write-Host ""
$modelArg = ""
if (($secrets -notcontains "CLAUDE_CODE_OAUTH_TOKEN") -and ($secrets -notcontains "ANTHROPIC_API_KEY")) {
  if ($secrets -contains "OPENAI_API_KEY") { $modelArg = " -f model=codex:gpt-5" }
  elseif ($secrets -contains "GEMINI_API_KEY") { $modelArg = " -f model=gemini:gemini-2.5-flash" }
  elseif ($choice -eq "deepseek") { $modelArg = " -f model=codex:deepseek-flash" }
  else {
    Write-Host "LLM_API_KEY already exists. Choose the matching provider and model in Agent testers."
    exit 0
  }
}
Write-Host "Done. Run the demo (2 Android + 2 iOS testers on the demo app, about 20 min):"
Write-Host "  gh workflow run agent-testers.yml$modelArg"
Write-Host "Follow it:"
Write-Host "  gh run watch"
