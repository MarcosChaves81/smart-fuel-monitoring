# Smart Fuel Monitoring - Grupo 13. Instalacion local independiente.
# Ejecutar desde cualquier carpeta; los dos archivos 7z deben estar junto al script.
[CmdletBinding()]
param([ValidateRange(1024,65535)][int]$Port = 3001)
$ErrorActionPreference = 'Stop'
$pg = "sfm-grupo13-pg-$Port"
$mb = "sfm-grupo13-mb-$Port"
$net = "sfm-grupo13-net-$Port"
$vol = "sfm-grupo13-data-$Port"
$base = "http://127.0.0.1:$Port"
$goldDb = 'smart_fuel_us08_review'
$seven = Join-Path $env:ProgramFiles '7-Zip\7z.exe'
$archiveApp = Join-Path $PSScriptRoot 'metabase_grupo13.7z'
$archiveGold = Join-Path $PSScriptRoot 'smart_fuel_gold_demo.7z'
$temp = Join-Path ([IO.Path]::GetTempPath()) ('sfm-install-' + [guid]::NewGuid().ToString('N'))
function D([string[]]$a) {
    & docker @a
    if ($LASTEXITCODE -ne 0) { throw "Docker fallo: $($a[0]). No se borraran datos existentes." }
}
function New-Password { [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N') }
function Secret([string]$prompt) {
    $s = Read-Host $prompt -AsSecureString
    try { ([pscredential]::new('local', $s)).GetNetworkCredential().Password }
    finally { $s.Dispose() }
}
if (!(Test-Path $seven)) { throw 'Instala 7-Zip primero: winget install --id 7zip.7zip --exact' }
foreach ($f in @($archiveApp,$archiveGold)) { if (!(Test-Path -LiteralPath $f)) { throw "Falta $f" } }
$null = D @('info','--format','{{.ServerVersion}}')
$names = D @('ps','-a','--format','{{.Names}}')
$nets = D @('network','ls','--format','{{.Name}}')
$vols = D @('volume','ls','--format','{{.Name}}')
if (($names -contains $pg) -or ($names -contains $mb) -or ($nets -contains $net) -or ($vols -contains $vol)) {
    throw 'Ya existe un entorno con ese puerto. No se modifica. Usa otro puerto con -Port 3002 (si esta libre).'
}
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
try { $listener.Start() } catch { throw "Puerto $Port ocupado. Usa otro puerto con -Port 3002." } finally { $listener.Stop() }
$null = New-Item -ItemType Directory -Path $temp
try {
    Write-Host '[1/5] Extrayendo respaldos. Ingresa la clave del nuevo archivo 7-Zip.'
    & $seven x $archiveApp "-o$temp"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo extraer el respaldo de Metabase.' }
    & $seven x $archiveGold "-o$temp"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo extraer Gold.' }
    $appFile = Join-Path $temp 'metabase_grupo13.dump'
    $goldFile = Join-Path $temp 'smart_fuel_gold_demo.sql'
    if (!(Test-Path $appFile) -or !(Test-Path $goldFile)) { throw 'Los archivos internos no tienen los nombres esperados.' }
    $adminPassword = Secret 'Contrasena de admin@smartfuel.example (la del respaldo nuevo)'
    if ([string]::IsNullOrWhiteSpace($adminPassword)) { throw 'La contrasena de administrador no puede estar vacia.' }
    # Generar las tres claves de PostgreSQL automaticamente, sin pedirlas al equipo.
    $pgPassword = New-Password
    $appPassword = New-Password
    $readerPassword = New-Password
    Write-Host '[2/5] Creando PostgreSQL aislado...'
    $null = D @('network','create',$net)
    $null = D @('volume','create',$vol)
    $env:POSTGRES_PASSWORD = $pgPassword
    try { $null = D @('run','-d','--name',$pg,'--network',$net,'--network-alias','postgres','-e','POSTGRES_USER=fuel_user','-e','POSTGRES_PASSWORD','-v',"${vol}:/var/lib/postgresql/data",'postgres:16') }
    finally { Remove-Item Env:POSTGRES_PASSWORD -ErrorAction SilentlyContinue }
    $ready = $false
    for ($i=0; $i -lt 120; $i++) {
        & docker exec $pg pg_isready -h 127.0.0.1 -U fuel_user -d postgres 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 2
    }
    if (!$ready) { throw 'PostgreSQL no inicio. Revisa Docker Desktop.' }
    # Las claves generadas solo contienen caracteres hexadecimales.
    $roles = "CREATE ROLE metabase_app_user LOGIN PASSWORD '$appPassword'; CREATE ROLE metabase_reader LOGIN PASSWORD '$readerPassword';"
    $roles | & docker exec -i $pg psql -X -q -U fuel_user -d postgres -v ON_ERROR_STOP=1
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron crear los roles.' }
    $null = D @('exec',$pg,'createdb','-U','fuel_user','-O','metabase_app_user','metabase_app')
    $null = D @('exec',$pg,'createdb','-U','fuel_user',$goldDb)
    Write-Host '[3/5] Restaurando tablero y Gold...'
    $null = D @('cp',$appFile,"${pg}:/tmp/app.dump")
    $null = D @('cp',$goldFile,"${pg}:/tmp/gold.sql")
    $null = D @('exec',$pg,'pg_restore','-U','fuel_user','-d','metabase_app','--no-owner','--no-acl','--role=metabase_app_user','--exit-on-error','--single-transaction','/tmp/app.dump')
    $null = D @('exec',$pg,'psql','-X','-U','fuel_user','-d',$goldDb,'-v','ON_ERROR_STOP=1','--single-transaction','-q','-f','/tmp/gold.sql')
    $grants = "GRANT CONNECT ON DATABASE $goldDb TO metabase_reader; GRANT USAGE ON SCHEMA analytics TO metabase_reader; GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO metabase_reader;"
    $null = D @('exec',$pg,'psql','-X','-U','fuel_user','-d',$goldDb,'-v','ON_ERROR_STOP=1','-c',$grants)
    $null = D @('exec',$pg,'rm','-f','/tmp/app.dump','/tmp/gold.sql')
    # Verificar las credenciales desde otro contenedor antes de iniciar Metabase.
    try {
        $env:PGPASSWORD = $appPassword
        $null = D @('run','--rm','--network',$net,'-e','PGPASSWORD','postgres:16','psql','-h',$pg,'-U','metabase_app_user','-d','metabase_app','-c','SELECT current_user;')
        $env:PGPASSWORD = $readerPassword
        $count = D @('run','--rm','--network',$net,'-e','PGPASSWORD','postgres:16','psql','-h',$pg,'-U','metabase_reader','-d',$goldDb,'-At','-c','SELECT COUNT(*) FROM analytics.fact_measurements;')
        if (($count -join '').Trim() -ne '221920') { throw 'Gold no coincide con el conteo esperado.' }
    } finally { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
    Write-Host '[4/5] Iniciando Metabase...'
    $env:MB_DB_PASS = $appPassword
    try { $null = D @('run','-d','--name',$mb,'--network',$net,'-p',"127.0.0.1:${Port}:3000",'-e','MB_DB_TYPE=postgres','-e','MB_DB_DBNAME=metabase_app','-e','MB_DB_PORT=5432','-e',"MB_DB_HOST=$pg",'-e','MB_DB_USER=metabase_app_user','-e','MB_DB_PASS','-e',"MB_SITE_URL=$base",'metabase/metabase:v0.65.7.4') }
    finally { Remove-Item Env:MB_DB_PASS -ErrorAction SilentlyContinue }
    $ready = $false
    for ($i=0; $i -lt 150; $i++) {
        try { $h = Invoke-RestMethod -Uri "$base/api/health" -TimeoutSec 5; if ($h.status -eq 'ok') { $ready = $true; break } } catch {}
        Start-Sleep -Seconds 2
    }
    if (!$ready) { throw "Metabase no respondio. Consulta docker logs --tail 60 $mb" }
    Write-Host '[5/5] Actualizando la conexion existente a Gold...'
    try {
        $loginBody = @{username='admin@smartfuel.example';password=$adminPassword} | ConvertTo-Json -Compress
        $session = Invoke-RestMethod -Method Post -Uri "$base/api/session" -ContentType 'application/json' -Body $loginBody
        $headers = @{'X-Metabase-Session'=$session.id}
        $db = Invoke-RestMethod -Uri "$base/api/database/2" -Headers $headers
        if ($db.name -ne 'Smart Fuel Monitoring - Gold' -or $db.engine -ne 'postgres' -or !$db.details) { throw 'Conexion inesperada.' }
        # Conservar los detalles y el ID de la conexion, incluidos los filtros de esquema.
        $details = @{}
        foreach ($prop in $db.details.PSObject.Properties) { $details[$prop.Name] = $prop.Value }
        $details['host'] = $pg
        $details['port'] = 5432
        $details['dbname'] = $goldDb
        $details['user'] = 'metabase_reader'
        $details['password'] = $readerPassword
        $body = @{name=$db.name;engine='postgres';details=$details} | ConvertTo-Json -Depth 20 -Compress
        $null = Invoke-RestMethod -Method Put -Uri "$base/api/database/2" -Headers $headers -ContentType 'application/json' -Body $body
        Write-Host 'Instalacion completada. Abre el tablero e ingresa como demo@smartfuel.example.' -ForegroundColor Green
        Write-Host "$base/dashboard/3"
    } catch {
        Write-Warning 'Metabase inicio, pero no se pudo actualizar Gold automaticamente. No reinstales ni borres los datos.'
        Write-Host 'Para completar manualmente, ejecuta:'
        Write-Host "docker exec -it $pg psql -U fuel_user -d postgres -c `"\password metabase_reader`""
        Write-Host "Despues entra en $base como administrador, edita Smart Fuel Monitoring - Gold y usa la clave nueva, host $pg, puerto 5432, base $goldDb, usuario metabase_reader. Guarda y abre el tablero."
        throw 'Falta completar la conexion a Gold.'
    } finally {
        if ($headers) { try { $null = Invoke-RestMethod -Method Delete -Uri "$base/api/session" -Headers $headers -TimeoutSec 10 } catch {} }
        Remove-Variable loginBody,session,headers,body,details,db -ErrorAction SilentlyContinue
    }
} finally {
    Remove-Variable pgPassword,appPassword,readerPassword,adminPassword,roles -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
