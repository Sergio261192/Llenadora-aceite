# Importar_V2.10i.ps1  (Issue #12 - entrada de botellas y palas)
# Importa en el proyecto abierto en TIA V19 los bloques de la V2.10i generados por aplicar_v2_10i.py.
# Antes de importar, EXPORTA una copia de seguridad de todo lo que va a sustituir (carpeta Backup_<fecha>).
# NO carga nada en el PLC ni en el panel: solo importa y compila.
#
# Uso: Windows PowerShell 5.1, TIA abierto con la COPIA del proyecto y DESCONECTADO del PLC:
#   powershell -ExecutionPolicy Bypass -File .\Importar_V2.10i.ps1
# Los XML tienen que estar en la misma carpeta que este script.
# Solo algunos bloques (sin UDT ni HMI):  .\Importar_V2.10i.ps1 -Solo 30.Llenado
# Solo bloques y algunas pantallas:  .\Importar_V2.10i.ps1 -Solo 20.Entrada_Botellas,25.Palas -SoloPantallas 05_Ajustes_Esclusa
param([string[]]$Solo, [string[]]$SoloPantallas)
# con -File las listas llegan como un solo texto 'a,b': se separan aqui
$Solo = @($Solo | Where-Object { $_ } | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$SoloPantallas = @($SoloPantallas | Where-Object { $_ } | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -eq 'Core') { throw "Ejecuta este script en Windows PowerShell 5.1, no en PowerShell 7." }
$aqui = $PSScriptRoot

# --- 1. API de Openness -----------------------------------------------------
$apiRoot = "C:\Program Files\Siemens\Automation\Portal V19\PublicAPI"
$cands = Get-ChildItem $apiRoot -Recurse -Filter "Siemens.Engineering.dll" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\V19\\' }
if (-not $cands) { throw "No se encuentra la API V19 de Openness en $apiRoot" }
$dll = $cands | Sort-Object { if ($_.FullName -match 'net48') { 0 } else { 1 } }, { $_.FullName.Length } | Select-Object -First 1
[void][System.Reflection.Assembly]::LoadFrom($dll.FullName)

# --- 2. Instancia de TIA abierta ------------------------------------------------
$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
if ($procs.Count -eq 0) { throw "No hay ninguna instancia de TIA Portal abierta." }
if ($procs.Count -gt 1) {
    for ($i = 0; $i -lt $procs.Count; $i++) { $pp = if ($procs[$i].ProjectPath) { $procs[$i].ProjectPath.FullName } else { "(sin proyecto)" }; Write-Host "[$i] $pp" }
    $proc = $procs[[int](Read-Host "Elige la instancia")]
} else { $proc = $procs[0] }
Write-Host "Conectando con TIA Portal (acepta el aviso de acceso en TIA si aparece)..."
$tia = $proc.Attach()
$project = $tia.Projects | Select-Object -First 1
if (-not $project) { throw "No hay ningun proyecto abierto." }

Write-Host ""
Write-Host "Proyecto abierto: $($project.Name)" -ForegroundColor Yellow
if ($Solo) { Write-Host "MODO -Solo: SOLO se sustituye(n): $($Solo -join ', ') (sin UDT ni DB de datos; pantallas: $(if ($SoloPantallas) { $SoloPantallas -join ', ' } else { 'ninguna' }))" -ForegroundColor Cyan }
Write-Host "Se sustituiran: UDT_Parametros, DB_Parametros, DB_Parametros_Copia, DB_Selectores, 01.Alarmas, 10.Marcha_Maquina," -ForegroundColor Yellow
Write-Host "20.Entrada_Botellas, 25.Palas, 30.Llenado, 40.Ajuste_Formatos, 50.Salidas, la tabla HMI Tags_LlenadoraV2," -ForegroundColor Yellow
Write-Host "las pantallas 00_Principal, 03_Menu, 05_Ajustes_Esclusa, 11_Llenado (nueva) y la lista TL_Alarmas (V2.10i)." -ForegroundColor Yellow
Write-Host "Antes se exporta una copia de seguridad. No se carga nada en el PLC." -ForegroundColor Yellow
$ok = Read-Host "Escribe el nombre del proyecto para confirmar"
if ($ok -ne $project.Name) { Write-Host "Cancelado."; exit 1 }

# --- 3. PLC y HMI -------------------------------------------------------------------
$getSC = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.HW.Features.SoftwareContainer])
function Find-Software($items) { foreach ($di in $items) { $sc = $getSC.Invoke($di, $null); if ($sc -and $sc.Software) { $sc.Software }; Find-Software $di.DeviceItems } }
function Find-Devices($g) { foreach ($d in $g.Devices) { $d }; foreach ($s in $g.Groups) { Find-Devices $s } }
$devices = @($project.Devices) + @(foreach ($g in $project.DeviceGroups) { Find-Devices $g })
$soft = @(foreach ($dev in $devices) { Find-Software $dev.DeviceItems })
$plc = @($soft | Where-Object { $_ -is [Siemens.Engineering.SW.PlcSoftware] }) | Select-Object -First 1
$hmi = @($soft | Where-Object { $_.GetType().FullName -eq 'Siemens.Engineering.Hmi.HmiTarget' }) | Select-Object -First 1
if (-not $plc) { throw "No hay PLC en el proyecto." }
if ($Solo -and -not $SoloPantallas) { $hmi = $null }

function Find-Block($group, $name) {
    $b = $group.Blocks.Find($name); if ($b) { return $b }
    foreach ($g in $group.Groups) { $r = Find-Block $g $name; if ($r) { return $r } }
}
function Find-Type($group, $name) {
    $t = $group.Types.Find($name); if ($t) { return $t }
    foreach ($g in $group.Groups) { $r = Find-Type $g $name; if ($r) { return $r } }
}

$bloques = @('DB_Parametros', 'DB_Parametros_Copia', 'DB_Selectores', '01.Alarmas', '10.Marcha_Maquina', '20.Entrada_Botellas', '25.Palas', '30.Llenado', '40.Ajuste_Formatos', '50.Salidas')
if ($Solo) { $bloques = $Solo }
foreach ($f in @(if (-not $Solo) { 'UDT_Parametros' }) + $bloques) { if (-not (Test-Path (Join-Path $aqui "$f.xml"))) { throw "Falta $f.xml en $aqui" } }

# --- 4. Copia de seguridad ---------------------------------------------------------------
$bk = Join-Path $aqui ("Backup_" + (Get-Date -Format "yyyyMMdd_HHmm"))
New-Item -ItemType Directory -Force -Path $bk | Out-Null
$opt = [Siemens.Engineering.ExportOptions]::WithDefaults
$udt = Find-Type $plc.TypeGroup "UDT_Parametros"
if (-not $udt) { throw "No encuentro UDT_Parametros" }
if (-not $Solo) { try { $udt.Export([System.IO.FileInfo](Join-Path $bk "UDT_Parametros.xml"), $opt) } catch { Write-Host "  Aviso: UDT_Parametros sin copia (sin compilar; la copia buena es la de un Backup anterior)" -ForegroundColor Yellow } }
$destino = @{}
foreach ($n in $bloques) {
    $b = Find-Block $plc.BlockGroup $n
    if (-not $b) { throw "No encuentro el bloque $n" }
    try { $b.Export([System.IO.FileInfo](Join-Path $bk "$n.xml"), $opt) } catch { Write-Host "  Aviso: $n sin copia (sin compilar; la copia buena es la de un Backup anterior)" -ForegroundColor Yellow }
    $destino[$n] = $b.Parent
}
$tablaHmi = $null
$pantallas = @('00_Principal', '03_Menu', '05_Ajustes_Esclusa', '11_Llenado')
if ($SoloPantallas) { $pantallas = $SoloPantallas }
$tl = $null
if ($hmi) {
    if ((Test-Path (Join-Path $aqui "Tags_LlenadoraV2.xml")) -and -not $Solo) {
        $tablaHmi = $hmi.TagFolder.TagTables.Find("Tags_LlenadoraV2")
        if ($tablaHmi) { $tablaHmi.Export([System.IO.FileInfo](Join-Path $bk "Tags_LlenadoraV2.xml"), $opt) }
    }
    foreach ($p in $pantallas) {
        $sc = $hmi.ScreenFolder.Screens.Find($p)
        if ($sc) { $sc.Export([System.IO.FileInfo](Join-Path $bk "$p.xml"), $opt) }
    }
    $tl = $hmi.TextLists.Find("TL_Alarmas")
    if ($tl) { $tl.Export([System.IO.FileInfo](Join-Path $bk "TL_Alarmas.xml"), $opt) }
}
Write-Host "Copia de seguridad en $bk" -ForegroundColor Green

# --- 5. Importar ---------------------------------------------------------------------
$ov = [Siemens.Engineering.ImportOptions]::Override
if (-not $Solo) {
    Write-Host ""; Write-Host "Importando UDT_Parametros..."
    [void]$udt.Parent.Types.Import([System.IO.FileInfo](Join-Path $aqui "UDT_Parametros.xml"), $ov)
}
foreach ($n in $bloques) {
    Write-Host "Importando $n..."
    [void]$destino[$n].Blocks.Import([System.IO.FileInfo](Join-Path $aqui "$n.xml"), $ov)
}
# --- 5b. Compilar (el PLC se compila antes de importar el HMI: las variables HMI apuntan a miembros nuevos de los DB de instancia) ---------------------------------------------------------------------
$getCompiler = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.Compiler.ICompilable])
$log = Join-Path $aqui "resultado_importacion_V2.10i.txt"
"Proyecto: $($project.Name)  Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm')  Copia: $bk" | Out-File $log -Encoding UTF8
function Show-Messages($msgs, $indent) {
    foreach ($m in $msgs) {
        if ($m.State -ne 'Success' -and $m.Description) {
            $color = if ($m.State -eq 'Error') { 'Red' } else { 'Yellow' }
            Write-Host "$indent$($m.Path) $($m.Description)" -ForegroundColor $color
            "$indent[$($m.State)] $($m.Path) $($m.Description)" | Out-File $log -Append -Encoding UTF8
        }
        Show-Messages $m.Messages ($indent + "  ")
    }
}
function Compile-Obj($obj) {
    if (-not $obj) { return }
    Write-Host ""; Write-Host "Compilando $($obj.Name)..."
    try { $res = $getCompiler.Invoke($obj, $null).Compile() }
    catch {
        if ($_.Exception.ToString() -match 'online') { Write-Host "TIA esta ONLINE: desconecta y compila a mano." -ForegroundColor Yellow; return }
        throw
    }
    Show-Messages $res.Messages "  "
    $color = if ($res.ErrorCount -gt 0) { 'Red' } else { 'Green' }
    Write-Host "$($obj.Name): $($res.State) - $($res.ErrorCount) errores, $($res.WarningCount) avisos" -ForegroundColor $color
    "$($obj.Name): $($res.State) - $($res.ErrorCount) errores, $($res.WarningCount) avisos" | Out-File $log -Append -Encoding UTF8
}
Compile-Obj $plc

if ($tablaHmi) {
    Write-Host "Importando la tabla HMI Tags_LlenadoraV2..."
    [void]$hmi.TagFolder.TagTables.Import([System.IO.FileInfo](Join-Path $aqui "Tags_LlenadoraV2.xml"), $ov)
}
if ($hmi) {
    if ((Test-Path (Join-Path $aqui "TL_Alarmas.xml")) -and -not $Solo) {
        Write-Host "Importando la lista de textos TL_Alarmas (A09, A16)..."
        [void]$hmi.TextLists.Import([System.IO.FileInfo](Join-Path $aqui "TL_Alarmas.xml"), $ov)
    }
    foreach ($p in $pantallas) {
        if (Test-Path (Join-Path $aqui "$p.xml")) {
            Write-Host "Importando la pantalla $p..."
            [void]$hmi.ScreenFolder.Screens.Import([System.IO.FileInfo](Join-Path $aqui "$p.xml"), $ov)
        }
    }
}
Write-Host "Importacion terminada." -ForegroundColor Green
Compile-Obj $hmi

Write-Host ""
Write-Host "Resultado en $log. NO se ha cargado nada en el PLC." -ForegroundColor Green
Write-Host "Si hay errores: pasa resultado_importacion_V2.10i.txt a Claude. Para volver atras: importa los XML de $bk." -ForegroundColor Yellow
