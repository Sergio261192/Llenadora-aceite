# Importar_Registro_Fase0.ps1  (Issue #10 - Fase 0)
# Añade al proyecto (V2.10h) un registrador de diagnóstico del final de cada llenado. SOLO LEE: no cambia la máquina.
#  - Variable E_PRESION_BRUTO (Int) en la direccion de la entrada analogica de presion (por defecto %IW64; cambiala con -DirPresion).
#  - Fuente externa Registro_Fase0.scl -> FB Registro_Fase0 + DB de instancia DB_Registro_Fase0 (carpeta Fase0).
#  - Main (OB1) = el de V2.10h + una red final que llama al registrador.
# Uso: Windows PowerShell 5.1 con TIA V19 abierto y DESCONECTADO del PLC:
#   powershell -ExecutionPolicy Bypass -File .\Importar_Registro_Fase0.ps1 -DirPresion "%IW64"
param([string]$DirPresion = "%IW64")
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -eq 'Core') { throw "Ejecuta este script en Windows PowerShell 5.1, no en PowerShell 7." }

# --- 1. API de Openness -----------------------------------------------------
$apiRoot = "C:\Program Files\Siemens\Automation\Portal V19\PublicAPI"
$cands = Get-ChildItem $apiRoot -Recurse -Filter "Siemens.Engineering.dll" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match '\\V19\\' }
if (-not $cands) { throw "No se encuentra la API V19 de Openness en $apiRoot" }
$dll = $cands | Sort-Object { if ($_.FullName -match 'net48') { 0 } else { 1 } }, { $_.FullName.Length } | Select-Object -First 1
[void][System.Reflection.Assembly]::LoadFrom($dll.FullName)
Write-Host "API: $($dll.FullName)"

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
Write-Host "Este script SOLO AÑADE el registrador de la Fase 0 (Registro_Fase0 + DB_Registro_Fase0 + variable E_PRESION_BRUTO) y una red al final de Main." -ForegroundColor Yellow
Write-Host "No toca ningun otro bloque, DB ni valor." -ForegroundColor Yellow
$ok = Read-Host "Escribe el nombre del proyecto para confirmar"
if ($ok -ne $project.Name) { Write-Host "Cancelado."; exit 1 }

# --- 3. PLC -------------------------------------------------------------------
$getService = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.HW.Features.SoftwareContainer])
function Find-PlcSoftware($items) { foreach ($di in $items) { $sc = $getService.Invoke($di, $null); if ($sc -and $sc.Software -is [Siemens.Engineering.SW.PlcSoftware]) { $sc.Software }; Find-PlcSoftware $di.DeviceItems } }
function Find-Devices($g) { foreach ($d in $g.Devices) { $d }; foreach ($s in $g.Groups) { Find-Devices $s } }
$devices = @($project.Devices) + @(foreach ($g in $project.DeviceGroups) { Find-Devices $g })
$plcs = @(foreach ($dev in $devices) { Find-PlcSoftware $dev.DeviceItems })
if ($plcs.Count -eq 0) { throw "No hay PLC en el proyecto." }
if ($plcs.Count -gt 1) { for ($i = 0; $i -lt $plcs.Count; $i++) { Write-Host "[$i] $($plcs[$i].Name)" }; $plc = $plcs[[int](Read-Host "Elige el PLC")] } else { $plc = $plcs[0] }
Write-Host "PLC: $($plc.Name)"

function Find-Block($group, $name) {
    $b = $group.Blocks.Find($name); if ($b) { return $b }
    foreach ($g in $group.Groups) { $r = Find-Block $g $name; if ($r) { return $r } }
}
function Find-Type($group, $name) {
    $t = $group.Types.Find($name); if ($t) { return $t }
    foreach ($g in $group.Groups) { $r = Find-Type $g $name; if ($r) { return $r } }
}
function Get-TagTables($g) { foreach ($t in $g.TagTables) { $t }; foreach ($s in $g.Groups) { Get-TagTables $s } }

# --- 4. Variable de presion en bruto ---------------------------------------------------------
Write-Host ""; Write-Host "Variable E_PRESION_BRUTO ($DirPresion)..."
$ya = $null; $ocupa = $null
foreach ($t in @(Get-TagTables $plc.TagTableGroup)) { foreach ($v in @($t.Tags)) {
    if ($v.Name -eq "E_PRESION_BRUTO") { $ya = $v }
    elseif ("$($v.LogicalAddress)".ToUpper() -eq $DirPresion.ToUpper()) { $ocupa = $v } } }
if ($ocupa) { Write-Host "  La direccion $DirPresion ya la usa la variable '$($ocupa.Name)': se usa esa misma direccion con otro nombre (permitido en TIA solo si el tipo coincide)." -ForegroundColor Yellow }
if ($ya) { $ya.LogicalAddress = $DirPresion; $ya.DataTypeName = "Int"; Write-Host "  OK  (ya existia; ajustada)" -ForegroundColor Green }
else {
    $tabla = @(Get-TagTables $plc.TagTableGroup) | Where-Object { $_.Name -eq "Variables_I_O" } | Select-Object -First 1
    if (-not $tabla) { $tabla = @(Get-TagTables $plc.TagTableGroup) | Select-Object -First 1 }
    [void]$tabla.Tags.Create("E_PRESION_BRUTO", "Int", $DirPresion)
    Write-Host "  OK  creada en '$($tabla.Name)'" -ForegroundColor Green
}

# --- 5. FB desde la fuente SCL + DB de instancia -------------------------------------------------
Write-Host ""; Write-Host "Generando Registro_Fase0 desde Registro_Fase0.scl..."
$scl = Join-Path $PSScriptRoot "Registro_Fase0.scl"
$fuentes = $plc.ExternalSourceGroup.ExternalSources
$vieja = $fuentes.Find("Registro_Fase0.scl"); if ($vieja) { $vieja.Delete() }
$src = $fuentes.CreateFromFile("Registro_Fase0.scl", $scl)
try { $src.GenerateBlocksFromSource([Siemens.Engineering.SW.ExternalSources.GenerateBlockOption]::KeepOnDeletion) } catch { $src.GenerateBlocksFromSource() }
Write-Host "  OK  Registro_Fase0" -ForegroundColor Green
if (-not (Find-Block $plc.BlockGroup "DB_Registro_Fase0")) {
    $g = $plc.BlockGroup.Groups.Find("Fase0"); if (-not $g) { $g = $plc.BlockGroup.Groups.Create("Fase0") }
    [void]$g.Blocks.CreateInstanceDB("DB_Registro_Fase0", $true, 1, "Registro_Fase0")
    Write-Host "  OK  DB_Registro_Fase0" -ForegroundColor Green
}

# --- 6. Main con la red del registrador ----------------------------------------------------------------
Write-Host ""; Write-Host "Importando Main (V2.10h + red Registro Fase 0)..."
[void]$plc.BlockGroup.Blocks.Import([System.IO.FileInfo](Join-Path $PSScriptRoot "Main.xml"), [Siemens.Engineering.ImportOptions]::Override)
Write-Host "  OK  Main" -ForegroundColor Green

# --- 7. Compilar ---------------------------------------------------------------------
$getCompiler = [Siemens.Engineering.IEngineeringServiceProvider].GetMethod("GetService").MakeGenericMethod([Siemens.Engineering.Compiler.ICompilable])
function Show-Messages($msgs, $indent) {
    foreach ($m in $msgs) {
        if ($m.State -ne 'Success' -and $m.Description) {
            $color = if ($m.State -eq 'Error') { 'Red' } else { 'Yellow' }
            Write-Host "$indent$($m.Path) $($m.Description)" -ForegroundColor $color
        }
        Show-Messages $m.Messages ($indent + "  ")
    }
}
Write-Host ""; Write-Host "Compilando software del PLC..."
try { $res = $getCompiler.Invoke($plc, $null).Compile() }
catch {
    if ($_.Exception.ToString() -match 'online') {
        Write-Host "La importacion ha terminado bien, pero TIA esta ONLINE con el PLC y asi no se puede compilar desde el script." -ForegroundColor Yellow
        Write-Host "Pulsa 'Desconectar online' en TIA, compila el PLC (Compilar > Software) y carga el software." -ForegroundColor Yellow
        return
    }
    throw
}
Show-Messages $res.Messages "  "
$color = if ($res.ErrorCount -gt 0) { 'Red' } else { 'Green' }
Write-Host "Resultado: $($res.State) - $($res.ErrorCount) errores, $($res.WarningCount) avisos" -ForegroundColor $color
$log = Join-Path $PSScriptRoot "resultado_importacion.txt"
"Proyecto: $($project.Name)  Resultado: $($res.State)  Errores: $($res.ErrorCount)  Avisos: $($res.WarningCount)" | Out-File $log -Encoding UTF8
Write-Host "Si hay 0 errores, guarda el proyecto (Ctrl+S) y carga SOLO el software en el PLC. El HMI no cambia." -ForegroundColor Green
