function gs { git status @args }
function gd { git diff @args }
function gds { git diff --staged @args }
function glog { git log --oneline --graph --decorate --all @args }
function gb { git branch -vv @args }
function gf { git fetch --all --prune @args }
function dps { docker ps @args }
function dpa { docker ps -a @args }
function di { docker images @args }
function dc { docker compose @args }
function dcu { docker compose up -d @args }
function dcd { docker compose down @args }
function dcl { docker compose logs -f @args }
function pa { php artisan @args }
function pat { php artisan test @args }
function par { php artisan route:list @args }
function pam { php artisan migrate @args }
function pai { php artisan inspire @args }
function cinstall { composer install @args }
function cpu { composer update @args }
function cpa { composer dump-autoload @args }
function ninstall { npm install @args }
function nrd { npm run dev @args }
function nrb { npm run build @args }
function nrt { npm run test @args }
function piplist { python -m pip list @args }
function pipout { python -m pip list --outdated @args }
function lint { python -m ruff check . @args }
function fmtcheck { python -m ruff format --check . @args }

function venv {
    $activate = Join-Path $PWD.Path '.venv\Scripts\Activate.ps1'
    if (-not (Test-Path -LiteralPath $activate -PathType Leaf)) {
        throw 'No virtual environment found. Run mkvenv.'
    }
    & $activate
}
function mkvenv {
    if ($env:VIRTUAL_ENV) { throw 'Deactivate the current environment first.' }
    if (Test-Path -LiteralPath '.venv') { throw '.venv already exists. Run venv.' }
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
    venv
    if ($env:VIRTUAL_ENV -ne (Join-Path $PWD.Path '.venv')) { throw 'Activation failed.' }
    Write-Host '[PASS] Virtual environment created and activated.' -ForegroundColor Green
}
